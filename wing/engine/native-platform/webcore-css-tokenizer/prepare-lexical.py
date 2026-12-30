#!/usr/bin/env python3
"""Isolate upstream lexical units without stubbing or implementing semantic methods."""
from pathlib import Path
import sys
wc=Path(sys.argv[1]); dest=Path(sys.argv[2]); dest.mkdir(parents=True,exist_ok=True)
parser=wc/'css/parser'
names=['CSSParserToken.cpp','CSSParserToken.h','CSSTokenizer.cpp','CSSTokenizer.h','CSSTokenizerInputStream.cpp','CSSTokenizerInputStream.h']
for name in names:(dest/name).write_bytes((parser/name).read_bytes())
h=dest/'CSSParserToken.h';s=h.read_text()
assert '#include <WebCore/CSSPrimitiveValue.h>' in s
assert 'enum CSSValueID : uint16_t' in (wc/'css/scripts/process-css-values.py').read_text()
assert 'enum CSSPropertyID : uint16_t' in (wc/'css/scripts/process-css-properties.py').read_text()
s=s.replace('#include <WebCore/CSSPrimitiveValue.h>','#include <WebCore/CSSUnits.h>\n#include <wtf/Vector.h>\n#include <wtf/FastMalloc.h>')
s=s.replace('namespace WebCore {','namespace WebCore {\n\nenum CSSValueID : uint16_t;\nenum CSSPropertyID : uint16_t;',1);h.write_text(s)
p=dest/'CSSParserToken.cpp';s=p.read_text()
a=s.index('CSSPropertyID CSSParserToken::parseAsCSSPropertyID() const');b=s.index('bool CSSParserToken::hasStringBacking() const',a)
first=s[a:b];s=s[:a]+s[b:]
a=s.index('bool CSSParserToken::tryUseStringLiteralBacking()');b=s.index('bool CSSParserToken::operator==',a)
second=s[a:b];s=s[:a]+s[b:]
p.write_text(s.replace('#include "CSSPropertyParser.h"\n',''))
# Preserve all semantic methods verbatim in an isolated source file.
# Not compiled by the lexical witness; it requires genuine generated CSS tables.
license=(parser/'CSSParserToken.cpp').read_text().split('#include "config.h"')[0]
(dest/'CSSParserTokenSemantic.cpp').write_text(license+'#include "config.h"\n#include "CSSParserToken.h"\n#include "CSSPropertyParser.h"\n\nnamespace WebCore {\n'+first+second+'\n} // namespace WebCore\n')
original=(parser/'CSSParserIdioms.h').read_text()
a=original.index('// Space characters as defined');b=original.index('inline bool isValidCustomIdentifier',a)
prefix=original.split('#pragma once')[0]
(dest/'CSSParserCharacterPredicates.h').write_text(prefix+'#pragma once\n#include <wtf/ASCIICType.h>\nnamespace WebCore {\n'+original[a:b]+'\n} // namespace WebCore\n')
for name in ['CSSTokenizer.cpp','CSSTokenizerInputStream.cpp']:
 f=dest/name;s=f.read_text();assert '#include "CSSParserIdioms.h"' in s
 f.write_text(s.replace('#include "CSSParserIdioms.h"','#include "CSSParserCharacterPredicates.h"'))
