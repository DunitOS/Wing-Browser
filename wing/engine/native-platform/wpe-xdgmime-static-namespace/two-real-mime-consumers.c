#define XDG_PREFIX _wk_xdg
#include "xdgmime.h"
#include <gio/gio.h>
#include <stdio.h>
#include <string.h>
int main(void)
{
    const unsigned char message[] = "actual MIME text";
    int priority = 0;
    const char *wk = xdg_mime_get_mime_type_for_data(message, sizeof(message) - 1, &priority);
    gboolean uncertain = FALSE;
    gchar *gio = g_content_type_guess("witness.txt", message, sizeof(message) - 1, &uncertain);
    if (!wk || !gio || !*wk || !*gio) { g_free(gio); return 1; }
    printf("WING_XDG_TWO_REAL_CONSUMERS wk=%s gio=%s uncertain=%d\n", wk, gio, uncertain);
    g_free(gio);
    return 0;
}
