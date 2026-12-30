#include <signal.h>
#include <stdio.h>
#include <string.h>
static int is_handler(int sig, void (*p)(int)) {
    struct sigaction action;
    return sigaction(sig,NULL,&action)==0 && action.sa_handler==p;
}
int main(int argc, char **argv) {
    if(argc!=2) return 1;
    const int legacy=!strcmp(argv[1],"legacy");
    const int defaults=!strcmp(argv[1],"defaults")||!strcmp(argv[1],"thread");
    const int explicit_mask=!strcmp(argv[1],"mask");
    if(!legacy&&!defaults&&!explicit_mask) return 2;
    if(!is_handler(SIGPIPE, legacy||defaults?SIG_DFL:SIG_IGN) ||
       !is_handler(SIGUSR1,SIG_DFL) ||
       !is_handler(SIGUSR2,legacy?SIG_DFL:SIG_IGN)) return 3;
    sigset_t actual;
    if(sigprocmask(SIG_SETMASK,NULL,&actual)) return 4;
    int usr1=(!strcmp(argv[1],"defaults")),usr2=explicit_mask||!strcmp(argv[1],"thread");
    if(sigismember(&actual,SIGUSR1)!=usr1||sigismember(&actual,SIGUSR2)!=usr2 ||
       sigismember(&actual,SIGKILL)!=0||sigismember(&actual,SIGSTOP)!=0) return 5;
    printf("WING_CHILD_SIGNAL_STATE_PASS %s\n",argv[1]);
    return 0;
}
