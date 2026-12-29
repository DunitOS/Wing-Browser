#ifndef WPE_DUNIT_KEYMAP_H
#define WPE_DUNIT_KEYMAP_H
#include <wpe/wpe-platform.h>
/* Explicit, ordinary serialized XKB_TEXT_V1 map supplied by the embedder.
 * No ambient include paths, file lookup or fallback layout. */
WPEKeymap *wpe_dunit_keymap_new(const char *text,gsize length,GError **error);
void wpe_dunit_keymap_set_modifiers(WPEKeymap *map,WPEModifiers modifiers);
#endif
