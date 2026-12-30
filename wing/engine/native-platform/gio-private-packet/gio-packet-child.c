#include <fcntl.h>
#include <unistd.h>
#include <string.h>
#include <stdlib.h>
#include <errno.h>
#include <stdio.h>

int main(int argc,char **argv) {
    if(argc!=4)return 1;
    int fd=atoi(argv[1]), forbidden=atoi(argv[2]),other=atoi(argv[3]);
    if(fcntl(forbidden,F_GETFD)!=-1||errno!=EBADF||fcntl(other,F_GETFD)!=-1||errno!=EBADF)return 2;
    const char expected[]="WING_GIO_PACKET_REQUEST";
    char got[64]={0};
    if(read(fd,got,sizeof(got))!=(ssize_t)sizeof(expected)||memcmp(expected,got,sizeof(expected)))return 3;
    const char response[]="WING_GIO_PACKET_RESPONSE";
    if(write(fd,response,sizeof(response))!=(ssize_t)sizeof(response))return 4;
    close(fd);
    puts("WING_GIO_PRIVATE_SEQPACKET_EXPLICIT_FD_PASS");
    return 0;
}
