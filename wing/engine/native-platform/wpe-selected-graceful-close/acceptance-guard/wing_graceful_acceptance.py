#!/usr/bin/env python3
"""Private native Wing acceptance candidate; official qemu_test owns the VM.

Never substitutes the Linux renderer, uses an actual approved prebuilt static
cohort ISO, and fails closed on missing real selected-DWM/SDK/WebKit evidence.
The selected developer DWM lease and trace markers are exact source contracts;
this is not a claim that the full linked Wing engine has executed in a guest.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import shlex
import struct
import subprocess
import sys
import tomllib
from urllib.parse import urlsplit
import wing_graceful_gate as grace

HERE = Path(__file__).resolve().parent
SCREEN = (1920, 1080)
LOCAL_URL = "http://192.0.2.2/wing-local.html"
LOCAL_HTML_SHA = "c05cebab3b029ded430f0598d4aa1a5e09f647d593f0a0a4d5ada0a8a4194fc0"
OFFICIAL_HARNESS_SHA = "8cccc0fbf4e8f1a2340fc4e2c454159b689e1c33ec8e8e57c89a0ba2f54d9a07"
LOCAL_HARNESS_SHA = "94a0261549e784c8709990b753236225388c7a9f38be1e97623be06f087e610a"
LOCAL_PEER_SHA = "7ce8d1165ff55ec5d67c54c265fb6ba65bbd8dc48542c7acb06e74d4b24e2725"
WPE_SHA = "f9b8bad19d2873a5a433b2d69877319ad1d910cb10fce7d35e2ae8ac42f6f77c"
CA = "/system/boot-services/wing-trust/ca.pem"
CA_SHA = "e356a5219f234da64b8589947e3a6f1ed9fc0906358c8d354d804bf3c0ff2f12"
DWM_PROFILE = "/system/share/dwm/default.toml"
CONFIG = "/boot/limine/limine.conf"
CATALOG = "/system/boot-services/native-wing-dwm-cohort.conf"
OLD_CATALOG = "/system/boot-services/native-wing-cohort.conf"
STATIC_CONFIG = "/system/boot-services/netd-ipv4.conf"
ROLE_PATHS = {"init":"/app/init","dwm":"/system/libexec/wing-native-dwm","ui":"/system/libexec/wing-native-ui","web":"/system/libexec/wing-native-web","network":"/system/libexec/wing-native-network"}
# Exact actual developer-only DWM source messages; nothing infers SDK receipt
# from Bootstrap enqueue alone.
DWM_SPAWN = "[WING-DWM-LEASE] spawned pid="
DWM_BOOTSTRAP = "[WING-DWM-LEASE] bootstrap pid="
DWM_REAP = "[WING-DWM-LEASE] reaped pid="
INIT_SPAWN = "[INIT] WING-DWM-COHORT: authenticated actual DWM-owned UI child pid="
INIT_READY = "[INIT] WING-DWM-COHORT: authenticated DWM READY; awaits one selected launch"
INIT_BOOT = "[INIT] WING-DWM-COHORT: authenticated DWM Bootstrap sent and registered UI pid="
SDK_CONNECT = "[WING-SDK] connected expected DWM pid="
INIT_REAP = "[INIT] WING-DWM-COHORT: authenticated actual DWM UI reap pid="
COHORT_READY = "[INIT] WING-COHORT: authentic Network role ACK; selected children ready"
COHORT_DONE = "[INIT] WING-COHORT: reaped actual roles=3; private endpoints closed (UI actual DWM reap report)"
DEV_SPAWN = "[INIT] WING-COHORT: two actual auxiliary children started; scope=2 delivered only to NetworkProcess role"
# The explicit production visual page addresses; never map these to local data.
PUBLIC = {"google": "https://www.google.com/", "youtube": "https://www.youtube.com/"}
TITLES = {"ready": "WING_NATIVE_LOCAL_READY", "clicked": "WING_NATIVE_LOCAL_CLICKED", "key": "WING_NATIVE_LOCAL_KEY_A"}
# Solid CSS colors, not computed engine screenshots or a browser substitute.
COLORS = {"ready": ("182f9b", "29a9e3"), "clicked": ("8c241b", "e76118"), "key": ("10564a", "14ba72")}
SIGNATURE = "c9ef31"
FAILURES = ["[PANIC]", "[USER-FAULT]", "[INIT] PANIC in init", "[INIT] netd: faulted", "[INIT] netd: restart", "WING-ACCEPT failure", "wing: native SDK failed", "wing: native WPE", "endpoint close failed; retaining owner", "retirement deadline exceeded", "static sealed role closure required; no launch or grant", "partial launch or grant failure; retiring", "WING_COHORT_FIXTURE", "DYNAMIC_ROLE_MUST_NOT_RUN", "WING-COHORT: reaped actual roles=1", "[WING-DWM-LEASE] failure", "UI reap unconfirmed", "malformed, duplicate or wrong-owner report", "WING_DWM_UI_FIXTURE", "WING_DWM_WRONG_SENDER", "[WING-DWM-LEASE-TEST]", "WING_NATIVE_LOCAL_RESOURCE_FAILED"]
HEX64 = re.compile(r"[0-9a-f]{64}\Z")
POSITIVE_PID = r"([1-9][0-9]{0,9})"


def need(ok: bool, reason: str) -> None:
    if not ok:
        raise ValueError(reason)


def digest(path: Path) -> str:
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def sha(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def hex_field(value: str) -> str:
    return value.encode("utf-8").hex() or "-"


def decoded_field(value: str) -> str:
    if value == "-":
        return ""
    need(bool(re.fullmatch(r"(?:[0-9a-f]{2}){1,512}", value)), "invalid or overflowed trace field")
    return bytes.fromhex(value).decode("utf-8", errors="strict")


def strict_sha(value: object, label: str) -> str:
    need(isinstance(value, str) and HEX64.fullmatch(value) is not None, f"{label}: expected exact SHA256")
    return value


def safe_archive_path(path: str) -> str:
    need(isinstance(path, str) and path.startswith("/") and "\x00" not in path, "invalid archive path")
    need(all(p not in {"", ".", ".."} for p in path[1:].split("/")), "invalid archive path components")
    return path


def archive_index(path: Path) -> dict[str, tuple[int,int]]:
    """Stream only the DUNITRD1 inventory, no duplicate extraction of large roles."""
    length = path.stat().st_size
    result: dict[str, tuple[int, int]] = {}
    with path.open("rb") as f:
        header = f.read(12)
        need(len(header) == 12 and header[:8] == b"DUNITRD1", "invalid root archive header")
        count, = struct.unpack_from("<I", header, 8)
        need(0 < count <= min(100000, (length - 12) // 8), "invalid archive count")
        for _ in range(count):
            record = f.read(8)
            need(len(record) == 8, "truncated archive entry")
            namesize, size = struct.unpack("<II", record)
            need(0 < namesize <= 4096 and f.tell() + namesize + size <= length, "truncated/oversize archive entry")
            name = safe_archive_path(f.read(namesize).decode("utf-8", errors="strict"))
            need(name not in result, "duplicate archive path")
            result[name] = (f.tell(), size)
            f.seek(size, 1)
        need(f.tell() == length, "trailing archive bytes")
    return result


def region_bytes(path: Path, entry: tuple[int,int], limit: int = 1024*1024) -> bytes:
    offset,size=entry
    need(size<=limit, "unexpected large metadata entry")
    with path.open("rb") as f:
        f.seek(offset)
        data=f.read(size)
    need(len(data)==size, "truncated archive region")
    return data


def region_sha(path: Path, entry: tuple[int,int]) -> str:
    offset,size=entry
    h=hashlib.sha256()
    with path.open("rb") as f:
        f.seek(offset)
        while size:
            data=f.read(min(size,1024*1024))
            need(bool(data), "truncated archive region")
            h.update(data); size-=len(data)
    return h.hexdigest()


def static_role(path: Path, entry: tuple[int,int]) -> None:
    """At least the real PID1 static ET_EXEC/NO INTERP/DYNAMIC guard, streaming."""
    start,size=entry
    need(size >= 64, "truncated role ELF")
    with path.open("rb") as f:
        f.seek(start); h=f.read(64)
        need(h[:9]==b"\x7fELF\x02\x01\x01\x00\x00", "role not native ELF64 LE system-v")
        kind,machine,version,entrypoint,phoff,_,flags,ehsize,phsize,phnum=struct.unpack_from("<HHIQQQIHHH",h,16)
        need(kind==2 and machine==62 and version==1 and flags==0 and entrypoint and ehsize==64 and phsize==56 and 0<phnum<=128 and phoff>=64 and phoff+56*phnum<=size, "role not static native ET_EXEC profile")
        f.seek(start+phoff); loads=0; entry_ok=False
        for _ in range(phnum):
            ph=f.read(56)
            need(len(ph)==56, "truncated role program header")
            t,pf,off,va,_,filesz,memsz,_=struct.unpack("<IIQQQQQQ",ph)
            need(t not in (2,3) and off+filesz<=size, "role has dynamic/interpreter or malformed segment")
            if t==1:
                loads+=1
                need(filesz<=memsz, "invalid role LOAD sizes")
                entry_ok |= bool(pf&1 and va<=entrypoint<va+memsz)
        need(loads>0 and entry_ok,"role lacks executable LOAD/entry")


def launcher_index(config: bytes, ui_path: str) -> int:
    cfg=tomllib.loads(config.decode("utf-8"))
    app=cfg["application"]["wing"]
    entries=cfg["launcher"]["entries"]
    shortcuts=cfg["shortcuts"]
    need(app.get("exec")==ui_path and not app.get("arguments") and app.get("kind","gui")=="gui", "launcher must identify exact sealed selected UI executable, not ordinary Wing")
    need(entries.count("wing")==1 and "wing" not in cfg["startup"]["entries"], "single deliberate launcher entry and no autostart")
    need(shortcuts.get("cmd_mod")=="super" and shortcuts.get("launcher") is True and shortcuts.get("win_close") is True, "unexpected DWM keyboard shortcuts")
    need(0 <= entries.index("wing") < 64, "unbounded launcher index")
    return entries.index("wing")


def preflight(os_root: Path, iso: Path, identity: dict, out: Path, mode: str) -> dict:
    # Identity must come from the real final static role/link/build producer;
    # this checker cannot judge arbitrary ELF semantics from hashes alone.
    need(identity.get("schema")=="dunit-wing-native-visual-image-v1" and identity.get("profile")=="selected-static-wing-wpe-native" and identity.get("authority_profile")=="selected-private-dwm-child-v1", "missing real selected-image identity; stock/cohort fixture denied")
    need(identity.get("status")=="sealed actual developer image verified; guest not run" and identity.get("installer_archive_kernel_efi_match") is True,"independent actual image/installer seal required before guest run")
    need(identity.get("wpe_source_sha256")==WPE_SHA and identity.get("trace_build")=={"c_define":"WING_ACCEPTANCE_TRACE=1","rust_feature":"acceptance-trace"}, "wrong source or acceptance trace build")
    for key in ("os_commit","wing_commit","dwm_commit"):
        need(re.fullmatch(r"[0-9a-f]{40}",str(identity.get(key,""))) is not None, f"missing exact {key}")
    actual_os=subprocess.check_output(["git","-C",str(os_root),"rev-parse","HEAD"],text=True).strip()
    need(actual_os==identity["os_commit"],"official harness checkout differs from selected image OS source")
    harness=os_root/"tools/qemu_test.py"
    source=subprocess.check_output(["git","-C",str(os_root),"show","HEAD:tools/qemu_test.py"])
    need(sha(source)==OFFICIAL_HARNESS_SHA,"unreviewed official harness revision; rebase/check exact test-only adaptation")
    need(digest(harness)==(LOCAL_HARNESS_SHA if mode=="local" else OFFICIAL_HARNESS_SHA),"wrong exact official harness/test-only local peer adaptation")
    if mode=="local":
        need(digest(os_root/"tools/net_wing_visual_transport.py")==LOCAL_PEER_SHA,"changed selected isolated content peer")
    need(not subprocess.check_output(["git","-C",str(os_root),"status","--porcelain","--","tools/boot_image_validation.py","limine_dwm.conf"],text=True).strip(),"official image validation/config changed")
    need(identity.get("network_profile")==("isolated-static-e1000-wing-visual" if mode=="local" else "native-dhcp-public-https"),"wrong frozen native network profile")
    need(iso.is_file() and not iso.is_symlink() and digest(iso)==strict_sha(identity.get("iso_sha256"),"ISO"),"wrong actual frozen developer ISO bytes")
    roles=identity.get("roles")
    need(isinstance(roles,dict) and set(roles)=={"init","dwm","ui","web","network"},"missing exact role identities")
    paths={name:safe_archive_path(spec["path"]) for name,spec in roles.items()}
    need(paths==ROLE_PATHS,"roles must match exact selected DWM-owned sealed executable paths")
    import tempfile
    with tempfile.TemporaryDirectory(prefix="wing-archive-",dir=out) as tmp:
        tmp=Path(tmp); archive=tmp/"root-archive.bin"; config=tmp/"limine.conf"; kernel=tmp/"kernel.elf"
        base=["xorriso","-osirrox","on","-indev",str(iso)]
        ls=subprocess.run(base+["-find","/","-exec","echo","--"],capture_output=True,check=True,text=True)
        configs=[]
        for line in ls.stdout.splitlines():
            fields=shlex.split(line)
            if len(fields)==1 and fields[0].startswith("/") and PurePosixPath(fields[0]).name.casefold().split(";",1)[0] in {"limine.conf","limine.cfg"}:
                configs.append(fields[0])
        need(configs==[CONFIG],"not exactly canonical boot selector")
        subprocess.run(base+["-extract",CONFIG,str(config),"-extract","/boot/root-archive.bin",str(archive),"-extract","/boot/kernel.elf",str(kernel)],check=True,capture_output=True)
        need(config.read_bytes()==(os_root/"limine_dwm.conf").read_bytes() and digest(config)==strict_sha(identity.get("limine_config_sha256"),"Limine config"),"not exact canonical DWM boot mode")
        need(digest(kernel)==strict_sha(identity.get("kernel_sha256"),"kernel"),"wrong kernel")
        need(digest(archive)==strict_sha(identity.get("root_archive_sha256"),"archive"),"wrong live archive")
        entries=archive_index(archive)
        evidence={}
        for name, spec in roles.items():
            actual=paths[name]; need(actual in entries,f"missing actual role {name}")
            static_role(archive,entries[actual])
            observed=region_sha(archive,entries[actual]); need(observed==strict_sha(spec.get("sha256"),name),f"changed static role {name}")
            evidence[name]={"path":actual,"sha256":observed,"bytes":entries[actual][1]}
        for name, expected in ((CATALOG,identity.get("catalog_sha256")),(DWM_PROFILE,identity.get("dwm_profile_sha256")),(CA,CA_SHA)):
            need(name in entries and region_sha(archive,entries[name])==strict_sha(expected,name),f"missing/changed sealed fixture {name}")
        # Proposed selected-DWM catalog must be actual approved implementation,
        # never accept the older direct PID1 UI catalog or ordinary GUI service.
        catalog=region_bytes(archive,entries[CATALOG],513).decode("utf-8")
        catalog_fields={}
        for line in catalog.splitlines():
            line=line.strip()
            if not line or line.startswith("#"): continue
            k,sep,v=line.partition("="); k=k.strip();v=v.strip()
            need(sep and k not in catalog_fields,"invalid duplicate catalog")
            catalog_fields[k]=v
        need(catalog_fields=={"format":"1","ui":json.dumps(paths["ui"]),"web":json.dumps(paths["web"]),"network":json.dumps(paths["network"]),"dwm":json.dumps(paths["dwm"])},"missing exact new selected DWM catalog; never accept old direct UI launch")
        need(OLD_CATALOG not in entries and "/system/libexec/wing-bootstrap-wrong-sender" not in entries,"competing old cohort catalog or wrong-sender test binary")
        for path,entry in entries.items():
            if path.startswith("/system/services/") and path.endswith(".toml"):
                manifest=tomllib.loads(region_bytes(archive,entry,16384).decode("utf-8"))
                flat=manifest.get("service",manifest)
                need(flat.get("name")!="gui-server" and flat.get("exec") not in {"/app/gui_server","/system/libexec/gui_server",paths["dwm"]},"competing stock DWM boot service")
        static=(os_root/"tests/fixtures/net-http/system/boot-services/netd-ipv4.conf").read_bytes()
        if mode=="local":
            need(STATIC_CONFIG in entries and region_bytes(archive,entries[STATIC_CONFIG],512)==static,"not exact native isolated static IPv4 profile")
        else:
            need(STATIC_CONFIG not in entries,"public HTTPS must use real native DHCP, not isolated fixture route")
        need(not any(p in entries for p in ("/system/boot-services/browser-netd.toml","/system/services/browser_netd.toml","/system/services/net-browser-test.toml","/system/boot-services/browser-private-fixture.case")),"unrelated host browser broker or viewer fixture")
        row=launcher_index(region_bytes(archive,entries[DWM_PROFILE]),paths["ui"])
        extra=identity.get("additional_pins",{})
        need(isinstance(extra,dict) and len(extra)<=128,"invalid bounded resource inventory")
        for path, want in extra.items():
            safe_archive_path(path); need(path in entries and region_sha(archive,entries[path])==strict_sha(want,path),f"wrong resource {path}")
    return {"roles":evidence,"launcher_index":row,"iso_sha256":identity["iso_sha256"],"root_archive_sha256":identity["root_archive_sha256"],"kernel_sha256":identity["kernel_sha256"],"ca_sha256":CA_SHA}


def key(*codes: str) -> list[dict]:
    return [{"execute":"send-key","arguments":{"keys":[{"type":"qcode","data":c} for c in codes],"hold-time":80}}, {"delay_ms":180}]


def wait(marker: str, occurrences: int=1, timeout: int=90) -> dict:
    return {"wait_marker":marker,"occurrences":occurrences,"timeout":timeout}


def capture(path: Path) -> list[dict]:
    return [{"delay_ms":1500},{"execute":"screendump","arguments":{"filename":str(path.resolve())}}]


def click(x:int,y:int) -> list[dict]:
    need(0<=x<SCREEN[0] and 0<=y<SCREEN[1],"click outside expected display")
    # Existing official DWM relative PS/2 pointer test pattern, not a second VM writer.
    steps=[{"relative_motion":{"x":-127,"y":-127,"repeat":24,"interval":0.01}}]
    for axis,value in (("x",x),("y",y)):
        count,remainder=divmod(value,127)
        if count: steps.append({"relative_motion":{axis:127,"repeat":count,"interval":0.025}})
        if remainder: steps.append({"relative_motion":{axis:remainder,"interval":0.025}})
    for down in (True,False):
        steps.extend([{"execute":"input-send-event","arguments":{"events":[{"type":"btn","data":{"button":"left","down":down}}]}},{"delay_ms":200}])
    return steps


def manifest(mode: str, expected: str, index: int, out: Path, xy: tuple[int,int]) -> dict:
    uri=LOCAL_URL if mode=="local" else PUBLIC[mode]
    target=hex_field(expected)
    finished=f"WING-ACCEPT load phase=finished uri={target} "
    uri_commit=f"WING-ACCEPT load phase=committed uri={target} "
    title=lambda t:f"WING-ACCEPT title value={hex_field(TITLES[t])} uri={target} "
    # Native route readiness is an observable gate, never inferred from
    # a successful socket open, generic netd start, or host DNS. Wait within
    # the existing DWM one-shot 120s lease before genuine direct input.
    route_ready="[NETD] IPv4 static bound 192.0.2.12" if mode=="local" else "[NETD] DHCP bound 10.0.2.15"
    steps=[wait("gui_server: desktop ready"),wait(INIT_READY),wait(route_ready,timeout=60)]+key("meta_l","spc")+key("down")*index+key("ret")
    steps += [wait(DWM_SPAWN),wait(DWM_BOOTSTRAP),wait(INIT_SPAWN),wait(INIT_BOOT),wait(SDK_CONNECT),wait("[GUI-PRESENT] app=wing"),wait("WING-ACCEPT window-ready"),wait("WING-ACCEPT engine-mapped")]+capture(out/"before.ppm")
    steps += key("ctrl","l")+key("ctrl","a")+[{"type_text":uri,"key_interval_ms":80,"submit":True}]
    steps += [wait(DEV_SPAWN),wait(COHORT_READY),wait(uri_commit,timeout=140),wait(finished,timeout=140)]
    if mode=="local":
        steps += [wait(title("ready"))]+capture(out/"ready.ppm")+click(*xy)+[wait(title("clicked"))]+capture(out/"clicked.ppm")+key("a")+[wait(title("key"))]+capture(out/"key.ppm")
    else:
        steps += [wait("WING-ACCEPT present serial=")]+capture(out/"page.ppm")
    steps += key("f5")+[wait("WING-ACCEPT reload-request"),wait(finished,2,140),wait(uri_commit,2,140)]
    if mode=="local": steps += [wait(title("ready"),2,140)]
    steps += capture(out/"reload.ppm")+key("meta_l","q")+[wait("WING-ACCEPT clean-close"),wait("[GUI-EXIT] app=wing kind=0 code=0"),wait(DWM_REAP),wait(INIT_REAP),wait(COHORT_DONE,timeout=60)]+capture(out/"closed.ppm")
    required=["[INIT] start: PID 1 userspace service manager","gui_server: desktop ready",route_ready,DWM_SPAWN,DWM_BOOTSTRAP,INIT_READY,INIT_SPAWN,INIT_BOOT,SDK_CONNECT,"[GUI-PRESENT] app=wing","WING-ACCEPT window-ready","WING-ACCEPT engine-mapped",DEV_SPAWN,COHORT_READY,uri_commit,finished,"WING-ACCEPT sdk-draw-ok","WING-ACCEPT present serial=","WING-ACCEPT reload-request","WING-ACCEPT clean-close","[GUI-EXIT] app=wing kind=0 code=0",DWM_REAP,INIT_REAP,"[INIT] WING-COHORT: reaped role=Web kind=0 code=","[INIT] WING-COHORT: reaped role=Network kind=0 code=",COHORT_DONE]
    if mode=="local": required += [title(t) for t in ("ready","clicked","key")]
    return {"description":f"Candidate real native Wing {mode} navigation/present/cleanup acceptance; no stock host renderer", "run":{"ready_marker":"gui_server: desktop ready","trusted_entropy":True,"actions":steps}, "required":required,"forbidden":FAILURES}

def once(log: str, pattern: str, label: str):
    matches=list(re.finditer(pattern,log,re.MULTILINE))
    need(len(matches)==1,f"need exactly one actual {label}, got {len(matches)}")
    return matches[0]


def verify_serial(log: str, expected: str, mode: str) -> dict:
    # Assertions bind the exact OS-returned child metadata, real SDK peer,
    # selected engine lifecycle and actual SDK-acknowledged present callback.
    for marker in FAILURES: need(marker not in log,f"forbidden serial marker: {marker}")
    d=once(log,re.escape(DWM_SPAWN)+POSITIVE_PID+r" conn=(\d+)","DWM spawn")
    b=once(log,re.escape(DWM_BOOTSTRAP)+POSITIVE_PID+r" conn=(\d+) bytes=8","DWM Bootstrap send")
    p=once(log,re.escape(INIT_SPAWN)+POSITIVE_PID,"PID1 actual DWM-owned UI")
    registered=once(log,re.escape(INIT_BOOT)+POSITIVE_PID+r"; SELECT permitted only now","PID1 Bootstrap admission")
    sdk=once(log,re.escape(SDK_CONNECT)+POSITIVE_PID,"SDK accepted actual DWM")
    ready=once(log,r"WING-ACCEPT window-ready pid="+POSITIVE_PID+r" width=(\d+) height=(\d+) content-top=(\d+)","native SDK Window")
    close=once(log,r"WING-ACCEPT clean-close pid="+POSITIVE_PID,"SDK clean close")
    reaped=once(log,re.escape(DWM_REAP)+POSITIVE_PID+r" kind=0 code=0 report=1","DWM real reap")
    report=once(log,re.escape(INIT_REAP)+POSITIVE_PID+r" kind=0 code=0; window and connection closed","PID1 real UI reap report")
    done=once(log,re.escape(COHORT_DONE),"complete selected closure")
    ui=int(d[1])
    need(1<ui<2**32-1 and all(int(m[1])==ui for m in (b,p,registered,ready,close,reaped,report)), "UI actual PID mismatch")
    need(d[2]==b[2] and int(d[2])>0 and int(sdk[1])>1 and int(sdk[1])!=ui,"actual DWM/connection identity mismatch")
    # DWM logs a successful send after kernel enqueue; PID1 may observe it
    # before the DWM thread prints its local marker. Enforce causal order
    # within each owner, not cross-process serial interleave.
    need(d.start()<b.start()<reaped.start() and p.start()<registered.start()<report.start()<done.start() and sdk.start()<ready.start()<close.start()<reaped.start(),"selected child lifecycle order")
    need(int(ready[2])>0 and int(ready[3])>int(ready[4])>=0,"invalid SDK geometry")
    for role in ("Web","Network"):
        m=once(log,rf"\[INIT\] WING-COHORT: reaped role={role} kind=0 code=(-?\d+)","actual "+role+" reap")
        need(int(m[1]) in (0,-9) and m.start()<done.start(),"unexpected auxiliary status, or unconfirmed final closure")

    loadpat=re.compile(r"WING-ACCEPT load phase=(started|committed|finished) uri=([0-9a-f-]+) serial=(\d+) title=([0-9a-f-]+)")
    nav={}
    for m in loadpat.finditer(log):
        phase,uri,serial,title=m[1],decoded_field(m[2]),int(m[3]),decoded_field(m[4])
        need(serial>0,"invalid load serial")
        phases=nav.setdefault(serial,{})
        need(phase not in phases,"duplicate load phase")
        phases[phase]=(m.start(),uri,title)
    chosen=sorted((serial,n) for serial,n in nav.items() if n.get("committed",(0,None))[1]==expected)
    need(len(chosen)==2,"exact final URI must commit twice (initial + real reload)")
    for serial,n in chosen:
        need(set(n)=={"started","committed","finished"} and n["started"][0]<n["committed"][0]<n["finished"][0] and n["finished"][1]==expected,"actual complete load phase ordering/URI")
    (first,a),(second,z)=chosen
    reload=once(log,r"WING-ACCEPT reload-request serial=(\d+)","real reload action")
    need(int(reload[1])==first and a["finished"][0]<reload.start()<z["started"][0] and second>first,"reload did not produce fresh actual navigation serial")

    titles={first:[],second:[]}
    for m in re.finditer(r"WING-ACCEPT title value=([0-9a-f-]+) uri=([0-9a-f-]+) serial=(\d+)",log):
        serial=int(m[3])
        if serial in titles:
            need(decoded_field(m[2])==expected,"title belongs to wrong committed URI")
            titles[serial].append((m.start(),decoded_field(m[1])))
    # Current C sink logs a present only AFTER actual SDK draw returned true
    # and wpe_view_buffer_rendered. Pair each present with the preceding
    # genuine SDK callback, exact native PID/viewport size and one-use marker.
    trace=re.compile(r"WING-ACCEPT (?:sdk-draw-ok pid=(\d+) width=(\d+) height=(\d+)|present serial=(\d+) frame=(\d+) phase=(\d+) width=(\d+) height=(\d+) stride=(\d+) hash=([0-9a-f]{16}))")
    draw=None; frames={first:[],second:[]}; previous=0
    for m in trace.finditer(log):
        if m[1] is not None:
            need(draw is None,"unpaired genuine SDK draw marker")
            draw=(int(m[1]),int(m[2]),int(m[3]),m.start());continue
        serial,frame,phase,w,h,stride=map(int,m.groups()[3:9]); fh=m[10]
        need(draw is not None and draw[:3]==(ui,w,h),"present without corresponding actual native SDK draw/geometry")
        need(frame>previous and phase in (2,3) and 0<w<=16384 and 0<h<=16384 and stride>=w*4,"bad frame sequencing/geometry/phase")
        previous=frame;draw=None
        if serial in frames:
            need(m.start()>nav[serial]["committed"][0],"frame precedes actual matching URI commit")
            frames[serial].append((m.start(),fh,w,h,frame))
    need(draw is None and all(frames.values()),"missing actual presented frame for one navigation serial")

    def shown_after(serial:int,value:str,after:int,before:int)->tuple[int,tuple]:
        marks=[pos for pos,title in titles[serial] if title==value and after<pos<before]
        need(bool(marks),f"missing genuine title {value} for navigation {serial}")
        first_mark=marks[0]
        real=[f for f in frames[serial] if first_mark<f[0]<before]
        need(bool(real),f"no matching SDK/WPE present after {value}")
        return first_mark,real[-1]
    if mode=="local":
        # Each actual JS title needs a later matching frame before the next
        # input phase. The actual screenshots independently verify CSS pixels.
        previous_pos=a["committed"][0]
        phase_marks=[]
        for phase in ("ready","clicked","key"):
            found=[pos for pos,t in titles[first] if t==TITLES[phase] and pos>previous_pos]
            need(bool(found),f"actual JS phase not observed: {phase}")
            previous_pos=found[0];phase_marks.append(previous_pos)
        bounds=phase_marks[1:]+[reload.start()]
        fhashes=[]
        for phase,start,end in zip(("ready","clicked","key"),phase_marks,bounds):
            _,f=shown_after(first,TITLES[phase],start-1,end);fhashes.append(f[1])
        _,f=shown_after(second,TITLES["ready"],z["committed"][0]-1,close.start())
        need(len(set(fhashes))==3,"same WPE content bytes for distinct actual page phases")
    else:
        for serial in (first,second):
            need(any(t.strip() and fpos>pos for pos,t in titles[serial] for fpos,*_ in frames[serial]),"no genuine nonempty page title followed by native frame")
        fhashes=[]
    return {"actual_ui_pid":ui,"expected_dwm_pid":int(sdk[1]),"connection":int(d[2]),"committed_exact_uri":expected,"nav_serials":[first,second],"frame_counts":[len(frames[first]),len(frames[second])],"phase_content_hashes":fhashes,"clean_actual_ui_reap":True}


def ppm(path:Path)->tuple[int,int,bytes]:
    need(path.is_file() and not path.is_symlink() and path.stat().st_size<=25*1024*1024,"missing or invalid QMP screendump")
    raw=path.read_bytes()
    h=re.match(rb"P6\s+(\d+)\s+(\d+)\s+255(?:\r\n|\n| )",raw)
    need(h is not None,"not an actual complete QEMU P6 capture")
    width,height=map(int,h.groups())
    need((width,height)==SCREEN and len(raw)==h.end()+width*height*3,"unexpected QMP display geometry or truncated pixels")
    return width,height,raw[h.end():]


def color_geometry(image:tuple[int,int,bytes],color:str)->dict:
    w,h,raw=image; rgb=bytes.fromhex(color); n=0;x0=w;y0=h;x1=-1;y1=-1
    # Exact pixel grid, subsampled 2×2 for bounded verification. No inference
    # from host-generated screenshots or browser DOM representations.
    for y in range(0,h,2):
        row=y*w*3
        for x in range(0,w,2):
            i=row+x*3
            if raw[i:i+3]==rgb:
                n+=1;x0=min(x0,x);y0=min(y0,y);x1=max(x1,x);y1=max(y1,y)
    return {"sampled_pixels":n,"bounds":[x0,y0,x1,y1]}


def difference(a:tuple[int,int,bytes],b:tuple[int,int,bytes])->int:
    need(a[:2]==b[:2],"screenshot geometry changed unexpectedly")
    return sum(a[2][i:i+3]!=b[2][i:i+3] for i in range(0,len(a[2]),12))


def verify_captures(out:Path,mode:str,xy:tuple[int,int])->dict:
    names=["before","ready","clicked","key","reload","closed"] if mode=="local" else ["before","page","reload","closed"]
    data={name:ppm(out/f"{name}.ppm") for name in names}
    result={name:{"sha256":digest(out/f"{name}.ppm"),"size":[*SCREEN]} for name in names}
    need(difference(data["before"],data["closed"])>100,"before/closed captures suspiciously identical")
    if mode=="local":
        for name,phase in (("ready","ready"),("clicked","clicked"),("key","key"),("reload","ready")):
            bg,pad,sg=[color_geometry(data[name],c) for c in (*COLORS[phase],SIGNATURE)]
            need(bg["sampled_pixels"]>=3000 and pad["sampled_pixels"]>=5000 and sg["sampled_pixels"]>=150,"controlled CSS region absent from real framebuffer: "+name)
            bx,by,bX,bY=bg["bounds"];px,py,pX,pY=pad["bounds"];sx,sy,sX,sY=sg["bounds"]
            need(bx<px<pX<bX and by<py<pY<bY and sx<px and sy<py,"controlled CSS geometric relationships absent")
            if name=="ready":
                need(px<xy[0]<pX and py<xy[1]<pY,"declared actual pointer position not inside rendered pad")
            result[name]["actual_css_pixels"]={"background":bg,"pad":pad,"signature":sg}
        for name in ("before","closed"):
            need(color_geometry(data[name],SIGNATURE)["sampled_pixels"]<150,"controlled page signature still present in "+name)
        for a,b in (("ready","clicked"),("clicked","key"),("key","reload"),("reload","closed")):
            need(difference(data[a],data[b])>=5000,"real screenshot failed to visibly change: "+a+"→"+b)
        result["visual_status"]="controlled actual HTML/CSS/JS pixel constraints passed; independent QMP screenshots retained"
    else:
        for a,b in (("page","before"),("reload","closed")):
            need(difference(data[a],data[b])>=5000,"actual page capture did not visibly change from browser chrome/desktop")
        result["visual_status"]="independent human visual verification REQUIRED: exact public site, no error/consent/interstitial-only claim"
    return result


def main()->int:
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--os-root",type=Path,required=True)
    parser.add_argument("--iso",type=Path,required=True)
    parser.add_argument("--identity",type=Path,required=True)
    parser.add_argument("--grace-build-receipt",type=Path,required=True,help="original actual cloud role build receipt bound by sealed identity")
    parser.add_argument("--grace-producer-provenance",type=Path,required=True,help="actual linked role producer provenance")
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--mode",choices=("local","google","youtube"),required=True)
    parser.add_argument("--expected-uri",help="exact committed HTTPS URI; default requested canonical URL")
    parser.add_argument("--click",type=int,nargs=2,metavar=("X","Y"),default=(750,455))
    parser.add_argument("--accel",choices=("tcg","kvm"),default="tcg")
    parser.add_argument("--mem",choices=("2G","4G","6G"),help="bounded guest memory; default 4G KVM / 2G TCG")
    parser.add_argument("--cpus",type=int,choices=(2,4),default=4)
    parser.add_argument("--firmware-dir",type=Path)
    parser.add_argument("--prepare-only",action="store_true")
    parser.add_argument("--public-authorized",action="store_true",help="explicit separately authorized public HTTPS native guest network")
    args=parser.parse_args()
    root=args.os_root.resolve();iso=args.iso.resolve();out=args.out.resolve();mode=args.mode
    expected=args.expected_uri or (LOCAL_URL if mode=="local" else PUBLIC[mode])
    if mode=="local":
        need(expected==LOCAL_URL,"controlled local URI cannot be redirected or mapped")
    else:
        p=urlsplit(expected)
        need(p.scheme=="https" and p.hostname==urlsplit(PUBLIC[mode]).hostname and p.port in (None,443) and not p.username and not p.password,"exact HTTPS final URI must stay on requested public site host")
        need(args.public_authorized or args.prepare_only,"public network execution not authorized for this run")
        need(args.accel=="kvm" or args.prepare_only,"public native HTTPS qualification requires explicitly authorized local KVM; no TCG fallback")
    need(not out.exists() or out.is_dir() and not any(out.iterdir()),"new empty output directory required, never reuse stale screenshots or logs")
    out.mkdir(parents=True,exist_ok=True)
    identity=json.loads(args.identity.read_text())
    need(digest(HERE/"wing_acceptance.py")==grace.ORIGINAL_WRAPPER_SHA,"original acceptance source changed")
    grace_inputs=grace.source_input_guard(root,identity,args.grace_build_receipt.resolve(),args.grace_producer_provenance.resolve())
    evidence=preflight(root,iso,identity,out,mode)
    plan=grace.extend_manifest(manifest(mode,expected,evidence["launcher_index"],out,tuple(args.click)))
    marks=out/"markers.json";marks.write_text(json.dumps(plan,indent=2)+"\n")
    cmd=[sys.executable,str(root/"tools/qemu_test.py"),"--iso",str(iso),"--image-profile","minimal","--accel",args.accel,
         "--cpus",str(args.cpus),"--mem",args.mem or ("4G" if args.accel=="kvm" else "2G"),"--qmp-transport","stdio","--markers-file",str(marks),"--workdir",str(out/"harness"),
         "--boot-timeout","120","--timeout","600","--post-boot-delay","0","--cmd-timeout","30","--json"]
    if args.firmware_dir:
        f=args.firmware_dir.resolve();need(f.is_dir(),"invalid actual QEMU firmware dir")
        cmd += ["--qemu-arg=-L","--qemu-arg="+str(f)]
    if mode=="local":
        html=HERE/"wing-local.html";need(digest(html)==LOCAL_HTML_SHA,"controlled page changed")
        cmd += ["--net-wing-visual","--wing-visual-html",str(html),"--wing-visual-html-sha256",LOCAL_HTML_SHA,"--wing-visual-count","2"]
    else:
        # Ordinary QEMU user network only; NO proxy, host renderer, TLS or
        # DNS rewrite, guest endpoint substitution or arbitrary extra args.
        cmd += ["--qemu-arg=-nic","--qemu-arg=none","--qemu-arg=-netdev","--qemu-arg=user,id=wingnet","--qemu-arg=-device","--qemu-arg=e1000,netdev=wingnet,mac=52:54:00:12:34:56"]
    (out/"command.json").write_text(json.dumps(cmd,indent=2)+"\n")
    result={"schema":"wing-native-acceptance-v1","mode":mode,"exact_identity":evidence,"expected_committed_uri":expected,"command":cmd,"execution":"not run","graceful_exact_source_inputs":grace_inputs}
    receipt=out/"receipt.json"
    receipt.write_text(json.dumps(result,indent=2)+"\n")
    if args.prepare_only:
        print("PREPARED only: frozen image identity + exact official harness/marker plan; no runtime claim")
        return 0
    with (out/"harness.stdout").open("w") as stdout,(out/"harness.stderr").open("w") as stderr:
        code=subprocess.run(cmd,cwd=root,stdout=stdout,stderr=stderr).returncode
    result.update(execution="attempted",harness_exit_code=code)
    receipt.write_text(json.dumps(result,indent=2)+"\n")
    need(code==0,"official QEMU harness failed; preserve raw logs and no claimed screenshot")
    serial=out/"harness/qemu-serial.full.log"
    need(serial.is_file(),"missing actual full guest serial")
    result["serial_sha256"]=digest(serial)
    result["actual_lifecycle"]=verify_serial(serial.read_text(),expected,mode)
    result["actual_graceful_close"]=grace.verify_graceful_serial(serial.read_text(),result["actual_lifecycle"])
    if mode=="local":
        peer=json.loads((out/"harness/net-peer.json").read_text())
        need(peer.get("ok") is True and peer.get("stream_drained") is True and peer.get("local_http_document_acked_replies")==2 and peer.get("same_origin_resource_acked_replies")==2 and peer.get("html_sha256")==LOCAL_HTML_SHA,"actual isolated document/resource wire proof absent")
        result["isolated_peer_receipt"]=peer
    result["actual_qmp_captures"]=verify_captures(out,mode,tuple(args.click))
    result["execution"]="local bounded native page PASS" if mode=="local" else "native exact public HTTPS URI and frame evidence PASS; human screenshot review pending"
    receipt.write_text(json.dumps(result,indent=2)+"\n")
    print(result["execution"])
    return 0

if __name__=="__main__":
    try: raise SystemExit(main())
    except (ValueError,KeyError,OSError,subprocess.CalledProcessError) as error:
        print(f"FAIL CLOSED: {error}",file=sys.stderr)
        raise SystemExit(1)
