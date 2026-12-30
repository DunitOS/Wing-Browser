#include <spawn.h>
#include <signal.h>
#include <sys/wait.h>
#include <stdio.h>
#include <errno.h>
extern char **environ;
int main(void) {
    char *argv[]={"/app/gio-child","wing-local-child",NULL};
    pid_t pid=-1; int status=0;
    int err=posix_spawn(&pid,argv[0],NULL,NULL,argv,environ);
    printf("WING_POSIX_SPAWN_NO_ATTR=%d\n",err);
    if(err || waitpid(pid,&status,0)!=pid || !WIFEXITED(status) || WEXITSTATUS(status)) return 1;
    puts("WING_POSIX_SPAWN_NO_ATTR_PASS");
    posix_spawnattr_t attr; sigset_t defaults;
    if(posix_spawnattr_init(&attr) || sigemptyset(&defaults) ||
       sigaddset(&defaults,SIGPIPE) ||
       posix_spawnattr_setsigdefault(&attr,&defaults) ||
       posix_spawnattr_setflags(&attr,POSIX_SPAWN_SETSIGDEF)) return 2;
    pid=-1;
    err=posix_spawn(&pid,argv[0],NULL,&attr,argv,environ);
    posix_spawnattr_destroy(&attr);
    printf("WING_POSIX_SPAWN_SETSIGDEF=%d\n",err);
    if(err==0) { if(waitpid(pid,&status,0)!=pid) return 3; return 4; }
    if(err!=ENOSYS || pid!=-1) return 5;
    puts("WING_POSIX_SPAWN_ATTR_UNSUPPORTED_FAIL_CLOSED");
    return 0;
}
