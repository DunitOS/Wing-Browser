#!/usr/bin/env python3
"""Record native ELF object evidence for coherent PAL codec/registry modules."""
import hashlib,json,re,struct,subprocess,sys
from pathlib import Path
if len(sys.argv)!=4: raise SystemExit('Usage: record-pal-proof.py RESUME_DIR BUILD_OUTPUT_DIR BUILD_LOG')
R,D,log=map(Path,sys.argv[1:]); R=R.resolve(); D=D.resolve()
pal=R/'webkit-native-work/wpewebkit-2.54.5/Source/WebCore/PAL/pal'
source_names=[pal/p for p in ['ThreadGlobalData.cpp','text/TextCodec.cpp','text/TextCodecICU.cpp','text/TextCodecUTF8.cpp','text/TextEncoding.cpp','text/TextEncodingRegistry.cpp','text/TextCodecLatin1.cpp','text/TextCodecUTF16.cpp','text/TextCodecReplacement.cpp','text/TextCodecSingleByte.cpp','text/TextCodecCJK.cpp','text/TextCodecUserDefined.cpp','text/EncodingTables.cpp','text/TextEncodingDetectorICU.cpp']]
h=lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
lines=log.read_text().splitlines(); expected={'PAL'+src.stem for src in source_names}; passed={line[5:] for line in lines if line.startswith('PASS ')}; failed={line[5:] for line in lines if line.startswith('FAIL ')}
assert passed.isdisjoint(failed); assert passed|failed <= expected
obj={}
for src in source_names:
 stem='PAL'+src.stem; o=D/'objects'/f'{stem}.o'; output=D/'objects'/f'{stem}.log'; metadata={'source':str(src.relative_to(R)),'source_sha256':h(src)}
 if stem in passed:
  b=o.read_bytes(); assert b[:6]==b'\x7fELF\x02\x01' and struct.unpack_from('<HH',b,16)==(1,62)
  obj[stem]={**metadata,'compile':'pass','sha256':h(o),'bytes':len(b),'elf':'ELF64 LSB ET_REL x86-64','diagnostic_bytes':output.stat().st_size,'warnings':[x.replace(str(R)+'/', '') for x in output.read_text().splitlines() if 'warning:' in x]}
 elif stem in failed:
  obj[stem]={**metadata,'compile':'failed','first_errors':[x.replace(str(R)+'/', '') for x in output.read_text().splitlines() if 'error:' in x][:5]}
 else: obj[stem]={**metadata,'compile':'pending'}
config=R/'webcore-real-platform-work/replay/coherent-profile/cmakeconfig.h'; xslt=R/'webkit-xslt-work/pb-stage1/system/include/libxslt/xsltconfig.h'
result={'scope':'real upstream WPE WebKit 2.54.5 PAL ThreadGlobalData, text codecs, encoding registry and detection; compile-only, no native browser or page claim','coherent_profile_sha256':h(config),'coherent_profile':'GLib WTF/GLib event loop, genuine GLib JSC private headers, native AT-SPI, native Soup and HarfBuzz, generated upstream IDL and JS builtins, native libxml2 and libxslt, Release C++23, actual PAL include roots and BUILDING_PAL=1','libxslt_header_sha256':h(xslt),'native_icu_ucnv_header_sha256':h(R/'webkit-native-work/staged/system/include/unicode/ucnv.h'),'native_objects_passed':len(passed),'native_objects_failed':len(failed),'objects':obj,'compile_complete':passed|failed==expected,'runtime_tested':False}
if passed == expected:
 defs=set(); undef=set()
 for p in (D/'objects').glob('*.o'):
  for line in subprocess.check_output(['nm','-g',str(p)],text=True).splitlines():
   parts=line.split()
   if len(parts)==2 and parts[0]=='U': undef.add(parts[1])
   elif len(parts)==3: defs.add(parts[2])
 is_pal=lambda n: re.search(r'(_ZN3PAL|_ZNK3PAL|_ZTVN3PAL|_ZTSN3PAL|_ZTIN3PAL)',n)
 refs=set()
 for p in (R/'webcore-html-coherent-work/replay/objects').glob('*.o'):
  for line in subprocess.check_output(['nm','-u',str(p)],text=True).splitlines():
   parts=line.split()
   if len(parts)==2 and parts[0]=='U' and is_pal(parts[1]): refs.add(parts[1])
 demangle=lambda names: [subprocess.check_output(['c++filt',n],text=True).strip() for n in sorted(names)]
 result['symbol_inventory_not_link']={'remaining_direct_pal_undefined':demangle(n for n in undef-defs if is_pal(n)),'direct_pal_refs_in_html_units':demangle(refs),'provided_by_object_union':demangle(refs&defs),'absent_from_object_union':demangle(refs-defs)}
print(json.dumps(result,indent=2,sort_keys=True))
