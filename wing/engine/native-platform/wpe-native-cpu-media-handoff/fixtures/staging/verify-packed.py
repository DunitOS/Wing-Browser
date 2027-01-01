#!/usr/bin/env python3
"""Read exact packed developer ISO bytes, streaming large initrd; never build/boot."""
from __future__ import annotations
import argparse,hashlib,importlib.util,json,os,re,shlex,stat,struct,subprocess,sys
from pathlib import Path,PurePosixPath
ROOT=Path(__file__).resolve().parents[1]; BASE=ROOT.parent; OS=BASE/'work/dunit-os'
spec=importlib.util.spec_from_file_location('stage_media',ROOT/'tools/stage-media.py'); stage=importlib.util.module_from_spec(spec);spec.loader.exec_module(stage)
need=stage.need;sha=stage.sha
KERNEL_SHA='ab8412f13c4a4686e013bfba4cc221e7b8cbf4d0f2940e83915a220bdadbce4c'
CONF_SHA='5e80accba84e0c0127629be0e0d18fff2a6c2b50d17053298dd1ca54a4038b55'
BASE_APPS={'calc':'4e9077c6bb26db9cb46012cdb3e4f809b05a7fabec5c0741b2ce7e808bd716c5','dsh':'52dd606d431af3f5b849b20cbf0b281544fef66395b9e90dc60e6f067d8f02df','dufetch':'494c6888f26e00dff947523ee7cf09d0152dc801fb2e0a251562d39b0cb68123','fsck_dunit':'f72cef2a3896a594a32ca6b347e69ba40bf75147c3d08c96a408d68bc673283e'}
LIMINE_COMMIT='aad3edd370955449717a334f0289dee10e2c5f01'
LIMINE_PINS={'limine':'fd79354076e45ae931e446ea22beaf52b095b32458f47d4006241f54cfb1acfc','limine-bios.sys':'b94bd7ae8a7faf58c7c9ba727b7becfe2f5161b2c5b60096e98853aa263f5150','limine-bios-cd.bin':'6eee0485702a0dc8a2df6f5e00bc6494a2a4a9d97f1dff2bdeed96e6e9f937d2','limine-uefi-cd.bin':'0ea0aa408c464014a306840acc843dc564e54f602b2077852ceb34178488bd03','BOOTX64.EFI':'51ca2b20ed14bbc678a396cdfb0c1d941acbc155cabebc9bfafabe4cdae1be73'}
CONFIG='/boot/limine/limine.conf'; KERNEL='/boot/kernel.elf'; ARCHIVE='/boot/root-archive.bin'; ESP='/boot/installer-esp.img'; BIOS='/boot/installer-bios.bin'
LIMITS={CONFIG:16*1024,KERNEL:32*1024**2,ARCHIVE:2*1024**3,ESP:2*1024**3,BIOS:1024**2}
LBA=re.compile(r'^File data lba:\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*,\s*(.+)$')
ROLE_PATHS={'ui':'/system/libexec/wing-native-ui','web':'/system/libexec/wing-native-web','network':'/system/libexec/wing-native-network','init':'/app/init','audio':'/system/libexec/wing-native-pcm-service','dwm':'/system/libexec/wing-native-dwm','netd':'/system/libexec/netd'}

def base_inputs():
    stage.check_os();stage.verify(OS/'build/kernel.elf',KERNEL_SHA);stage.verify(OS/'limine_dwm.conf',CONF_SHA)
    files=stage.file_tree(OS/'build/userspace');need({n:x['sha256'] for n,x in files.items()}==BASE_APPS,'exact restored measured Minimal base differs')
    need(subprocess.check_output(['git','-C',str(OS/'limine'),'rev-parse','HEAD'],text=True).strip()==LIMINE_COMMIT,'Limine source pin differs')
    for n,h in LIMINE_PINS.items():stage.verify(OS/'limine'/n,h)
    return {'kernel_sha256':KERNEL_SHA,'config_sha256':CONF_SHA,'base_apps':files,'limine_commit':LIMINE_COMMIT,'limine_sha256':LIMINE_PINS}

def file_identity(s):return (s.st_dev,s.st_ino,s.st_mode,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
def extents(report,size):
    # Same actual xorriso single-extent checks as existing Dunit typed ISO
    # verifier, widened archive bound only for this known >400MiB media image.
    found={};confs=[]
    for line in report.splitlines():
        if not line.startswith('File data lba:'):continue
        m=LBA.fullmatch(line);need(m is not None,'malformed xorriso extent record')
        part,start,blocks,count=map(int,m.groups()[:4]);names=shlex.split(m[5]);need(len(names)==1,'ambiguous xorriso path');name=names[0]
        if PurePosixPath(name).name.casefold().split(';',1)[0] in ('limine.conf','limine.cfg'):confs.append(name)
        if name not in LIMITS:continue
        need(name not in found and part==0 and 0<count<=LIMITS[name] and blocks==(count+2047)//2048 and start>0 and (start+blocks)*2048<=size,'invalid/multi-extent selected ISO path: '+name)
        found[name]=(start*2048,count)
    need(confs==[CONFIG] and found.keys()==LIMITS.keys(),'need exact one canonical config and five boot payloads')
    ordered=sorted(found.values());need(all(a+n<=b for (a,n),(b,_) in zip(ordered,ordered[1:])),'overlapping selected ISO extents')
    return found

class Region:
    def __init__(self,f,offset,count):self.f=f;f.seek(offset);self.remaining=count;self.count=count;self.h=hashlib.sha256()
    def read(self,n):
        need(0<=n<=self.remaining,'truncated/overflow packed archive')
        b=self.f.read(n);need(len(b)==n,'short packed ISO extent read');self.remaining-=n;self.h.update(b);return b
    def skip_hash(self,n):
        need(0<=n<=self.remaining,'oversized packed file');h=hashlib.sha256();left=n
        while left:
            b=self.read(min(left,1024*1024));h.update(b);left-=len(b)
        return h.hexdigest()
    def stamp(self):need(self.remaining==0,'unread selected ISO extent');return {'bytes':self.count,'sha256':self.h.hexdigest()}

def archive_entries(region):
    need(region.read(8)==b'DUNITRD1','not a Dunit root archive');count,=struct.unpack('<I',region.read(4));need(0<count<=10000,'invalid archive entry count');out={}
    for _ in range(count):
        a,b=struct.unpack('<II',region.read(8));need(0<a<=4096 and a<=region.remaining,'invalid archive path size')
        name=region.read(a).decode('utf-8');need(name.startswith('/') and stage.safe_rel(name[1:]) and name not in out,'unsafe/duplicate archive entry')
        out[name]={'bytes':b,'sha256':region.skip_hash(b)}
    need(region.remaining==0,'trailing packed archive bytes');return out,region.stamp()

def verify_packed(iso,stage_dir):
    r=stage.verify_stage(stage_dir);base=base_inputs();iso=iso.absolute();before=iso.lstat();need(stat.S_ISREG(before.st_mode) and not iso.is_symlink(),'need regular actual ISO')
    need(iso==OS/'build/microkernel.iso','not the coordinated actual developer output path')
    report=subprocess.run(['xorriso','-indev',str(iso),'-find','/','-type','f','-exec','report_lba','--'],check=True,capture_output=True,text=True).stdout
    loc=extents(report,before.st_size);payloads={}
    with iso.open('rb') as f:
        need(file_identity(os.fstat(f.fileno()))==file_identity(before),'ISO changed before opening');iso_sha=hashlib.file_digest(f,'sha256').hexdigest()
        for name,(offset,n) in loc.items():
            region=Region(f,offset,n)
            if name==ARCHIVE:entries,payloads[name]=archive_entries(region)
            else:region.skip_hash(n);payloads[name]=region.stamp()
    need(file_identity(iso.lstat())==file_identity(before),'ISO changed while verifying')
    expected={CONFIG:stage.info(OS/'limine_dwm.conf'),KERNEL:stage.info(OS/'build/kernel.elf'),ARCHIVE:stage.info(OS/'build/initrd.img'),ESP:stage.info(OS/'build/installer-esp.img'),BIOS:stage.info(OS/'build/installer-bios.bin')}
    need(payloads==expected,'actual packed ISO payload bytes differ from generated exact files')
    need(all(entries.get('/'+n)==v for n,v in r['files'].items()),'actual packed root archive omitted or altered staged files')
    need(all(entries.get('/app/'+n)==v for n,v in base['base_apps'].items()),'actual packed measured Minimal base apps changed')
    # Profile's canonical JSON is emitted by the unchanged packer.
    data=(json.dumps(json.loads((OS/'images/minimal/profile.json').read_text()),sort_keys=True)+'\n').encode()
    need(entries.get('/system/share/dunit-image.json')=={'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()},'not exact Minimal profile metadata')
    need('/system/services/gui-server.toml' not in entries and '/system/boot-services/native-wing-cohort.conf' not in entries,'conflicting old stock/direct launch path in packed root')
    want_roles={v for v in ROLE_PATHS.values() if v.startswith('/system/libexec/wing-native-')}
    need({n for n in entries if n.startswith('/system/libexec/wing-native-')}==want_roles,'unexpected native role in packed root')
    packed_roles={k:{'path':v,**entries[v]} for k,v in ROLE_PATHS.items()}
    return {'schema':'wing-local-media-packed-v1','actual_packed_identity_verified':True,'scope':'explicit local CPU media developer image; no guest/runtime claim','os_commit':stage.BASE_COMMIT,'launcher_index':r['owner_inputs']['launcher_index'],'iso':{'path':str(iso),'bytes':before.st_size,'sha256':iso_sha},'actual_selected_boot_payloads':payloads,'packed_roles':packed_roles,'packed_files':len(entries),'stage_receipt':str((stage_dir/'receipt.json').absolute()),'stage_receipt_sha256':sha(stage_dir/'receipt.json'),'packed_verifier_sha256':sha(Path(__file__)),'staging_tool_sha256':sha(ROOT/'tools/stage-media.py'),'final_role_receipt_sha256':r['linked']['final_receipt_sha256'],'overlay_sha256_manifest':r['overlay_sha256_manifest'],'base':base}

def main():
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='action',required=True);sub.add_parser('check-base');q=sub.add_parser('verify');q.add_argument('--iso',type=Path,required=True);q.add_argument('--stage',type=Path,required=True);q.add_argument('--out',type=Path,required=True);a=p.parse_args()
    if a.action=='check-base':print(json.dumps(base_inputs(),indent=2));return
    need(not a.out.exists(),'need unused packed receipt path');r=verify_packed(a.iso,a.stage);stage.save(a.out,r);print(json.dumps(r,indent=2))
if __name__=='__main__':main()
