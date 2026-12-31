// Exactly one native main-stack request in each explicit selected executable.
// This TU is never part of a common framework, DSO, or reusable archive.
#if !defined(__DUNIT__) || !defined(DUNIT_WING_PRIVATE_COHORT_RUNTIME)
#error "Dunit selected executable stack request requires the native private cohort profile"
#endif
#include <dunit/main-stack.h>
DUNIT_REQUEST_MAIN_STACK_BYTES(DUNIT_MAIN_STACK_MAX);
