/* Isolated ordinary baseline: demonstrate that the real unprotected backend
 * would consume the mutable decoy config or CA. Never receives network rights. */
#define _GNU_SOURCE
#include "verify-chain.h"
#include <openssl/ssl.h>
#include <openssl/evp.h>
#include <dunit/posix-sockets.h>
#include <dunit/syscall.h>
#include <sys/socket.h>
#include <errno.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>
extern void g_io_openssl_load(GIOModule *);
#define CHECK(x) do { if(!(x)){char t[128];int n=snprintf(t,sizeof t,"WING_TRUST_FAIL baseline line=%d errno=%d\n",__LINE__,errno);if(n>0&&(size_t)n<sizeof t)(void)write(1,t,(size_t)n);return 1;} }while(0)
#define MARK(s) do {static const char m[]=s "\n";CHECK(write(1,m,sizeof m-1)==sizeof m-1);}while(0)
int main(int argc,char **argv)
{
    CHECK(argc==2&&syscall(SYS_ABI_QUERY,3L,1L,0L,0L,0L,0L)==1);
    CHECK(dunit_socket_use_grant(0)==0&&socket(AF_INET,SOCK_STREAM,0)==-1&&errno==EACCES);
    CHECK(OPENSSL_init_ssl(0,NULL)==1);
    if(!strcmp(argv[1],"--config")){
        CHECK(EVP_default_properties_is_fips_enabled(NULL)==1);
        MARK("WING_TRUST_BASELINE actual mutable default OpenSSL configuration read");
    }else{
        CHECK(!strcmp(argv[1],"--ca")&&!EVP_default_properties_is_fips_enabled(NULL));
        g_io_openssl_load(NULL);GTlsBackend *backend=g_tls_backend_get_default();
        CHECK(backend&&!strcmp(G_OBJECT_TYPE_NAME(backend),"GTlsBackendOpenssl"));
        GTlsDatabase *database=g_tls_backend_get_default_database(backend);
        GTlsCertificateFlags flags=G_TLS_CERTIFICATE_GENERIC_ERROR;
        CHECK(database&&verify_test_chain(database,"/data/wing-trust/decoy-leaf.pem","decoy.du.net.test",&flags)&&flags==0);
        g_object_unref(database);
        MARK("WING_TRUST_BASELINE actual mutable default CA accepted decoy leaf");
    }
    return 0;
}
