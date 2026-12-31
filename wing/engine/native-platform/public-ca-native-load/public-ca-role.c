/* Native bounded production-pin Mozilla CA load from sealed path, ordinary
 * exact-environment fixture role only. Never receives a network grant.
 * No public host, HTTP/TLS handshake, credential or browser operation. */
#define main ordinary_env_role_main
#include "role.c"
#undef main
#include "dunit-network-trust.h"
#include <sys/random.h>
#include <time.h>
extern void g_io_openssl_load(GIOModule *);
#define MARK_PUBLIC(s) do {static const char m[]=s "\n";CHECK(write(1,m,sizeof m-1)==sizeof m-1);}while(0)
int main(int argc,char **argv,char **env)
{
    int result=ordinary_env_role_main(argc,argv,env);
    if(result)return result;
    /* Only the actual Network-shaped ordinary child touches the candidate.
       UI/Web were checked by the real exact env/typed endpoint role fixture. */
    if(argc!=4||strcmp(argv[1],"102"))return 0;
    struct timespec utc={0};unsigned char bytes[32];
    CHECK(!clock_gettime(CLOCK_REALTIME,&utc)&&utc.tv_sec>=1704067200&&getrandom(bytes,sizeof bytes,0)==sizeof bytes);
    memset(bytes,0,sizeof bytes);
    DunitNetworkTrust state={0};
#ifdef DUNIT_PUBLIC_CA_TAMPER_CONTROL
    CHECK(!dunit_network_trust_prepare(&state)&&state.prepared==-1&&dunit_network_trust_database(&state)==NULL);
    MARK_PUBLIC("PUBLIC_CA_TAMPER_REJECTED production pin mismatch before backend or session");
#else
    CHECK(dunit_network_trust_prepare(&state));
    g_io_openssl_load(NULL);
    CHECK(dunit_network_trust_install(&state));
    GTlsDatabase *database=dunit_network_trust_database(&state);CHECK(database);
    GError *error=NULL;
    GList *certificates=g_tls_certificate_list_new_from_file("/system/boot-services/wing-trust/ca.pem",&error);
    CHECK(certificates&&!error&&g_list_length(certificates)==113);
    for(GList *p=certificates;p;p=p->next)CHECK(G_IS_TLS_CERTIFICATE(p->data)&&!strcmp(G_OBJECT_TYPE_NAME(p->data),"GTlsCertificateOpenssl"));
    g_list_free_full(certificates,g_object_unref);
    SoupSession *session=soup_session_new();CHECK(session&&dunit_network_trust_attach_session(&state,session));
    GTlsDatabase *observed=g_tls_backend_get_default_database(g_tls_backend_get_default());
    CHECK(observed==database&&soup_session_get_tls_database(session)==database);
    g_object_unref(observed);g_object_unref(session);
    MARK_PUBLIC("PUBLIC_CA_LOAD_PASS exact production pin native Mozilla 113 anchors parsed and real default session database identical");
#endif
    CHECK(dunit_socket_use_grant(0)==0&&socket(AF_INET,SOCK_STREAM,0)==-1&&errno==EACCES);
    CHECK(socket(AF_INET6,SOCK_STREAM,0)==-1&&errno==EACCES);
    MARK_PUBLIC("PUBLIC_CA ordinary role still no IPv4 or IPv6 authority");
    return 0;
}
