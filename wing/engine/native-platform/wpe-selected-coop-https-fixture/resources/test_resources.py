"""Host positive controls only. Never substitute this result for a guest run."""
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import json
import re
import shutil
import subprocess
import unittest

from PIL import Image
from fixture_pages import EXPECTED, HOST, Pages
from test_fixture import Tls
from check_resources import verify_asset_receipt
from resource_pages import ASSET_NAMES, ASSET_PATHS, QUADRANTS, ResourcePages, asset_body, coop_document, png
from resource_peer import ResourceHttpsPeer


class ResourceControls(unittest.TestCase):
    def test_real_authenticated_positive_resources(self):
        peer = ResourceHttpsPeer(Path("."))
        tls = Tls(peer._contexts[443])
        self.assertEqual(tls.c.version(), "TLSv1.3")
        def fetch(path):
            q = f"GET {path} HTTP/1.1\r\nHost: {HOST}\r\n\r\n".encode()
            self.assertEqual(tls.c.write(q), len(q))
            tls.transfer()
            method, seen = peer._pop_http_request(bytearray(tls.s.read(8192)))
            self.assertEqual((method, seen), ("GET", path))
            answer = peer._handle_http(method, seen)
            self.assertEqual(tls.s.write(answer), len(answer))
            tls.transfer()
            reply = tls.c.read(8192)
            self.assertEqual(reply, answer)
            headers, body = reply.split(b"\r\n\r\n")
            self.assertIn(f"Content-Length: {len(body)}".encode(), headers.split(b"\r\n"))
            self.assertIn(b"Cache-Control: no-store", headers)
            return headers, body
        start = fetch("/start")
        self.assertEqual(b"\r\n\r\n".join(start), Pages().respond("GET", "/start"))
        for n in (1, 2):
            headers, body = fetch("/coop")
            self.assertIn(b"Cross-Origin-Opener-Policy: same-origin", headers)
            self.assertIn(f"COOP {n}".encode(), body)
            self.assertIn(b"<title>Resources pending</title>", body)
            names = ASSET_NAMES if n == 1 else tuple(reversed(ASSET_NAMES))
            for name in names:
                mime, want = asset_body(n, name)
                headers, body = fetch(f"/assets/{n}/{name}")
                self.assertIn(("Content-Type: " + mime).encode(), headers)
                self.assertEqual(body, want)
        self.assertTrue(peer.pages.expected_documents())
        self.assertEqual([row["path"] for row in peer.pages.documents], EXPECTED)
        self.assertTrue(peer.pages.expected_assets())
        self.assertEqual(verify_asset_receipt({"ok": True, "errors": [], "prepared_assets": peer.pages.assets}),
                         sorted(ASSET_PATHS))
        self.assertFalse(peer.wait_complete(0))  # host TLS is NOT native DNS/E1000

    def test_image_is_real_lossless_png(self):
        im = Image.open(BytesIO(png()))
        self.assertEqual((im.format, im.size, im.mode), ("PNG", (96, 96), "RGB"))
        im.load()
        for xy,color in zip(((5,5),(75,5),(5,75),(75,75)),QUADRANTS):
            self.assertEqual(im.getpixel(xy), tuple(bytes.fromhex(color)))

    def test_positive_js_source_syntax(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("node unavailable; no JS parser claim")
        for n in (1, 2):
            script = re.search(rb"<script>(.*?)</script>", coop_document(n), re.S)[1]
            subprocess.run([node, "--check", "-"], input=script, check=True)
            _, asset = asset_body(n, "script.js")
            subprocess.run([node, "--check", "-"], input=asset, check=True)
            _, payload = asset_body(n, "status.json")
            self.assertEqual(json.loads(payload), {"ordinal": n, "status": "ready"})


if __name__ == "__main__":
    unittest.main()
