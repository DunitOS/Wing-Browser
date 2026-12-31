/* Native actual SoupSession/GIO/OpenSSL HTTPS over scoped stock netd.
 * Only the existing isolated E1000 test peer; no public endpoint or proxy. */
#define _GNU_SOURCE
#include "dunit_net_bootstrap.h"
#include <gio/gio.h>
#include <libsoup/soup.h>
#include <sys/random.h>
#include <stdio.h>
#include <string.h>
#include <sys/socket.h>
#include <unistd.h>
extern void g_io_openssl_load(GIOModule *module);
#define TEST_CA "/data/native-soup-test-ca.pem"
#define BODY_LIMIT 512
#define CHECK(x) do { if(!(x)){char t[256];int n=snprintf(t,sizeof t,"SOUP_CONTROLLED_FAIL line=%d errno=%d detail=%s\n",__LINE__,errno,error?error->message:"none");if(n>0&&(size_t)n<sizeof t)(void)write(1,t,(size_t)n);g_clear_error(&error);return 1;} }while(0)
#define MARK(s) do{static const char m[]=s "\n";CHECK(write(1,m,sizeof m-1)==sizeof m-1);}while(0)
static gboolean reject_cert(SoupMessage *msg,GTlsCertificate *cert,GTlsCertificateFlags errors,gpointer data)
{
    (void)msg;(void)cert;*(GTlsCertificateFlags*)data |= errors;
    return FALSE; /* observe and strictly reject; never grant a certificate exception */
}
static int trusted_msg(SoupMessage *msg)
{
    return soup_message_get_tls_peer_certificate(msg)!=NULL &&
        soup_message_get_tls_peer_certificate_errors(msg)==0 &&
        soup_message_get_tls_protocol_version(msg)==G_TLS_PROTOCOL_VERSION_TLS_1_3;
}
static int bounded_read(GInputStream *stream,unsigned char buf[BODY_LIMIT],size_t *length,GError **error)
{
    size_t off=0;
    while(off<BODY_LIMIT){
        gssize n=g_input_stream_read(stream,buf+off,BODY_LIMIT-off,NULL,error);
        if(n<0)return -1;
        if(!n){*length=off;return 0;}
        off+=(size_t)n;
    }
    /* Exactly at limit require EOF, reject any extra byte. No unbounded body. */
    unsigned char extra;
    if(g_input_stream_read(stream,&extra,1,NULL,error)==0){*length=off;return 0;}
    return -1;
}
static int negative_cert(SoupSession *session,const char *url,GTlsCertificateFlags bit,const char *label)
{
    GError *error=NULL;GTlsCertificateFlags seen=0;
    SoupMessage *msg=soup_message_new("GET",url);CHECK(msg);
    g_signal_connect(msg,"accept-certificate",G_CALLBACK(reject_cert),&seen);
    GInputStream *stream=soup_session_send(session,msg,NULL,&error);
    if(stream){g_input_stream_close(stream,NULL,NULL);g_object_unref(stream);}
    char text[180];int n=snprintf(text,sizeof text,"SOUP_CERT_RESULT %s bits=%u connection=%s\n",label,(unsigned)seen,stream?"ACCEPTED":"REJECTED");
    CHECK(n>0&&(size_t)n<sizeof text&&write(1,text,(size_t)n)==n);
    CHECK(!stream&&error&&(seen&bit));
    g_clear_error(&error);g_object_unref(msg);return 0;
}
int main(void)
{
    GError *error=NULL;uint32_t grant=0;
    CHECK(!dunit_curl_network(&grant)&&grant);
    uint64_t start=0,now=0;CHECK(!dunit_curl_monotonic(&start));
    int fd;
    while((fd=socket(AF_INET,SOCK_STREAM|SOCK_NONBLOCK|SOCK_CLOEXEC,0))<0){
        CHECK(errno==EPIPE||errno==EAGAIN||errno==ENOENT);
        CHECK(!dunit_curl_monotonic(&now)&&now>=start&&now-start<10000);
        CHECK(poll(NULL,0,50)>=0||errno==EINTR);
    }
    CHECK(!close(fd));MARK("SOUP_CONTROLLED scoped real TCP socket ready");
    struct timespec utc={0};unsigned char entropy[32];CHECK(!clock_gettime(CLOCK_REALTIME,&utc)&&utc.tv_sec>=1704067200&&getrandom(entropy,sizeof entropy,0)==sizeof entropy);memset(entropy,0,sizeof entropy);
    g_io_openssl_load(NULL);GTlsBackend *backend=g_tls_backend_get_default();CHECK(g_tls_backend_supports_tls(backend)&&!strcmp(G_OBJECT_TYPE_NAME(backend),"GTlsBackendOpenssl"));
    GTlsDatabase *db=g_tls_file_database_new(TEST_CA,&error);CHECK(db&&!error);
    SoupSession *session=soup_session_new();CHECK(session);soup_session_set_timeout(session,20);soup_session_set_tls_database(session,db);
    GProxyResolver *direct=g_simple_proxy_resolver_new(NULL,NULL);CHECK(direct);soup_session_set_proxy_resolver(session,direct);g_object_unref(direct);
    if(!soup_session_has_feature(session,SOUP_TYPE_CONTENT_DECODER))soup_session_add_feature_by_type(session,SOUP_TYPE_CONTENT_DECODER);
    // Real DNS -> TCP -> TLS1.3, same signed test host, actual 302/chunked/gzip.
    SoupMessage *msg=soup_message_new("GET","https://https.du.net.test/redirect");CHECK(msg);
    GInputStream *stream=soup_session_send(session,msg,NULL,&error);CHECK(stream&&!error);
    unsigned char body[BODY_LIMIT];size_t length=0;
    CHECK(!bounded_read(stream,body,&length,&error)&&!error&&soup_message_get_status(msg)==200&&trusted_msg(msg));
    const char expected[]="tls13-chunked-gzip-over-e1000!tls13-chunked-gzip-over-e1000!tls13-chunked-gzip-over-e1000!tls13-chunked-gzip-over-e1000!";
    CHECK(length==sizeof expected-1&&!memcmp(body,expected,length)&&!strcmp(g_uri_get_path(soup_message_get_uri(msg)),"/tls-gzip"));
    CHECK(g_input_stream_close(stream,NULL,&error));g_object_unref(stream);g_object_unref(msg);
    MARK("SOUP_CONTROLLED TLS13 verified CA hostname DNS redirect chunked gzip exact body");
    // The test client explicitly refuses insecure downgrade. Do not claim
    // SoupSession's default redirect policy rejected it automatically.
    msg=soup_message_new("GET","https://https.du.net.test/downgrade");CHECK(msg);soup_message_set_flags(msg,soup_message_get_flags(msg)|SOUP_MESSAGE_NO_REDIRECT);
    stream=soup_session_send(session,msg,NULL,&error);CHECK(stream&&!error&&soup_message_get_status(msg)==302&&trusted_msg(msg));
    const char *location=soup_message_headers_get_one(soup_message_get_response_headers(msg),"Location");CHECK(location&&!strcmp(location,"http://https.du.net.test/"));
    CHECK(g_input_stream_close(stream,NULL,&error));g_object_unref(stream);g_object_unref(msg);MARK("SOUP_CONTROLLED downgrade not followed by explicit client policy");
    CHECK(!negative_cert(session,"https://https.du.net.test:8444/",G_TLS_CERTIFICATE_BAD_IDENTITY,"wrong-host"));
    CHECK(!negative_cert(session,"https://expired.du.net.test:8445/",G_TLS_CERTIFICATE_EXPIRED,"expired"));
    CHECK(!negative_cert(session,"https://https.du.net.test:8446/",G_TLS_CERTIFICATE_UNKNOWN_CA,"untrusted"));
    MARK("SOUP_CONTROLLED wrong hostname expired and untrusted certificates rejected");
    // Stock peer injects genuine ARP conflict to revoke existing sockets.
    msg=soup_message_new("GET","https://192.0.2.2/after-conflict");CHECK(msg);
    stream=soup_session_send(session,msg,NULL,&error);CHECK(!stream&&error);g_clear_error(&error);g_object_unref(msg);
    MARK("SOUP_CONTROLLED network withdrawal reported error");
    soup_session_abort(session);g_object_unref(session);g_object_unref(db);dunit_curl_close_grant(grant);
    MARK("SOUP_CONTROLLED DONE PASS");return 0;
}
