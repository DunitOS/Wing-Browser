#!/usr/bin/env python3
"""Stage reduced exact native Wing developer overlay. No build/VM/network execution."""
from __future__ import annotations
import argparse,hashlib,json,os,re,shutil,subprocess,sys,tomllib
from pathlib import Path,PurePosixPath

BASE_MANIFEST="3dfb3b5c75e7ddf6c34ceaadb02ff0b6acf14473db6cc02bfd965d53cde068ba"
BASE_INIT="063c0acd4a519be1aed675dc28eb0b67735e7b6058d2da0600f56f57a5a60a3b"
BASE_DWM="fa570b00f4ad75af2b59b22d4d6b0ef3099a43552e5360036c2ab2a23749f197"
BASE_OS="4823dfa57f34622b99f161e6bfdd88cf4be26b46"
BASE_OS_TREE="5f02c3e1bdff7b35e70f8ced73d9da204f7444ea"
BASE_DWM_COMMIT="a1891a155810a71b8cb94b620b862724be0184ec"
BASE_PROOF_SHA="e218b56de33b5abc60f7135ef96c156a23c7cac7cea4466290eedc942f9e702e"
BASE_PROOF_PATH="tools/fixtures/native_wing_dwm_cohort/proof-graceful-x86_64.json"
CA_SHA="e356a5219f234da64b8589947e3a6f1ed9fc0906358c8d354d804bf3c0ff2f12"
FONTS={"DejaVuSans.ttf":"6038a160b491e121c1f12c7bccb4a9c8730296e3adc1086a059404ed84b7451c",
       "DejaVuSansMono.ttf":"b5babc084554ebdd142fe099d8b7c573ff161738bca913723d3e84f5c3df1c78",
       "DejaVu-LICENSE.txt":"7a083b136e64d064794c3419751e5c7dd10d2f64c108fe5ba161eae5e5958a93"}
WPE_SHA="f9b8bad19d2873a5a433b2d69877319ad1d910cb10fce7d35e2ae8ac42f6f77c"
ROLE_PATHS={"init":"app/init","dwm":"system/libexec/wing-native-dwm","ui":"system/libexec/wing-native-ui",
            "web":"system/libexec/wing-native-web","network":"system/libexec/wing-native-network"}
# Actual prior SDK/aux fixtures must NEVER be substituted for browser roles.
REJECT_FIXTURES={
    "1e08c2b62dbadf2bdc34d4acea644f4353caac784f2463cdfe819cd7455f68b9",
    "4a9e0f076777210f507c195c602f73e5600424a10322b1f895f9004814e1d9f5",
    "4adb0389676ee3818edadb78c89f2fc552edc99fe2f85c66925c955aa91a9518",
    "581e0f685949636fd96d4a32b231e8166e63071a79f9c65ff01b515117b798c7",
    "684ff15354f5d32736bc349a1e45cdfc18edfe17c294a9cb71b54ba94188dc41",
    "9f347e819fbd956b5e5b19db620e2a526c48fecd70b45a1b5d6949ee2bdcd113",
    "bdbdf7a2d57e1c3fbd1fbca5e8ec93b896c7d7701b0361be944e14c7ee91e3cb",
    "c1334b3e26104651e327b2d6ad27d671a7c3f0c894562e798818f1e5a250eb53",
    "e2b568055c136295c3688ae31ab9b13225b16a5b628c943a05b30279e23265a0",
}
HEX=re.compile(r"[0-9a-f]{64}\Z")
GITHEX=re.compile(r"[0-9a-f]{40}\Z")
def need(ok,msg):
    if not ok: raise ValueError(msg)
def sha(path):
    with path.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def pin(path,checksum):
    need(path.is_file() and not path.is_symlink() and isinstance(checksum,str) and HEX.fullmatch(checksum),f"invalid file/hash pin: {path}")
    need(sha(path)==checksum,f"changed exact input: {path}")
def rel(path):
    need(isinstance(path,str) and not path.startswith("/") and "\x00" not in path,"unsafe relative path")
    p=PurePosixPath(path);need(path==str(p) and all(c not in ("",".","..") for c in p.parts),"unsafe path components")
    return path
def read_manifest(path):
    result={}
    for line in path.read_text().splitlines():
        digest,sep,key=line.partition("  ");need(bool(sep) and HEX.fullmatch(digest),"invalid exact SHA manifest")
        key=rel(key);need(key not in result,"duplicate path in exact SHA manifest");result[key]=digest
    return result
def copy(src,dst,hardlink=False):
    need(src.is_file() and not src.is_symlink() and not dst.exists() and not dst.is_symlink(),"not fresh regular copy")
    dst.parent.mkdir(parents=True,exist_ok=True)
    if hardlink:os.link(src,dst,follow_symlinks=False)
    else:shutil.copy2(src,dst)
def write_fresh(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open("xb") as f:f.write(data)
def git_value(root,*args):
    return subprocess.check_output(["git","-C",str(root),*args],text=True).strip()

def final_role(root,spec,key):
    need(isinstance(spec,dict),"missing actual final role specification")
    path=Path(spec["file"])
    need(path.is_absolute() and not path.is_symlink(),"final producer role must be a materialized absolute file")
    pin(path,spec["sha256"]);need(spec["sha256"] not in REJECT_FIXTURES,"fixture binary is not a browser role")
    need(path.stat().st_size==spec.get("bytes") and spec.get("bytes",0)>0,"changed role size")
    need(HEX.fullmatch(spec.get("link_receipt_sha256","")) is not None,"missing independent actual final link receipt pin")
    # Use the existing strict native ELF gate on the actual frozen file. This
    # never executes target code, and does not attest arbitrary metadata as WebKit.
    subprocess.run([sys.executable,str(root/"tools/check_userspace_elf.py"),str(path)],check=True)
    return path

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--os-root",type=Path,required=True,help="clean exact OS source (published DWM gitlink)")
    ap.add_argument("--dwm-base-overlay",type=Path,required=True,help="actual 111-file positive DWM SDK witness overlay")
    ap.add_argument("--dwm-base-manifest",type=Path,required=True)
    ap.add_argument("--reduced-dwm-base",action="store_true",help="exact original 111-file manifest, transfer only 108 non-engine files; three witnessed fixture UI/Web/Net files must be ABSENT")
    ap.add_argument("--font-overlay",type=Path,required=True,help="exact actual positive native font fixture overlay")
    ap.add_argument("--public-ca",type=Path,required=True,help="exact verified production public CA bundle, NOT fixture CA")
    ap.add_argument("--build-receipt",type=Path,required=True,help="actual final native static UI/Web/Network producer pin JSON")
    ap.add_argument("--mode",choices=("local","public"),required=True)
    ap.add_argument("--out",type=Path,required=True)
    ap.add_argument("--hardlink-immutable-frozen-roles",action="store_true",help="only explicit immutable frozen role input tree, same filesystem, no producer writer")
    a=ap.parse_args();root=a.os_root.resolve();base=a.dwm_base_overlay.resolve();out=a.out.resolve()
    need(not out.exists(),"fresh output required")
    rec=json.loads(a.build_receipt.read_text())
    need(rec.get("schema")=="dunit-wing-static-selected-role-build-v1" and rec.get("profile")=="selected-static-wing-wpe-native" and rec.get("wpe_source_sha256")==WPE_SHA,"actual final producer receipt required")
    need(rec.get("trace_build")=={"c_define":"WING_ACCEPTANCE_TRACE=1","rust_feature":"acceptance-trace"},"exact actual trace producer required")
    for k in ("os_commit","wing_commit","dwm_commit"):need(GITHEX.fullmatch(rec.get(k,"")) is not None,f"missing actual {k}")
    need(rec["os_commit"]==BASE_OS and rec["dwm_commit"]==BASE_DWM_COMMIT and git_value(root,"rev-parse","HEAD")==BASE_OS and git_value(root,"rev-parse","HEAD^{tree}")==BASE_OS_TREE,"exact published grace-only OS/DWM source mismatch")
    pin(root/BASE_PROOF_PATH,BASE_PROOF_SHA)
    gitlink=git_value(root,"ls-tree","HEAD","userspace/system_apps/gui_server").split()
    need(len(gitlink)>=3 and gitlink[0]=="160000" and gitlink[2]==rec["dwm_commit"],"published DWM source gitlink mismatch")
    need(not git_value(root,"status","--porcelain","--untracked-files=no"),"exact clean tracked packaging source required")
    need(rec.get("icudata_embedded_archive_sha256")=="0fb30f9583288c3e7bffd06e945f840fdfa3b3f41139bc6b8b2c0cac369beac9","actual embedded target ICU archive receipt missing")
    need(rec.get("native_keymap_embedded_sha256")=="aac34a6e47f67dc9908bdc118df5aa0c57f39279419113a0fa7fc790616fccde","actual embedded native keymap receipt missing")
    need(isinstance(rec.get("roles"),dict) and set(rec["roles"])=={"ui","web","network"},"need all three actual final native static browser roles")
    inputs={k:final_role(root,rec["roles"][k],k) for k in ("ui","web","network")}
    need(len({rec["roles"][k]["sha256"] for k in inputs})==3,"distinct actual role executables required")
    pin(a.dwm_base_manifest,BASE_MANIFEST);base_manifest=read_manifest(a.dwm_base_manifest)
    need(len(base_manifest)==111,"positive DWM fixture base expected 111 exact entries")
    observed={}
    for f in base.rglob("*"):
        need(not f.is_symlink(),"no symlinks in genuine DWM asset fixture")
        if f.is_file():observed[f.relative_to(base).as_posix()]=sha(f)
    omitted_fixture={ROLE_PATHS[k] for k in ("ui","web","network")}
    expected_base={p:h for p,h in base_manifest.items() if not a.reduced_dwm_base or p not in omitted_fixture}
    need(len(expected_base)==(108 if a.reduced_dwm_base else 111) and observed==expected_base,"changed exact positive DWM base inputs (or forbidden fixture role files present in reduced mode)")
    need(observed[ROLE_PATHS["init"]]==BASE_INIT and observed[ROLE_PATHS["dwm"]]==BASE_DWM,"incorrect actual qualified PID1/DWM inputs")
    for path in ("system/services/gui-server.toml","system/boot-services/native-wing-cohort.conf","system/libexec/wing-bootstrap-wrong-sender","system/boot-services/netd-ipv4.conf"):
        need(path not in observed,"competing/fixture activation in base")
    pin(a.public_ca,CA_SHA);need(a.public_ca.stat().st_size==189475,"not exact production CA")
    fonts=a.font_overlay.resolve()/"system/boot-services/wing-fonts"
    for filename,digest in FONTS.items():pin(fonts/filename,digest)
    # No dynamic module/config/cache, external fake TLS or host fallback.
    # Additional required data may be included only as separately verified
    # bounded immutable resources. Reject boot config, executable, library,
    # user/persistent and authority overrides.
    data=rec.get("runtime_resources",{})
    need(isinstance(data,dict) and len(data)<=96,"invalid bounded producer data inventory")
    for path,spec in data.items():
        rp=rel(path)
        need(rp.startswith(("system/share/wing/","system/share/wpe-webkit-2.0/","system/share/locale/","system/share/mime/","assets/wing/"))
            and rp not in observed and ".so" not in PurePosixPath(rp).name,"unreviewed runtime data path or override")
        source=Path(spec["file"]);need(source.is_absolute(),"runtime resource producer file must be absolute")
        pin(source,spec["sha256"]);need(source.stat().st_size==spec.get("bytes",0)>0,"changed resource byte count")
        with source.open("rb") as f:need(f.read(4)!=b"\x7fELF","no executable disguised as data")
    out.mkdir(parents=True);overlay=out/"overlay";overlay.mkdir()
    omit={ROLE_PATHS[k] for k in ("ui","web","network")}
    omit|={"assets/dwm/default.toml","system/share/dwm/default.toml"}
    for path in sorted(observed):
        if path not in omit:copy(base/path,overlay/path)
    original=(base/"system/share/dwm/default.toml").read_text()
    need(original==(base/"assets/dwm/default.toml").read_text(),"DWM config copies differ")
    # The genuinely tested native DWM config remains single direct launcher;
    # explicitly use current real SDK theme for actual Wing, not fixture label.
    need(original.count('name="Wing Native DWM Fixture"')==1 and original.count('palette="/assets/dwm/palettes/default.toml"')==1,"unexpected DWM preimage")
    cfg=original.replace('# Selected developer DWM SDK witness only; no startup app or private fallback.','# Selected native Wing developer visual profile; no startup app or private fallback.').replace('name="Wing Native DWM Fixture"','name="Wing"').replace('palette="/assets/dwm/palettes/default.toml"','palette="/assets/dwm/palettes/default.toml"\nsdk_theme="/assets/dwm/sdk/iris/dark.dss"')
    parsed=tomllib.loads(cfg);need(parsed["launcher"]["entries"]==["wing"] and parsed["startup"]["entries"]==[]
        and parsed["application"]["wing"]["exec"]=="/system/libexec/wing-native-ui","selected direct launcher contract changed")
    for path in ("assets/dwm/default.toml","system/share/dwm/default.toml"):write_fresh(overlay/path,cfg.encode())
    for k,path in inputs.items():copy(path,overlay/ROLE_PATHS[k],a.hardlink_immutable_frozen_roles)
    copy(a.public_ca,overlay/"system/boot-services/wing-trust/ca.pem")
    for name in FONTS:copy(fonts/name,overlay/"system/boot-services/wing-fonts"/name)
    if a.mode=="local":
        copy(root/"tests/fixtures/net-http/system/boot-services/netd-ipv4.conf",overlay/"system/boot-services/netd-ipv4.conf")
    for path,spec in data.items():copy(Path(spec["file"]),overlay/path)
    actual={p.relative_to(overlay).as_posix():sha(p) for p in sorted(overlay.rglob("*")) if p.is_file()}
    need(all(actual[ROLE_PATHS[k]]==rec["roles"][k]["sha256"] for k in inputs),"role bytes changed during staging")
    need(all("wing-bootstrap-wrong-sender" not in p and "no-dynamic-modules/" not in p for p in actual),"fixture/dynamic module activated")
    manifest="".join(f"{h}  {p}\n" for p,h in sorted(actual.items()))
    write_fresh(out/"overlay.sha256",manifest.encode())
    rolepins={k:{"path":"/"+p,"sha256":actual[p],"bytes":(overlay/p).stat().st_size} for k,p in ROLE_PATHS.items()}
    extra={"/system/boot-services/wing-fonts/"+name:actual["system/boot-services/wing-fonts/"+name] for name in FONTS}
    extra.update({"/"+path:spec["sha256"] for path,spec in data.items()})
    for path in ("assets/dwm/default.toml","assets/dwm/sdk/iris/dark.dss","assets/dwm/sdk/base.dss","assets/dwm/sdk/shell.dss","system/libexec/netd","app/gui_shbuf_peer","system/share/network/defaults.toml","system/boot-services/netd.toml"):
        need(path in actual,"missing real stock/config resource");extra["/"+path]=actual[path]
    if a.mode=="local":extra["/system/boot-services/netd-ipv4.conf"]=actual["system/boot-services/netd-ipv4.conf"]
    identity={"schema":"dunit-wing-native-visual-image-v1","profile":rec["profile"],"authority_profile":"selected-private-dwm-child-v1",
        "network_profile":"isolated-static-e1000-wing-visual" if a.mode=="local" else "native-dhcp-public-https",
        "wpe_source_sha256":WPE_SHA,"trace_build":rec["trace_build"],"os_commit":rec["os_commit"],"wing_commit":rec["wing_commit"],"dwm_commit":rec["dwm_commit"],
        "roles":rolepins,"catalog_sha256":actual["system/boot-services/native-wing-dwm-cohort.conf"],"dwm_profile_sha256":actual["system/share/dwm/default.toml"],
        "limine_config_sha256":sha(root/"limine_dwm.conf"),"additional_pins":extra,"overlay_sha_manifest_sha256":sha(out/"overlay.sha256"),"final_role_build_receipt_sha256":sha(a.build_receipt),
        "status":"staged only, not ISO or guest acceptance"}
    write_fresh(out/"identity-staged.json",(json.dumps(identity,indent=2,sort_keys=True)+"\n").encode())
    total=sum((overlay/p).stat().st_size for p in actual)
    print(f"STAGED only: {len(actual)} exact files, {total} bytes. Official Minimal developer ISO still required; no guest/public runtime claim.")
    print("Approximate official packaging peak includes live archive, installer FAT32, ISO tree and final ISO. Recheck disk; transfer compressed roles/bundle and assemble on authorized local clean clone if cloud insufficient.")

if __name__=="__main__":
    try:main()
    except (ValueError,OSError,KeyError,subprocess.CalledProcessError) as error:
        print(f"FAIL CLOSED: {error}",file=sys.stderr);raise SystemExit(1)
