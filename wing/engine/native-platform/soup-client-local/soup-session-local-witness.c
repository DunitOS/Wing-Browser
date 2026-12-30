/* Native local-only SoupSession client witness.
 * No external address, TLS setting, network privilege, or alternate transport.
 */
#include <libsoup/soup.h>
#include <gio/gio.h>
#include <stdio.h>
#include <string.h>

static const char payload[] = "<html><title>Dunit local fixture</title><p>Wing</p></html>";
typedef struct {
    GMainLoop *loop;
    SoupMessage *msg;
    GCancellable *cancel;
    unsigned server_calls;
    gboolean done;
    int status;
} Witness;

static void handler(SoupServer *server, SoupServerMessage *msg, const char *path,
                    GHashTable *query, gpointer data) {
    (void)server; (void)query;
    Witness *w = data;
    const char *method = soup_server_message_get_method(msg);
    const char *accept = soup_message_headers_get_one(
        soup_server_message_get_request_headers(msg), "Accept");
    if (strcmp(method,"GET") || strcmp(path,"/fixture") ||
        !accept || strcmp(accept,"text/html")) {
        soup_server_message_set_status(msg,SOUP_STATUS_BAD_REQUEST,NULL);
        return;
    }
    ++w->server_calls;
    soup_server_message_set_status(msg,SOUP_STATUS_OK,NULL);
    soup_server_message_set_response(msg,"text/html",SOUP_MEMORY_STATIC,
                                     payload,sizeof payload-1);
}

static void finish(GObject *source, GAsyncResult *r, gpointer data) {
    Witness *w = data;
    GError *error = NULL;
    GBytes *body = soup_session_send_and_read_finish(SOUP_SESSION(source),r,&error);
    if (!body) {
        fprintf(stderr,"SOUP_LOCAL_CLIENT_ERROR domain=%s code=%d reason=%s\n",
                error ? g_quark_to_string(error->domain) : "unknown",
                error ? error->code : -1,error ? error->message : "unknown");
        g_clear_error(&error);
        w->status = 3;
    } else {
        gsize count = 0;
        const void *bytes = g_bytes_get_data(body,&count);
        guint status = soup_message_get_status(w->msg);
        const char *type = soup_message_headers_get_content_type(
           soup_message_get_response_headers(w->msg),NULL);
        if (status != SOUP_STATUS_OK || count != sizeof payload-1 ||
            memcmp(bytes,payload,count) || !type || strcmp(type,"text/html") ||
            w->server_calls != 1) {
            fprintf(stderr,"SOUP_LOCAL_MISMATCH status=%u bytes=%zu calls=%u\n",
                    status,count,w->server_calls);
            w->status = 4;
        } else {
            printf("SOUP_LOCAL_CLIENT_PASS status=200 bytes=%zu requests=1\n",count);
        }
        g_bytes_unref(body);
    }
    w->done = TRUE;
    g_main_loop_quit(w->loop);
}
static gboolean deadline(gpointer data) {
    Witness *w = data;
    if (!w->done) g_cancellable_cancel(w->cancel);
    return G_SOURCE_REMOVE;
}
int main(void) {
    setvbuf(stdout,NULL,_IONBF,0);
    setvbuf(stderr,NULL,_IONBF,0);
    puts("SOUP_LOCAL_BEGIN");
    Witness w = {0};
    GError *error = NULL;
    SoupServer *server = soup_server_new(NULL,NULL);
    soup_server_add_handler(server,"/fixture",handler,&w,NULL);
    if (!soup_server_listen_local(server,0,SOUP_SERVER_LISTEN_IPV4_ONLY,&error)) {
        fprintf(stderr,"SOUP_LOCAL_LISTEN_ERROR domain=%s code=%d reason=%s\n",
                error ? g_quark_to_string(error->domain) : "unknown",
                error ? error->code : -1,error ? error->message : "unknown");
        g_clear_error(&error);
        g_object_unref(server);
        return 2;
    }
    GSList *uris = soup_server_get_uris(server);
    if (!uris || strcmp(g_uri_get_host(uris->data),"127.0.0.1") ||
        g_uri_get_port(uris->data)<=0) {
        fprintf(stderr,"SOUP_LOCAL_NONLOCAL_OR_MISSING_ENDPOINT\n");
        g_slist_free_full(uris,(GDestroyNotify)g_uri_unref);
        soup_server_disconnect(server);g_object_unref(server);return 5;
    }
    int port = g_uri_get_port(uris->data);
    g_slist_free_full(uris,(GDestroyNotify)g_uri_unref);
    gchar *uri = g_strdup_printf("http://127.0.0.1:%d/fixture",port);
    printf("SOUP_LOCAL_LISTEN_PASS endpoint=loopback port=%d\n",port);
    /* Pin the test to the exact local endpoint, never an ambient proxy. */
    GProxyResolver *proxy = g_simple_proxy_resolver_new(NULL,NULL);
    SoupSession *session = soup_session_new_with_options("proxy-resolver",proxy,"timeout",5,NULL);
    g_object_unref(proxy);
    w.loop = g_main_loop_new(NULL,FALSE);
    w.cancel = g_cancellable_new();
    w.msg = soup_message_new("GET",uri);
    g_free(uri);
    soup_message_headers_append(soup_message_get_request_headers(w.msg),"Accept","text/html");
    GSource *timer = g_timeout_source_new_seconds(10);
    g_source_set_callback(timer,deadline,&w,NULL);
    g_source_attach(timer,NULL);
    soup_session_send_and_read_async(session,w.msg,G_PRIORITY_DEFAULT,w.cancel,finish,&w);
    if (!w.done) g_main_loop_run(w.loop);
    g_source_destroy(timer); g_source_unref(timer);
    g_object_unref(w.msg); g_object_unref(w.cancel); g_main_loop_unref(w.loop);
    soup_session_abort(session); g_object_unref(session);
    soup_server_disconnect(server); g_object_unref(server);
    return w.status;
}
