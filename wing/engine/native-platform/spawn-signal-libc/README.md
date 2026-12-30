# Dunit musl bounded child-only POSIX spawn signal attributes

Native x86-64 candidate based on verified Dunit-musl master
cd16d84424a4ee360659853b979c895868b6ecfe, original
src/process/posix_spawn.c blob a67cd12489461da85a368fabc283f2fcd3712b8e.

Changes only src/process/posix_spawn.c and PORTING.md, plus the independent
local witness. Supported flags are POSIX_SPAWN_SETSIGDEF and POSIX_SPAWN_SETSIGMASK;
all other flags/callbacks keep ENOSYS. Extended record tags 7 and 8 encode
little-endian low/high words, require zero reserved words, and count toward
the existing record and copied-byte limits. No-flag callers do not receive
these records. Musl sigset_t's unused padding is not read. No rights/handles,
filesystem, socket, network, or privilege behavior changes.

Rebuild using build-candidate.sh. It configures the isolated, real Dunit musl
source and uses its regular make rule for obj/src/process/posix_spawn.lo;
copies the strict native SDK archive and replaces its single same-named
member. The native witness links the replacement directly before the
unchanged strict libc using the existing target-cc wrapper. It tests actual
child dispositions and masks without exercising external targets or rights.

Original strict libc.a SHA256:
4c018503f82c25b84898206260c2347ff4b5e54f61a284d550953e2e30b3a138

Candidate object:
43c35b549dd9f1ae5200328c5473c8595748f2e3b9544c556d997bd23cc48640

Candidate isolated archive (1355 members, one replacement):
773f0df1ea5903e966282083407398e75a8c958ec2bde227ddd39753099dce6f

Witness:
694306338c7e3ae0de467c5b66f030c1003343ad7fbec17eef7ec30db3e0d745

Guest runtime verified: real native Dunit kernel SHA256
426c01a01c0ce7dd261d2808088061cf9bc4d625d9cf482f8778556e5262ade5,
QEMU 256 MiB / NIC disabled; all four child modes exit and reap cleanly,
parent unchanged, unsupported flags and record cap fail before child. See
proof.json. The initial test's formatted marker was split across stdout
frames; the rerun changed only output reporting to constant puts strings.
