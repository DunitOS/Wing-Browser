#!/usr/bin/env python3
"""Separate the exact lookup prefix from the generated property source.
Keep the complete original input and unmodified semantic definitions.
Only the prefix is compiled by the standalone native witness."""
import pathlib,sys
src=pathlib.Path(sys.argv[1]).read_text()
dst=pathlib.Path(sys.argv[2])
dst.mkdir(parents=True,exist_ok=True)
boundary='bool isInternal(CSSPropertyID id)\n'
assert src.count(boundary)==1
prefix,semantic=src.split(boundary,1)
removed=['BoxSides.h','CSSParserContext.h','CSSProperty.h','CSSValueKeywords.h','DeprecatedGlobalSettings.h','Settings.h']
for h in removed:
 line=f'#include "{h}"\n'
 assert prefix.count(line)==1
 prefix=prefix.replace(line,'')
# Dependencies previously obtained transitively via the full generated TU.
prefix=prefix.replace('#include <wtf/ASCIICType.h>\n','#include <wtf/ASCIICType.h>\n#include <wtf/NeverDestroyed.h>\n#include <wtf/text/WTFString.h>\n')
prefix += '} // namespace WebCore\n\nWTF_ALLOW_UNSAFE_BUFFER_USAGE_END\nIGNORE_WARNINGS_END\n'
(dst/'CSSPropertyNamesLookup.cpp').write_text(prefix)
# Retained exactly, beginning from the first excluded semantic definition.
(dst/'CSSPropertyNamesSemanticTail.txt').write_text(boundary+semantic)
assert src.endswith((dst/'CSSPropertyNamesSemanticTail.txt').read_text())
