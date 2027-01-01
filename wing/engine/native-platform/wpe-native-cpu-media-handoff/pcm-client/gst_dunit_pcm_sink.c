#include "gst_dunit_pcm_sink.h"
#include "pcm_client.h"
#include <gst/base/gstbasesink.h>
#include <gst/audio/audio.h>
#include <errno.h>
#include <string.h>

typedef struct {
    GstBaseSink parent;
    struct wing_pcm_client own_client;
    struct wing_pcm_client* client;
    wing_dunit_pcm_claim claim;
    wing_dunit_pcm_release release;
    void* provider;
    bool leased;
    GMutex io;
    gint interrupt;
} WingDunitPcmSink;
typedef struct { GstBaseSinkClass parent; } WingDunitPcmSinkClass;
G_DEFINE_TYPE(WingDunitPcmSink, wing_dunit_pcm_sink, GST_TYPE_BASE_SINK)
#define SELF(obj) ((WingDunitPcmSink*)(obj))
#define PARENT_BASE GST_BASE_SINK_CLASS(wing_dunit_pcm_sink_parent_class)
#define PARENT_ELEMENT GST_ELEMENT_CLASS(wing_dunit_pcm_sink_parent_class)
#define PREFILL_FRAMES (PCM_RING_FRAMES-PCM_MAX_DATA_FRAMES)
#define PCM_LATENCY_BOUND_NS gst_util_uint64_scale(PCM_RETIRE_BOUND_FRAMES+PCM_RING_FRAMES,GST_SECOND,PCM_RATE)

static GstStaticPadTemplate sink_template=GST_STATIC_PAD_TEMPLATE("sink",GST_PAD_SINK,GST_PAD_ALWAYS,
    GST_STATIC_CAPS("audio/x-raw,format=(string)S16LE,layout=(string)interleaved,rate=(int)48000,channels=(int)2"));

static bool interrupted(void* context)
{
    return g_atomic_int_get(&SELF(context)->interrupt)!=0;
}
static int64_t deadline_ms(int interval)
{
    int64_t now=wing_pcm_now_ms();return now<0?0:now+interval;
}
static enum wing_pcm_transfer request(WingDunitPcmSink* s,uint16_t op,const void* p,size_t n,int64_t deadline,bool interruptible)
{
    return wing_pcm_request(s->client,op,p,n,deadline,interruptible?interrupted:NULL,s);
}
static void report_error(WingDunitPcmSink* s,const char* operation)
{
    GST_ELEMENT_ERROR(s,RESOURCE,WRITE,("Native PCM service failed during %s",operation),
        ("transport errno=%d response=%u state=%u device=%u",s->client->error,
          s->client->remote_result,s->client->state,s->client->device_error));
}
static gboolean caps(GstBaseSink* base,GstCaps* c)
{
    (void)base;GstAudioInfo info;
    if(!gst_caps_is_fixed(c)||!gst_audio_info_from_caps(&info,c))return FALSE;
    GstCaps* allowed=gst_static_pad_template_get_caps(&sink_template);
    const gboolean subset=gst_caps_is_subset(c,allowed);
    gst_caps_unref(allowed);
    if(!subset)return FALSE;
    return GST_AUDIO_INFO_FORMAT(&info)==GST_AUDIO_FORMAT_S16LE &&
           GST_AUDIO_INFO_LAYOUT(&info)==GST_AUDIO_LAYOUT_INTERLEAVED &&
           GST_AUDIO_INFO_RATE(&info)==PCM_RATE && GST_AUDIO_INFO_CHANNELS(&info)==PCM_CHANNELS &&
           GST_AUDIO_INFO_BPF(&info)==PCM_FRAME_BYTES;
}
static void retire_lease(WingDunitPcmSink* s)
{
    if(!s->leased)return;
    s->release(s->provider,s->client);
    s->leased=false;
    s->client=&s->own_client;
}
static gboolean start(GstBaseSink* base)
{
    WingDunitPcmSink* s=SELF(base);gboolean ok=FALSE;
    g_mutex_lock(&s->io);g_atomic_int_set(&s->interrupt,0);
    if(s->claim){
        struct wing_pcm_client* borrowed=s->claim(s->provider);
        if(borrowed){s->client=borrowed;s->leased=true;}
    }
    if(s->client->fd>=0 && s->client->state==PCM_NEW){
        unsigned char h[8];
        pcm_store32(h,PCM_RATE);pcm_store16(h+4,PCM_CHANNELS);pcm_store16(h+6,1);
        ok=request(s,PCM_HELLO,h,sizeof h,deadline_ms(2000),false)==WING_PCM_OK && s->client->state==PCM_READY;
    }else if(s->leased && s->client->fd>=0 && s->client->state==PCM_READY){
        // A clean preceding sink RESET the same live logical connection.
        ok=TRUE;
    }
    if(!ok){
        GST_ELEMENT_ERROR(s,RESOURCE,OPEN_WRITE,("No usable exclusive native PCM stream"),("endpoint errno=%d state=%u",s->client->error,s->client->state));
        wing_pcm_close(s->client);retire_lease(s);
    }
    g_mutex_unlock(&s->io);return ok;
}
static gboolean stop(GstBaseSink* base)
{
    WingDunitPcmSink* s=SELF(base);g_atomic_int_set(&s->interrupt,1);
    g_mutex_lock(&s->io);
    gboolean ok=TRUE;
    if(s->leased){
        // This is the only safe way to reuse the same endpoint/session:
        // RESET drops unsubmitted private frames while retaining prior
        // physical retirement fence and monotonically increasing sequence.
        if(s->client->fd<0 || request(s,PCM_RESET,NULL,0,deadline_ms(2000),false)!=WING_PCM_OK ||
            s->client->state!=PCM_READY || s->client->free_frames!=PCM_RING_FRAMES){
            report_error(s,"release private PCM lease");
            wing_pcm_close(s->client);ok=FALSE;
        }
        retire_lease(s);
    }else wing_pcm_close(s->client);
    g_mutex_unlock(&s->io);
    return ok;
}
static gboolean unlock(GstBaseSink* base)
{
    g_atomic_int_set(&SELF(base)->interrupt,1);return TRUE;
}
static gboolean unlock_stop(GstBaseSink* base)
{
    g_atomic_int_set(&SELF(base)->interrupt,0);return TRUE;
}
static enum wing_pcm_transfer start_if_ready(WingDunitPcmSink* s,int64_t due,bool force)
{
    if(s->client->state!=PCM_READY)return WING_PCM_OK;
    if(!force && PCM_RING_FRAMES-s->client->free_frames<PREFILL_FRAMES)return WING_PCM_OK;
    enum wing_pcm_transfer result=request(s,PCM_START,NULL,0,due,true);
    if(result==WING_PCM_OK && s->client->state!=PCM_RUNNING){s->client->error=EPROTO;return WING_PCM_FAILED;}
    return result;
}
static GstFlowReturn render(GstBaseSink* base,GstBuffer* buf)
{
    WingDunitPcmSink* s=SELF(base);GstMapInfo map;
    if(!gst_buffer_map(buf,&map,GST_MAP_READ))return GST_FLOW_ERROR;
    if(map.size%PCM_FRAME_BYTES || map.size/PCM_FRAME_BYTES>PCM_RATE*2u){
        gst_buffer_unmap(buf,&map);
        GST_ELEMENT_ERROR(s,STREAM,FORMAT,("PCM buffer is not bounded whole stereo frames"),(NULL));
        return GST_FLOW_ERROR;
    }
    enum wing_pcm_transfer status=WING_PCM_OK;
    size_t sent=0,frames=map.size/PCM_FRAME_BYTES;
    int64_t due=deadline_ms(15000);
    g_mutex_lock(&s->io);
    while(sent<frames){
        // GstBaseSink unlocks for ordinary PLAYING->PAUSED as well as flush.
        // Settle any in-flight ACK, release our IO lock, then wait using the
        // actual base-sink preroll protocol. Resume the precise unsent suffix.
        if(interrupted(s) || status==WING_PCM_INTERRUPTED){
            g_mutex_unlock(&s->io);
            GstFlowReturn resumed=gst_base_sink_wait_preroll(base);
            if(resumed!=GST_FLOW_OK){gst_buffer_unmap(buf,&map);return resumed;}
            g_mutex_lock(&s->io);due=deadline_ms(15000);status=WING_PCM_OK;
            continue;
        }
        if(wing_pcm_now_ms()>=due){s->client->error=ETIMEDOUT;status=WING_PCM_FAILED;break;}
        if(s->client->state!=PCM_READY && s->client->state!=PCM_RUNNING){
            s->client->error=EPROTO;status=WING_PCM_FAILED;break;
        }
        status=start_if_ready(s,due,false);
        if(status==WING_PCM_INTERRUPTED)continue;
        if(status!=WING_PCM_OK)break;
        if(!s->client->free_frames){
            status=request(s,PCM_STATUS,NULL,0,due,true);
            if(status==WING_PCM_INTERRUPTED)continue;
            if(status!=WING_PCM_OK)break;
            if(!s->client->free_frames){g_usleep(5000);continue;}
        }
        size_t n=frames-sent;
        if(n>s->client->free_frames)n=s->client->free_frames;
        if(n>PCM_MAX_DATA_FRAMES)n=PCM_MAX_DATA_FRAMES;
        status=request(s,PCM_DATA,map.data+sent*PCM_FRAME_BYTES,n*PCM_FRAME_BYTES,due,true);
        if(status==WING_PCM_FULL){g_usleep(5000);continue;} // acknowledged zero acceptance only
        if(status==WING_PCM_INTERRUPTED)continue;
        if(status!=WING_PCM_OK)break;
        sent+=n; // only complete DATA ACK advances input cursor
        status=start_if_ready(s,due,false);
        if(status==WING_PCM_INTERRUPTED)continue;
        if(status!=WING_PCM_OK)break;
    }
    // A final interrupted START request is not a lost PCM buffer: its DATA ACK
    // has already completed. The next render or EOS will perform START.
    if(status==WING_PCM_INTERRUPTED && sent==frames)status=WING_PCM_OK;
    if(status==WING_PCM_FAILED)report_error(s,"render");
    g_mutex_unlock(&s->io);gst_buffer_unmap(buf,&map);
    return status==WING_PCM_OK && sent==frames ? GST_FLOW_OK : GST_FLOW_ERROR;
}
static gboolean event(GstBaseSink* base,GstEvent* e)
{
    WingDunitPcmSink* s=SELF(base);
    if(GST_EVENT_TYPE(e)==GST_EVENT_FLUSH_STOP){
        g_mutex_lock(&s->io);
        enum wing_pcm_transfer result=WING_PCM_FAILED;
        if(s->client->fd>=0 && s->client->state!=PCM_NEW)
            result=request(s,PCM_RESET,NULL,0,deadline_ms(2000),false);
        if(result==WING_PCM_OK && s->client->state!=PCM_READY)result=WING_PCM_FAILED;
        if(result!=WING_PCM_OK)report_error(s,"flush reset");
        g_mutex_unlock(&s->io);
        if(result!=WING_PCM_OK){gst_event_unref(e);return FALSE;}
    }
    return PARENT_BASE->event(base,e);
}
static GstFlowReturn wait_event(GstBaseSink* base,GstEvent* e)
{
    GstFlowReturn parent=PARENT_BASE->wait_event(base,e);
    if(parent!=GST_FLOW_OK || GST_EVENT_TYPE(e)!=GST_EVENT_EOS)return parent;
    WingDunitPcmSink* s=SELF(base);
    int64_t due=deadline_ms(10000);bool end_sent=false;
    enum wing_pcm_transfer result=WING_PCM_OK;
    g_mutex_lock(&s->io);
    for(;;){
        if(interrupted(s) || result==WING_PCM_INTERRUPTED){
            g_mutex_unlock(&s->io);
            GstFlowReturn resumed=gst_base_sink_wait_preroll(base);
            if(resumed!=GST_FLOW_OK)return resumed;
            g_mutex_lock(&s->io);due=deadline_ms(10000);result=WING_PCM_OK;
        }
        if(wing_pcm_now_ms()>=due){s->client->error=ETIMEDOUT;result=WING_PCM_FAILED;break;}
        if(!end_sent){
            result=start_if_ready(s,due,true);
            if(result==WING_PCM_INTERRUPTED)continue;
            if(result!=WING_PCM_OK)break;
            result=request(s,PCM_END,NULL,0,due,true);
            if(result==WING_PCM_INTERRUPTED)continue;
            if(result!=WING_PCM_OK)break;
            end_sent=true;
        }
        if(s->client->state==PCM_DRAINED)break;
        if(s->client->state!=PCM_ENDING){s->client->error=EPROTO;result=WING_PCM_FAILED;break;}
        g_usleep(5000);
        result=request(s,PCM_STATUS,NULL,0,due,true);
        if(result==WING_PCM_INTERRUPTED)continue;
        if(result!=WING_PCM_OK)break;
    }
    if(result==WING_PCM_FAILED)report_error(s,"EOS hardware retirement");
    g_mutex_unlock(&s->io);
    return result==WING_PCM_OK ? GST_FLOW_OK : GST_FLOW_ERROR;
}
static GstStateChangeReturn change_state(GstElement* elem,GstStateChange transition)
{
    WingDunitPcmSink* s=SELF(elem);
    if(transition==GST_STATE_CHANGE_PAUSED_TO_PLAYING){
        g_mutex_lock(&s->io);
        if(s->client->state==PCM_PAUSED){
            unsigned char no[4]={0};
            if(request(s,PCM_CORK,no,sizeof no,deadline_ms(2000),false)!=WING_PCM_OK){
                report_error(s,"resume");g_mutex_unlock(&s->io);return GST_STATE_CHANGE_FAILURE;
            }
        }
        g_mutex_unlock(&s->io);
    }
    GstStateChangeReturn result=PARENT_ELEMENT->change_state(elem,transition);
    if(result!=GST_STATE_CHANGE_FAILURE && transition==GST_STATE_CHANGE_PLAYING_TO_PAUSED){
        g_mutex_lock(&s->io);
        if(s->client->state==PCM_RUNNING){
            unsigned char yes[4];pcm_store32(yes,1);
            if(request(s,PCM_CORK,yes,sizeof yes,deadline_ms(2000),false)!=WING_PCM_OK){
                report_error(s,"pause");result=GST_STATE_CHANGE_FAILURE;
            }
        }
        g_mutex_unlock(&s->io);
    }
    return result;
}
static gboolean query(GstBaseSink* base,GstQuery* q)
{
    if(GST_QUERY_TYPE(q)==GST_QUERY_POSITION)return FALSE; /* no measured hardware playhead */
    if(!PARENT_BASE->query(base,q))return FALSE;
    if(GST_QUERY_TYPE(q)==GST_QUERY_LATENCY){
        gboolean live;GstClockTime min,max;gst_query_parse_latency(q,&live,&min,&max);
        /* No fake exact timing. Expose the service's conservative additional
         * upper bound; unknown upstream latency remains unknown. */
        const GstClockTime b=PCM_LATENCY_BOUND_NS;
        if(GST_CLOCK_TIME_IS_VALID(max))
            max=max>GST_CLOCK_TIME_NONE-b?GST_CLOCK_TIME_NONE:max+b;
        gst_query_set_latency(q,live,min,max);
    }
    return TRUE;
}
static void finalize(GObject* object)
{
    WingDunitPcmSink* s=SELF(object);wing_pcm_close(s->client);retire_lease(s);g_mutex_clear(&s->io);
    G_OBJECT_CLASS(wing_dunit_pcm_sink_parent_class)->finalize(object);
}
static void wing_dunit_pcm_sink_class_init(WingDunitPcmSinkClass* klass)
{
    GObjectClass* object=G_OBJECT_CLASS(klass);GstElementClass* element=GST_ELEMENT_CLASS(klass);GstBaseSinkClass* base=GST_BASE_SINK_CLASS(klass);
    object->finalize=finalize;element->change_state=change_state;
    gst_element_class_add_static_pad_template(element,&sink_template);
    gst_element_class_set_static_metadata(element,"Dunit private PCM session","Sink/Audio",
        "Genuine bounded PCM client for an explicitly authorized native audio service endpoint","Wing");
    base->set_caps=caps;base->start=start;base->stop=stop;base->unlock=unlock;base->unlock_stop=unlock_stop;base->render=render;base->event=event;base->wait_event=wait_event;base->query=query;
}
static void wing_dunit_pcm_sink_init(WingDunitPcmSink* s)
{
    g_mutex_init(&s->io);s->client=&s->own_client;s->own_client.fd=-1;s->own_client.seq=1;s->own_client.state=PCM_NEW;
    // A native service supplies no precise audio clock; use the pipeline clock.
    gst_base_sink_set_last_sample_enabled(GST_BASE_SINK(s),FALSE);
}
GstElement* wing_dunit_pcm_sink_new(int fd)
{
    WingDunitPcmSink* sink=g_object_new(wing_dunit_pcm_sink_get_type(),NULL);
    (void)wing_pcm_adopt(sink->client,fd);
    return GST_ELEMENT(sink);
}
GstElement* wing_dunit_pcm_sink_new_with_provider(wing_dunit_pcm_claim claim,wing_dunit_pcm_release release,void* context)
{
    WingDunitPcmSink* sink=g_object_new(wing_dunit_pcm_sink_get_type(),NULL);
    if(claim&&release){sink->claim=claim;sink->release=release;sink->provider=context;}
    return GST_ELEMENT(sink);
}
gboolean wing_dunit_pcm_sink_register(void)
{
    // Rank NONE: never an automatic device choice. An endpointless instance
    // starts with an actual resource error, not a null/fake audio sink.
    return gst_element_register(NULL,"dunitpcmsink",GST_RANK_NONE,wing_dunit_pcm_sink_get_type());
}
