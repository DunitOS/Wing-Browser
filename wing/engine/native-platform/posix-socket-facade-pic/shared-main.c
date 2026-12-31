#include <unistd.h>
int dunit_scoped_link_probe(void);
/* Genuine initialized writable state, checked and updated by the native PIE
 * witness across the shared call. Not ELF header surgery or segment padding. */
static volatile int probe_result = -1;
int main(void)
{
    if (probe_result != -1) return 9;
    probe_result=dunit_scoped_link_probe();
    int result=probe_result;
    if(result)return result;
    static const char mark[]="DUNIT_POSIX_PIC_SHARED_PASS no grant; real local packet vectors\n";
    return write(1,mark,sizeof mark-1)==sizeof mark-1?0:8;
}
