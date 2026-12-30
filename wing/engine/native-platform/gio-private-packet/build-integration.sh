#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
R="$(realpath ..)"
W="$R/webkit-native-work"
D="$R/gtk-lane-work/deps/system"
source "$R/env.sh"
python3 build-object.py
python3 - <<'PY'
from pathlib import Path
import shlex,subprocess
here=Path.cwd()
build=here.parent/'root-test/musl-build'
cmd=subprocess.check_output(['make','-Bn','obj/src/process/posix_spawn.lo'],cwd=build,text=True).splitlines()[-1]
args=shlex.split(cmd)
assert args[-3]=='-o' and args[-2]=='obj/src/process/posix_spawn.lo' and args[-1].endswith('/src/process/posix_spawn.c')
args[-2]=str(here/'posix_spawn.lo');args[-1]=str(here/'posix_spawn.c')
args.insert(-4,"-I"+str(here.parent/"source/dunit-musl/src/process"))
subprocess.run(args,cwd=build,check=True)
PY
"$W/target-cc" -O2 -Wall -Wextra -Werror -Wl,--gc-sections -Wl,--strip-all gio-packet-child.c -o gio-packet-child
"$W/target-cc" -O2 -Wall -Wextra -Werror -ffunction-sections -fdata-sections -I"$D/include/glib-2.0" -I"$D/lib/glib-2.0/include" -c gio-packet-parent.c -o gio-packet-parent.o
"$W/target-cc" -Wl,--gc-sections -Wl,--icf=safe -Wl,--strip-all gio-packet-parent.o socketpair.lo posix_spawn.lo -Wl,--start-group "$D/lib/"lib{gio-2.0,gobject-2.0,gmodule-2.0,glib-2.0,ffi-call,pcre2-8,z}.a "$W/atomic/libatomic.a" -Wl,--end-group -o gio-packet-parent
