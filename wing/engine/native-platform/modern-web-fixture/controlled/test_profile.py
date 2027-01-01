"""Non-guest controls. No host browser, fake network, or injected TLS settings."""

import hashlib, ssl, struct, tempfile, subprocess, unittest
from pathlib import Path
import modern_profile as m


class PeerTest(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.peer = m.Modern(Path(self.tmp.name))

    def request(self, method, path, hosts):
        b = bytearray(
            f"{method} {path} HTTP/1.1\r\n".encode()
            + b"".join((b"Host: " + host + b"\r\n" for host in hosts))
            + b"\r\n"
        )
        return self.peer._pop_http_request(b)

    def test_six_exact_resources(self):
        for f, (mime, digest) in m.ASSETS.items():
            method, path = self.request("GET", "/modern/" + f, [m.HOST.encode()])
            headers, body = self.peer._handle_http(method, path).split(b"\r\n\r\n", 1)
            self.assertIn(f"Content-Type: {mime}".encode(), headers)
            self.assertEqual(body, (m.MODERN / f).read_bytes())
            self.assertEqual(hashlib.sha256(body).hexdigest(), digest)
        self.assertEqual(len(self.peer.rows), 6)

    def test_only_configured_profile(self):
        for method, path, hosts in [
            ("POST", "/modern/index.html", [m.HOST.encode()]),
            ("GET", "/start", [m.HOST.encode()]),
            ("GET", "/modern/unknown", [m.HOST.encode()]),
            ("GET", "/modern/index.html", [b"outside.invalid"]),
            ("GET", "/modern/index.html", []),
            ("GET", "/modern/index.html", [m.HOST.encode()] * 2),
        ]:
            with self.subTest(path=path, hosts=hosts), self.assertRaises(ValueError):
                self.request(method, path, hosts)
        self.assertEqual(self.peer.rows, [])
        self.assertEqual(set(self.peer._contexts), {443})
        ctx = self.peer._contexts[443]
        self.assertEqual(ctx.minimum_version, ssl.TLSVersion.TLSv1_3)
        self.assertEqual(ctx.maximum_version, ssl.TLSVersion.TLSv1_3)

    def test_leaf_chains_to_exact_sealed_test_root(self):
        blob = (m.OS / "tests/fixtures/net-https/system/etc/ssl/roots.dcrt").read_bytes()
        payload, digest = (blob[:-32], blob[-32:])
        self.assertEqual(
            hashlib.sha256(blob).hexdigest(),
            "bb269253bf951def1ba4442c883f6e210acf5f5eff1579760f14aec15bf58188",
        )
        self.assertEqual(hashlib.sha256(payload).digest(), digest)
        self.assertEqual(struct.unpack_from("<4sIIQI", payload), (b"DCRT", 1, 1, 1, 1))
        (n,) = struct.unpack_from("<I", payload, 24)
        der = payload[28:]
        self.assertEqual(len(der), n)
        self.assertEqual(
            hashlib.sha256(der).hexdigest(),
            "d51a0c0fba592d365de43c2cd64a6e5dd5062fd0052fd158fd5481df675382ee",
        )
        ca = Path(self.tmp.name) / "approved-test-root.pem"
        ca.write_text(ssl.DER_cert_to_PEM_cert(der))
        self.assertEqual(
            m.sha(ca), "0fe25df21adf2fbc8dca669aa5533390af26dd719a11ac893f231faf93a47fb6"
        )
        leaf = m.OS / "tests/net-https-pki/valid.pem"

        def verify(name):
            return subprocess.run(
                [
                    "openssl",
                    "verify",
                    "-no-CAfile",
                    "-no-CApath",
                    "-no-CAstore",
                    "-trusted",
                    str(ca),
                    "-purpose",
                    "sslserver",
                    "-verify_hostname",
                    name,
                    str(leaf),
                ],
                capture_output=True,
            ).returncode

        self.assertEqual(verify(m.HOST), 0)
        self.assertNotEqual(verify("outside.invalid"), 0)


if __name__ == "__main__":
    unittest.main()
