#include <gio/gio.h>
#include <fcntl.h>
#include <unistd.h>
#include <string.h>
#include <stdio.h>
int main(void) {
    int p[2];
    if(pipe(p)||fcntl(p[0],F_SETFD,FD_CLOEXEC)||fcntl(p[1],F_SETFD,FD_CLOEXEC)) return 1;
    gchar w[24],r[24];
    g_snprintf(w,sizeof(w),"%d",p[1]); g_snprintf(r,sizeof(r),"%d",p[0]);
    const gchar *argv[]={"/app/gio-fd-child",w,r,NULL};
    GError *error=NULL;
    GSubprocessLauncher *launcher=g_subprocess_launcher_new(G_SUBPROCESS_FLAGS_INHERIT_FDS);
    g_subprocess_launcher_take_fd(launcher,p[1],p[1]); /* launcher owns only write end */
    GSubprocess *child=g_subprocess_launcher_spawnv(launcher,argv,&error);
    g_object_unref(launcher);
    if(!child) {
        printf("WING_GIO_FD_SPAWN_BLOCKED %s\n",error?error->message:"none");
        g_clear_error(&error); close(p[0]); return 2;
    }
    if(!g_subprocess_wait_check(child,NULL,&error)) {
        printf("WING_GIO_FD_WAIT_BLOCKED %s\n",error?error->message:"none");
        g_clear_error(&error); g_object_unref(child); close(p[0]); return 3;
    }
    g_object_unref(child);
    char bytes[64]={0}; const char expected[]="WING_LOCAL_PIPE_OK";
    ssize_t n=read(p[0],bytes,sizeof(bytes));
    if(n!=(ssize_t)sizeof(expected)||memcmp(bytes,expected,sizeof(expected))) { close(p[0]); return 4; }
    if(read(p[0],bytes,sizeof(bytes))!=0) { close(p[0]); return 5; }
    close(p[0]);
    puts("WING_GIO_FD_EXPLICIT_LOCAL_PIPE_PASS");
    return 0;
}
