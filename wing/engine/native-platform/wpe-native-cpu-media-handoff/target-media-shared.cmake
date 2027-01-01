# Separate media-only toolchain wrapper. All actual selected compiler,
# runtime, sysroot and find-root behavior comes from the unchanged qualified
# visual toolchain. Enable only the second target plugin metadata directory.
if(NOT DEFINED ENV{DUNIT_BASE_TOOLCHAIN} OR NOT EXISTS "$ENV{DUNIT_BASE_TOOLCHAIN}")
  message(FATAL_ERROR "Explicit verified native base toolchain required")
endif()
include("$ENV{DUNIT_BASE_TOOLCHAIN}")
if(NOT DEFINED ENV{DUNIT_WPE_PREFIX} OR "$ENV{DUNIT_WPE_PREFIX}" STREQUAL "")
  message(FATAL_ERROR "Explicit native media prefix required")
endif()
file(REAL_PATH "$ENV{DUNIT_WPE_PREFIX}" _dunit_media_target_prefix)
set(_dunit_media_pkg_root "${_dunit_media_target_prefix}/system/lib/pkgconfig")
set(_dunit_media_plugin_pc "${_dunit_media_target_prefix}/system/lib/gstreamer-1.0/pkgconfig")
if(NOT IS_DIRECTORY "${_dunit_media_pkg_root}" OR NOT IS_DIRECTORY "${_dunit_media_plugin_pc}")
  message(FATAL_ERROR "Missing exact target static media metadata directories")
endif()
set(ENV{PKG_CONFIG_SYSROOT_DIR} "${_dunit_media_target_prefix}")
set(ENV{PKG_CONFIG_LIBDIR} "${_dunit_media_pkg_root}:${_dunit_media_plugin_pc}")
set(ENV{PKG_CONFIG_PATH} "")
