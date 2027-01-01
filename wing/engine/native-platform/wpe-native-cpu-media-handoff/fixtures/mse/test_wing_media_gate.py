"""Host-only oracle controls. Never creates a guest transcript or QEMU screenshot."""
import json,tempfile,unittest,wave
from pathlib import Path
import numpy as np
from wing_media_gate import AT,data_offset,frames,reference,sound
from wing_media_capture import hda_args,LABELS,run_scene

class GateTests(unittest.TestCase):
    def test_video_positions_and_wrong_pixels(self):
        ref=reference();source={}
        for s,i in zip(AT,(0,12,27,45)):
            # An explicitly simulated 4x4-reduced checker input with a diagnostic frame.
            screen=np.zeros((1080,1920,3),np.uint8)
            x,y=113,200
            screen[y:y+192,x:x+332]=[254,0,195]
            screen[y+6:y+186,x+6:x+326]=0
            screen[y+6:y+182,x+6:x+326]=np.repeat(np.repeat(ref[i].astype(np.uint8),8,0),8,1)
            source[s]=screen
        self.assertEqual(frames(ref,source.__getitem__)['matched_source_frames']['SEEKED']['best_frame'],45)
        for shim in [lambda s:source['FRAME_A'], lambda s:np.zeros_like(source[s])]:
            with self.assertRaises(ValueError):frames(ref,shim)
        bad=source['SEEKED'].copy();bad[206:386,119:439]=0
        with self.assertRaises(ValueError):frames(ref,lambda s:bad if s=='SEEKED' else source[s])
    def test_phase_bound_audio_active_and_idle_clock(self):
        rate=48000
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'audio.wav'
            def record(bad=0):
                data=[];rec=[];written=0
                def chunk(seconds,hz):
                    nonlocal written
                    count=round(rate*seconds)
                    v=(1500*np.sin(2*np.pi*hz*np.arange(count)/rate)).astype('<i2')
                    data.append(np.column_stack((v,v if bad!=3 else np.zeros_like(v))));written+=count
                for j,label in enumerate(LABELS):
                    if label in ['FRAME_A.begin','FRAME_B.begin','EOS.begin']:
                        chunk({'FRAME_A.begin':.8,'FRAME_B.begin':.95,'EOS.begin':2}[label],733 if bad==1 else 997)
                        chunk(.15,0)
                    if label.endswith('.end') and bad==2:chunk(.45,997)
                    if label=='BUFFERED.end' and bad==4:chunk(.45,997)
                    if label in ('READY.end','FRAME_B.end','EOS.end','closed.end'):chunk(.15,0)
                    rec.append({'label':label,'bytes':44+written*4,'mono_ns':4_000_000_000*j})
                with wave.open(str(p),'wb') as w:
                    w.setnchannels(2);w.setsampwidth(2);w.setframerate(rate);w.writeframes(np.concatenate(data).tobytes())
                return rec
            rec=record();proof=sound(p,rec);self.assertEqual(proof['active_seconds']['EOS'],2)
            self.assertEqual(proof['quiet_holds']['FRAME_A']['pcm_frames_written'],0)
            for i in (1,2,3,4):
                with self.subTest(case=i),self.assertRaises(ValueError):sound(p,record(i))
            rec=record();rec[1]['mono_ns']=100
            with self.assertRaises(ValueError):sound(p,rec)
    def test_capture_is_tcg_only_and_no_arbitrary_backend(self):
        with tempfile.TemporaryDirectory() as d:
            d=Path(d)
            self.assertIn('ich9-intel-hda,id=hda',hda_args(d,[],'tcg'))
            for accel,extra in [('kvm',[]),('tcg',['-nic','user']),('tcg',['-audiodev','none'])]:
                with self.assertRaises(ValueError):hda_args(d,extra,accel)
            with self.assertRaises(ValueError):run_scene(lambda *args:None,None,None,[{'wing_media_pcm_sample':'made-up'}],1,d)
            (d/'hda.wav').write_bytes(b'existing')
            with self.assertRaises(ValueError):hda_args(d,[],'tcg')
if __name__=='__main__':unittest.main()
