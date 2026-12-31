#include <dunit/main-stack.h>
#include <sys/auxv.h>
#include <stdint.h>
#include <stdio.h>
int main(void)
{
    unsigned long version = getauxval(DUNIT_AT_STACK_VERSION);
    unsigned long base = getauxval(DUNIT_AT_STACK_BASE);
    unsigned long size = getauxval(DUNIT_AT_STACK_SIZE);
    unsigned long guard = getauxval(DUNIT_AT_STACK_GUARD);
    uintptr_t here = (uintptr_t)&version;
    if (version != DUNIT_MAIN_STACK_VERSION || size != DUNIT_MAIN_STACK_MAX || guard != DUNIT_MAIN_STACK_PAGE
        || !base || here < base || here - base >= size) return 1;
    printf("WING_MAIN_STACK_NOTE_PASS bytes=%lu guard=%lu actual_auxv\n", size, guard);
    return 0;
}
