cmake_minimum_required(VERSION 3.20)
project(WingNativeEngine LANGUAGES C)

# Native-only explicit target build. A host library or temporary standalone
# WPEPlatform archive must not satisfy this target.
if(NOT CMAKE_CROSSCOMPILING OR NOT CMAKE_SYSTEM_NAME STREQUAL "Dunit")
    message(FATAL_ERROR "Wing native engine requires the Dunit cross-toolchain")
endif()
if(NOT CMAKE_FIND_ROOT_PATH_MODE_LIBRARY STREQUAL "ONLY" OR
   NOT CMAKE_FIND_ROOT_PATH_MODE_INCLUDE STREQUAL "ONLY" OR
   NOT CMAKE_FIND_ROOT_PATH_MODE_PACKAGE STREQUAL "ONLY")
    message(FATAL_ERROR "Require target-only library, include and package lookup in the native toolchain")
endif()
# pkg-config itself is a build-host tool, but every module below must come
# from the installed Dunit target prefix.
set(PKG_CONFIG_USE_CMAKE_PREFIX_PATH FALSE)
set(DUNIT_WPE_STAGE "" CACHE PATH "Native installed WPE dependency DESTDIR, containing system/")
if(NOT IS_DIRECTORY "${DUNIT_WPE_STAGE}/system/lib/pkgconfig")
    message(FATAL_ERROR "Supply the genuine installed native WPE dependency stage")
endif()
file(REAL_PATH "${DUNIT_WPE_STAGE}" target_stage)
if(NOT "$ENV{PKG_CONFIG_SYSROOT_DIR}" STREQUAL "${target_stage}" OR
   NOT "$ENV{PKG_CONFIG_LIBDIR}" STREQUAL "${target_stage}/system/lib/pkgconfig" OR
   NOT "$ENV{PKG_CONFIG_PATH}" STREQUAL "")
    message(FATAL_ERROR "Set target-only PKG_CONFIG_SYSROOT_DIR and PKG_CONFIG_LIBDIR; PKG_CONFIG_PATH must be empty")
endif()
set(wpe_prefix "${target_stage}/system")
set(wpe_shared "${wpe_prefix}/lib/libWPEWebKit-2.0.so")
if(NOT EXISTS "${wpe_shared}" OR
   NOT EXISTS "${wpe_prefix}/include/wpe-webkit-2.0/wpe/webkit.h" OR
   NOT EXISTS "${wpe_prefix}/include/wpe-webkit-2.0/wpe-platform/wpe/wpe-platform.h")
    message(FATAL_ERROR "The full installed native WPE 2.0 shared runtime is required")
endif()
file(REAL_PATH "${wpe_shared}" resolved_wpe)
cmake_path(IS_PREFIX wpe_prefix "${resolved_wpe}" NORMALIZE wpe_in_stage)
if(NOT wpe_in_stage)
    message(FATAL_ERROR "WPE shared library resolves outside the native stage")
endif()

find_package(PkgConfig REQUIRED)
pkg_check_modules(WPE REQUIRED IMPORTED_TARGET
    "wpe-webkit-2.0=2.54.5" "wpe-platform-2.0=2.54.5"
    "xkbcommon=1.13.2")
add_library(wing-native-engine STATIC
    wing-native-engine.c
    ../content.c
    ../keymap.c
    ../blit.c)
set_target_properties(wing-native-engine PROPERTIES
    C_STANDARD 17
    C_STANDARD_REQUIRED ON
    POSITION_INDEPENDENT_CODE ON)
target_include_directories(wing-native-engine PUBLIC "${CMAKE_CURRENT_SOURCE_DIR}")
# WPEPlatform is included in the genuine WPE shared library. Do not link the
# standalone witness archive or host libwpe. The transitive target carries the
# exact native installed public headers and pkg-config dependencies.
target_link_libraries(wing-native-engine PUBLIC "${wpe_shared}" PkgConfig::WPE)
