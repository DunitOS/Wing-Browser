// One real musl C++ CRT owns the executable. Rust SDK owns its Window and
// private allocator only. No second _start or host transport.
extern "C" int wing_sdk_native_run();
int main() { return wing_sdk_native_run(); }
