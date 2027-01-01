#include "pcm_client.h"
#include <errno.h>
#include <fcntl.h>
#include <poll.h>
#include <string.h>
#include <time.h>
#include <unistd.h>
#include <sys/socket.h>

int64_t wing_pcm_now_ms(void)
{
    struct timespec t;
    if(clock_gettime(CLOCK_MONOTONIC,&t)!=0)return -1;
    return (int64_t)t.tv_sec*1000+t.tv_nsec/1000000;
}
static bool transient(int e){ return e==EAGAIN || e==EINTR; }
void wing_pcm_close(struct wing_pcm_client* c)
{
    if(c->fd>=0)close(c->fd);
    c->fd=-1;
}
bool wing_pcm_adopt(struct wing_pcm_client* c,int fd)
{
    memset(c,0,sizeof *c);c->fd=-1;c->seq=1;c->state=PCM_NEW;
    if(fd<=STDERR_FILENO){c->error=EINVAL;return false;}
    c->fd=fd;
    int mode=fcntl(fd,F_GETFL),flags=fcntl(fd,F_GETFD);
    if(mode<0 || flags<0)goto bad;
    if((mode&O_ACCMODE)!=O_RDWR || !(mode&O_NONBLOCK)){errno=EINVAL;goto bad;}
    if(fcntl(fd,F_SETFD,flags|FD_CLOEXEC)<0)goto bad;
#ifndef __DUNIT__
    int type=0;socklen_t len=sizeof type;
    if(getsockopt(fd,SOL_SOCKET,SO_TYPE,&type,&len)!=0 || len!=sizeof type || type!=SOCK_SEQPACKET)goto bad;
#endif
    return true;
bad:
    c->error=errno?errno:EINVAL;
    wing_pcm_close(c);return false;
}
static ssize_t write_packet(int fd,const void* p,size_t size)
{
#ifdef __DUNIT__
    return write(fd,p,size);
#else
    return send(fd,p,size,MSG_NOSIGNAL);
#endif
}
static ssize_t read_packet(int fd,void* p,size_t size)
{
#ifdef __DUNIT__
    return read(fd,p,size);
#else
    return recv(fd,p,size,MSG_TRUNC);
#endif
}
static enum wing_pcm_transfer failed(struct wing_pcm_client* c,int error)
{
    c->error=error?error:EIO;
    wing_pcm_close(c);
    return WING_PCM_FAILED;
}
/* Poll, cancellation checked prior to send; after send complete an outstanding
 * ACK within its bounded deadline even when asked to interrupt. If completion
 * is uncertain the endpoint is poisoned rather than replaying DATA/commands. */
static int wait_event(int fd,short events,int64_t end,wing_pcm_cancel cancel,void* data,bool sent)
{
    bool tightened=false;
    for(;;){
        int64_t now=wing_pcm_now_ms();
        if(now<0)return -EIO;
        if(cancel && cancel(data)){
            if(!sent)return -ECANCELED;
            if(!tightened && end>now+250){end=now+250;tightened=true;}
        }
        if(now>=end)return -ETIMEDOUT;
        int ms=(int)(end-now);if(ms>10)ms=10;
        struct pollfd p={fd,events,0};int rc=poll(&p,1,ms);
        if(rc<0 && !transient(errno))return -errno;
        if(rc>0){
            if(p.revents&(POLLERR|POLLNVAL))return -EIO;
            if(p.revents&events)return 0;
            if(p.revents&POLLHUP)return -EPIPE;
        }
    }
}
enum wing_pcm_transfer wing_pcm_request(struct wing_pcm_client* c,uint16_t op,const void* body,size_t n,int64_t deadline,wing_pcm_cancel cancel,void* data)
{
    unsigned char packet[PCM_MAX_PACKET], reply[PCM_MAX_PACKET];
    if(c->fd<0)return WING_PCM_FAILED;
    if(n>sizeof packet-PCM_WIRE_HEADER || !c->seq || c->seq==UINT32_MAX || (n && !body))
        return failed(c,EINVAL);
    int64_t now=wing_pcm_now_ms();
    if(now<0 || deadline<=now)return failed(c,ETIMEDOUT);
    int64_t ack_end=now+1000;if(ack_end>deadline)ack_end=deadline;
    pcm_header(packet,op,c->seq,(uint32_t)n);
    if(n)memcpy(packet+PCM_WIRE_HEADER,body,n);
    for(;;){
        if(cancel && cancel(data))return WING_PCM_INTERRUPTED;
        const ssize_t sent=write_packet(c->fd,packet,PCM_WIRE_HEADER+n);
        if(sent==(ssize_t)(PCM_WIRE_HEADER+n))break;
        if(sent>=0 || !transient(errno))return failed(c,sent>=0?EIO:errno);
        int e=wait_event(c->fd,POLLOUT,ack_end,cancel,data,false);
        if(e==-ECANCELED)return WING_PCM_INTERRUPTED;
        if(e)return failed(c,-e);
    }
    for(;;){
        const ssize_t received=read_packet(c->fd,reply,sizeof reply);
        if(received==PCM_WIRE_REPLY)break;
        if(received>=0 || !transient(errno))return failed(c,received==0?EPIPE:received>=0?EPROTO:errno);
        int e=wait_event(c->fd,POLLIN,ack_end,cancel,data,true);
        if(e)return failed(c,-e);
    }
    if(pcm_load32(reply)!=PCM_MAGIC || pcm_load16(reply+4)!=PCM_VERSION ||
       pcm_load16(reply+6)!=(op|0x8000u) || pcm_load32(reply+8)!=c->seq ||
       pcm_load32(reply+12)!=PCM_WIRE_REPLY-PCM_WIRE_HEADER)
        return failed(c,EPROTO);
    ++c->seq;
    c->remote_result=pcm_load32(reply+16);c->state=pcm_load32(reply+20);
    c->free_frames=pcm_load32(reply+24);c->device_error=pcm_load32(reply+28);
    c->submitted=pcm_load64(reply+32);c->epoch=pcm_load64(reply+40);
    if(c->remote_result>PCM_DEVICE_FAILED || c->state>PCM_FAILED || c->free_frames>PCM_RING_FRAMES)
        return failed(c,EPROTO);
    if(c->state==PCM_FAILED || c->remote_result==PCM_DEVICE_FAILED){
        c->error=c->device_error?(int)c->device_error:EIO;
        return WING_PCM_FAILED;
    }
    if(c->remote_result==PCM_FULL && op==PCM_DATA)return WING_PCM_FULL;
    if(c->remote_result!=PCM_OK){c->error=EPROTO;return WING_PCM_FAILED;}
    c->error=0;return WING_PCM_OK;
}
