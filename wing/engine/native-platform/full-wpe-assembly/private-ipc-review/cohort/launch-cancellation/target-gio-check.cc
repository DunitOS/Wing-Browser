#include <gio/gio.h>
#include <type_traits>

// Compile/link availability of the real GIO operation only; never run it here.
static_assert(std::is_same_v<decltype(&g_subprocess_force_exit), void (*)(GSubprocess*)>);
static_assert(std::is_same_v<decltype(&g_subprocess_get_identifier), const gchar* (*)(GSubprocess*)>);
