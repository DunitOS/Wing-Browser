#include "dunit-wing-fonts.h"
#include <fontconfig/fontconfig.h>
#include <ft2build.h>
#include FT_FREETYPE_H
#include <errno.h>
#include <fcntl.h>
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>

#define ROOT "/system/boot-services/wing-fonts/"
static int match_and_render(FT_Library ft, const char *query, const char *family, const char *path)
{
    FcPattern *p = FcPatternCreate();
    if (!p) return 0;
    FcPattern *match = NULL;
    FT_Face face = NULL;
    int ok = 0;
    FcResult status = FcResultNoMatch;
    if (!FcPatternAddString(p, FC_FAMILY, (const FcChar8 *)query)
        || !FcConfigSubstitute(NULL, p, FcMatchPattern)) goto out;
    FcDefaultSubstitute(p);
    match = FcFontMatch(NULL, p, &status);
    FcChar8 *got_family = NULL, *got_file = NULL;
    FcCharSet *charset = NULL;
    if (!match || status != FcResultMatch
        || FcPatternGetString(match, FC_FAMILY, 0, &got_family) != FcResultMatch || !got_family
        || strcmp((const char *)got_family, family)
        || FcPatternGetString(match, FC_FILE, 0, &got_file) != FcResultMatch || !got_file
        || strcmp((const char *)got_file, path)
        || FcPatternGetCharSet(match, FC_CHARSET, 0, &charset) != FcResultMatch || !charset
        || !FcCharSetHasChar(charset, 'A') || !FcCharSetHasChar(charset, 0x0416)) goto out;
    if (FT_New_Face(ft, (const char *)got_file, 0, &face) || FT_Select_Charmap(face, FT_ENCODING_UNICODE)
        || FT_Set_Pixel_Sizes(face, 0, 19)) goto out;
    uint64_t digest = UINT64_C(14695981039346656037);
    unsigned nonzero = 0;
    const FT_ULong letters[] = {'A', 0x0416};
    for (unsigned i = 0; i < sizeof letters / sizeof letters[0]; ++i) {
        if (!FT_Get_Char_Index(face, letters[i]) || FT_Load_Char(face, letters[i], FT_LOAD_RENDER)) goto out;
        FT_Bitmap *bm = &face->glyph->bitmap;
        if (!bm->buffer || bm->pixel_mode != FT_PIXEL_MODE_GRAY || !bm->width || !bm->rows
            || bm->width > 128 || bm->rows > 128 || bm->pitch <= 0 || (unsigned)bm->pitch < bm->width) goto out;
        for (unsigned y = 0; y < bm->rows; ++y) for (unsigned x = 0; x < bm->width; ++x) {
            unsigned char v = bm->buffer[(size_t)y * (unsigned)bm->pitch + x];
            nonzero += v != 0;
            digest ^= v;
            digest *= UINT64_C(1099511628211);
        }
    }
    if (!nonzero) goto out;
    printf("WING_FONT_MATCH family=%s real_file=%s glyph_pixels=%u fnv=%016" PRIx64 "\n", family, path, nonzero, digest);
    ok = 1;
out:
    if (face) FT_Done_Face(face);
    if (match) FcPatternDestroy(match);
    FcPatternDestroy(p);
    return ok;
}

static int sealed(const char *path)
{
    int fd = open(path, O_WRONLY | O_CLOEXEC);
    if (fd >= 0) { close(fd); return 0; }
    return errno == EACCES || errno == EROFS || errno == EPERM;
}

int main(int argc, char **argv)
{
    if (argc == 2 && !strcmp(argv[1], "reject")) {
        if (dunit_wing_fonts_install()) return 20;
        puts("WING_FONT_PROFILE_REJECT: missing or changed exact sealed font input");
        return 0;
    }
    if (argc == 2 && !strcmp(argv[1], "stock-default")) {
        FcBool result = FcInit();
        FcChar8 *cfg_name = FcConfigFilename(NULL);
        FcConfig *cfg = result ? FcConfigGetCurrent() : NULL;
        FcFontSet *system = cfg ? FcConfigGetFonts(cfg, FcSetSystem) : NULL;
        FcFontSet *app = cfg ? FcConfigGetFonts(cfg, FcSetApplication) : NULL;
        printf("WING_FONT_STOCK_DEFAULT result=%d config=%s system=%d app=%d\n", result, cfg_name ? (char *)cfg_name : "missing", system ? system->nfont : 0, app ? app->nfont : 0);
        int unconfigured = !cfg_name && (!system || !system->nfont) && (!app || !app->nfont);
        if (cfg_name) FcStrFree(cfg_name);
        FcFini();
        return unconfigured ? 0 : 21;
    }
    if (argc != 1 || !sealed(ROOT "DejaVuSans.ttf") || !sealed(ROOT "DejaVuSansMono.ttf")) return 1;
    if (!dunit_wing_fonts_install()) return 2;
    FT_Library ft = NULL;
    if (FT_Init_FreeType(&ft)) return 3;
    int ok = match_and_render(ft, "sans-serif", "DejaVu Sans", ROOT "DejaVuSans.ttf")
        && match_and_render(ft, "monospace", "DejaVu Sans Mono", ROOT "DejaVuSansMono.ttf");
    FT_Done_FreeType(ft);
    if (!ok) return 4;
    FcFini();
    puts("WING_FONT_PROFILE_PASS: sealed exact fonts, actual default Fontconfig matching, Latin/Cyrillic raster");
    return 0;
}
