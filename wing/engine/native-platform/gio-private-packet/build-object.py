#!/usr/bin/env python3
from pathlib import Path
import shlex,subprocess
here=Path(__file__).resolve().parent
build=here.parent/'root-test/musl-build'
cmd=subprocess.check_output(['make','-Bn','obj/src/network/socketpair.lo'],cwd=build,text=True).splitlines()[-1]
args=shlex.split(cmd)
assert args[-3]=='-o' and args[-2]=='obj/src/network/socketpair.lo' and args[-1].endswith('/src/network/socketpair.c')
args[-2]=str(here/'socketpair.lo')
args[-1]=str(here/'socketpair.c')
subprocess.run(args,cwd=build,check=True)
