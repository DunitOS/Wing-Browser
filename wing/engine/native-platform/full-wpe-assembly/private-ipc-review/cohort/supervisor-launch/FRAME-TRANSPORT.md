# Native WPE frame path: real boundaries and next implementation

Source: actual WPE 2.54.5 pinned release
f9b8bad19d2873a5a433b2d69877319ad1d910cb10fce7d35e2ae8ac42f6f77c.
This is a handoff for the real selected one-window CPU WPEPlatform
profile, not an implemented renderer or a page receipt.

## The actual unsupported producer contract

- `WebProcess/WebPage/CoordinatedGraphics/AcceleratedSurface.cpp`,
  RenderTargetSHMImage::create and constructor: create a ShareableBitmap,
  create its read-only handle before rendering, send DidCreateSHMBuffer,
  and subsequently write the reusable backing on didRenderFrame.
- `WebCore/platform/graphics/ShareableBitmap.cpp:89-100`: this first
  requires writable SharedMemory::allocate, not the existing Dunit
  sealed-copy immutable snapshot contract. The verified native
  SharedMemory::createCopy(ReadOnly) cannot masquerade as either RW
  allocation or a live mutable view.
- `UIProcess/wpe/AcceleratedBackingStore.cpp` didCreateSHMBuffer maps
  one shared contiguous bitmap read-only and binds WPEBufferSHM to its
  reusable RendererBufferIdentifier. frame() finds that mutable-live
  backing by ID, then renderPendingBuffer feeds WPE.
- A 960x400 ARGB8888 frame is 1,536,000 bytes, much larger than the
  65,536-byte existing immutable sealed copy limit. A sealed handle
  cannot represent mutations even for smaller windows. A simple
  read-only-handle replacement, a resize to fit 64KiB, or a zero-filled
  fake buffer is not a valid rendering port.

## Actual independent transport control now verified

Existing ABI121/122/123, private inherited pair only, on DunitOS source HEAD
18ceff5a (test-only commit; exact kernel binary identical to 11dba33a):
two full 960x400 immutable generations each 1,536,000 bytes passed in
ordinary native QEMU Minimal dev overlay. Actual eight queued sealed
attachments, ninth EAGAIN; real poll readiness, complete content checked
and ACK, independent app exit 0 and clean VFS, no fault/panic:

    FRAME_IPC_BACKPRESSURE_PASS eight queued attachments, ninth EAGAIN
    FRAME_IPC_CHILD_PASS two complete 960x400 immutable generations
    FRAME_IPC_PASS two 1536000-byte generations, verified contents, bounded queue

Kernel SHA-256 77d4868ee278825228198bf43b0bd8a1735fb07f1a959fcb6c2a580bd9ebd3af
ISO SHA-256 938d4cb2142b5ba225743501de9055f1db9bfe7cd95148267ca3c2715c0a7470
Native fixture ELF (verified extracted initrd bytes)
2175cff519c253b682fc9bba83387e6be58ebea65e6651356a6b414ca7a7c7a7
Full serial SHA-256 63e36f492888cd27ecf0ee040cf09c99e2125646b6dae01d21457c58e394b279
Original frame manifest SHA-256
43816a0041d381240208b85703886471daa4ef32bd79b30f4011768681d74f90.

This independent fixture proves bounded native transport capacity and
content correctness, not WebKit serialization, rasterization, WPE
presentation, or a browser page.

## Actual source integration order

1. **Connection ownership.** The current source candidate in
   `wpe-inline-frames/inline-frame-integration.patch` only accepts
   canonical inline MessageInfo and <4096-byte complete messages;
   it rejects every attachment and out-of-line body. The kernel's
   LocalPacket ordinary receive op2 explicitly rejects a queued typed
   sealed packet with EOPNOTSUPP and leaves it intact. Do not add a
   competing raw reader to the existing Web↔UI control endpoint. Its
   one ConnectionGLib owns receiving/sending, with an explicit
   role/destination-gated typed sealed path for the real
   AcceleratedBackingStore frame messages. Use op4 after the ordinary
   attachment rejection, validate canonical header and actual generated
   decoder message name, exactly one immutable typed handle, logical
   size/bounds then readonly map, close/unmap as soon as copied. Reject
   other attachment types/messages, network endpoint and wrong selected
   surface; no general FD passage. Resolve ordinary >4KiB startup
   messages separately: a working frame-specific attachment path alone
   cannot qualify initialization.
2. **Real CPU producer.** In actual AcceleratedSurface.h/.cpp, use a
   selected Dunit-only true CPU RenderTarget for the real Skia
   renderer (SkSurfaces::Raster or WrapPixels over checked local-owned
   writable pixels, premultiplied BGRA, width/height/stride bounds,
   readPixels success checked). Not ShareableBitmap's generic writable
   shared-memory handle or GL/DMABUF fallback. Raster surface lifetime
   must include the actual render target and swapchain, not a local
   temporary. The current RenderTargetShareableBuffer base destructor
   sends DidDestroyBuffer; a new private frame generation path must
   define exact buffer ownership/retirement rather than accidentally
   sending that old message for an unregistered reusable ID.
3. **Transport after rendering.** Use actual didRenderFrame/sendFrame
   and m_pendingFrameNotifyTargets; copy from completed raster only.
   Define a private generated frame chunk message in
   `UIProcess/glib/AcceleratedBackingStore.messages.in`, correlated
   to real authenticated UI receiver destination surface, monotonically
   increasing generation plus exact renderer-buffer ID, dimensions,
   stride, total size, offset, chunk length and canonical format.
   One sealed immutable attachment per chunk. Explicit credits / ACK
   from actual matching receiver, bounded queue (the existing kernel
   permits 8 packets/direction and 128 global sealed objects). Do not
   allocate/seal or queue all chunks eagerly. At most one active frame
   generation per surface in first profile; arrange send credits on
   existing Connection work queue without blocking UI or Web main loop.
   A failed local snapshot or undersized partial data must cause a real
   failure/cancel, never a pretend rendered frame.
4. **Real consumer.** In `UIProcess/wpe/AcceleratedBackingStore.cpp`,
   validate every chunk on the authenticated expected surface receiver,
   exact generation/renderer ID, checked multiplication and cumulative
   offset/length, strict increasing non-overlapping chunks, bounds and
   no duplicate/stale/partial commit. Copy sealed bytes into one
   bounded UI-owned contiguous generation; release each readonly
   mapping/descriptor before granting further credit. Only after all
   bytes validate, build real GBytes with owner lifetime and real
   WPEBufferSHM, call actual frame/renderPendingBuffer and retain
   committed buffer until real release. A new resize/surface ID,
   cancellation, process death, invalid transport, or teardown retires
   staged generation and all outstanding credits; old generation
   must not paint under a new navigation/size.
5. **Actual swapchain and callbacks.** Existing
   AcceleratedSurface::releaseBuffer calls m_swapChain.releaseTarget;
   FrameDone invokes the real frame-complete handler. On UI
   AcceleratedBackingStore::bufferRendered sends FrameDone,
   bufferReleased sends ReleaseBuffer for a known real buffer.
   Avoid reusing producer pixels before its correct release and
   duplicate or stale release after resize. Stock frame() also calls
   FrameDone on missing buffer and renderPendingBuffer does so on
   render failure, so those markers alone cannot prove presentation.
   Count actual viewport present only after real WPE buffer render,
   SDK draw and correct load committed/finished non-failed URI.
6. **Compile/run order.** Whole WPE target config/DerivedSources,
   actual generated message names/serializers and ConnectionGLib,
   actual Skia CPU/WPE render targets, real selected UI/Web/Net
   process launch and status-only session registration, actual local
   page and repeated input/resize/termination. Verify real native
   screenshots; then strict HTTPS and real sites. Do not use a
   host renderer or disconnected synthetic raster control as the
   requested screenshot.

No new public IPC, syscall, mutable cross-process shared memory or
network authority is needed or proposed. This document deliberately
does not add a speculative disconnected render target before the
actual upstream engine can compile. All named upstream source
locations were inspected; the complete engine is still not built.
