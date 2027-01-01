/* Trusted synthetic WebM A/V fixtures. This decodes to memory, never a playback device. */
#include <gst/gst.h>
#include <gst/app/gstappsink.h>
#include <gst/pbutils/install-plugins.h>
#include <gst/video/video.h>
#include <stdio.h>
#include <string.h>
#include <stdint.h>
#include <stdlib.h>
#include <inttypes.h>
#include <math.h>

GST_PLUGIN_STATIC_DECLARE(videoparsersbad);
GST_PLUGIN_STATIC_DECLARE(opusparse);
GST_PLUGIN_STATIC_DECLARE(coreelements);
GST_PLUGIN_STATIC_DECLARE(matroska);
GST_PLUGIN_STATIC_DECLARE(vpx);
GST_PLUGIN_STATIC_DECLARE(opus);
GST_PLUGIN_STATIC_DECLARE(app);
GST_PLUGIN_STATIC_DECLARE(playback);
GST_PLUGIN_STATIC_DECLARE(typefindfunctions);
GST_PLUGIN_STATIC_DECLARE(audioconvert);
GST_PLUGIN_STATIC_DECLARE(audioresample);
GST_PLUGIN_STATIC_DECLARE(videoconvertscale);
GST_PLUGIN_STATIC_DECLARE(volume);
void gst_init_static_plugins(void) {
    GST_PLUGIN_STATIC_REGISTER(videoparsersbad); GST_PLUGIN_STATIC_REGISTER(opusparse);
    GST_PLUGIN_STATIC_REGISTER(app);
    GST_PLUGIN_STATIC_REGISTER(playback);
    GST_PLUGIN_STATIC_REGISTER(typefindfunctions);
    GST_PLUGIN_STATIC_REGISTER(audioconvert);
    GST_PLUGIN_STATIC_REGISTER(audioresample);
    GST_PLUGIN_STATIC_REGISTER(videoconvertscale);
    GST_PLUGIN_STATIC_REGISTER(volume);

    GST_PLUGIN_STATIC_REGISTER(coreelements); GST_PLUGIN_STATIC_REGISTER(matroska);
    GST_PLUGIN_STATIC_REGISTER(vpx); GST_PLUGIN_STATIC_REGISTER(opus);
}
GST_DEBUG_CATEGORY_STATIC(probe_log);

enum { W=128, H=96, FRAMES=8, VL=W*H*3/2*FRAMES, AS=48000 };
struct Run {
    const char *codec; GstElement *vc, *ac;
    guint8 yuv[VL], pcm[AS*2]; unsigned vf, as, vl, al, bad;
    uint64_t energy, sqerr; unsigned maxerr;
    GstClockTime last_v_pts, last_a_pts;
};
static struct Run s;
static gboolean read_exact(const char *path, guint8 *dst, size_t n) {
    FILE *f=fopen(path,"rb");if (!f) return FALSE;
    gboolean ok=fread(dst,1,n,f)==n && fgetc(f)==EOF && !ferror(f);
    return fclose(f)==0 && ok;
}
static void on_video(GstElement *e,GstBuffer *buf,GstPad *pad,gpointer data) {
    (void)e;struct Run *r=data; GstCaps *caps=gst_pad_get_current_caps(pad);GstVideoInfo vi;GstVideoFrame fr;
    if (!caps || !gst_video_info_from_caps(&vi,caps) || GST_VIDEO_INFO_FORMAT(&vi)!=GST_VIDEO_FORMAT_I420 ||
        GST_VIDEO_INFO_WIDTH(&vi)!=W || GST_VIDEO_INFO_HEIGHT(&vi)!=H || r->vf>=FRAMES ||
        !GST_CLOCK_TIME_IS_VALID(GST_BUFFER_PTS(buf)) || (r->vf && GST_BUFFER_PTS(buf)<=r->last_v_pts) ||
        !gst_video_frame_map(&fr,&vi,buf,GST_MAP_READ)) {r->bad=4; goto done;}
    r->last_v_pts=GST_BUFFER_PTS(buf);
    size_t off=(size_t)r->vf*W*H*3/2;
    for (unsigned c=0;c<3;c++) {
        unsigned w=c?W/2:W,h=c?H/2:H;
        const guint8 *v=GST_VIDEO_FRAME_COMP_DATA(&fr,c);
        gint stride=GST_VIDEO_FRAME_COMP_STRIDE(&fr,c);
        for (unsigned row=0; row<h; row++,off+=w) {
            if (memcmp(v+stride*row,r->yuv+off,w)) {r->bad=5; break;}
        }
        if (r->bad) break;
    }
    r->vf++; gst_video_frame_unmap(&fr);
done: if (caps) gst_caps_unref(caps);
}
static void on_audio(GstElement *e,GstBuffer *buf,GstPad *pad,gpointer data) {
    (void)e; (void)pad; struct Run *r=data; GstMapInfo m;
    if (!gst_buffer_map(buf,&m,GST_MAP_READ)) {r->bad=6;return;}
    if ((m.size%2) || m.size/2>AS-r->as || !GST_CLOCK_TIME_IS_VALID(GST_BUFFER_PTS(buf)) ||
        (r->as && GST_BUFFER_PTS(buf)<r->last_a_pts)) {r->bad=7;gst_buffer_unmap(buf,&m);return;}
    r->last_a_pts=GST_BUFFER_PTS(buf);
    for (unsigned j=0;j<m.size/2;j++) {
        size_t k=r->as+j;
        int o=(int16_t)GST_READ_UINT16_LE(m.data+2*j), ref=(int16_t)GST_READ_UINT16_LE(r->pcm+2*k);
        int delta=o-ref;unsigned ae=(unsigned)abs(delta);if (ae>r->maxerr) r->maxerr=ae;
        r->sqerr+=(uint64_t)((int64_t)delta*delta);r->energy+=(uint64_t)((int64_t)ref*ref);
    }
    r->as+=(unsigned)(m.size/2);gst_buffer_unmap(buf,&m);
}
static gboolean factory_list_contains(const char *codec, const char *name) {
    GstCaps *caps=gst_caps_from_string(codec);GList *all=gst_element_factory_list_get_elements(GST_ELEMENT_FACTORY_TYPE_DECODER,GST_RANK_MARGINAL);
    GList *accept=gst_element_factory_list_filter(all,caps,GST_PAD_SINK,FALSE);gboolean yes=FALSE;
    for (GList *p=accept;p;p=p->next) if (!strcmp(gst_plugin_feature_get_name(p->data),name)) yes=TRUE;
    gst_plugin_feature_list_free(accept);gst_plugin_feature_list_free(all);gst_caps_unref(caps);return yes;
}
static GMutex lock;
static GstFlowReturn sample_ready(GstAppSink *sink,gpointer context) {
    GstSample *sample=gst_app_sink_pull_sample(sink); if(!sample) return GST_FLOW_ERROR;
    GstPad *pad=gst_element_get_static_pad(GST_ELEMENT(sink),"sink"); GstBuffer *buf=gst_sample_get_buffer(sample);
    g_mutex_lock(&lock);
    if(context) on_video(GST_ELEMENT(sink),buf,pad,&s); else on_audio(GST_ELEMENT(sink),buf,pad,&s);
    g_mutex_unlock(&lock); gst_object_unref(pad); gst_sample_unref(sample);return GST_FLOW_OK;
}
static unsigned vp_packets,op_packets;
static GstPadProbeReturn observe_packet(GstPad *pad, GstPadProbeInfo *info,gpointer counter) {
    (void)pad; GstBuffer *buf=GST_PAD_PROBE_INFO_BUFFER(info);
    g_mutex_lock(&lock);
    if (!buf || !gst_buffer_get_size(buf)) s.bad=17; else ++*(unsigned*)counter;
    g_mutex_unlock(&lock); return GST_PAD_PROBE_OK;
}
static int run(const char *codec) {
    memset(&s,0,sizeof s);s.codec=codec; vp_packets=op_packets=0;
    char path[128], cn[16];snprintf(path,sizeof path,"/tmp/gst-av/%s.yuv",codec);
    if (!read_exact(path,s.yuv,VL)||!read_exact("/tmp/gst-av/ref.pcm",s.pcm,AS*2)) return 10;
    (void)cn;
    GError *parse_error=NULL;
    GstElement *p=gst_parse_launch("filesrc location=/tmp/gst-av/vp9.webm ! matroskademux name=demux "
        "demux.video_0 ! queue ! vp9parse name=vp ! vp9dec name=vd threads=1 ! appsink name=vsink "
        "demux.audio_0 ! queue ! opusparse name=op ! opusdec name=ad ! audioconvert ! appsink name=asink",&parse_error);
    if (!p || parse_error || !GST_IS_BIN(p)) {
        if (parse_error) fprintf(stderr,"parse error: %s\n",parse_error->message);
        return 11;
    }
    GstElement *vsink=gst_bin_get_by_name(GST_BIN(p),"vsink"), *asink=gst_bin_get_by_name(GST_BIN(p),"asink");
    GstElement *vp=gst_bin_get_by_name(GST_BIN(p),"vp"), *op=gst_bin_get_by_name(GST_BIN(p),"op");
    GstElement *vd=gst_bin_get_by_name(GST_BIN(p),"vd"), *ad=gst_bin_get_by_name(GST_BIN(p),"ad");
    if (!vsink||!asink||!vp||!op||!vd||!ad) return 11;
    GstPad *vppad=gst_element_get_static_pad(vp,"src"),*oppad=gst_element_get_static_pad(op,"src");
    if (!vppad || !oppad) return 11;
    gst_pad_add_probe(vppad,GST_PAD_PROBE_TYPE_BUFFER,observe_packet,&vp_packets,NULL);
    gst_pad_add_probe(oppad,GST_PAD_PROBE_TYPE_BUFFER,observe_packet,&op_packets,NULL);
    gst_object_unref(vppad);gst_object_unref(oppad);
    s.vl=!strcmp(gst_plugin_feature_get_name(GST_PLUGIN_FEATURE(gst_element_get_factory(vd))),"vp9dec");
    s.al=!strcmp(gst_plugin_feature_get_name(GST_PLUGIN_FEATURE(gst_element_get_factory(ad))),"opusdec");
    gst_object_unref(vp);gst_object_unref(op);gst_object_unref(vd);gst_object_unref(ad);
    GstCaps *a=gst_caps_from_string("audio/x-raw,format=S16LE,channels=1,rate=48000"),*v=gst_caps_from_string("video/x-raw,format=I420");
    g_object_set(vsink,"caps",v,"sync",FALSE,"emit-signals",TRUE,NULL);g_object_set(asink,"caps",a,"sync",FALSE,"emit-signals",TRUE,NULL); gst_caps_unref(a);gst_caps_unref(v);
    g_signal_connect(vsink,"new-sample",G_CALLBACK(sample_ready),(gpointer)1);g_signal_connect(asink,"new-sample",G_CALLBACK(sample_ready),NULL);
    gst_object_unref(vsink);gst_object_unref(asink);
    GstBus *bus=gst_element_get_bus(p);
    if (gst_element_set_state(p,GST_STATE_PLAYING)==GST_STATE_CHANGE_FAILURE) return 13;
    GstMessage *msg=gst_bus_timed_pop_filtered(bus,30*GST_SECOND,GST_MESSAGE_EOS|GST_MESSAGE_ERROR);
    int rc=0; if (!msg) rc=14; else if (GST_MESSAGE_TYPE(msg)==GST_MESSAGE_ERROR) {
        GError *err=NULL;gchar *d=NULL;gst_message_parse_error(msg,&err,&d);
        fprintf(stderr,"pipeline error: %s (%s)\n",err->message,d?d:"");g_clear_error(&err);g_free(d);rc=15;
    }
    if (msg) gst_message_unref(msg);
    gst_element_set_state(p,GST_STATE_NULL);gst_object_unref(bus);gst_object_unref(p);
    char line[256];
    snprintf(line,sizeof line,"[GST-PARSER] %s video=%u audio=%u decoders=%u,%u bad=%u sqerr=%" PRIu64 " energy=%" PRIu64 " peakdiff=%u",codec,s.vf,s.as,s.vl,s.al,s.bad,s.sqerr,s.energy,s.maxerr);
    puts(line);
    printf("[GST-PARSER] VP9 parser emitted %u, Opus parser emitted %u encoded buffers\n",vp_packets,op_packets);
    if (rc) return rc;
    if (vp_packets!=8 || op_packets==0) return 18;
    /* Independent FFmpeg output: exact video bytes, exact audio length, bounded numerical codec variance. */
    if (s.bad || s.vf!=FRAMES || s.as!=AS || s.vl!=1 || s.al!=1 || s.energy<UINT64_C(10000000000) ||
        s.sqerr>s.energy/10000 || s.maxerr>512) return 16;
    snprintf(line,sizeof line,"[GST-PARSER] %s+opus EOS I420=147456 bytes exact PCM=48000 mono S16 within tolerance PASS",codec);
    puts(line);return 0;
}
int main(void) {
    setvbuf(stdout,NULL,_IONBF,0);setvbuf(stderr,NULL,_IONBF,0);puts("[GST-PARSER] start");
    GError *err=NULL;if (!gst_init_check(NULL,NULL,&err)) return 1;
    GST_DEBUG_CATEGORY_INIT(probe_log,"gst-dunit-probe",0,"Dunit local media qualification");if(!probe_log) return 2;
    GstElement *b=gst_parse_bin_from_description("tee name=audioTee",TRUE,&err);if(!b || err || !GST_IS_BIN(b)) return 3;
    GstElement *tee=gst_bin_get_by_name(GST_BIN(b),"audioTee");if (!tee) return 4;gst_object_unref(tee);gst_object_unref(b);
    if (!factory_list_contains("video/x-vp8","vp8dec") || !factory_list_contains("video/x-vp9","vp9dec") ||
        !factory_list_contains("audio/x-opus","opusdec") || gst_install_plugins_supported()) return 5;
    gst_registry_fork_set_enabled(TRUE);if (gst_registry_fork_is_enabled()||gst_registry_scan_path(gst_registry_get(),"/system/lib")) return 6;
    if (gst_plugin_load_file("/tmp/no-plugin.so",&err)||!g_error_matches(err,GST_PLUGIN_ERROR,GST_PLUGIN_ERROR_MODULE)) return 7;
    g_clear_error(&err); puts("[GST-PARSER] parser debug registry decoder caps PASS; dynamic plugins and installer disabled");
    g_mutex_init(&lock); int rc=run("vp9");gst_deinit();g_mutex_clear(&lock);
    if (rc) fprintf(stderr,"[GST-PARSER] FAIL rc=%d\n",rc);else puts("[GST-PARSER] explicit native VP9/Opus parsers and decode to appsinks PASS");return rc;
}
