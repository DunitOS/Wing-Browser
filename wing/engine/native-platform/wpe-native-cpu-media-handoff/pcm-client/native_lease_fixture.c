#define _GNU_SOURCE
#include "gst_dunit_pcm_sink.h"
#include "pcm_wire.h"
#include <gst/app/gstappsrc.h>
#include <gst/audio/audio.h>
#include <errno.h>
#include <fcntl.h>
#include <signal.h>
#include <spawn.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>
#include <stdbool.h>
extern char **environ;
extern bool fixture_install_endpoint(int);
extern void fixture_retire_endpoint(void);
extern GstElement* fixture_new_sink(void);
GST_PLUGIN_STATIC_DECLARE(coreelements);
GST_PLUGIN_STATIC_DECLARE(app);
GST_PLUGIN_STATIC_DECLARE(audioconvert);
GST_PLUGIN_STATIC_DECLARE(audioresample);
void gst_init_static_plugins(void)
{
    GST_PLUGIN_STATIC_REGISTER(coreelements);GST_PLUGIN_STATIC_REGISTER(app);
    GST_PLUGIN_STATIC_REGISTER(audioconvert);GST_PLUGIN_STATIC_REGISTER(audioresample);
}
enum { FIX_FRAMES=48000, SERVICE_FD=20 };
static gboolean fixture_error(const char* stage)
{
    fprintf(stderr,"[GST-DUNIT-PCM] FAIL %s errno=%d\n",stage,errno);return FALSE;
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
static int16_t oracle(unsigned frame)
{
    int16_t magnitude=(int16_t)(1000u+(frame*73u)%7000u);
    return frame&1u ? -magnitude:magnitude;
}
struct capcheck{unsigned frames,bad;};
static GstPadProbeReturn observe(GstPad* pad,GstPadProbeInfo* probe,gpointer opaque)
{
    struct capcheck* r=opaque;GstBuffer* b=GST_PAD_PROBE_INFO_BUFFER(probe);
    GstCaps* c=gst_pad_get_current_caps(pad);GstAudioInfo ai;GstMapInfo map;
    if(!b||!c||!gst_audio_info_from_caps(&ai,c)||GST_AUDIO_INFO_CHANNELS(&ai)!=2||
       GST_AUDIO_INFO_RATE(&ai)!=PCM_RATE||GST_AUDIO_INFO_FORMAT(&ai)!=GST_AUDIO_FORMAT_S16LE||
       !gst_buffer_map(b,&map,GST_MAP_READ)){r->bad=1;if(c)gst_caps_unref(c);return GST_PAD_PROBE_DROP;}
    gst_caps_unref(c);
    if(map.size%4 || map.size/4>FIX_FRAMES-r->frames)r->bad=2;
    else for(size_t j=0;j<map.size/4;j++){
        int16_t expected=oracle(r->frames+(unsigned)j);
        if((int16_t)pcm_load16(map.data+j*4)!=expected ||
           (int16_t)pcm_load16(map.data+j*4+2)!=expected)r->bad=3;
    }
    r->frames+=(unsigned)(map.size/4);gst_buffer_unmap(b,&map);
    return r->bad?GST_PAD_PROBE_DROP:GST_PAD_PROBE_OK;
}
static gboolean capture(void)
{
    GstElement *p=gst_pipeline_new(NULL),*src=gst_element_factory_make("appsrc",NULL),*cv=gst_element_factory_make("audioconvert",NULL),*rs=gst_element_factory_make("audioresample",NULL),*sink=fixture_new_sink();
    if(!p||!src||!cv||!rs||!sink)return FALSE;
    GstCaps* c=mono_caps();gst_app_src_set_caps(GST_APP_SRC(src),c);gst_caps_unref(c);
    gst_app_src_set_max_bytes(GST_APP_SRC(src),2*FIX_FRAMES);
    g_object_set(src,"format",GST_FORMAT_TIME,"block",TRUE,NULL);
    // Isolate actual service delivery; A/V clock alignment is not qualified.
    g_object_set(sink,"sync",FALSE,NULL);
    struct capcheck data={0};GstPad* pad=gst_element_get_static_pad(sink,"sink");
    gst_pad_add_probe(pad,GST_PAD_PROBE_TYPE_BUFFER,observe,&data,NULL);gst_object_unref(pad);
    gst_bin_add_many(GST_BIN(p),src,cv,rs,sink,NULL);
    if(!gst_element_link_many(src,cv,rs,sink,NULL))return FALSE;
    GstBus* bus=gst_element_get_bus(p);gboolean ok=FALSE;
    if(gst_element_set_state(p,GST_STATE_PLAYING)==GST_STATE_CHANGE_FAILURE)goto done;
    const unsigned blocks[]={113,2048,491,1777,33};
    for(unsigned at=0,k=0;at<FIX_FRAMES;k++){
        unsigned n=blocks[k%5];if(n>FIX_FRAMES-at)n=FIX_FRAMES-at;
        GstBuffer* b=gst_buffer_new_allocate(NULL,2*n,NULL);GstMapInfo m;
        if(!b||!gst_buffer_map(b,&m,GST_MAP_WRITE)){if(b)gst_buffer_unref(b);goto done;}
        for(unsigned j=0;j<n;j++)pcm_store16(m.data+2*j,(uint16_t)oracle(at+j));
        gst_buffer_unmap(b,&m);GST_BUFFER_PTS(b)=gst_util_uint64_scale(at,GST_SECOND,PCM_RATE);
        GST_BUFFER_DURATION(b)=gst_util_uint64_scale(at+n,GST_SECOND,PCM_RATE)-GST_BUFFER_PTS(b);
        at+=n;
        if(gst_app_src_push_buffer(GST_APP_SRC(src),b)!=GST_FLOW_OK)goto done;
    }
    if(gst_app_src_end_of_stream(GST_APP_SRC(src))!=GST_FLOW_OK)goto done;
    GstMessage* m=gst_bus_timed_pop_filtered(bus,25*GST_SECOND,GST_MESSAGE_EOS|GST_MESSAGE_ERROR);
    if(m){
        if(GST_MESSAGE_TYPE(m)==GST_MESSAGE_EOS)ok=TRUE;
        else {GError* e=NULL;gchar* d=NULL;gst_message_parse_error(m,&e,&d);
            fprintf(stderr,"[GST-DUNIT-PCM] pipeline error: %s (%s)\n",e->message,d?d:"");g_clear_error(&e);g_free(d);}
        gst_message_unref(m);
    }
done:
    gst_element_set_state(p,GST_STATE_NULL);gst_object_unref(bus);gst_object_unref(p);
    if(!ok||data.bad||data.frames!=FIX_FRAMES){fprintf(stderr,"[GST-DUNIT-PCM] capture error frames=%u bad=%u\n",data.frames,data.bad);return FALSE;}
    puts("[GST-DUNIT-PCM] real mono->stereo conversion 48000 exact frames; service drain-ACK EOS PASS");return TRUE;
}
static gboolean reap(pid_t pid)
{
    const int64_t due=g_get_monotonic_time()+20*G_USEC_PER_SEC;
    int status=0;
    while(g_get_monotonic_time()<due){
        pid_t n=waitpid(pid,&status,WNOHANG);
        if(n==pid)return WIFEXITED(status)&&WEXITSTATUS(status)==0;
        if(n<0 && errno!=EINTR)return FALSE;
        g_usleep(5000);
    }
    kill(pid,SIGKILL);while(waitpid(pid,&status,0)<0&&errno==EINTR){}
    return FALSE;
}
int main(void)
{
    setvbuf(stdout,NULL,_IONBF,0);setvbuf(stderr,NULL,_IONBF,0);
    if(!gst_init_check(NULL,NULL,NULL)||!wing_dunit_pcm_sink_register()||!expect_unavailable(fixture_new_sink()))return !fixture_error("initialization or unavailable endpoint check");
    puts("[GST-DUNIT-PCM-LEASE] endpointless sink rejects absent service PASS");
    int p[2];
    if(socketpair(AF_UNIX,SOCK_SEQPACKET|SOCK_NONBLOCK|SOCK_CLOEXEC,0,p)!=0)return !fixture_error("private packet pair");
    if(p[0]==SERVICE_FD||p[1]==SERVICE_FD){close(p[0]);close(p[1]);return !fixture_error("fd collision");}
    posix_spawn_file_actions_t files;
    const int init=posix_spawn_file_actions_init(&files);
    if(init){close(p[0]);close(p[1]);return !fixture_error("spawn init");}
    int err=posix_spawn_file_actions_adddup2(&files,p[0],SERVICE_FD);
    pid_t pid=-1; char* args[]={"/app/pcm_service_candidate","--fd","20",NULL};
    if(!err)err=posix_spawn(&pid,args[0],&files,NULL,args,environ);
    posix_spawn_file_actions_destroy(&files);close(p[0]);
    if(err){close(p[1]);errno=err;return !fixture_error("native service spawn");}
    puts("[GST-DUNIT-PCM] separate native service started with one private inherited endpoint");
    gboolean ok=fixture_install_endpoint(p[1]); /* one process owner, never dup */
    if(ok){
        // Construct an inert sink before claim. Actual start of the holder
        // obtains lease, a second active sink must report resource failure.
        GstElement* inert=fixture_new_sink(),*holder=fixture_new_sink();
        ok=inert&&holder&&gst_element_set_state(holder,GST_STATE_PAUSED)!=GST_STATE_CHANGE_FAILURE;
        if(ok)ok=expect_unavailable(inert);
        else if(inert)gst_object_unref(inert);
        if(ok)puts("[GST-DUNIT-PCM-LEASE] concurrent second actual sink refused shared endpoint PASS");
        if(holder){
            if(gst_element_set_state(holder,GST_STATE_NULL)==GST_STATE_CHANGE_FAILURE)ok=FALSE;
            gst_object_unref(holder);
        }
    }
    if(ok)ok=capture();
    if(ok)puts("[GST-DUNIT-PCM-LEASE] first actual sink drained and released private lease PASS");
    if(ok)ok=capture();
    if(ok)puts("[GST-DUNIT-PCM-LEASE] second actual sink same live sequence drained and released PASS");
    fixture_retire_endpoint();
    if(!ok)kill(pid,SIGKILL);
    gboolean service_ok=reap(pid);
    gst_deinit();
    if(!ok||!service_ok)return !fixture_error("service capture or reap");
    puts("[GST-DUNIT-PCM-LEASE] one endpoint reused sequentially; actual service cleanly reaped PASS");
    return 0;
}
