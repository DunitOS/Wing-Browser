"""Passive snapshots of QEMU's fixed local WAV sink during genuine UI actions."""
import json,os,stat,time
from pathlib import Path
PHASES=('READY','BUFFERED','FRAME_A','FRAME_B','SEEKED','EOS','reload','closed')
LABELS=[f'{p}.{point}' for p in PHASES for point in ('begin','end')]

def hda_args(workdir,extra,accel):
    # No human-supplied network, audio device, renderer or other QEMU options.
    if accel!='tcg' or not (not extra or len(extra)==2 and extra[0]=='-L' and Path(extra[1]).is_dir()):
        raise ValueError('CPU-only Wing media requires TCG; only explicit firmware directory -L is optional')
    wav=(Path(workdir)/'hda.wav').resolve()
    if ',' in str(wav) or os.path.lexists(Path(workdir)/'hda.wav') or os.path.lexists(Path(workdir)/'media-offsets.json'):
        raise ValueError('need a safe fresh local WAV sink and offsets file')
    return ['-audiodev',f'wav,id=pcm,path={wav},out.frequency=48000,out.channels=2,out.format=s16',
            '-device','ich9-intel-hda,id=hda','-device','hda-output,bus=hda.0,audiodev=pcm']

def run_scene(run,qmp,serial,steps,deadline,workdir):
    path=workdir/'hda.wav';records=[];ordinary=[]
    for step in steps:
        if 'wing_media_pcm_sample' not in step:
            ordinary.append(step);continue
        if len(records)>=len(LABELS) or step!={'wing_media_pcm_sample':LABELS[len(records)]}:
            raise ValueError('invalid local media sample sequence')
        run(qmp,serial,ordinary,0,deadline);ordinary=[]
        try:
            st=path.lstat()
            if not stat.S_ISREG(st.st_mode):raise ValueError('QEMU PCM sink is not a regular file')
            size=st.st_size
        except FileNotFoundError:size=0
        if records and size<records[-1]['bytes']:raise ValueError('QEMU WAV sink shrank')
        records.append({'label':step['wing_media_pcm_sample'],'bytes':size,'mono_ns':time.monotonic_ns()})
    run(qmp,serial,ordinary,0,deadline)
    if len(records)!=len(LABELS):raise ValueError('missing media PCM timing samples')
    with (workdir/'media-offsets.json').open('x') as out:json.dump(records,out,indent=2)
