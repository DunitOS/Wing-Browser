"""Host controls only. Never feed their output into a native run."""
import hashlib
from pathlib import Path
import ssl
import struct
import unittest

from coop_peer import CoopHttpsPeer
from fixture_pages import EXPECTED, HOST, Pages
from net_https_transport import ROOT


def fixture_ca():
    # Exact same input and certificate as ../soup-https-controlled/build.sh.
    blob = (ROOT / "tests/fixtures/net-https/system/etc/ssl/roots.dcrt").read_bytes()
    if hashlib.sha256(blob).hexdigest() != "bb269253bf951def1ba4442c883f6e210acf5f5eff1579760f14aec15bf58188":
        raise RuntimeError("unexpected test CA bundle")
    payload, digest = blob[:-32], blob[-32:]
    if hashlib.sha256(payload).digest() != digest:
        raise RuntimeError("incorrect test CA container checksum")
    fmt = struct.unpack_from("<4sIIQII", payload)
    der = payload[28:]
    if fmt != (b"DCRT", 1, 1, 1, 1, len(der)) or hashlib.sha256(der).hexdigest() != "d51a0c0fba592d365de43c2cd64a6e5dd5062fd0052fd158fd5481df675382ee":
        raise RuntimeError("incorrect Dunit test trust anchor")
    return ssl.DER_cert_to_PEM_cert(der)


class Tls:
    """Host OpenSSL exchanges genuine records entirely in memory."""
    def __init__(self, server_ctx, host=HOST, trust=True):
        self.c_in, self.c_out = ssl.MemoryBIO(), ssl.MemoryBIO()
        self.s_in, self.s_out = ssl.MemoryBIO(), ssl.MemoryBIO()
        client_ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        if trust:
            client_ctx.load_verify_locations(cadata=fixture_ca())
        self.c = client_ctx.wrap_bio(self.c_in, self.c_out, server_hostname=host)
        self.s = server_ctx.wrap_bio(self.s_in, self.s_out, server_side=True)
        for _ in range(32):
            complete = True
            for sock in (self.c, self.s):
                try:
                    sock.do_handshake()
                except ssl.SSLWantReadError:
                    complete = False
                self.transfer()
            if complete:
                return
        raise RuntimeError("host TLS handshake did not finish")

    def transfer(self):
        for source, dest in ((self.c_out, self.s_in), (self.s_out, self.c_in)):
            if source.pending:
                dest.write(source.read())


class Controls(unittest.TestCase):
    def peer(self):
        # No start() or stop(): host controls create no guest/wire receipts.
        return CoopHttpsPeer(Path("."))

    def test_exact_authenticated_documents(self):
        peer = self.peer()
        tls = Tls(peer._contexts[443])
        self.assertEqual(tls.c.version(), "TLSv1.3")
        for index, path in enumerate(EXPECTED):
            request = f"GET {path} HTTP/1.1\r\nHost: {HOST}\r\n\r\n".encode()
            self.assertEqual(tls.c.write(request), len(request))
            tls.transfer()
            method, actual_path = peer._pop_http_request(bytearray(tls.s.read(8192)))
            response = peer._handle_http(method, actual_path)
            self.assertEqual(tls.s.write(response), len(response))
            tls.transfer()
            reply = tls.c.read(8192)
            self.assertEqual(reply, response)
            headers, body = reply.split(b"\r\n\r\n")
            self.assertIn(f"Content-Length: {len(body)}".encode(), headers.split(b"\r\n"))
            self.assertIn(b"Cache-Control: no-store", headers)
            self.assertEqual(b"Cross-Origin-Opener-Policy: same-origin" in headers, index > 0)
            self.assertNotIn(b"Report-Only", headers)
            if index:
                self.assertIn(f"COOP {index}".encode(), body)
            else:
                self.assertIn(b'href="/coop"', body)
        self.assertTrue(peer.pages.expected_documents())
        # No E1000 or DNS occurred in this host-only test.
        self.assertFalse(peer.wait_complete(0))

    def test_host_verified_against_fixture_leaf(self):
        with self.assertRaises(ssl.SSLCertVerificationError) as err:
            Tls(self.peer()._contexts[443], host="other.du.net.test")
        self.assertIn("hostname mismatch", err.exception.verify_message.lower())

    def test_missing_private_anchor_rejected(self):
        with self.assertRaises(ssl.SSLCertVerificationError):
            Tls(self.peer()._contexts[443], trust=False)

    def test_missing_repeat_and_excess_documents_are_not_complete(self):
        for paths in (["/start", "/coop"], ["/coop", "/start", "/coop"],
                      [*EXPECTED, "/coop"]):
            pages = Pages()
            for path in paths:
                pages.respond("GET", path)
            self.assertFalse(pages.expected_documents())

    def test_icon_is_not_a_document(self):
        pages = Pages()
        for path in ["/favicon.ico", "/start", "/coop", "/favicon.ico", "/coop"]:
            pages.respond("GET", path)
        self.assertTrue(pages.expected_documents())

    def test_authority_and_routes_are_local_only(self):
        for target, authority in (("/start", "elsewhere.invalid"), ("/unknown", HOST)):
            raw = bytearray(f"GET {target} HTTP/1.1\r\nHost: {authority}\r\n\r\n".encode())
            with self.assertRaises(ValueError):
                self.peer()._pop_http_request(raw)


if __name__ == "__main__":
    unittest.main()
