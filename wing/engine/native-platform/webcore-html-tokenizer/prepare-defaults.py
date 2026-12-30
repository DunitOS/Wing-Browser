"""Use the exact original parser defaults without linking the DOM TU in this narrow witness."""
import pathlib,sys
p=pathlib.Path(sys.argv[1])
source=pathlib.Path(sys.argv[2]).read_text()
settings=pathlib.Path(sys.argv[3]).read_text()
assert 'maximumDOMTreeDepth(Settings::defaultMaximumHTMLParserDOMTreeDepth)' in source
assert 'defaultMaximumHTMLParserDOMTreeDepth = 512;' in settings
s=p.read_text()
assert 'explicit HTMLParserOptions();' in s
s=s.replace('explicit HTMLParserOptions();','explicit HTMLParserOptions() = default;')
for name in ['scriptingFlag','usePreHTML5ParserQuirks','enhancedSelect','enhancedSelectQuirk']:
    assert name+'(false)' in source and 'bool '+name+';' in s
    s=s.replace('bool '+name+';','bool '+name+' { false };')
assert 'unsigned maximumDOMTreeDepth;' in s
s=s.replace('unsigned maximumDOMTreeDepth;','unsigned maximumDOMTreeDepth { 512 };')
p.write_text(s)
