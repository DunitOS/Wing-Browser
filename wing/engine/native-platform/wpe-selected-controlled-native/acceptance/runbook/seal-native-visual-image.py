#!/usr/bin/env python3
"""Verify actual final developer ISO and installer duplicate vs frozen overlay/source. No guest launch."""
from __future__ import annotations
import argparse,hashlib,json,os,re,shutil,struct,subprocess,sys,tempfile
from pathlib import Path,PurePosixPath
HEX=re.compile(r"[0-9a-f]{64}\Z")
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(path):
    with path.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def pin(path,digest):
    need(path.is_file() and not path.is_symlink() and isinstance(digest,str) and HEX.fullmatch(digest),"invalid exact file pin")
    need(sha(path)==digest,f"wrong exact SHA256: {path}")
def safe_relative(v):
    need(isinstance(v,str) and not v.startswith("/") and "\x00" not in v and str(PurePosixPath(v))==v and all(c not in ("",".","..") for c in PurePosixPath(v).parts),"invalid archive path")
    return v
def manifest(path):
    result={}
    for line in path.read_text().splitlines():
        h,sep,k=line.partition("  ");need(bool(sep and HEX.fullmatch(h)),"invalid overlay manifest")
        k=safe_relative(k);need(k not in result,"duplicate overlay path");result[k]=h
    return result
def archive(path):
    result={};length=path.stat().st_size
    with path.open("rb") as f:
        header=f.read(12);need(len(header)==12 and header[:8]==b"DUNITRD1","bad root archive signature")
        count=struct.unpack_from("<I",header,8)[0];need(0<count<=100000,"bad root archive count")
        for _ in range(count):
            raw=f.read(8);need(len(raw)==8,"truncated root archive header")
            namesize,n=struct.unpack("<II",raw);need(0<namesize<=4096 and f.tell()+namesize+n<=length,"truncated root archive")
            raw=f.read(namesize).decode("utf-8");need(raw.startswith("/"),"non-absolute VFS path")
            name=safe_relative(raw[1:]);need(name not in result,"duplicate VFS entry")
            h=hashlib.sha256();left=n
            while left:
                chunk=f.read(min(1024*1024,left));need(bool(chunk),"truncated archive bytes")
                h.update(chunk);left-=len(chunk)
            result[name]={"sha256":h.hexdigest(),"bytes":n}
        need(f.tell()==length,"trailing archive bytes")
    return result
def extract_iso(iso,source,dest):
    subprocess.run(["xorriso","-osirrox","on","-indev",str(iso),"-extract",source,str(dest)],
        check=True,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
def extract_fat(esp,source,dest):
    subprocess.run(["mcopy","-i",str(esp),source,str(dest)],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--os-root",type=Path,required=True,help="clean exact official source used by build/harness")
    ap.add_argument("--staged",type=Path,required=True,help="original actual staged identity JSON")
    ap.add_argument("--overlay-manifest",type=Path,required=True)
    ap.add_argument("--iso",type=Path,required=True)
    ap.add_argument("--expected-iso-sha256",required=True,help="exact actual produced uncompressed ISO SHA from durable transfer receipt")
    ap.add_argument("--expected-kernel-sha256",required=True,help="exact actual built kernel SHA from producer receipt")
    ap.add_argument("--out",type=Path,required=True,help="fresh sealed identity JSON")
    a=ap.parse_args();root=a.os_root.resolve();iso=a.iso.resolve();out=a.out.resolve()
    need(not out.exists() and out.parent.is_dir(),"fresh output identity path required")
    rec=json.loads(a.staged.read_text())
    need(rec.get("status")=="staged only, not ISO or guest acceptance" and rec.get("authority_profile")=="selected-private-dwm-child-v1","need exact stage receipt")
    head=subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()
    need(head==rec.get("os_commit"),"source checkout HEAD differs from actual stage receipt")
    for p in ("tools/boot_image_validation.py","limine_dwm.conf","images/minimal/profile.json"):
        v=subprocess.check_output(["git","-C",str(root),"show","HEAD:"+p])
        need(hashlib.sha256(v).hexdigest()==sha(root/p),"changed actual boot/profile validator source")
    pin(a.overlay_manifest,rec["overlay_sha_manifest_sha256"]);ov=manifest(a.overlay_manifest)
    pin(iso,a.expected_iso_sha256)
    need(shutil.disk_usage(out.parent).free>iso.stat().st_size*2+128*1024*1024,"insufficient temporary space for independent exact live+installer verification")
    with tempfile.TemporaryDirectory(prefix="native-image-verify-",dir=out.parent) as tmp:
        tmp=Path(tmp);live=tmp/"archive.bin";ker=tmp/"kernel.elf";cfg=tmp/"limine.conf";esp=tmp/"installer-esp.img"
        for source,dest in (("/boot/root-archive.bin",live),("/boot/kernel.elf",ker),("/boot/limine/limine.conf",cfg),("/boot/installer-esp.img",esp)):
            extract_iso(iso,source,dest)
        pin(ker,a.expected_kernel_sha256);pin(cfg,rec["limine_config_sha256"])
        need(cfg.read_bytes()==(root/"limine_dwm.conf").read_bytes(),"not exact canonical DWM boot mode")
        records=archive(live)
        need(all(records.get(p,{}).get("sha256")==h for p,h in ov.items()),"actual embedded overlay bytes changed")
        minimal=json.loads((root/"images/minimal/profile.json").read_text())
        extra=set(records)-set(ov)
        base={"app/"+p for p in minimal["apps"]+minimal.get("c_apps",[])}|{"assets/exec-path","system/share/dunit-image.json"}
        need(extra==base,"unexpected non-overlay image files (not the reduced developer Minimal composition)")
        for p in ("system/services/gui-server.toml","system/boot-services/native-wing-cohort.conf","system/libexec/wing-bootstrap-wrong-sender"):
            need(p not in records,"unrelated stock/old/test cohort activation")
        need(not any(p.startswith("system/boot-services/wing-trust/no-dynamic-modules/") for p in records),"dynamic module path unexpectedly present")
        if rec["network_profile"]=="native-dhcp-public-https":
            need("system/boot-services/netd-ipv4.conf" not in records,"public image contains isolated static address")
        else:
            need(rec["network_profile"]=="isolated-static-e1000-wing-visual" and "system/boot-services/netd-ipv4.conf" in records,"wrong local static network profile")
        # Actual installer FAT payload must match actual live bytes; never
        # borrow an unrelated minimal installer or silently drop its modules.
        for source,expected in (("::/boot/initrd.img",live),("::/boot/kernel.elf",ker)):
            dest=tmp/"fat-check.bin";extract_fat(esp,source,dest)
            need(sha(dest)==sha(expected) and dest.stat().st_size==expected.stat().st_size,"live/installer payload mismatch")
            dest.unlink()
        sys.path.insert(0,str(root/"tools"))
        from boot_image_validation import verify_efi_media
        loaders=verify_efi_media(iso,tmp,("x86_64",))
        loader=tmp/"installed-BOOTX64.EFI";extract_fat(esp,"::/EFI/BOOT/BOOTX64.EFI",loader)
        need(loader.read_bytes()==loaders["x86_64"],"actual EFI boot and installer loader mismatch")
        rec.update(iso_sha256=a.expected_iso_sha256,kernel_sha256=a.expected_kernel_sha256,
            root_archive_sha256=sha(live),root_archive_bytes=live.stat().st_size,root_archive_entries=len(records),
            exact_embedded_overlay_count=len(ov),installer_esp_sha256=sha(esp),
            installer_archive_kernel_efi_match=True,status="sealed actual developer image verified; guest not run")
    with out.open("x") as f:json.dump(rec,f,indent=2,sort_keys=True);f.write("\n")
    print(f"SEALED actual ISO identity: {rec['exact_embedded_overlay_count']} overlay files byte-exact, {rec['root_archive_entries']} archive entries, installer/EFI/kernel match. No browser runtime claim.")

if __name__=="__main__":
    try:main()
    except (ValueError,OSError,KeyError,subprocess.CalledProcessError) as error:
        print(f"FAIL CLOSED: {error}",file=sys.stderr);raise SystemExit(1)
