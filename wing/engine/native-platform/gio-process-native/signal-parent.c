#include <pthread.h>
#include <signal.h>
#include <spawn.h>
#include <sys/wait.h>
#include <stdio.h>
#include <errno.h>
#include <string.h>
#include <stdint.h>
extern char **environ;
static void caught(int signal) { (void)signal; }
static int set_action(int sig,void (*handler)(int)) {
    struct sigaction a={0}; a.sa_handler=handler;
    if(sigemptyset(&a.sa_mask)) return 1;
    return sigaction(sig,&a,NULL);
}
static int handler_is(int sig,void (*handler)(int)) {
    struct sigaction a;
    return sigaction(sig,NULL,&a)==0&&a.sa_handler==handler;
}
static int spawn_check(const char *mode,const posix_spawnattr_t *a) {
    char *args[]={"/app/signal-child",(char *)mode,NULL};
    pid_t pid=-1; int status=0;
    int err=posix_spawn(&pid,args[0],NULL,a,args,environ);
    if(err||pid<=0) { printf("WING_SPAWN_FAIL %s err=%d\n",mode,err); return 1; }
    if(waitpid(pid,&status,0)!=pid||!WIFEXITED(status)||WEXITSTATUS(status)) {
        printf("WING_CHILD_FAIL %s status=%d\n",mode,status); return 2;
    }
    return 0;
}
static int check_defaults(const char *mode) {
    posix_spawnattr_t a; sigset_t defaults;
    if(posix_spawnattr_init(&a)||sigemptyset(&defaults)||sigaddset(&defaults,SIGPIPE)||
       posix_spawnattr_setsigdefault(&a,&defaults)||posix_spawnattr_setflags(&a,POSIX_SPAWN_SETSIGDEF)) return 1;
    int failed=spawn_check(mode,&a); posix_spawnattr_destroy(&a);
    return failed;
}
static void *thread_main(void *unused) {
    (void)unused;
    sigset_t mask,actual;
    if(sigemptyset(&mask)||sigaddset(&mask,SIGUSR2)||pthread_sigmask(SIG_SETMASK,&mask,NULL)) return (void *)(uintptr_t)1;
    if(check_defaults("thread")||pthread_sigmask(SIG_SETMASK,NULL,&actual)||
       sigismember(&actual,SIGUSR1)!=0||sigismember(&actual,SIGUSR2)!=1) return (void *)(uintptr_t)2;
    return NULL;
}
int main(void) {
    if(set_action(SIGPIPE,SIG_IGN)||set_action(SIGUSR2,SIG_IGN)||set_action(SIGUSR1,caught)) return 10;
    sigset_t mask,actual;
    if(sigemptyset(&mask)||sigaddset(&mask,SIGUSR1)||pthread_sigmask(SIG_SETMASK,&mask,NULL)) return 11;
    if(spawn_check("legacy",NULL)) return 12;
    if(check_defaults("defaults")) return 13;
    posix_spawnattr_t a; sigset_t explicit_mask;
    if(posix_spawnattr_init(&a)||sigemptyset(&explicit_mask)||sigaddset(&explicit_mask,SIGUSR2)||
       sigaddset(&explicit_mask,SIGKILL)||sigaddset(&explicit_mask,SIGSTOP)||
       posix_spawnattr_setsigmask(&a,&explicit_mask)||posix_spawnattr_setflags(&a,POSIX_SPAWN_SETSIGMASK)) return 14;
    if(spawn_check("mask",&a)) return 15;
    posix_spawnattr_destroy(&a);
    pthread_t thread; void *result=(void *)1;
    if(pthread_create(&thread,NULL,thread_main,NULL)||pthread_join(thread,&result)||result) return 16;
    if(!handler_is(SIGPIPE,SIG_IGN)||!handler_is(SIGUSR2,SIG_IGN)||!handler_is(SIGUSR1,caught)||
       pthread_sigmask(SIG_SETMASK,NULL,&actual)||sigismember(&actual,SIGUSR1)!=1||sigismember(&actual,SIGUSR2)!=0) return 17;
    if(posix_spawnattr_init(&a)||posix_spawnattr_setflags(&a,POSIX_SPAWN_RESETIDS)) return 18;
    pid_t pid=-1; char *argv[]={"/app/signal-child","legacy",NULL};
    int err=posix_spawn(&pid,argv[0],NULL,&a,argv,environ);
    posix_spawnattr_destroy(&a);
    if(err!=ENOSYS||pid!=-1) return 19;
    puts("WING_PARENT_UNCHANGED_UNSUPPORTED_ATTR_DENIED_PASS");
    return 0;
}
