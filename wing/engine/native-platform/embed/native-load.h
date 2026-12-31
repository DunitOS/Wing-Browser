#ifndef WING_NATIVE_LOAD_H
#define WING_NATIVE_LOAD_H

#include <stdint.h>

/* Internal snapshot of main-frame WebKit signals; neither a network receipt
 * nor a rendered-frame acknowledgement. The owner thread alone mutates it. */
enum WingLoadPhase {
    WING_LOAD_IDLE, WING_LOAD_STARTED, WING_LOAD_COMMITTED,
    WING_LOAD_FINISHED, WING_LOAD_FAILED, WING_LOAD_TERMINATED
};
typedef struct { uint64_t serial; uint32_t phase; } WingLoad;

static inline void wing_load_request(WingLoad *load)
{
    if (load->phase != WING_LOAD_TERMINATED)
        load->phase = WING_LOAD_IDLE;
}

static inline void wing_load_start(WingLoad *load)
{
    if (load->phase == WING_LOAD_TERMINATED)
        return;
    ++load->serial;
    load->phase = WING_LOAD_STARTED;
}

static inline void wing_load_commit(WingLoad *load)
{
    if (load->phase == WING_LOAD_STARTED)
        load->phase = WING_LOAD_COMMITTED;
}

static inline void wing_load_fail(WingLoad *load)
{
    if (load->phase == WING_LOAD_STARTED || load->phase == WING_LOAD_COMMITTED)
        load->phase = WING_LOAD_FAILED;
}

static inline void wing_load_finish(WingLoad *load)
{
    /* WebKit emits FINISHED after load-failed too. Never erase the error
     * or convert an uncommitted provisional load into a success. */
    if (load->phase == WING_LOAD_COMMITTED)
        load->phase = WING_LOAD_FINISHED;
    else if (load->phase == WING_LOAD_STARTED)
        load->phase = WING_LOAD_FAILED;
}

#endif
