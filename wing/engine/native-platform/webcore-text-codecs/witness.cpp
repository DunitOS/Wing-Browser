#include "config.h"
#include "TextCodecUTF8.h"
#include "TextCodecUTF16.h"
#include "TextCodecLatin1.h"
#include "TextCodecSingleByte.h"
#include "TextCodecCJK.h"
#include "TextCodecUserDefined.h"
#include "TextCodecReplacement.h"
#include <wtf/MainThread.h>
#include <wtf/text/ASCIILiteral.h>
#include <wtf/text/StringBuilder.h>
#include <wtf/text/StringView.h>
#include <wtf/text/WTFString.h>
#include <unicode/uclean.h>
#include <unicode/ucnv.h>
#include <cstdio>
#include <cstring>

static_assert(!ASSERT_ENABLED && sizeof(WTF::StringView)==16);
using namespace PAL;
static const char* requested;
static std::unique_ptr<TextCodec> chosen;
static void capture(ASCIILiteral name,NewTextCodecFunction&& make)
{
    if (!std::strcmp(name.characters(),requested))
        chosen=make();
}
static std::unique_ptr<TextCodec> makeCodec(const char* name)
{
    requested=name;
    TextCodecUTF8::registerCodecs(capture);
    TextCodecUTF16::registerCodecs(capture);
    TextCodecLatin1::registerCodecs(capture);
    TextCodecSingleByte::registerCodecs(capture);
    TextCodecCJK::registerCodecs(capture);
    TextCodecUserDefined::registerCodecs(capture);
    TextCodecReplacement::registerCodecs(capture);
    return WTF::move(chosen);
}
struct Fixture {
    const char* name;
    std::span<const uint8_t> bytes;
    const char16_t* expected;
    size_t units;
};
template<size_t N,size_t M> constexpr Fixture fixture(const char* name,const uint8_t (&bytes)[N],const char16_t (&expected)[M])
{
    return {name,{bytes,N},expected,M-1};
}
static constexpr uint8_t utf8[]={0x41,0xe2,0x82,0xac,0xd0,0x96,0xe7,0x8c,0xab,0xf0,0x9f,0x98,0x80};
static constexpr uint8_t utf16le[]={0x41,0x00,0xac,0x20,0x16,0x04,0x2b,0x73,0x3d,0xd8,0x00,0xde};
static constexpr uint8_t utf16be[]={0x00,0x41,0x20,0xac,0x04,0x16,0x73,0x2b,0xd8,0x3d,0xde,0x00};
static constexpr uint8_t latin[]={0x80,0x97,0xe9};
static constexpr uint8_t shiftjis[]={0x93,0xfa,0x96,0x7b};
static constexpr uint8_t eucjp[]={0xc6,0xfc,0xcb,0xdc};
static constexpr uint8_t iso2022jp[]={0x1b,0x24,0x42,0x46,0x7c,0x4b,0x5c,0x1b,0x28,0x42};
static constexpr uint8_t euckr[]={0xc7,0xd1,0xb1,0xdb};
static constexpr uint8_t big5[]={0xa4,0xa4,0xa4,0xe5};
static constexpr uint8_t gbk[]={0xd6,0xd0,0xce,0xc4};
static constexpr uint8_t gb18030[]={0xd6,0xd0,0xce,0xc4,0x94,0x39,0xfc,0x36};
static constexpr uint8_t ibm866[]={0x8f,0xe0,0xa8,0xa2,0xa5,0xe2};
static constexpr uint8_t koi8u[]={0xb7,0xd6,0xc1,0xcb};
static constexpr uint8_t greek[]={0xc5,0xeb,0xeb,0xdc,0xe4,0xe1};
static constexpr uint8_t user[]={0x41,0x80,0xff};
static constexpr Fixture fixtures[]={
    fixture("UTF-8",utf8,u"A€Ж猫😀"),fixture("UTF-16LE",utf16le,u"A€Ж猫😀"),fixture("UTF-16BE",utf16be,u"A€Ж猫😀"),
    fixture("windows-1252",latin,u"€—é"),fixture("Shift_JIS",shiftjis,u"日本"),fixture("EUC-JP",eucjp,u"日本"),
    fixture("ISO-2022-JP",iso2022jp,u"日本"),fixture("EUC-KR",euckr,u"한글"),fixture("Big5",big5,u"中文"),
    fixture("GBK",gbk,u"中文"),fixture("gb18030",gb18030,u"中文😀"),fixture("IBM866",ibm866,u"Привет"),
    fixture("KOI8-U",koi8u,u"Їжак"),fixture("windows-1253",greek,u"Ελλάδα"),fixture("x-user-defined",user,u"A\uF780\uF7FF")
};
#define CHECK(...) do { if (!(__VA_ARGS__)) { std::printf("[PAL-CODEC] FAIL line=%d\n", __LINE__); return 1; } ++checks; } while (0)
int main()
{
    WTF::initializeMainThread();
    unsigned checks=0;
    UErrorCode status=U_ZERO_ERROR;
    u_init(&status);
    CHECK(U_SUCCESS(status));
    for (const char* name : {"EUC-JP","Big-5","windows-949","gb18030"}) {
        status=U_ZERO_ERROR;
        UConverter* converter=ucnv_open(name,&status);
        CHECK(converter && U_SUCCESS(status));
        ucnv_close(converter);
    }
    for (const auto& f:fixtures) {
        const String expected(std::span<const char16_t>(f.expected,f.units));
        for(size_t split=0;split<=f.bytes.size();++split) {
            auto codec=makeCodec(f.name);
            CHECK(codec);
            bool error=false;
            StringBuilder output;
            output.append(codec->decode(f.bytes.first(split),false,false,error));
            output.append(codec->decode(f.bytes.subspan(split),true,false,error));
            if (error || output.toString()!=expected) {
                std::printf("[PAL-CODEC] decode %s split=%zu\n",f.name,split);
                return 1;
            }
            ++checks;
        }
        auto codec=makeCodec(f.name);
        CHECK(codec);
        auto encoded=codec->encode(expected,UnencodableHandling::Entities);
        if (!std::ranges::equal(encoded,f.bytes)) {
            std::printf("[PAL-CODEC] encode %s FAIL\n",f.name);
            return 1;
        }
        ++checks;
    }
    const uint8_t bom[]={0xef,0xbb,0xbf,0x41};
    auto bomCodec=makeCodec("UTF-8");
    bomCodec->stripByteOrderMark();
    bool error=false;
    CHECK(bomCodec->decode(bom,true,false,error)=="A"_s && !error);
    const uint8_t replacementInput[]={0x41};
    auto replacement=makeCodec("replacement");
    CHECK(replacement->decode(replacementInput,true,false,error)==String(std::span<const char16_t>(u"\ufffd",1)) && error);
    CHECK(replacement->decode(replacementInput,true,false,error).isEmpty());
    std::printf("[PAL-CODEC] checks=%u\n",checks);
    std::puts("[PAL-CODEC] native codecs PASS");
    return 0;
}
