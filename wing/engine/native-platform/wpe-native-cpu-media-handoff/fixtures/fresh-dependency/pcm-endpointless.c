/* Non-privileged negative endpointless state only; no real service or device is accessed. */
#include "gst_dunit_pcm_sink.h"
#include <gst/app/gstappsrc.h>
#include <stdio.h>
GST_PLUGIN_STATIC_DECLARE(coreelements);
GST_PLUGIN_STATIC_DECLARE(app);
void gst_init_static_plugins(void) {
    GST_PLUGIN_STATIC_REGISTER(coreelements); GST_PLUGIN_STATIC_REGISTER(app);
}
static GstCaps* mono_caps(void)
{
    return gst_caps_from_string("audio/x-raw,format=S16LE,layout=interleaved,rate=48000,channels=1");
}
static gboolean expect_unavailable(GstElement* sink)
{
    GstElement *p=gst_pipeline_new(NULL),*src=gst_element_factory_make("appsrc",NULL);
    if(!p||!src||!sink)return FALSE;
    GstCaps* c=mono_caps();gst_app_src_set_caps(GST_APP_SRC(src),c);gst_caps_unref(c);
    // Do not assume missing device is success or manufacture a silent sink.
    GstCaps* stereo=gst_caps_from_string("audio/x-raw,format=S16LE,layout=interleaved,rate=48000,channels=2");
    gst_app_src_set_caps(GST_APP_SRC(src),stereo);gst_caps_unref(stereo);
    gst_bin_add_many(GST_BIN(p),src,sink,NULL);
    if(!gst_element_link(src,sink))return FALSE;
    GstBus* bus=gst_element_get_bus(p);
    GstStateChangeReturn r=gst_element_set_state(p,GST_STATE_PLAYING);
    GstMessage* m=gst_bus_timed_pop_filtered(bus,3*GST_SECOND,GST_MESSAGE_ERROR);
    gboolean ok=r==GST_STATE_CHANGE_FAILURE && m && GST_MESSAGE_TYPE(m)==GST_MESSAGE_ERROR;
    if(m){GError* err=NULL;gchar* d=NULL;gst_message_parse_error(m,&err,&d);
        ok=ok&&g_error_matches(err,GST_RESOURCE_ERROR,GST_RESOURCE_ERROR_OPEN_WRITE);
        g_clear_error(&err);g_free(d);gst_message_unref(m);}
    gst_element_set_state(p,GST_STATE_NULL);gst_object_unref(bus);gst_object_unref(p);
    return ok;
}
int main(void) {
    if(!gst_init_check(NULL,NULL,NULL)||!wing_dunit_pcm_sink_register()
       ||!expect_unavailable(wing_dunit_pcm_sink_new(-1))) return 1;
    puts("PCM_FRESH_ENDPOINTLESS_RESOURCE_ERROR_PASS");
    gst_deinit();return 0;
}
