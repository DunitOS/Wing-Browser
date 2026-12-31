# Genuine WebKit host generators

The missing host executables are staged in `stage/bin`. The `unifdef` program is compiled from WPE WebKit 2.54.5's unchanged vendored ThirdParty/unifdef source, using the upstream CMake target (C99) and the host C compiler. `gperf`, `glib-compile-resources` and `glib-mkenums` use the already available genuine host artifacts. Their ordinary version invocations succeeded: unifdef 2.12, gperf 3.3, both GLib generators 2.84.4. `stage/host-tools.sha256` records paths and hashes. The target sysroot must not receive these Linux/Python host tools.

Replay in a new directory:

```sh
bash prepare-host-tools.sh "$RESUME_DIR" "$HOST_TOOLS_OUTPUT"
source "$RESUME_DIR/env.sh"
export PATH="$HOST_TOOLS_OUTPUT/bin:$PATH"
```

This change supplies only original host-generating executables; no WPE configuration checks or feature flags have been altered, and no guest or complete browser runtime has been verified.
