/* Actual ordinary cohort UI mutates only disposable trust fixture files and
 * reaps its two no-network baseline subprocesses before selecting roles. */
#define main ordinary_cohort_main
#include "cohort-fixture.c"
#undef main
#include <spawn.h>
#include <dunit/syscall.h>
#include <sys/wait.h>
#include <sys/stat.h>
#define CATALOG_TRUST "/system/boot-services/wing-trust/ca.pem"
#define MODULE_PATH "/system/boot-services/wing-trust/no-dynamic-modules"
#define CONFIG "/system/etc/ssl/openssl.cnf"
#define MUTABLE_CA "/system/etc/ssl/cert.pem"
#define MODULE_CACHE "/system/lib/gio/modules/giomodule.cache"
#define BASELINE "/system/libexec/wing-trust-baseline"
static int replace(const char *file,const char *bytes,size_t size)
{
    int fd=open(file,O_WRONLY|O_TRUNC|O_CLOEXEC);
    if(fd<0)return 0;
    ssize_t n=write(fd,bytes,size);int closed=close(fd);
    if(n!=(ssize_t)size||closed)return 0;
    char actual[4096];if(size>=sizeof actual)return 0;
    fd=open(file,O_RDONLY|O_CLOEXEC);if(fd<0)return 0;
    n=read(fd,actual,sizeof actual);closed=close(fd);
    return n==(ssize_t)size&&!closed&&!memcmp(bytes,actual,size);
}
static int baseline(const char *mode,char **env)
{
    pid_t pid=-1;char *argv[]={(char*)BASELINE,(char*)mode,NULL};
    int result=posix_spawn(&pid,BASELINE,NULL,NULL,argv,env);
    if(result||pid<=0)return 0;
    int status=0;
    return waitpid(pid,&status,0)==pid&&WIFEXITED(status)&&WEXITSTATUS(status)==0;
}

int main(int argc,char **argv,char **env)
{
    CHECK(syscall(SYS_ABI_QUERY,3L,1L,0L,0L,0L,0L)==1);
    CHECK(exact_env(env)&&raw_local(20)&&raw_local(21)&&raw_local(22)&&deny_network());
    int fd=open(CATALOG_TRUST,O_WRONLY|O_TRUNC|O_CLOEXEC);
    CHECK(fd<0&&errno==EACCES);
    CHECK(mkdir(MODULE_PATH,0700)==-1&&errno==EACCES);
    MARK("WING_TRUST_UI ordinary sealed CA mutation and module path creation denied");
    char ca[4096];fd=open("/data/wing-trust/decoy-ca.pem",O_RDONLY|O_CLOEXEC);CHECK(fd>=0);
    ssize_t n=read(fd,ca,sizeof ca);CHECK(n>0&&(size_t)n<sizeof ca&&close(fd)==0);
    CHECK(replace(MUTABLE_CA,ca,(size_t)n));
    const char cache[]="# harmless ordinary writable module-cache fixture\n";
    CHECK(replace(MODULE_CACHE,cache,sizeof cache-1));
    const char config[]="openssl_conf = openssl_init\n[openssl_init]\nalg_section = evp_properties\n[evp_properties]\ndefault_properties = fips=yes\n";
    CHECK(replace(CONFIG,config,sizeof config-1));
    MARK("WING_TRUST_UI actual writable default CA config and module cache changed");
    CHECK(baseline("--config",env));
    const char safe[]="# bounded baseline default CA inspection only\n";
    CHECK(replace(CONFIG,safe,sizeof safe-1)&&baseline("--ca",env));
    CHECK(replace(CONFIG,config,sizeof config-1));
    MARK("WING_TRUST_UI actual baselines reaped, mutable poison config restored");
#ifdef WING_TRUST_BAD_PIN_CONTROL
    (void)argc;(void)argv;
    unsigned char b[WING_COHORT_PACKET_BYTES];frame(b,WING_COHORT_SELECT,101,102);
    CHECK(write(WING_SUPERVISOR_FD,b,sizeof b)==sizeof b);
    CHECK(read_packet(WING_SUPERVISOR_FD,b,sizeof b)==sizeof b&&!memcmp(b,WING_COHORT_MAGIC,4)&&get16(b+4)==WING_COHORT_VERSION);
    CHECK(get16(b+6)==WING_COHORT_RETIRED||get16(b+6)==WING_COHORT_FAILED);
    CHECK(get32(b+24)==0&&get32(b+28)==0&&get32(b+32)!=0);
    MARK("WING_TRUST_UI tampered sealed CA selected role refused before READY");
    return 0;
#else
    return ordinary_cohort_main(argc,argv,env);
#endif
}
