#!/usr/bin/env python3
from pathlib import Path
import shlex,subprocess
here=Path(__file__).resolve().parent
build=here.parent.parent/'root-test/musl-build'
for name in ['socketpair','getsockopt','getsockname','getpeername','sendmsg','recvmsg','sendto','recvfrom']:
 target=f'obj/src/network/{name}.lo'
 cmd=subprocess.check_output(['make','-Bn',target],cwd=build,text=True).splitlines()[-1]
 args=shlex.split(cmd)
 assert args[-3]=='-o' and args[-2]==target and args[-1].endswith('/src/network/'+name+'.c')
 args[-2]=str(here/(name+'.lo'));args[-1]=str(here/(name+'.c'))
 subprocess.run(args,cwd=build,check=True)
