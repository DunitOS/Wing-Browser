#include <gio/gio.h>
#include <stdio.h>
#include <string.h>
__asm__(".section .note.dunit.stack,\"a\",@note\n"
        ".balign 4\n.long 6,16,0x4453544b\n.asciz \"DUNIT\"\n"
        ".balign 4\n.long 1,0\n.quad 1048576\n.balign 4\n.previous\n");
int main(void) {
    GError *error = NULL;
    GSubprocessLauncher *launcher = g_subprocess_launcher_new(G_SUBPROCESS_FLAGS_STDOUT_PIPE | G_SUBPROCESS_FLAGS_STDERR_PIPE);
    const gchar *argv[] = {"/app/gio-child", "wing-local-child", NULL};
    GSubprocess *child = g_subprocess_launcher_spawnv(launcher, argv, &error);
    g_object_unref(launcher);
    if (!child) {
        printf("WING_GIO_LAUNCH_BLOCKED domain=%s code=%d detail=%s\n",error?g_quark_to_string(error->domain):"none",error?error->code:0,error?error->message:"none");
        g_clear_error(&error);
        return 2;
    }
    gchar *out = NULL, *err = NULL;
    if (!g_subprocess_communicate_utf8(child, NULL, NULL, &out, &err, &error)) {
        printf("WING_GIO_COMMUNICATE_BLOCKED %s\n", error?error->message:"none");
        g_clear_error(&error);
        g_object_unref(child); g_free(out); g_free(err);
        return 3;
    }
    if (!g_subprocess_get_successful(child) || !out || strcmp(out,"WING_CHILD_STDOUT\n") || !err || strcmp(err,"WING_CHILD_STDERR\n")) {
        printf("WING_GIO_CHILD_FAILED\n");
        g_object_unref(child); g_free(out); g_free(err);
        return 4;
    }
    puts("WING_GIO_LAUNCH_STDOUT_STDERR_EXIT_PASS");
    g_object_unref(child); g_free(out); g_free(err);
    return 0;
}
