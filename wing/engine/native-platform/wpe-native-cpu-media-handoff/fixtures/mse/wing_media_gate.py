"""Prepare and verify, never start QEMU. Use the existing official qemu_test.py.
A successful fixture is local VP8+Opus only. Pin the new media ISO and native
role/PCM identities separately before running. Never feed host WAV/screenshots.
"""
from pathlib import Path
import argparse,hashlib,importlib,json,re,struct,subprocess,sys,wave
from wing_media_capture import LABELS
from net_wing_media_transport import FILES,VID,FRAGMENTS,pinned_files
import numpy as np

def require(test,reason):
    if not test: raise ValueError(reason)
def sha(p):
    with p.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
URL='http://192.0.2.2/index.html'
PHASES=('READY','BUFFERED','FRAME_A','FRAME_B','SEEKED','EOS')
AT={'BUFFERED':(0,4),'FRAME_A':(10,22),'FRAME_B':(24,37),'SEEKED':(42,48)}  # frame indices, 15 fps
def module(d):
    src=d/'wing_graceful_acceptance.py'; gr=d/'wing_graceful_gate.py'
    require(sha(src)=='2e20c04b612fd0dff17594338502f19405d933f41326fdc90a6e3644237249c6' and sha(gr)=='c3238018df329387f948ad4e0adc382828a5a3158e1925698781547f5092fcca','acceptance guard inputs changed')
    sys.path.insert(0,str(d.resolve()))
    return importlib.import_module('wing_graceful_acceptance')
def title(stage):
    return 'WING-ACCEPT title value='+('WING_MSE_'+stage).encode().hex()+' uri='+URL.encode().hex()+' '
def plan(a,out,index):
    require(0<=index<=20,'invalid selected DWM menu index')
    wait=a.wait;key=a.key;click=a.click; uri=URL.encode().hex()
    route='[NETD] IPv4 static bound 192.0.2.12'
    commit=f'WING-ACCEPT load phase=committed uri={uri} ';done=f'WING-ACCEPT load phase=finished uri={uri} '
    def shot(name):
        cap={'execute':'screendump','arguments':{'filename':str((out/(name+'.ppm')).resolve())}}
        if name=='before':return [{'delay_ms':5000},cap]
        return [{'delay_ms':1500},{'wing_media_pcm_sample':name+'.begin'},{'delay_ms':3500},{'wing_media_pcm_sample':name+'.end'},cap]
    seq=[wait('gui_server: desktop ready'),wait(a.INIT_READY),wait(route,timeout=60)]+key('meta_l','spc')+key('down')*index+key('ret')
    seq += [wait(s) for s in (a.DWM_SPAWN,a.DWM_BOOTSTRAP,a.INIT_SPAWN,a.INIT_BOOT,a.SDK_CONNECT,'[GUI-PRESENT] app=wing','WING-ACCEPT window-ready','WING-ACCEPT engine-mapped')]
    seq+=shot('before')+key('ctrl','l')+key('ctrl','a')+[{'type_text':URL,'key_interval_ms':80,'submit':True}]
    seq+=[wait(a.DEV_SPAWN),wait(a.COHORT_READY),wait(commit,timeout=140),wait(done,timeout=140),wait(title('READY'))]+shot('READY')
    for s in PHASES[1:]:
        seq+=click(750,455)+[wait(title(s),timeout=120)]+shot(s)
    seq+=key('f5')+[wait('WING-ACCEPT reload-request'),wait(commit,2,140),wait(done,2,140),wait(title('READY'),2,140)]+shot('reload')
    seq+=key('meta_l','q')+[wait(s) for s in ('WING-ACCEPT clean-close','[GUI-EXIT] app=wing kind=0 code=0',a.DWM_REAP,a.INIT_REAP,a.COHORT_DONE)]+shot('closed')
    req=['[INIT] start: PID 1 userspace service manager','gui_server: desktop ready',route,a.DWM_SPAWN,a.DWM_BOOTSTRAP,a.INIT_READY,a.INIT_SPAWN,a.INIT_BOOT,a.SDK_CONNECT,'[GUI-PRESENT] app=wing','WING-ACCEPT window-ready','WING-ACCEPT engine-mapped',a.DEV_SPAWN,a.COHORT_READY,commit,done,'WING-ACCEPT sdk-draw-ok','WING-ACCEPT present serial=','WING-ACCEPT reload-request','WING-ACCEPT clean-close',a.DWM_REAP,a.INIT_REAP,a.COHORT_DONE]+[title(s) for s in PHASES]
    return a.grace.extend_manifest({'description':'Isolated native Wing VP8+Opus CPU MediaSource diagnostic; not public YouTube','run':{'ready_marker':'gui_server: desktop ready','trusted_entropy':True,'actions':seq},'required':req,'forbidden':[*a.FAILURES,title('FAIL'),'pcm service: audio session failed']})

def reference():
    file=Path(__file__).parent/'wing_media_fixture'/'fixture.webm'
    require(sha(file)==FILES[VID][2],'reference mismatch')
    b=subprocess.check_output(['ffmpeg','-nostdin','-v','error','-threads','1','-i',str(file),'-map','0:v:0','-an','-threads','1','-f','rawvideo','-pix_fmt','rgb24','-'])
    require(len(b)==75*160*90*3,'unexpected reference dimensions or frame count')
    # Average 4x4 blocks to tolerate normal YUV conversion/scaling differences.
    return np.frombuffer(b,dtype=np.uint8).reshape(75,90,160,3)[:,:88].reshape(75,22,4,40,4,3).mean(axis=(2,4)).astype(np.float32)
def framed_roi(rgb):
    require(rgb.shape==(1080,1920,3),'not the required native display size')
    pink=np.all(rgb==[254,0,195],axis=2)
    # Require the full unique diagnostic border; no supplied crop coordinates.
    ys,xs=np.where(pink);require(len(ys)>=6060,'missing fixture video border')
    for y in np.flatnonzero(np.sum(pink,axis=1)>=332):
        row=pink[y]
        starts=np.flatnonzero(row & ~np.r_[False,row[:-1]])
        for x in starts:
            if x+332>1920 or y+192>1080:continue
            k=pink[y:y+192,x:x+332]
            if k[:6].all() and k[-6:].all() and k[:, :6].all() and k[:, -6:].all():
                z=rgb[y+6:y+186,x+6:x+326][:176]
                return z.reshape(22,8,40,8,3).mean(axis=(1,3)).astype(np.float32),(int(x),int(y))
    raise ValueError('missing exact 332x192 video outline')
def frames(ref,shots):
    loc=None; out={}
    for s,(lo,hi) in AT.items():
        roi,xy=framed_roi(shots(s));require(loc is None or xy==loc,'video moved between captures');loc=xy
        errors=np.abs(ref-roi).mean(axis=(1,2,3));idx=int(errors.argmin());err=float(errors[idx])
        require(lo<=idx<=hi and err<10.0,f'{s}: reference pixels/time mismatch; best frame {idx}, mean error {err:.1f}')
        out[s]={'best_frame':idx,'mae':round(err,3)}
    require(out['BUFFERED']['best_frame']<out['FRAME_A']['best_frame']<out['FRAME_B']['best_frame']<out['SEEKED']['best_frame'],'held video frames did not advance')
    return {'border_origin':loc,'matched_source_frames':out}

def data_offset(path):
    with path.open('rb') as f:
        h=f.read(12); require(len(h)==12 and h[:4]==b'RIFF' and h[8:]==b'WAVE','bad RIFF header')
        for _ in range(64):
            tag=f.read(8);require(len(tag)==8,'absent RIFF data chunk')
            typ,n=struct.unpack('<4sI',tag)
            if typ==b'data':return f.tell()
            f.seek(n+(n%2),1)
    raise ValueError('RIFF chunk budget')
def sound(path,records):
    win=2400; rate=48000; taper=np.hanning(win); t=np.arange(win)/rate
    basis=np.exp(-2j*np.pi*np.array([997,733,1253,1994])[:,None]*t)*taper*(2/taper.sum())
    states=[]
    with wave.open(str(path),'rb') as w:
        require((w.getframerate(),w.getnchannels(),w.getsampwidth(),w.getcomptype())==(rate,2,2,'NONE'),'need real stereo 48 kHz S16 WAV')
        n=w.getnframes();require(3*rate<n<=1200*rate,'invalid or unbounded PCM capture')
        while True:
            data=w.readframes(win)
            if len(data)<4*win:break
            x=np.frombuffer(data,dtype='<i2').reshape(-1,2).astype(float);rms=np.sqrt(np.mean(x*x,axis=0))
            if np.max(rms)<12:states.append(0);continue
            mag=np.abs(basis@x)
            good=(rms>=16)&(mag[0]>=16)&(mag[0]>=rms)&(mag[0]>=8*np.maximum(mag[1:].max(axis=0),1))
            states.append(1 if good.all() else -1)
    # QEMU can omit inactive time entirely from its WAV file. A real previous
    # native capture began on its first nonzero PCM frame. Bind the actual byte
    # offsets to recorded real-time quiet periods; do not assume wall time == WAV time.
    require([r['label'] for r in records]==LABELS,'missing real PCM scene samples')
    first=data_offset(path); total=path.stat().st_size
    require(all(type(r['bytes'])==int and 0<=r['bytes']<=total for r in records),'invalid QEMU WAV offsets')
    require(all(a['bytes']<=b['bytes'] and a['mono_ns']<b['mono_ns'] for a,b in zip(records,records[1:])),'out-of-order QEMU samples')
    offsets={r['label']:max(0,r['bytes']-first)//4 for r in records}
    held={}
    def slice_samples(left,right):
        return states[(left+win-1)//win:right//win]
    for i in range(0,len(records),2):
        a,b=records[i:i+2]; label=a['label'].split('.')[0]
        require(b['mono_ns']-a['mono_ns']>=3_300_000_000,'pause/EOS observation too short')
        quiet=slice_samples(offsets[a['label']],offsets[b['label']])
        require(all(v==0 for v in quiet),'unexpected sound during '+label)
        held[label]={'duration_wall_s':round((b['mono_ns']-a['mono_ns'])/1e9,3),'pcm_frames_written':offsets[b['label']]-offsets[a['label']]}
    def boundary(label):return offsets[label]
    active={}
    for left,right,lo,hi in [('BUFFERED.end','FRAME_A.begin',.45,1.5),('FRAME_A.end','FRAME_B.begin',.45,1.6),('SEEKED.end','EOS.begin',1.50,2.4)]:
        chunk=slice_samples(boundary(left),boundary(right))
        require(chunk.count(-1)<=2,'unexpected non-tone/one-channel PCM in active playback')
        pos=[i for i,v in enumerate(chunk) if v==1]
        seconds=len(pos)*.05
        require(lo<=seconds<=hi,f'missing or wrong stereo tone interval {left} -> {right}: {seconds:.2f}s')
        require(pos[-1]-pos[0]+1-len(pos)<=2,'PCM dropout beyond two 50-ms boundary blocks')
        active[right.split('.')[0]]=round(seconds,3)
    # No PCM outside actual playback. Ignore at most one partially flushed 50ms block
    # at boundaries, but fail if any full active block is observed in seek/close periods.
    for left,right in [(0,boundary('BUFFERED.end')),(boundary('FRAME_B.end'),boundary('SEEKED.begin')),(boundary('EOS.end'),n)]:
        require(all(x==0 for x in slice_samples(left,right)), 'non-silent captured PCM outside playback')
    return {'format':'stereo signed 16-bit 48 kHz','tone_hz':997,'active_seconds':active,'quiet_holds':held,'capture_seconds':n/rate,
            'limit':'Zero written frames in a quiet hold means no PCM emitted to the emulator sink, not captured wall-time silence.'}

def verify(a,o):
    log=(o/'harness/qemu-serial.full.log').read_text();p=json.loads((o/'harness/net-peer.json').read_text())
    run=json.loads((o/'harness.json').read_text());stamp=json.loads((o/'identity.json').read_text())
    require(run.get('ok') is True and run.get('booted') is True and run.get('exit_code')==0 and run.get('markers_checked') is True and run.get('missing_markers')==[] and run.get('forbidden_hits')==[],'official harness/marker run failed')
    require(run.get('network_test')==p and Path(run['full_serial_log']).resolve()==(o/'harness/qemu-serial.full.log').resolve(),'official receipts do not match')
    iso=Path(stamp['iso']);require(iso==Path(run['iso']).resolve() and sha(iso)==stamp['sha256'],'frozen ISO changed')
    require(tool_inputs()==stamp['inputs'] and stamp['markers_sha256']==sha(o/'markers.json'),'frozen marker/harness/fixture inputs changed')
    require(p.get('ok') is True and p.get('stream_drained') is True and p.get('native_guest_static_probe') is True and p.get('fixture_sha256')=={k:v[2] for k,v in FILES.items()},'missing actual successful media peer proof')
    req=p['requests'];require(req==p['replies'] and req['/index.html']==req['/check.js']==2 and req[VID]==4,'missing exact acknowledged content')
    require(p["acked_video_intervals_exclusive"]==[[lo,hi+1] for lo,hi in FRAGMENTS],"wrong MSE fragment ACK sequence")
    cover=0
    for lo,hi in sorted(p['acked_video_intervals_exclusive']):
        require(0<=lo<=cover and lo<hi<=119287,'invalid or incomplete acknowledged interval');cover=max(cover,hi)
    require(cover==119287,'missing acknowledged media bytes')
    life=a.verify_serial(log,URL,'media')
    grace=a.grace.verify_graceful_serial(log,life)
    serial=life['nav_serials'][0]; marks=[]
    for s in PHASES:
        hits=list(re.finditer(re.escape(title(s)+'serial=')+str(serial)+r'(?!\d)',log))
        require(len(hits)==1,'missing or duplicated '+s)
        marks.append(hits[0].start())
    reload_serial=life['nav_serials'][1]
    require(len(re.findall(re.escape(title('READY')+'serial=')+str(reload_serial)+r'(?!\d)',log))==1,'missing or duplicated reloaded READY')
    require(all(len(re.findall(re.escape(title(s)),log))==(2 if s=='READY' else 1) for s in PHASES),'unexpected media callback on another navigation')
    require(marks==sorted(marks) and title('FAIL') not in log,'media callback sequence invalid')
    bounds=marks[1:]+[log.index('WING-ACCEPT reload-request')]
    for phase,b,e in zip(PHASES,marks,bounds):
        require(re.search(r'WING-ACCEPT present serial='+str(serial)+r' frame=',log[b:e]),'no native present after '+phase)
    def read(s):
        w,h,b=a.ppm(o/(s+'.ppm'));return np.frombuffer(b,dtype=np.uint8).reshape(h,w,3)
    v=frames(reference(),read)
    # Before/reloaded pages may be ready but must not already show the real video.
    ready,_=framed_roi(read('READY')); reload,_=framed_roi(read('reload'))
    require(np.max(ready)<15 and np.max(reload)<15,'unexpected rendered movie before genuine click')
    close=read('closed');require(not np.any(np.sum(np.all(close==[254,0,195],axis=2),axis=1)>=332),'video still visible after close')
    return {'scope':'isolated native CPU local muxed VP8+Opus MSE only; not public networking','iso_sha256':stamp['sha256'], 'lifecycle':life,'graceful':grace,'visual':v,'HDA':sound(o/'harness/hda.wav',json.loads((o/'harness/media-offsets.json').read_text())),'serial_sha256':sha(o/'harness/qemu-serial.full.log'),'wav_sha256':sha(o/'harness/hda.wav')}

def tool_inputs():
    root=Path(__file__).parent
    return {f:sha(root/f) for f in ('qemu_test.py','net_wing_visual_transport.py','net_wing_media_transport.py','wing_media_capture.py','wing_media_gate.py')}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=['prepare','verify']);p.add_argument('guard',type=Path);p.add_argument('output',type=Path);p.add_argument('--launcher-index',type=int,default=0);p.add_argument('--iso',type=Path);p.add_argument('--iso-sha256')
    args=p.parse_args();a=module(args.guard);o=args.output.resolve()
    if args.action=='prepare':
        require(args.iso and args.iso.is_file() and args.iso_sha256 and re.fullmatch('[a-f0-9]{64}',args.iso_sha256) and sha(args.iso)==args.iso_sha256,'need exact prebuilt media-enabled ISO and independent expected SHA256')
        pinned_files(Path(__file__).parent/'wing_media_fixture')
        require(not o.exists() or o.is_dir() and not any(o.iterdir()),'need a fresh result directory')
        o.mkdir(parents=True,exist_ok=True)
        (o/'markers.json').write_text(json.dumps(plan(a,o,args.launcher_index),indent=2)+'\n')
        (o/'identity.json').write_text(json.dumps({'iso':str(args.iso.resolve()),'sha256':args.iso_sha256,'inputs':tool_inputs(),'markers_sha256':sha(o/'markers.json')},indent=2)+'\n')
        print('Prepared only; no claims about guest runtime')
    else:print(json.dumps(verify(a,o),indent=2))
if __name__=='__main__':main()
