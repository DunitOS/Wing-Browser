#!/usr/bin/env bash
# Build the isolated DunitOS browser transport from this exact OS checkout.
set -euo pipefail
out="$1"
mkdir -p "$out/system/boot-services" "$out/system/libexec"
target="${CARGO_TARGET_DIR:-$DUNIT_OS/build/dusurf/target}"
(
    cd "$DUNIT_OS/userspace/system_apps/browser_netd"
    cargo build --release --target ../../../userspace/x86_64-unknown-none.json --target-dir "$target" \
      -Z build-std=core,alloc -Z build-std-features=compiler-builtins-mem -Z json-target-spec
)
strip --strip-all -o "$out/system/libexec/browser_netd" "$target/x86_64-unknown-none/release/browser_netd"
cat > "$out/system/boot-services/browser-netd.toml" <<'TOML'
name = "browser-netd"
exec = "/system/libexec/browser_netd"
net_connect = 3
restart = "on-failure"
critical = false
max_restarts = 3
TOML
cat > "$out/system/boot-services/browser-netd.conf" <<'CONF'
allow_host = 10.0.2.2
allow_http = true
allow_private_ips = true
allow_cross_origin_redirect = false
max_body_bytes = 1000000
max_decompressed_bytes = 1000000
max_redirects = 0
CONF
