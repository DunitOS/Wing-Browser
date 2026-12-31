/* Scoped native Wing trust profile candidate. No trust fallback, fake UID,
 * mutable default config/CA, generic module load or ambient authority. */
#define _GNU_SOURCE
#include "dunit-network-trust.h"
#include <openssl/ssl.h>
#include <openssl/evp.h>
#include <sys/stat.h>
#include <sys/auxv.h>
#include <fcntl.h>
#include <errno.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

#define TRUST_CA "/system/boot-services/wing-trust/ca.pem"
#define MODULE_PATH "/system/boot-services/wing-trust/no-dynamic-modules"
#define MODULE_ENV "GIO_MODULE_DIR=" MODULE_PATH

/* Production source pin: curl CA Extract official Mozilla bundle, Dec 3 2026,
 * exact 113 anchors, downloaded sidecar digest and actual file compared.
 * Fixture builds deliberately use the existing Dunit CA1 instead; the
 * test macro must never be defined for a production selected-role binary. */
#ifdef DUNIT_WING_TRUST_TEST_FIXTURE
#define TRUST_CA_SIZE 615u
#define TRUST_CA_SHA "0fe25df21adf2fbc8dca669aa5533390af26dd719a11ac893f231faf93a47fb6"
#else
#define TRUST_CA_SIZE 189475u
#define TRUST_CA_SHA "e356a5219f234da64b8589947e3a6f1ed9fc0906358c8d354d804bf3c0ff2f12"
#endif

extern char **environ;
static int exact_network_environment(void)
{
    /* Kernel entry env from the feature-scoped exact replacement wrapper.
       This shape check is not process authority; authentic scoped grant and
       private cohort checks belong to the selected NetworkProcess owner. */
    if(!environ||!environ[0]||!environ[1]||!environ[2]||!environ[3]||environ[4])return 0;
    if(strcmp(environ[0],"DUNIT_NET_ROOT=")||strcmp(environ[2],"DUNIT_NET_COUNT=1")||
       strcmp(environ[3],MODULE_ENV))return 0;
    static const char prefix[]="DUNIT_NET_SUPERVISOR=";
    if(strncmp(environ[1],prefix,sizeof prefix-1))return 0;
    const char *p=environ[1]+sizeof prefix-1;
    uint32_t pid=0;unsigned digits=0;
    while(*p){if(*p<'0'||*p>'9'||++digits>10)return 0;
        uint32_t d=(uint32_t)(*p++-'0');if(pid>(UINT32_MAX-d)/10u)return 0;pid=pid*10u+d;}
    return pid!=0&&digits!=0;
}

static int ca_hash_equal(void)
{
    struct stat st;unsigned char buf[4096],digest[EVP_MAX_MD_SIZE];unsigned digest_len=0;
    unsigned long total=0;int accepted=0;
    int fd=open(TRUST_CA,O_RDONLY|O_CLOEXEC);
    if(fd<0)return 0;
    EVP_MD_CTX *ctx=NULL;
    if(fstat(fd,&st)||!S_ISREG(st.st_mode)||st.st_size!=(off_t)TRUST_CA_SIZE)goto out;
    ctx=EVP_MD_CTX_new();
    if(!ctx||EVP_DigestInit_ex(ctx,EVP_sha256(),NULL)!=1)goto out;
    for(;;){
        ssize_t got=read(fd,buf,sizeof buf);
        if(got<0&&errno==EINTR)continue;
        if(got<0)goto out;
        if(!got)break;
        if((unsigned long)got>TRUST_CA_SIZE-total)goto out;
        total+=(unsigned long)got;
        if(EVP_DigestUpdate(ctx,buf,(size_t)got)!=1)goto out;
    }
    if(total!=TRUST_CA_SIZE||EVP_DigestFinal_ex(ctx,digest,&digest_len)!=1||digest_len!=32u)goto out;
    static const char hex[]="0123456789abcdef";
    char encoded[65];
    for(unsigned i=0;i<32;++i){encoded[2*i]=hex[digest[i]>>4];encoded[2*i+1]=hex[digest[i]&15u];}
    encoded[64]=0;
    accepted=!strcmp(encoded,TRUST_CA_SHA);
out:
    EVP_MD_CTX_free(ctx);
    if(close(fd)!=0)accepted=0;
    return accepted;
}

int dunit_network_trust_prepare(DunitNetworkTrust *state)
{
    if(!state||state->prepared||state->database)return 0;
    state->prepared=-1; /* terminal failure; no default trust fallback */
    if(!exact_network_environment())return 0;
    /* The actual pinned GLib honors GIO_MODULE_DIR only when AT_SECURE
       is zero. This is a module-path selection precondition, not an
       assertion of POSIX identity or native privilege. Otherwise fail closed. */
    errno=0;
    if(getauxval(AT_SECURE)!=0||errno!=0)return 0;
    int fd=open(MODULE_PATH,O_RDONLY|O_CLOEXEC);
    if(fd>=0){(void)close(fd);return 0;}
    if(errno!=ENOENT)return 0;
    /* OpenSSL's automatic config RUN_ONCE is sticky ONLY when this runs
       before any prior config-triggering crypto init. Final linked role's
       entry/.init_array ordering must be verified independently. */
    if(OPENSSL_init_ssl(OPENSSL_INIT_NO_LOAD_CONFIG,NULL)!=1)return 0;
    if(EVP_default_properties_is_fips_enabled(NULL))return 0;
    if(!ca_hash_equal())return 0;
    state->prepared=1;
    return 1;
}

int dunit_network_trust_install(DunitNetworkTrust *state)
{
    if(!state||state->prepared!=1||state->database)return 0;
    state->prepared=-1;
    GTlsBackend *backend=g_tls_backend_get_default();
    if(!backend||!g_tls_backend_supports_tls(backend)||
       strcmp(G_OBJECT_TYPE_NAME(backend),"GTlsBackendOpenssl"))return 0;
    /* The path is regular, bounded and sealed by the existing archive
       namespace. Recheck the exact bytes; the actual file DB reads the same
       pinned path (including its certificate index) and no default paths. */
    if(!ca_hash_equal())return 0;
    GError *error=NULL;
    GTlsDatabase *db=g_tls_file_database_new(TRUST_CA,&error);
    if(!db||error||!G_IS_TLS_FILE_DATABASE(db)){
        g_clear_error(&error);g_clear_object(&db);return 0;
    }
    char *anchors=NULL;
    g_object_get(db,"anchors",&anchors,NULL);
    int exact=anchors&&!strcmp(anchors,TRUST_CA);
    g_free(anchors);
    if(!exact){g_object_unref(db);return 0;}
    g_tls_backend_set_default_database(backend,db);
    GTlsDatabase *observed=g_tls_backend_get_default_database(backend);
    exact=observed==db;
    g_clear_object(&observed);
    if(!exact){g_object_unref(db);return 0;}
    state->database=db; /* keep for selected process lifetime */
    state->prepared=2;
    return 1;
}

GTlsDatabase *dunit_network_trust_database(DunitNetworkTrust *state)
{
    return state&&state->prepared==2?state->database:NULL;
}

int dunit_network_trust_attach_session(DunitNetworkTrust *state,SoupSession *session)
{
    GTlsDatabase *db=dunit_network_trust_database(state);
    if(!db||!SOUP_IS_SESSION(session))return 0;
    soup_session_set_tls_database(session,db);
    return soup_session_get_tls_database(session)==db;
}
