#include <errno.h>
#include <fcntl.h>
#include <poll.h>
#include <spawn.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/wait.h>
#include <unistd.h>
#include "local_packet.h"
extern char **environ;
#define CHECK(x) do { if (!(x)) { fprintf(stderr,"[PIPE-IPC] FAIL line=%d errno=%d\n",__LINE__,errno); return 1; } } while (0)
static const size_t lengths[]={1,255,256,257,4096,17};
static void fill(uint8_t *b,size_t n,unsigned s) { for(size_t i=0;i<n;++i)b[i]=(uint8_t)(i*31+17*s); }
static int readable(int fd) { struct pollfd p={fd,POLLIN,0}; return poll(&p,1,5000)==1 && (p.revents&(POLLIN|POLLHUP)); }
static int child_main(void) {
  uint8_t expected[PACKET_MAX], data[PACKET_MAX];
  for (unsigned i=0;i<sizeof lengths/sizeof lengths[0];++i) {
    size_t n=lengths[i];
    CHECK(readable(10)); CHECK(packet_receive(10,data)==(ssize_t)n);
    fill(expected,n,i); CHECK(!memcmp(data,expected,n));
    fill(data,n,i+17); CHECK(packet_send(11,data,n)==0);
  }
  CHECK(readable(10)); CHECK(packet_receive(10,data)==0); CHECK(!close(10)); CHECK(!close(11));
  puts("[PIPE-IPC] child packet order and EOF PASS"); return 0;
}
int main(int argc,char **argv) {
  if(argc==2 && !strcmp(argv[1],"child")) return child_main();
  int req[2], resp[2]; uint8_t data[PACKET_MAX], expected[PACKET_MAX];
  CHECK(!pipe(req)); CHECK(!pipe(resp));
  for(size_t i=0;i<2;++i) { CHECK(req[i]!=10 && req[i]!=11 && resp[i]!=10 && resp[i]!=11); CHECK(!fcntl(req[i],F_SETFD,FD_CLOEXEC)); CHECK(!fcntl(resp[i],F_SETFD,FD_CLOEXEC)); }
  posix_spawn_file_actions_t actions; pid_t pid; int status;
  CHECK(!posix_spawn_file_actions_init(&actions));
  CHECK(!posix_spawn_file_actions_adddup2(&actions,req[0],10)); CHECK(!posix_spawn_file_actions_adddup2(&actions,resp[1],11));
  char *args[]={"private-pipe-ipc","child",NULL};
  CHECK(!posix_spawn(&pid,"/app/private-pipe-ipc",&actions,NULL,args,environ));
  CHECK(!posix_spawn_file_actions_destroy(&actions)); CHECK(!close(req[0])); CHECK(!close(resp[1]));
  for(unsigned i=0;i<sizeof lengths/sizeof lengths[0];++i) {
    size_t n=lengths[i]; fill(data,n,i); CHECK(!packet_send(req[1],data,n));
    CHECK(readable(resp[0])); CHECK(packet_receive(resp[0],data)==(ssize_t)n);
    fill(expected,n,i+17); CHECK(!memcmp(data,expected,n));
  }
  CHECK(packet_send(req[1],data,0)==-1 && errno==EINVAL);
  CHECK(!close(req[1])); CHECK(readable(resp[0])); CHECK(packet_receive(resp[0],data)==0);
  CHECK(!close(resp[0])); CHECK(waitpid(pid,&status,0)==pid && WIFEXITED(status) && WEXITSTATUS(status)==0);
  puts("[PIPE-IPC] parent round-trip sizes 1,255,256,257,4096,17 PASS");
  return 0;
}
