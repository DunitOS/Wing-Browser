/* Negative-only static Web role. Actual selected Network trust refusal must
 * close its genuine private endpoint before any data; no normal frame expected. */
#define main ordinary_cohort_main
#include "cohort-fixture.c"
#undef main
int main(int argc,char **argv,char **env)
{
    CHECK(exact_env(env)&&argc==3&&!strcmp(argv[1],"101")&&!strcmp(argv[2],"20"));
    CHECK(raw_local(WING_CHILD_UI_FD)&&raw_local(WING_CHILD_DATA_FD));
    CHECK(fcntl(WING_UI_NETWORK_FD,F_GETFD)==-1&&errno==EBADF&&deny_network());
    struct pollfd p={.fd=WING_CHILD_DATA_FD,.events=POLLIN};
    CHECK(poll(&p,1,10000)>0);
    unsigned char data[32];
    CHECK(read(WING_CHILD_DATA_FD,data,sizeof data)==0);
    MARK("WING_TRUST_WEB actual selected peer EOF, no data or network authority");
    return 0;
}
