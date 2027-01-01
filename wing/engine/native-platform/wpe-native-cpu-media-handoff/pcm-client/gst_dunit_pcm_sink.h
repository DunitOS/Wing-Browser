#ifndef WING_GST_DUNIT_PCM_SINK_H
#define WING_GST_DUNIT_PCM_SINK_H
#include <gst/gst.h>
G_BEGIN_DECLS
/* One explicit privately-owned service endpoint per sink. Consumes fd>2,
 * including failure; fd<0 creates a real element whose start reports an
 * unavailable service. No ambient lookup or automatic audio-device fallback. */
GstElement* wing_dunit_pcm_sink_new(int fd);
struct wing_pcm_client;
typedef struct wing_pcm_client* (*wing_dunit_pcm_claim)(void*);
typedef void (*wing_dunit_pcm_release)(void*,struct wing_pcm_client*);
/* Explicit process-owned exclusive lease. claim only at start, release only
 * after RESET or transport close. No descriptor duplication or sequence reset. */
GstElement* wing_dunit_pcm_sink_new_with_provider(wing_dunit_pcm_claim,wing_dunit_pcm_release,void* context);
gboolean wing_dunit_pcm_sink_register(void);
G_END_DECLS
#endif
