# WPE target PIC image archive build

Rebuild the unchanged pinned Dunit-PB upstream image codec recipes with exactly
one added compile flag, `-fPIC`. Base archive sources are libjpeg-turbo 3.2.2,
libpng 1.6.59, and libwebp 1.6.0; the source checksums remain those from
existing source-only verified recipes. WebP/demux/mux and SharpYUV remain
separate archives. Existing native target compiler wrappers and native zlib
are used. No host codec, no upstream source substitution, no feature changes.

The `recipe` directory contains the original recipe copies with the PIC
argument appended to their original compiler settings. The `stage/system`
output is separate from the existing qualified static artifacts. The following
command replays the native builds after placing the two exact authenticated
JPEG/PNG source archives in `source/`; the existing WebP archive is reused:

```sh
bash build-pic-images.sh "$RESUME_DIR" "$WORK_DIR" libwebp libwebpdemux libwebpmux libjpeg-turbo libpng
python3 record-proof.py "$RESUME_DIR" "$WORK_DIR" > proof.json
```

Proof records actual native x86-64 ET_REL members and selected absolute 32/32S
relocation counts before/after. This eliminates the recorded relocation
class in text/data/rodata section names, but it does not certify complete PIC
linkability, a complete WPE build, or guest execution. No new standalone
QEMU tests were performed; these new variants remain runtime-unverified.
