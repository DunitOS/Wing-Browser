#!/usr/bin/env python3
"""Independent exact stereo, two sequential 1-second streams with real silence between."""
import argparse,hashlib,json,struct,wave
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__);p.add_argument('capture',type=Path);p.add_argument('--receipt',type=Path);a=p.parse_args()
blob=a.capture.read_bytes()
with wave.open(str(a.capture),'rb') as w:
    assert (w.getframerate(),w.getnchannels(),w.getsampwidth(),w.getcomptype())==(48000,2,2,'NONE')
    payload=w.readframes(w.getnframes())
frames=list(struct.iter_unpack('<hh',payload))
expected=[(1000+(i*73)%7000)*(-1 if i%2 else 1) for i in range(48000)]
cursor=0;spans=[]
for _ in range(2):
    onset=next((k for k in range(cursor,len(frames)) if frames[k]!=(0,0)),None)
    assert onset is not None, 'missing real signal'
    actual=frames[onset:onset+48000]
    if actual!=[(v,v) for v in expected]:
        diff=[i for i,(pair,want) in enumerate(zip(actual,expected)) if pair!=(want,want)]
        raise SystemExit(f'WAV differs at stream {_+1} onset={onset} actual={len(actual)} mismatches={len(diff)} first={diff[:10]}')
    assert all(f==(0,0) for f in frames[cursor:onset]);spans.append({'start_frame':onset,'frames':48000,'both_channels_exact':True})
    cursor=onset+48000
assert all(f==(0,0) for f in frames[cursor:]),'unexpected signal after second stream'
r={'capture_sha256':hashlib.sha256(blob).hexdigest(),'bytes':len(blob),'rate':48000,'channels':2,'sample_format':'S16_LE','total_frames':len(frames),'spans':spans,'interstream_silence_frames':spans[1]['start_frame']-spans[0]['start_frame']-48000,'trailing_silence_frames':len(frames)-cursor,'exact_active_frames':96000,'sample_mismatches':0,'interior_stream_gaps':0,'latency_measurement':None}
if a.receipt:a.receipt.write_text(json.dumps(r,indent=2)+'\n')
print(json.dumps(r,indent=2));print('GST_PCM_LEASE_CAPTURE_EXACT_PASS')
