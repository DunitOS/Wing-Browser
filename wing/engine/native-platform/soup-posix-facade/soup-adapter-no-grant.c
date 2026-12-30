/* Native libraries using Dunit's opt-in POSIX facade. No grants or peer. */
#include <dunit/posix-sockets.h>
#include <errno.h>
#include <gio/gio.h>
#include <libsoup/soup.h>
#include <stdio.h>
#include <sys/socket.h>
#include <unistd.h>

static int denied_socket(int family) {
    errno = 0;
    int fd = socket(family, SOCK_STREAM | SOCK_CLOEXEC, 0);
    if (fd >= 0) { close(fd); return 0; }
    return errno == EACCES;
}
int main(void) {
    setvbuf(stdout, NULL, _IONBF, 0);
    setvbuf(stderr, NULL, _IONBF, 0);
    /* Deliberate empty selection. Never acquire or select a grant. */
    if (dunit_socket_use_grant(0) != 0) return 1;
    if (!denied_socket(AF_INET) || !denied_socket(AF_INET6)) return 2;
    puts("SOUP_FACADE_DIRECT_DENIAL_PASS");
    GError *error = NULL;
    GSocket *sock = g_socket_new(G_SOCKET_FAMILY_IPV4, G_SOCKET_TYPE_STREAM,
                                 G_SOCKET_PROTOCOL_TCP, &error);
    if (sock || !g_error_matches(error, G_IO_ERROR, G_IO_ERROR_PERMISSION_DENIED)) {
        fprintf(stderr, "SOUP_FACADE_GIO_UNEXPECTED domain=%s code=%d reason=%s\n",
                error ? g_quark_to_string(error->domain) : "none",
                error ? error->code : -1, error ? error->message : "none");
        if (sock) g_object_unref(sock);
        g_clear_error(&error);
        return 3;
    }
    g_clear_error(&error);
    puts("SOUP_FACADE_GIO_DENIAL_PASS");
    SoupServer *server = soup_server_new(NULL, NULL);
    gboolean listened = soup_server_listen_local(server, 0, SOUP_SERVER_LISTEN_IPV4_ONLY, &error);
    if (listened || !g_error_matches(error, G_IO_ERROR, G_IO_ERROR_PERMISSION_DENIED)) {
        fprintf(stderr, "SOUP_FACADE_LISTEN_UNEXPECTED listened=%d domain=%s code=%d reason=%s\n",
                listened, error ? g_quark_to_string(error->domain) : "none",
                error ? error->code : -1, error ? error->message : "none");
        if (listened) soup_server_disconnect(server);
        g_clear_error(&error);
        g_object_unref(server);
        return 4;
    }
    g_clear_error(&error);
    g_object_unref(server);
    puts("SOUP_FACADE_LIBSOUP_DENIAL_PASS");
    return 0;
}
