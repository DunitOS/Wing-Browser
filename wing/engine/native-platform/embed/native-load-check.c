/* Unit test for the actual frontend's signal-state helper. Does not launch WebKit. */
#include "native-load.h"
#include "wing-native-engine.h"
#include <assert.h>

_Static_assert(sizeof(WingNativeState) == 48, "x86-64 C/Rust snapshot size");
_Static_assert(offsetof(WingNativeState, phase) == 12, "phase offset");
_Static_assert(offsetof(WingNativeState, progress) == 16, "progress offset");
_Static_assert(offsetof(WingNativeState, serial) == 40, "serial offset");
_Static_assert(WING_LOAD_COMMITTED == 2 && WING_LOAD_FINISHED == 3 &&
               WING_LOAD_FAILED == 4 && WING_LOAD_TERMINATED == 5,
               "C/Rust phase tags");

int main(void)
{
    WingLoad load = { 0 };
    wing_load_finish(&load);
    assert(load.phase == WING_LOAD_IDLE);
    wing_load_start(&load);
    wing_load_commit(&load);
    wing_load_finish(&load);
    assert(load.phase == WING_LOAD_FINISHED && load.serial == 1);

    wing_load_start(&load);
    wing_load_fail(&load);
    wing_load_finish(&load);
    assert(load.phase == WING_LOAD_FAILED);
    wing_load_start(&load);
    wing_load_commit(&load);
    wing_load_fail(&load);
    wing_load_finish(&load);
    assert(load.phase == WING_LOAD_FAILED);
    wing_load_start(&load);
    wing_load_finish(&load);
    assert(load.phase == WING_LOAD_FAILED);

    wing_load_request(&load);
    wing_load_fail(&load);
    wing_load_finish(&load);
    assert(load.phase == WING_LOAD_IDLE);
    wing_load_start(&load);
    assert(load.serial == 5);
    load.phase = WING_LOAD_TERMINATED;
    wing_load_request(&load);
    wing_load_start(&load);
    wing_load_commit(&load);
    wing_load_fail(&load);
    wing_load_finish(&load);
    assert(load.phase == WING_LOAD_TERMINATED && load.serial == 5);
    return 0;
}
