#define _POSIX_C_SOURCE 200809L
/* Native SHM raster boundary witness; no WebKit process, no fake WPE object. */
#include "raster.h"
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <time.h>
#define CHECK(x) do { if (!(x)) { fprintf(stderr,"WPE_RASTER_FAIL:%d %s\n",__LINE__,#x); return 1; } } while (0)
static int present(uint64_t surface, dunit_qpa_size_t size) {
    size_t stride=(size_t)size.width*4+8;
    if (size.width>4094) return -EINVAL;
    size_t bytes=stride*size.height;
    unsigned char *src=malloc(bytes); if (!src) return -ENOMEM;
    memset(src,0xee,bytes);
    for (uint32_t y=0;y<size.height;++y) {
        for (uint32_t x=0;x<size.width;++x) {
            unsigned char *p=src+y*stride+x*4;
            if (x<size.width/2) { p[0]=0x66;p[1]=0xcc;p[2]=0x33;p[3]=0xff; }
            else { p[0]=0x18;p[1]=0x40;p[2]=0x60;p[3]=0x80; }
        }
    }
    int rc=wpe_dunit_present_argb(surface,src,bytes,size.width,size.height,stride);
    free(src);
    return rc;
}
int main(void) {
    setvbuf(stdout,NULL,_IONBF,0);
    /* BGRA byte order, padded row, transparent black flattened to white. */
    const unsigned char pixels[]={0x66,0xcc,0x33,0xff,0x18,0x40,0x60,0x80,1,1,1,1,
                                  0,0,0,0,0x11,0x22,0x33,0xff};
    uint32_t *copy=NULL;
    CHECK(wpe_dunit_copy_argb(pixels,sizeof pixels,2,2,12,&copy)==0);
    CHECK(copy[0]==0xff33cc66 && copy[1]==0xffdfbf97 && copy[2]==0xffffffff && copy[3]==0xff332211);
    free(copy);
    CHECK(wpe_dunit_copy_argb(pixels,sizeof pixels-1,2,2,12,&copy)==-EINVAL && !copy);
    CHECK(wpe_dunit_copy_argb(pixels,sizeof pixels,4097,2,12,&copy)==-EINVAL && !copy);
    CHECK(wpe_dunit_copy_argb(pixels,sizeof pixels,2,2,7,&copy)==-EINVAL && !copy);
    CHECK(wpe_dunit_present_argb(0,pixels,sizeof pixels,2,2,12)==-EINVAL);
    puts("WPE_RASTER_COPY_PASS alpha+stride exact");
    dunit_qpa_screen_t screen;
    CHECK(dunit_qpa_multi_init()==0);
    puts("WPE_RASTER_NATIVE_INIT");
    int rc=dunit_qpa_multi_connect(&screen);
    printf("WPE_RASTER_NATIVE_CONNECT rc=%d\n",rc);
    CHECK(rc==0 && screen.scale_milli==1000);
    uint64_t id=0; dunit_qpa_size_t size;
    rc=dunit_qpa_multi_open(320,200,&id,&size);
    printf("WPE_RASTER_NATIVE_OPEN rc=%d size=%ux%u\n",rc,size.width,size.height);
    CHECK(rc==0 && id);
    CHECK(size.width==320 && size.height==200);
    rc=present(id,size);
    printf("WPE_RASTER_NATIVE_PRESENT rc=%d\n",rc);
    CHECK(rc==0);
    puts("WPE_RASTER_PRESENT_PASS 320x200");
    unsigned resize_seen=0,key_seen=0;
    for (unsigned i=0;i<2000;++i) {
        dunit_qpa_multi_event_t e={0};
        int rc=dunit_qpa_multi_next_event(&e);
        CHECK(rc>=0);
        if (!rc) { struct timespec delay={.tv_nsec=10000000}; nanosleep(&delay,NULL); continue; }
        CHECK(!e.reserved);
        if (e.surface!=id) continue;
        if (e.kind==DUNIT_MULTI_KEY && e.value==4 && (e.flags&1)) {
            key_seen=1; puts("WPE_RASTER_INPUT_PASS HID=4");
        } else if (e.kind==DUNIT_MULTI_RESIZE) {
            size=e.size; CHECK(size.width!=320 || size.height!=200);
            CHECK(present(id,size)==0);
            resize_seen=1;
            printf("WPE_RASTER_RESIZE_PASS %ux%u\n",size.width,size.height);
        } else if (e.kind==DUNIT_MULTI_CLOSE) {
            CHECK(resize_seen && key_seen);
            CHECK(dunit_qpa_multi_destroy(id)==0);
            CHECK(dunit_qpa_multi_disconnect()==0);
            puts("WPE_RASTER_CLOSE_PASS");
            return 0;
        }
    }
    CHECK(0);
}
