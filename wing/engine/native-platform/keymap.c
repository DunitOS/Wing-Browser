#include "keymap.h"
#include <xkbcommon/xkbcommon.h>

typedef struct {
    WPEKeymap parent;
    struct xkb_keymap *map;
    WPEModifiers modifiers;
} DunitKeymap;
typedef struct { WPEKeymapClass parent; } DunitKeymapClass;
G_DEFINE_TYPE(DunitKeymap,dunit_keymap,WPE_TYPE_KEYMAP)

static const struct { WPEModifiers flag; const char *name; } mods[]={
    {WPE_MODIFIER_KEYBOARD_CONTROL,XKB_MOD_NAME_CTRL},
    {WPE_MODIFIER_KEYBOARD_SHIFT,XKB_MOD_NAME_SHIFT},
    {WPE_MODIFIER_KEYBOARD_ALT,XKB_MOD_NAME_ALT},
    {WPE_MODIFIER_KEYBOARD_META,XKB_MOD_NAME_LOGO},
    {WPE_MODIFIER_KEYBOARD_CAPS_LOCK,XKB_MOD_NAME_CAPS}
};
static xkb_mod_mask_t xkb_bit(struct xkb_keymap *map,const char *name) {
    xkb_mod_index_t index=xkb_keymap_mod_get_index(map,name);
    if (index==XKB_MOD_INVALID || index>=sizeof(xkb_mod_mask_t)*8) return 0;
    return (xkb_mod_mask_t)1 << index;
}
static xkb_mod_mask_t native_mask(struct xkb_keymap *map,WPEModifiers m) {
    xkb_mod_mask_t result=0;
    for (guint i=0;i<G_N_ELEMENTS(mods);++i)
        if (m&mods[i].flag) result|=xkb_bit(map,mods[i].name);
    return result;
}
static WPEModifiers wpe_mask(struct xkb_keymap *map,xkb_mod_mask_t m) {
    WPEModifiers result=0;
    for (guint i=0;i<G_N_ELEMENTS(mods);++i)
        if (m&xkb_bit(map,mods[i].name)) result|=mods[i].flag;
    return result;
}
static gboolean entries_for_keyval(WPEKeymap *keymap,guint keyval,
                                    WPEKeymapEntry **entries,guint *count) {
    DunitKeymap *d=(DunitKeymap*)keymap;
    if (!entries || !count || !d->map) return FALSE;
    *entries=NULL;*count=0;
    GArray *array=g_array_new(FALSE,FALSE,sizeof(WPEKeymapEntry));
    xkb_keycode_t min=xkb_keymap_min_keycode(d->map),max=xkb_keymap_max_keycode(d->map);
    for (xkb_keycode_t code=min;code<=max;++code) {
        xkb_layout_index_t groups=xkb_keymap_num_layouts_for_key(d->map,code);
        for (xkb_layout_index_t group=0;group<groups;++group) {
            xkb_level_index_t levels=xkb_keymap_num_levels_for_key(d->map,code,group);
            for (xkb_level_index_t level=0;level<levels;++level) {
                const xkb_keysym_t *symbols=NULL;
                int n=xkb_keymap_key_get_syms_by_level(d->map,code,group,level,&symbols);
                for (int i=0;i<n;++i) {
                    if (symbols[i]==keyval) {
                        WPEKeymapEntry entry={code,group,level};
                        g_array_append_val(array,entry);
                        break;
                    }
                }
            }
        }
        if (code==max) break;
    }
    *count=array->len;
    *entries=(WPEKeymapEntry*)g_array_free(array,*count==0);
    return *count!=0;
}
static gboolean translate(WPEKeymap *keymap,guint code,WPEModifiers modifiers,
                           int group,guint *keyval,int *effective,int *level,
                           WPEModifiers *consumed) {
    DunitKeymap *d=(DunitKeymap*)keymap;
    if (!d->map || group<0 || (xkb_layout_index_t)group>=xkb_keymap_num_layouts(d->map)
        || code<xkb_keymap_min_keycode(d->map) || code>xkb_keymap_max_keycode(d->map))
        return FALSE;
    struct xkb_state *state=xkb_state_new(d->map);
    if (!state) return FALSE;
    xkb_mod_mask_t mask=native_mask(d->map,modifiers);
    xkb_mod_mask_t lock=mask&xkb_bit(d->map,XKB_MOD_NAME_CAPS);
    xkb_state_update_mask(state,mask&~lock,0,lock,0,0,(xkb_layout_index_t)group);
    xkb_keysym_t sym=xkb_state_key_get_one_sym(state,code);
    xkb_layout_index_t actual=xkb_state_key_get_layout(state,code);
    if (keyval) *keyval=sym;
    if (effective) *effective=actual==XKB_LAYOUT_INVALID?-1:(int)actual;
    if (level) {
        xkb_level_index_t l=actual==XKB_LAYOUT_INVALID?XKB_LEVEL_INVALID:
                            xkb_state_key_get_level(state,code,actual);
        *level=l==XKB_LEVEL_INVALID?-1:(int)l;
    }
    if (consumed)
        *consumed=wpe_mask(d->map,mask & xkb_state_key_get_consumed_mods2(state,code,XKB_CONSUMED_MODE_XKB));
    xkb_state_unref(state);
    return sym!=XKB_KEY_NoSymbol;
}
static WPEModifiers get_modifiers(WPEKeymap *keymap) {return ((DunitKeymap*)keymap)->modifiers;}
static void dispose(GObject *o) {
    DunitKeymap *d=(DunitKeymap*)o;
    if (d->map) {xkb_keymap_unref(d->map);d->map=NULL;}
    G_OBJECT_CLASS(dunit_keymap_parent_class)->dispose(o);
}
static void dunit_keymap_class_init(DunitKeymapClass *c) {
    G_OBJECT_CLASS(c)->dispose=dispose;
    WPEKeymapClass *map=WPE_KEYMAP_CLASS(c);
    map->translate_keyboard_state=translate;
    map->get_entries_for_keyval=entries_for_keyval;
    map->get_modifiers=get_modifiers;
}
static void dunit_keymap_init(DunitKeymap *m) {(void)m;}
WPEKeymap *wpe_dunit_keymap_new(const char *text,gsize length,GError **error) {
    if (!text || !length || length>(1024u*1024u)) {
        g_set_error_literal(error,WPE_DISPLAY_ERROR,WPE_DISPLAY_ERROR_NOT_SUPPORTED,
                           "A bounded complete serialized XKB keymap is required");
        return NULL;
    }
    struct xkb_context *ctx=xkb_context_new(XKB_CONTEXT_NO_DEFAULT_INCLUDES|XKB_CONTEXT_NO_ENVIRONMENT_NAMES);
    if (!ctx) {
        g_set_error_literal(error,WPE_DISPLAY_ERROR,WPE_DISPLAY_ERROR_NOT_SUPPORTED,"Cannot initialize XKB");
        return NULL;
    }
    struct xkb_keymap *map=xkb_keymap_new_from_buffer(ctx,text,length,XKB_KEYMAP_FORMAT_TEXT_V1,
                                                         XKB_KEYMAP_COMPILE_NO_FLAGS);
    xkb_context_unref(ctx);
    if (!map || xkb_keymap_min_keycode(map)>xkb_keymap_max_keycode(map)
        || xkb_keymap_max_keycode(map)>65535 || xkb_keymap_num_layouts(map)!=1) {
        if (map) xkb_keymap_unref(map);
        g_set_error_literal(error,WPE_DISPLAY_ERROR,WPE_DISPLAY_ERROR_NOT_SUPPORTED,
                           "Cannot compile a single-layout serialized XKB map");
        return NULL;
    }
    DunitKeymap *out=g_object_new(dunit_keymap_get_type(),NULL);
    out->map=map;
    return WPE_KEYMAP(out);
}
void wpe_dunit_keymap_set_modifiers(WPEKeymap *map,WPEModifiers modifiers) {
    if (G_TYPE_CHECK_INSTANCE_TYPE(map,dunit_keymap_get_type()))
        ((DunitKeymap*)map)->modifiers=modifiers;
}
