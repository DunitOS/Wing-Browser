#include <gio/gio.h>
#include <stdio.h>
/* An ordinary local terminal fixture with no grants and NIC disabled.
 * Match the existing upstream GSubprocessLauncher flags; not a new policy. */
int main(void) {
    GError *error = NULL;
    GSubprocessLauncher *launcher = g_subprocess_launcher_new(G_SUBPROCESS_FLAGS_INHERIT_FDS);
    const gchar *argv[] = {"/app/gio-child", "wing-local-child", NULL};
    GSubprocess *child = g_subprocess_launcher_spawnv(launcher, argv, &error);
    g_object_unref(launcher);
    if (!child) {
        printf("WING_WEBKIT_GIO_LAUNCH_BLOCKED domain=%s code=%d detail=%s\n",error?g_quark_to_string(error->domain):"none",error?error->code:0,error?error->message:"none");
        g_clear_error(&error); return 2;
    }
    if (!g_subprocess_wait_check(child, NULL, &error)) {
        printf("WING_WEBKIT_GIO_WAIT_BLOCKED %s\n",error?error->message:"none");
        g_clear_error(&error); g_object_unref(child); return 3;
    }
    g_object_unref(child);
    puts("WING_WEBKIT_GIO_LAUNCH_WAIT_PASS");
    return 0;
}
