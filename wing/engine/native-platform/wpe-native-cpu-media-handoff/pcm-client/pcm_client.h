#ifndef WING_PCM_CLIENT_H
#define WING_PCM_CLIENT_H
#include <stdbool.h>
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
#include "pcm_wire.h"
/* Private session endpoint, owned exclusively by this client. No lookup,
 * duplicates or access to the audio device. All calls are externally serialized. */
struct wing_pcm_client {
    int fd;
    uint32_t seq, state, free_frames, remote_result, device_error;
    uint64_t submitted, epoch;
    int error;
};
enum wing_pcm_transfer { WING_PCM_OK=0, WING_PCM_FULL=1, WING_PCM_FAILED=-1, WING_PCM_INTERRUPTED=-2 };
typedef bool (*wing_pcm_cancel)(void*);
int64_t wing_pcm_now_ms(void);
bool wing_pcm_adopt(struct wing_pcm_client*,int fd);
void wing_pcm_close(struct wing_pcm_client*);
enum wing_pcm_transfer wing_pcm_request(struct wing_pcm_client*,uint16_t op,const void*,size_t,int64_t deadline,wing_pcm_cancel,void*);
#ifdef __cplusplus
}
#endif
#endif
