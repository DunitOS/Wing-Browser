#!/usr/bin/env python3
"""Read only local ELF64 ET_REL to trace compiled object dependencies.

Approximate section graph, not ld and not a runtime test. It follows actual
allocatable-section relocations rooted in witness main and constructor roots;
all available same-name definitions are retained conservatively. It does not
simulate archive extraction, symbol interposition, COMDAT selection, unwind
tables, or dynamic linkage.
"""
from pathlib import Path
import collections,json,struct,sys,subprocess
R,D=map(lambda p:Path(p).resolve(),sys.argv[1:3])
with_support='--with-support' in sys.argv[3:]
P=R/'webcore-idl-bindings-work'
files={
'Document':P/'probe-glib-xslt/Document.o',
'Node':P/'probe-glib/Node.o',
'ContainerNode':P/'probe-glib/ContainerNode.o',
'Element':P/'probe-glib/Element.o',
'HTMLDocument':P/'probe-glib/HTMLDocument.o',
'witness':D/'dom-witness.o',
}
if with_support:
    for dirname in ('support','support-public'):
        for path in sorted((D/dirname).glob('*.o')):files[dirname+'/'+path.stem]=path
def cstr(d,n):return d[n:d.index(b'\0',n)].decode('utf-8','replace')
class Elf:
    def __init__(self,path):
        self.data=path.read_bytes()
        assert self.data[:6]==b'\x7fELF\x02\x01'
        eh=struct.unpack_from('<16sHHIQQQIHHHHHH',self.data)
        assert eh[1]==1 and eh[2]==62 and eh[11]==64
        shoff,shnum,shnames=eh[6],eh[12],eh[13]
        self.sections=[struct.unpack_from('<IIQQQQIIQQ',self.data,shoff+i*64) for i in range(shnum)]
        names=self.section_bytes(shnames)
        self.names=[cstr(names,s[0]) for s in self.sections]
        self.symtabs={}
        self.relocations=collections.defaultdict(list)
        for i,s in enumerate(self.sections):
            if s[1]==2: # SHT_SYMTAB
                tbl=self.section_bytes(s[6])
                assert s[9]==24
                records=[]
                for off in range(s[4],s[4]+s[5],s[9]):
                    name,info,other,shndx,value,size=struct.unpack_from('<IBBHQQ',self.data,off)
                    records.append((cstr(tbl,name), info>>4, info&15, shndx))
                self.symtabs[i]=records
        for i,s in enumerate(self.sections):
            if s[1] not in (4,9):continue # SHT_RELA or SHT_REL
            assert s[6] in self.symtabs
            for off in range(s[4],s[4]+s[5],s[9]):
                addr,info=struct.unpack_from('<QQ',self.data,off)
                self.relocations[s[7]].append(self.symtabs[s[6]][info>>32])
    def section_bytes(self,i):
        s=self.sections[i];return self.data[s[4]:s[4]+s[5]]
    def allocatable(self,i):return 0<i<len(self.sections) and bool(self.sections[i][2]&2)
objs={k:Elf(p) for k,p in files.items()}
defs=collections.defaultdict(set)
roots=set()
weak=collections.defaultdict(set)
for name,obj in objs.items():
    for symbols in obj.symtabs.values():
        for sym,bind,typ,idx in symbols:
            if bind in (1,2,10) and sym and obj.allocatable(idx):
                defs[sym].add((name,idx))
            if name=='witness' and sym=='main':
                assert obj.allocatable(idx);roots.add((name,idx))
    for idx,sec in enumerate(obj.sections):
        if obj.allocatable(idx) and (sec[1] in (14,15,16) or sec[2]&0x200000):
            roots.add((name,idx))
assert roots
queue=collections.deque(sorted(roots))
visited=set();missing=collections.defaultdict(set)
while queue:
    name,idx=queue.popleft()
    if (name,idx) in visited:continue
    visited.add((name,idx));obj=objs[name]
    for sym,bind,typ,sec in obj.relocations[idx]:
        targets=set()
        if obj.allocatable(sec):
            targets.add((name,sec))
        elif sec==0 and sym:
            targets.update(defs.get(sym,()))
            if not targets:
                if bind==2:weak[sym].add((name,obj.names[idx]))
                elif bind!=0:missing[sym].add((name,obj.names[idx]))
        for target in targets:
            if target not in visited:queue.append(target)
mangled=sorted(missing)
demangled=subprocess.check_output(['c++filt'],input='\n'.join(mangled)+'\n',text=True).splitlines()
assert len(mangled)==len(demangled)
rows=[{'symbol':s,'demangled':d,'referencing_sections':sorted([list(x) for x in missing[s]])} for s,d in zip(mangled,demangled)]
out={'scope':__doc__.strip(),'objects':sorted(files),'root_sections':sorted([[n,objs[n].names[i]] for n,i in roots]),'visited_sections':len(visited),'external_strong_references':len(missing),'external_weak_references':len(weak),'unresolved':rows}
prefix='support-' if with_support else ''
(D/(prefix+'section-dependencies.json')).write_text(json.dumps(out,indent=2,sort_keys=True)+'\n')
print(json.dumps({k:v for k,v in out.items() if k!='unresolved'},indent=2))
