#include "dunit-wing-fonts.h"
#include <fontconfig/fontconfig.h>
#include <glib.h>
#include <sys/stat.h>
#include <fcntl.h>
#include <errno.h>
#include <stdint.h>
#include <string.h>
#include <unistd.h>

#define FONT_DIR "/system/boot-services/wing-fonts/"
struct font_pin { const char *path, *family, *sha; unsigned long size; };
static const struct font_pin pins[] = {
    {FONT_DIR "DejaVuSans.ttf", "DejaVu Sans", "6038a160b491e121c1f12c7bccb4a9c8730296e3adc1086a059404ed84b7451c", 759720ul},
    {FONT_DIR "DejaVuSansMono.ttf", "DejaVu Sans Mono", "b5babc084554ebdd142fe099d8b7c573ff161738bca913723d3e84f5c3df1c78", 343140ul},
};
/* Genuine process-local Fontconfig rules using the exact real installed
 * font files. No directory scanning, caches, system/home includes, host
 * paths or ambient configuration. This limited font inventory is not full
 * desktop font coverage; normal font matching still selects real faces. */
static const FcChar8 profile_xml[] =
    "<fontconfig>"
    "<alias><family>sans-serif</family><prefer><family>DejaVu Sans</family></prefer></alias>"
    "<alias><family>monospace</family><prefer><family>DejaVu Sans Mono</family></prefer></alias>"
    "</fontconfig>";

static int exact_font(const struct font_pin *pin)
{
    int fd = open(pin->path, O_RDONLY | O_CLOEXEC);
    if (fd < 0) return 0;
    struct stat st;
    unsigned char bytes[4096];
    unsigned long total = 0;
    GChecksum *sha = NULL;
    int ok = 0;
    if (fstat(fd, &st) || !S_ISREG(st.st_mode) || st.st_size != (off_t)pin->size) goto out;
    sha = g_checksum_new(G_CHECKSUM_SHA256);
    if (!sha) goto out;
    for (;;) {
        ssize_t got = read(fd, bytes, sizeof bytes);
        if (got < 0 && errno == EINTR) continue;
        if (got < 0) goto out;
        if (!got) break;
        if ((unsigned long)got > pin->size - total) goto out;
        g_checksum_update(sha, bytes, got);
        total += (unsigned long)got;
    }
    const char *digest = g_checksum_get_string(sha);
    ok = total == pin->size && digest && !strcmp(digest, pin->sha);
out:
    if (sha) g_checksum_free(sha);
    if (close(fd)) ok = 0;
    return ok;
}

static int exact_face(FcPattern *p, const struct font_pin *pin)
{
    FcChar8 *family = NULL, *file = NULL;
    FcCharSet *charset = NULL;
    return FcPatternGetString(p, FC_FAMILY, 0, &family) == FcResultMatch && family
        && !strcmp((const char *)family, pin->family)
        && FcPatternGetString(p, FC_FILE, 0, &file) == FcResultMatch && file
        && !strcmp((const char *)file, pin->path)
        && FcPatternGetCharSet(p, FC_CHARSET, 0, &charset) == FcResultMatch && charset
        && FcCharSetHasChar(charset, 'A') && FcCharSetHasChar(charset, 0x0416);
}

int dunit_wing_fonts_install(void)
{
    static int attempted;
    if (attempted) return 0;
    attempted = 1;
    /* The selected caller must use the existing sealed boot-services files.
     * Verify original bytes before any Fontconfig/FreeType font parsing. */
    for (unsigned i = 0; i < G_N_ELEMENTS(pins); ++i)
        if (!exact_font(&pins[i])) return 0;
    FcConfigEnableHome(FcFalse);
    FcConfig *config = FcConfigCreate();
    if (!config) return 0;
    int ok = 0;
    if (!FcConfigParseAndLoadFromMemory(config, profile_xml, FcTrue)
        || !FcConfigSetRescanInterval(config, 0)
        || !FcConfigBuildFonts(config)) goto out;
    for (unsigned i = 0; i < G_N_ELEMENTS(pins); ++i)
        if (!FcConfigAppFontAddFile(config, (const FcChar8 *)pins[i].path)) goto out;
    FcFontSet *system = FcConfigGetFonts(config, FcSetSystem);
    FcFontSet *app = FcConfigGetFonts(config, FcSetApplication);
    if (!system || system->nfont != 0 || !app || app->nfont != (int)G_N_ELEMENTS(pins)) goto out;
    for (unsigned i = 0; i < G_N_ELEMENTS(pins); ++i) {
        int found = 0;
        for (int j = 0; j < app->nfont; ++j)
            if (exact_face(app->fonts[j], &pins[i])) ++found;
        if (found != 1 || !exact_font(&pins[i])) goto out;
    }
    /* Publish the real Fontconfig process default used by unchanged WebCore
     * FcInit/FcFontMatch and Skia. FcConfigSetCurrent owns a new reference. */
    if (!FcConfigSetCurrent(config) || !FcInit() || FcConfigGetCurrent() != config) goto out;
    ok = 1;
out:
    FcConfigDestroy(config);
    return ok;
}
