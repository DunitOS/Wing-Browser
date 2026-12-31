/* Actual selected static cohort Network role: pre/post trust bootstrap and
 * real certificate/DB controls precede the original authentic grant ACK. */
#define main ordinary_cohort_main
#include "cohort-fixture.c"
#undef main
#undef UI
#undef WEB
#undef NET
#include "dunit-network-trust.h"
#include "verify-chain.h"
#include <openssl/evp.h>
#include <sys/random.h>
extern void g_io_openssl_load(GIOModule *);
static int controls(DunitNetworkTrust *state)
{
    GTlsDatabase *database=dunit_network_trust_database(state);CHECK(database);
    GTlsCertificateFlags flags=G_TLS_CERTIFICATE_GENERIC_ERROR;
    CHECK(verify_test_chain(database,"/data/wing-trust/valid.pem","https.du.net.test",&flags)&&flags==0);
    CHECK(verify_test_chain(database,"/data/wing-trust/wrong.pem","https.du.net.test",&flags)&&(flags&G_TLS_CERTIFICATE_BAD_IDENTITY));
    CHECK(verify_test_chain(database,"/data/wing-trust/expired.pem","expired.du.net.test",&flags)&&(flags&G_TLS_CERTIFICATE_EXPIRED));
    CHECK(verify_test_chain(database,"/data/wing-trust/untrusted.pem","https.du.net.test",&flags)&&(flags&G_TLS_CERTIFICATE_UNKNOWN_CA));
    CHECK(verify_test_chain(database,"/data/wing-trust/decoy-leaf.pem","decoy.du.net.test",&flags)&&(flags&G_TLS_CERTIFICATE_UNKNOWN_CA));
    MARK("WING_TRUST_NETWORK real valid certificate accepted; wrong expired unrelated mutable CA rejected");
    SoupSession *session=soup_session_new();CHECK(session&&dunit_network_trust_attach_session(state,session));
    GTlsBackend *backend=g_tls_backend_get_default();GTlsDatabase *observed=g_tls_backend_get_default_database(backend);
    CHECK(observed==database&&soup_session_get_tls_database(session)==database);
    g_object_unref(observed);g_object_unref(session);
    MARK("WING_TRUST_NETWORK real sealed default and per-session TLS database identical");
    return 0;
}
int main(int argc,char **argv,char **env)
{
    CHECK(exact_env(env)&&raw_local(20)&&raw_local(21));
    struct timespec utc={0};unsigned char bytes[32];
    CHECK(!clock_gettime(CLOCK_REALTIME,&utc)&&utc.tv_sec>=1704067200&&getrandom(bytes,sizeof bytes,0)==sizeof bytes);
    memset(bytes,0,sizeof bytes);
    DunitNetworkTrust state={0};
    if(!dunit_network_trust_prepare(&state)){
        static const char marker[]="WING_TRUST_NETWORK sealed CA or pre-init trust refused before backend and grant ACK\n";
        (void)write(1,marker,sizeof marker-1);return 17;
    }
    CHECK(!EVP_default_properties_is_fips_enabled(NULL));
    MARK("WING_TRUST_NETWORK no mutable config; exact sealed CA hash and module isolation");
    g_io_openssl_load(NULL);
    CHECK(dunit_network_trust_install(&state)&&!controls(&state));
    MARK("WING_TRUST_NETWORK strict trust ready before authentic scoped ACK");
    return ordinary_cohort_main(argc,argv,env);
}
