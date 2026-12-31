/* Explicit selected static visual profile; no OS policy or authority change. */
#ifndef DUNIT_WING_FONTS_H
#define DUNIT_WING_FONTS_H
#ifdef __cplusplus
extern "C" {
#endif
/* Call once before WebKit/Skia Fontconfig use, in the authenticated selected
 * UI or WebProcess only. Failure is terminal for that process; no fallback. */
int dunit_wing_fonts_install(void);
#ifdef __cplusplus
}
#endif
#endif
