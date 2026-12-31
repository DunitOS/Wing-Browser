from pathlib import Path
# Dunit target triplet and generic ELF make rules; no GNU/Linux OS spoof.
p=Path('icu/source/config.sub');s=p.read_text();needle='| fiwix* \\'
assert needle in s;s=s.replace(needle,'| fiwix* \\\n\t| dunit* \\',1);p.write_text(s)
for n in ('configure','acinclude.m4'):
    p=Path('icu/source')/n;s=p.read_text();needle='*-*-linux*|*-*-gnu|*-*-k*bsd*-gnu|*-*-kopensolaris*-gnu) icu_cv_host_frag=mh-linux ;;'
    assert needle in s;s=s.replace(needle,'*-*-dunit) icu_cv_host_frag=mh-dunit ;;\n'+needle,1);p.write_text(s)
p=Path('icu/source/config/mh-linux');s=p.read_text().replace('## Linux-specific setup','## DunitOS static ELF toolchain setup (derived from generic Clang/GNU make rules)').replace('## End Linux-specific setup','## End DunitOS setup');Path('icu/source/config/mh-dunit').write_text(s)
