#include <gio/gio.h>
#include <sys/socket.h>
#include <sys/un.h>
#include <unistd.h>
#include <fcntl.h>
#include <errno.h>
#include <string.h>
#include <stdio.h>
#include <stdint.h>
#include <stddef.h>

static gboolean ready(GSocket *socket,GIOCondition condition,gpointer data)
{
    (void)socket;
    if(condition & G_IO_IN) *(gboolean*)data=TRUE;
    return G_SOURCE_REMOVE;
}
static int fail(const char *where,GError *error)
{
    printf("GS_FAIL %s: %s\n",where,error?error->message:"none");
    g_clear_error(&error); return 1;
}
extern int native_wpe_pair(int fd[2]);
int main(void)
{
    int p[2];
    if(native_wpe_pair(p))return 1;
    GError *error=NULL;
    GSocket *a=g_socket_new_from_fd(p[0],&error);
    if(!a)return fail("adopt a",error);
    GSocket *b=g_socket_new_from_fd(p[1],&error);
    if(!b)return fail("adopt b",error);
    g_socket_set_blocking(a,FALSE); g_socket_set_blocking(b,FALSE);
    if(g_socket_get_family(a)!=G_SOCKET_FAMILY_UNIX || g_socket_get_socket_type(a)!=G_SOCKET_TYPE_SEQPACKET ||
       !g_socket_is_connected(a)||!g_socket_is_connected(b)||
       !(fcntl(p[0],F_GETFL)&O_NONBLOCK))return fail("metadata",NULL);
    GSocketAddress *local=g_socket_get_local_address(a,&error);
    if(!local)return fail("local address",error);
    GSocketAddress *peer=g_socket_get_remote_address(a,&error);
    if(!peer)return fail("remote address",error);
    if(g_socket_address_get_family(local)!=G_SOCKET_FAMILY_UNIX||
       g_socket_address_get_family(peer)!=G_SOCKET_FAMILY_UNIX)return fail("unnamed family",NULL);
    g_object_unref(local);g_object_unref(peer);
    puts("GS_NATIVE_ADOPT_METADATA_PASS");
    char buf[64]={0};
    GInputVector in={buf,sizeof buf};
    int flags=0;GSocketControlMessage **messages=NULL;gint count=0;
    if(g_socket_receive_message(b,NULL,&in,1,&messages,&count,&flags,NULL,&error)!=-1
       || !g_error_matches(error,G_IO_ERROR,G_IO_ERROR_WOULD_BLOCK))return fail("empty nonblock",error);
    g_clear_error(&error);
    GMainContext *context=g_main_context_new(); gboolean fired=FALSE;
    GSource *source=g_socket_create_source(b,G_IO_IN,NULL);
    g_source_set_callback(source,G_SOURCE_FUNC(ready),&fired,NULL);
    g_source_attach(source,context);
    const char first[]="Wing:",second[]=" GSocket",third[]=" native";
    GOutputVector v[3]={{first,sizeof first-1},{second,sizeof second-1},{third,sizeof third}};
    const char expected[]="Wing: GSocket native";
    if(g_socket_send_message(a,NULL,v,3,NULL,0,0,NULL,&error)!=(gssize)sizeof expected)return fail("send scatter",error);
    const char next[]="second";
    GOutputVector v2={next,sizeof next};
    if(g_socket_send_message(a,NULL,&v2,1,NULL,0,0,NULL,&error)!=(gssize)sizeof next)return fail("send second",error);
    for(int i=0;i<16&&!fired;++i)g_main_context_iteration(context,FALSE);
    if(!fired)return fail("GSocket source readiness",NULL);
    g_source_unref(source);g_main_context_unref(context);
    char one[7]={0},two[57]={0};GInputVector ins[2]={{one,sizeof one},{two,sizeof two}};
    if(g_socket_receive_message(b,NULL,ins,2,&messages,&count,&flags,NULL,&error)!=(gssize)sizeof expected
       ||count!=0||flags||memcmp(one,expected,sizeof one)||memcmp(two,expected+sizeof one,sizeof expected-sizeof one))return fail("scatter receive",error);
    g_free(messages);messages=NULL;count=0;
    memset(buf,0,sizeof buf);flags=0;
    if(g_socket_receive_message(b,NULL,&in,1,&messages,&count,&flags,NULL,&error)!=(gssize)sizeof next
       ||count||flags||memcmp(buf,next,sizeof next))return fail("packet boundary",error);
    g_free(messages);
    puts("GS_NATIVE_ATOMIC_SCATTER_AND_SOURCE_PASS");
    /* An explicit local-only unsupported ancillary request must not enqueue. */
    struct iovec raw={.iov_base=buf,.iov_len=1};
    unsigned char control[CMSG_SPACE(sizeof(int))]={0};
    struct msghdr m={.msg_iov=&raw,.msg_iovlen=1,.msg_control=control,.msg_controllen=sizeof control};
    struct cmsghdr *cmsg=CMSG_FIRSTHDR(&m);cmsg->cmsg_level=SOL_SOCKET;cmsg->cmsg_type=SCM_RIGHTS;cmsg->cmsg_len=CMSG_LEN(sizeof(int));
    memcpy(CMSG_DATA(cmsg),&p[0],sizeof(int));
    if(sendmsg(p[0],&m,MSG_NOSIGNAL)!=-1||errno!=EOPNOTSUPP)return fail("ancillary refusal",NULL);
    if(g_socket_receive(b,buf,sizeof buf,NULL,&error)!=-1||!g_error_matches(error,G_IO_ERROR,G_IO_ERROR_WOULD_BLOCK))return fail("ancillary empty",error);
    g_clear_error(&error);
    if(!g_socket_close(a,&error))return fail("close",error);
    if(g_socket_receive(b,buf,sizeof buf,NULL,&error)!=0)return fail("EOF",error);
    g_object_unref(a);g_object_unref(b);
    puts("GS_NATIVE_ANCILLARY_REFUSED_EOF_PASS");
    return 0;
}
