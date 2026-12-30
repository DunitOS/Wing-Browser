#include <libtasn1.h>
#include <string.h>

/* A real public API reference forces extraction of the upstream object. */
int main(void)
{
    const char* version = asn1_check_version("4.21.0");
    return version && !strcmp(version, "4.21.0") ? 0 : 1;
}
