#include <gio/gio.h>
#include <sys/socket.h>
#include <fcntl.h>
#include <unistd.h>
#include <string.h>
#include <stdio.h>
#include <errno.h>
#include <poll.h>

int main(void) {
    int pair[2], other[2], denied[2]={-7,-7};
    if(socketpair(AF_UNIX,SOCK_SEQPACKET,0,denied)!=-1||errno!=EOPNOTSUPP||denied[0]!=-7||denied[1]!=-7) return 1;
    if(socketpair(AF_UNIX,SOCK_SEQPACKET|SOCK_CLOEXEC|SOCK_NONBLOCK,0,pair)||
       socketpair(AF_UNIX,SOCK_SEQPACKET|SOCK_CLOEXEC|SOCK_NONBLOCK,0,other)) return 2;
    if(!(fcntl(pair[0],F_GETFD)&FD_CLOEXEC)||!(fcntl(pair[1],F_GETFD)&FD_CLOEXEC)||
       !(fcntl(pair[0],F_GETFL)&O_NONBLOCK)) return 3;
    const char request[]="WING_GIO_PACKET_REQUEST";
    if(write(pair[0],request,sizeof(request))!=(ssize_t)sizeof(request)) return 4;
    gchar selected[24],unselected[24],otherfd[24];
    g_snprintf(selected,sizeof(selected),"%d",pair[1]);
    g_snprintf(unselected,sizeof(unselected),"%d",pair[0]);
    g_snprintf(otherfd,sizeof(otherfd),"%d",other[0]);
    const gchar *argv[]={"/app/gio-packet-child",selected,unselected,otherfd,NULL};
    GError *error=NULL;
    GSubprocessLauncher *launcher=g_subprocess_launcher_new(G_SUBPROCESS_FLAGS_INHERIT_FDS);
    g_subprocess_launcher_take_fd(launcher,pair[1],pair[1]);
    GSubprocess *child=g_subprocess_launcher_spawnv(launcher,argv,&error);
    g_object_unref(launcher);
    if(!child) { printf("WING_GIO_PACKET_SPAWN_FAILED %s\n",error?error->message:"none");g_clear_error(&error);return 5; }
    if(!g_subprocess_wait_check(child,NULL,&error)) { printf("WING_GIO_PACKET_WAIT_FAILED %s\n",error?error->message:"none");g_clear_error(&error);return 6; }
    g_object_unref(child);
    struct pollfd poller={.fd=pair[0],.events=POLLIN};
    if(poll(&poller,1,1000)!=1||!(poller.revents&POLLIN))return 7;
    const char expected[]="WING_GIO_PACKET_RESPONSE";
    char got[64]={0};
    ssize_t n=read(pair[0],got,sizeof(got));
    if(n!=(ssize_t)sizeof(expected)||memcmp(got,expected,sizeof(expected)))return 8;
    if(read(pair[0],got,sizeof(got))!=0)return 9;
    close(pair[0]);close(other[0]);close(other[1]);
    puts("WING_GIO_PRIVATE_SEQPACKET_ROUNDTRIP_PASS");
    return 0;
}
