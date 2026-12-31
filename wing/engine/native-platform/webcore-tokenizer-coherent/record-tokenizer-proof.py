#!/usr/bin/env python3
"""Record native ELF object evidence for the coherent WebCore tokenizer compile batch."""
import hashlib,json,struct,sys
from pathlib import Path
if len(sys.argv)!=4: raise SystemExit('Usage: record-tokenizer-proof.py RESUME_DIR BUILD_OUTPUT_DIR BUILD_LOG')
R,D,log=map(Path,sys.argv[1:]); R=R.resolve(); D=D.resolve()
wc=R/'webkit-native-work/wpewebkit-2.54.5/Source/WebCore'; dom=R/'webcore-dom-integration-work/generated'
source_names=[wc/'html/parser/HTMLTokenizer.cpp',wc/'html/parser/HTMLParserOptions.cpp',wc/'html/parser/HTMLEntityParser.cpp',wc/'html/parser/HTMLEntitySearch.cpp',dom/'HTMLEntityTable.cpp',wc/'platform/text/SegmentedString.cpp']
h=lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
lines=log.read_text().splitlines(); expected={src.stem for src in source_names}; passed={line[5:] for line in lines if line.startswith('PASS ')}; failed={line[5:] for line in lines if line.startswith('FAIL ')}
assert passed.isdisjoint(failed); assert passed|failed <= expected
obj={}
for src in source_names:
 stem=src.stem; o=D/'objects'/f'{stem}.o'; output=D/'objects'/f'{stem}.log'; metadata={'source':str(src.relative_to(R)),'source_sha256':h(src)}
 if stem in passed:
  b=o.read_bytes(); assert b[:6]==b'\x7fELF\x02\x01' and struct.unpack_from('<HH',b,16)==(1,62)
  obj[stem]={**metadata,'compile':'pass','sha256':h(o),'bytes':len(b),'elf':'ELF64 LSB ET_REL x86-64','diagnostic_bytes':output.stat().st_size,'warnings':[x.replace(str(R)+'/', '') for x in output.read_text().splitlines() if 'warning:' in x]}
 elif stem in failed:
  obj[stem]={**metadata,'compile':'failed','first_errors':[x for x in output.read_text().splitlines() if 'error:' in x][:5]}
 else: obj[stem]={**metadata,'compile':'pending'}
config=R/'webcore-real-platform-work/replay/coherent-profile/cmakeconfig.h'; xslt=R/'webkit-xslt-work/pb-stage1/system/include/libxslt/xsltconfig.h'
result={'scope':'real upstream WPE WebKit 2.54.5 HTML tokenizer/options/entity table and SegmentedString compilation only; no linked DOM or rendered page claim','coherent_profile_sha256':h(config),'coherent_profile':'GLib WTF/GLib event loop, genuine GLib JSC private headers, native AT-SPI, native Soup and HarfBuzz, generated upstream IDL and JS builtins, native libxml2 and libxslt, Release C++23','libxslt_header_sha256':h(xslt),'native_objects_passed':len(passed),'native_objects_failed':len(failed),'objects':obj,'compile_complete':passed|failed==expected,'runtime_tested':False}
print(json.dumps(result,indent=2,sort_keys=True))
