#include <errno.h>
#include <fcntl.h>
#include <stdlib.h>
#include <unistd.h>
#include <stdio.h>
int main(int argc,char **argv) {
    if(argc!=3) return 1;
    int write_fd=atoi(argv[1]),read_fd=atoi(argv[2]);
    if(write_fd<3||read_fd<3||read_fd==write_fd) return 2;
    errno=0;
    if(fcntl(read_fd,F_GETFD)!=-1||errno!=EBADF) return 3;
    const char msg[]="WING_LOCAL_PIPE_OK";
    if(write(write_fd,msg,sizeof(msg))!=(ssize_t)sizeof(msg)) return 4;
    if(close(write_fd)) return 5;
    puts("WING_GIO_FD_CHILD_PASS");
    return 0;
}
