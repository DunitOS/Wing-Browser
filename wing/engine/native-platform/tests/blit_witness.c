#include "blit.h"
#include <errno.h>
#include <stdio.h>
#include <stdint.h>
#include <string.h>
#define CHECK(x) do {if (!(x)) {fprintf(stderr,"WING_CONTENT_BLIT_FAIL:%d %s\n",__LINE__,#x);return 1;}}while(0)
int main(void) {
    uint32_t frame[32],before[32];
    for (unsigned i=0;i<32;++i) frame[i]=UINT32_C(0x7f102030)+i;
    memcpy(before,frame,sizeof frame);
    const unsigned char pixels[]={0x66,0xcc,0x33,0xff,0x18,0x40,0x60,0x80,1,1,1,1,
                                  0,0,0,0,0x11,0x22,0x33,0xff};
    CHECK(wing_content_blit_argb(frame,32,8,4,3,1,pixels,sizeof pixels,2,2,12)==0);
    for (unsigned i=0;i<32;++i) {
        uint32_t expected=before[i];
        if (i==11) expected=0xff33cc66;
        if (i==12) expected=0xffdfbf97;
        if (i==19) expected=0xffffffff;
        if (i==20) expected=0xff332211;
        CHECK(frame[i]==expected);
    }
    memcpy(before,frame,sizeof frame);
    CHECK(wing_content_blit_argb(frame,32,8,4,7,1,pixels,sizeof pixels,2,2,12)==-EINVAL);
    CHECK(wing_content_blit_argb(frame,32,8,4,3,3,pixels,sizeof pixels,2,2,12)==-EINVAL);
    CHECK(wing_content_blit_argb(frame,31,8,4,3,1,pixels,sizeof pixels,2,2,12)==-EINVAL);
    CHECK(wing_content_blit_argb(frame,32,8,4,3,1,pixels,sizeof pixels-1,2,2,12)==-EINVAL);
    CHECK(wing_content_blit_argb(frame,32,8,4,3,1,frame,16,2,2,8)==-EINVAL);
    CHECK(memcmp(before,frame,sizeof frame)==0);
    puts("WING_CONTENT_BLIT_PASS viewport=2x2 chrome=28 untouched bounds=5 rejected alpha+stride exact");
    return 0;
}
