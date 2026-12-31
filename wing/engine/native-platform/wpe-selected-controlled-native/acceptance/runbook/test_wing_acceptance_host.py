"""Host-only acceptance parser/guard unit tests. No guest or screenshot claims."""
import unittest
from pathlib import Path
from wing_acceptance import (DWM_SPAWN,DWM_BOOTSTRAP,DWM_REAP,INIT_SPAWN,INIT_BOOT,INIT_REAP,
    SDK_CONNECT,COHORT_DONE,LOCAL_URL,TITLES,hex_field,manifest,verify_serial,color_geometry,launcher_index)

# Synthetic marker *unit vectors*, never output as guest serial/artifacts.
def serial_fixture():
    p=24;u=hex_field(LOCAL_URL)
    lines=[f"{DWM_SPAWN}{p} conn=7",f"{INIT_SPAWN}{p}",
        f"{DWM_BOOTSTRAP}{p} conn=7 bytes=8",f"{INIT_BOOT}{p}; SELECT permitted only now",
        f"{SDK_CONNECT}9",f"WING-ACCEPT window-ready pid={p} width=960 height=480 content-top=80"]
    def load(phase,n):lines.append(f"WING-ACCEPT load phase={phase} uri={u if phase!='started' else '-'} serial={n} title=-")
    def title(t,n):lines.append(f"WING-ACCEPT title value={hex_field(t)} uri={u} serial={n}")
    def present(n,f):
        lines.extend([f"WING-ACCEPT sdk-draw-ok pid={p} width=960 height=400",
            f"WING-ACCEPT present serial={n} frame={f} phase=3 width=960 height=400 stride=3840 hash={f:016x}"])
    load("started",1);load("committed",1);load("finished",1)
    for i,phase in enumerate(("ready","clicked","key"),1):
        title(TITLES[phase],1);present(1,i)
    lines.append("WING-ACCEPT reload-request serial=1")
    load("started",2);load("committed",2);load("finished",2);title(TITLES["ready"],2);present(2,4)
    lines.extend(["WING-ACCEPT clean-close pid=24",
                  "[INIT] WING-COHORT: reaped role=Web kind=0 code=-9","[INIT] WING-COHORT: reaped role=Network kind=0 code=0",
                  f"{DWM_REAP}{p} kind=0 code=0 report=1",f"{INIT_REAP}{p} kind=0 code=0; window and connection closed",COHORT_DONE])
    return "\n".join(lines)

class Guards(unittest.TestCase):
    def test_strict_serial_identity_and_reloaded_real_callback_vector(self):
        result=verify_serial(serial_fixture(),LOCAL_URL,"local")
        self.assertEqual(result["actual_ui_pid"],24);self.assertEqual(result["nav_serials"],[1,2])
    def test_reject_wrong_ui_pid_wrong_geometry_or_bad_reap(self):
        valid=serial_fixture()
        for change in (("clean-close pid=24","clean-close pid=25"),("bytes=8","bytes=7"),
            ("sdk-draw-ok pid=24 width=960","sdk-draw-ok pid=23 width=960"),
            ("stride=3840","stride=2"),("UI actual DWM reap report","UI unconfirmed"),
            ("kind=0 code=-9","kind=1 code=-9"),("report=1","report=0")):
            with self.subTest(change=change),self.assertRaises(ValueError):verify_serial(valid.replace(*change),LOCAL_URL,"local")
    def test_reject_old_generation_or_missing_real_sdk_callback(self):
        valid=serial_fixture()
        for rep in (("serial=2 frame=4","serial=1 frame=4"),("phase=3 width=960","phase=1 width=960"),
            ("reload-request serial=1","reload-request serial=2"),
            ("sdk-draw-ok pid=24 width=960 height=400","sdk-draw-unconfirmed"),
            ("hash=0000000000000002","hash=0000000000000001")):
            with self.subTest(rep=rep),self.assertRaises(ValueError):verify_serial(valid.replace(*rep),LOCAL_URL,"local")
    def test_exact_local_or_public_input_without_proxy(self):
        out=Path("/tmp/host-unit-no-vm")
        plan=manifest("local",LOCAL_URL,1,out,(750,455))
        self.assertEqual([x["type_text"] for x in plan["run"]["actions"] if "type_text" in x],[LOCAL_URL])
        self.assertTrue(plan["run"]["trusted_entropy"])
        pub=manifest("youtube","https://www.youtube.com/",0,out,(0,0))
        self.assertEqual([x["type_text"] for x in pub["run"]["actions"] if "type_text" in x],["https://www.youtube.com/"])
        for run,marker in ((plan,"[NETD] IPv4 static bound 192.0.2.12"),(pub,"[NETD] DHCP bound 10.0.2.15")):
            actions=run["run"]["actions"]
            first_press=next(i for i,v in enumerate(actions) if v.get("execute")=="send-key")
            route=next(i for i,v in enumerate(actions) if v.get("wait_marker")==marker)
            self.assertLess(route,first_press)
            self.assertIn(marker,run["required"])
    def test_launcher_reject_autostart(self):
        config=b'''[application.wing]
exec="/system/libexec/wing-native-ui"
kind="gui"
[launcher]
entries=["wing"]
[startup]
entries=[]
[shortcuts]
cmd_mod="super"
launcher=true
win_close=true
'''
        self.assertEqual(launcher_index(config,"/system/libexec/wing-native-ui"),0)
        with self.assertRaises(ValueError):launcher_index(config.replace(b"entries=[]",b'entries=["wing"]'),"/system/libexec/wing-native-ui")
    def test_color_array_exact_alignment_only(self):
        # Pure in-memory pixel math, not a PPM/screenshot generator.
        data=bytes.fromhex("112233")*16
        self.assertEqual(color_geometry((4,4,data),"112233"),
            {"sampled_pixels":4,"bounds":[0,0,2,2]})
        self.assertEqual(color_geometry((4,4,data),"223311")["sampled_pixels"],0)

if __name__=="__main__":unittest.main()
