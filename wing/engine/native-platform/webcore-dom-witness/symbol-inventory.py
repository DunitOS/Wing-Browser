#!/usr/bin/env python3
"""Static ET_REL symbol inventory only. This is not a linker dry run."""
from pathlib import Path
import collections,json,re,subprocess,sys
R,D=map(lambda p:Path(p).resolve(),sys.argv[1:3])
with_support='--with-support' in sys.argv[3:]
P=R/'webcore-idl-bindings-work'
files={
'Document':P/'probe-glib-xslt/Document.o',
'Node':P/'probe-glib/Node.o',
'ContainerNode':P/'probe-glib/ContainerNode.o',
'Element':P/'probe-glib/Element.o',
'HTMLDocument':P/'probe-glib/HTMLDocument.o',
}
if (D/'dom-witness.o').is_file():files['witness']=D/'dom-witness.o'
if with_support:
    for dirname in ('support','support-public'):
        for path in sorted((D/dirname).glob('*.o')):files[dirname+'/'+path.stem]=path
output_prefix='support-' if with_support else ''
definitions=set()
refs=collections.defaultdict(set)
weak_refs=collections.defaultdict(set)
for name,path in files.items():
    header=subprocess.check_output(['readelf','-h',str(path)],text=True)
    assert 'REL (Relocatable file)' in header and 'Advanced Micro Devices X86-64' in header
    for line in subprocess.check_output(['nm','-P','-g',str(path)],text=True).splitlines():
        bits=line.split()
        if len(bits)<2:continue
        symbol,kind=bits[:2]
        if kind=='U': refs[symbol].add(name)
        elif kind in ('w','v'):weak_refs[symbol].add(name)
        else: definitions.add(symbol)
missing=sorted(set(refs)-definitions)
names=subprocess.check_output(['c++filt'],input='\n'.join(missing)+'\n',text=True).splitlines()
assert len(names)==len(missing)
namespaces=collections.Counter()
classes=collections.Counter()
rows=[]
for symbol,demangled in zip(missing,names):
    short=re.sub(r'^(?:non-virtual thunk to |virtual thunk to |typeinfo(?: name)? for |vtable for |guard variable for )','',demangled)
    # Label by first demangled namespace occurrence, not by namespaces
    # appearing only inside nested template arguments.
    owner=re.search(r'\b(WebCore|JSC|WTF|PAL|std)::',short)
    if owner:
        group=owner[1]
        if group=='std':group='C++ runtime'
    else: group='other'
    if group=='WebCore':
        match=re.search(r'WebCore::([\w]+)',short)
        if match:classes[match[1]]+=1
    namespaces[group]+=1
    rows.append({'symbol':symbol,'demangled':demangled,'refs':sorted(refs[symbol]),'group':group})
out={'scope':'External strong undefined symbols of complete individual native DOM ET_REL translation units, excluding definitions among those objects only. All sections counted; no link, no garbage collection, no remaining-runtime claim.',
'objects':sorted(files),'defined_symbols':len(definitions),'distinct_strong_undefined_before_internal_resolution':len(refs),'internally_resolved':len(set(refs)&definitions),
'remaining_external_strong_undefined_upper_bound':len(missing),'weak_undefined_distinct':len(weak_refs),'namespace_counts':dict(namespaces),
'webcore_class_counts':dict(classes),'witness_direct_external':[row for row in rows if 'witness' in row['refs']]}
(D/(output_prefix+'symbol-proof.json')).write_text(json.dumps(out,indent=2,sort_keys=True)+'\n')
(D/(output_prefix+'external-symbols.tsv')).write_text('symbol\tdemangled\tgroup\tobjects\n'+''.join('{}\t{}\t{}\t{}\n'.format(row['symbol'],row['demangled'],row['group'],','.join(row['refs'])) for row in rows))
print(json.dumps({k:v for k,v in out.items() if k not in ('webcore_class_counts','witness_direct_external')},indent=2,sort_keys=True))
print('Top WebCore groups',classes.most_common(20))
