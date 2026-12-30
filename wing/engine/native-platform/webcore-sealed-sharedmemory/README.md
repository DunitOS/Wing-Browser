# Native WebCore read-only sealed SharedMemory copy
The real WPE WebKit 2.54.5 Unix SharedMemory platform translation unit
is ported for a narrow Dunit-only SharedMemoryHandle::createCopy(ReadOnly)
using the genuine private native sealed-copy fd (ABI 123). Original
SharedMemoryHandle constructor is moved unchanged into the Dunit platform
branch. Actual SharedMemory::map uses the verified fd logical size and
real mmap, and actual SharedMemory destructor munmaps it. The trusted
synthetic 4097-byte witness compares exact immutable bytes, closes the
handle with a live mapping, mutates its own original source, compares again,
then releases the mapping. RW copy is not supported. The native kernel
witness separately qualifies dup/close, no ambient child inheritance,
zero tail, and mapping protection.

This patch is NOT generic SharedMemory::allocate, writable handles,
out-of-line IPC attachments or whole WebKit. The full common WebCore
translation unit with the guarded old constructor/createCopy was not
linked; it remains a source-only integration candidate. The original
platform TU and real createCopy/map/destructor paths were built and tested.
No raw ID, network, or cross-process transfer is used.

Run build-native.sh alongside pinned webkit-native-work and run the
resulting native ELF in the ordinary Dunit QEMU terminal fixture with
kernel 469c8aa9a904cb7948b17e384c04eeb37e7c73ae, 256 MiB, NIC disabled,
markers.json. Exact source and runtime hashes in proof.json.
