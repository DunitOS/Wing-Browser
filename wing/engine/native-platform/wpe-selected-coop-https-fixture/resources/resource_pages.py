"""Small valid same-origin browser pages; fixture only, no guest/runtime claims."""
from hashlib import sha256
from struct import pack
from zlib import compress, crc32
import json

from fixture_pages import EXPECTED, Pages

TILE = "523e8c"
QUADRANTS = ("c94245", "39a66c", "286fc4", "e5b643")
SCRIPT_COLORS = {1: "d27024", 2: "395daa"}
STATUS_COLORS = {1: "267b74", 2: "8a3475"}
ASSET_NAMES = ("style.css", "script.js", "picture.png", "status.json")
ASSET_PATHS = {f"/assets/{n}/{name}": (n, name)
               for n in (1, 2) for name in ASSET_NAMES}
ROUTES = {"/start", "/coop", "/favicon.ico", *ASSET_PATHS}


def png():
    def chunk(kind, data):
        return pack(">I", len(data)) + kind + data + pack(">I", crc32(kind + data))
    pixels = tuple(bytes.fromhex(c) for c in QUADRANTS)
    rows = b"".join(b"\x00" + pixels[2 * (y >= 48)] * 48
                    + pixels[2 * (y >= 48) + 1] * 48 for y in range(96))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", pack(">IIBBBBB", 96, 96, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", compress(rows, 9)) + chunk(b"IEND", b""))


def asset_body(n, name):
    if name == "style.css":
        return "text/css; charset=utf-8", (
            f"#tile{{background:#{TILE};width:320px;height:60px;padding:8px;box-sizing:border-box}}"
            "#asset-row{display:flex;align-items:flex-start;gap:12px;margin:12px 0}"
            "#script-status,#fetch-status{width:192px;height:48px;padding:5px;box-sizing:border-box}"
        ).encode()
    if name == "script.js":
        return "application/javascript; charset=utf-8", (
            f"document.getElementById('script-status').textContent='Script {n}';"
            f"document.getElementById('script-status').style.backgroundColor='#{SCRIPT_COLORS[n]}';"
            f"window.resourceScriptOrdinal={n};"
        ).encode()
    if name == "picture.png":
        return "image/png", png()
    if name == "status.json":
        return "application/json", json.dumps({"ordinal": n, "status": "ready"}).encode()
    raise ValueError("unplanned fixture asset")


def response(mime, body, coop=False):
    headers = ["HTTP/1.1 200 OK", "Content-Type: " + mime,
               "Cache-Control: no-store", f"Content-Length: {len(body)}"]
    if coop:
        headers.append("Cross-Origin-Opener-Policy: same-origin")
    return ("\r\n".join(headers) + "\r\n\r\n").encode() + body


def coop_document(n):
    label = f"COOP {n}"
    # Keep the original label, background, layout and physical button geometry.
    # Publish the original success title only after the actual four resource checks.
    return f"""<!doctype html><meta charset=utf-8><title>Resources pending</title>
<link rel=icon href="data:,">
<style>body{{margin:32px;background:#a84a1a;color:white;font:28px sans-serif}}
a,button{{display:inline-block;background:white;color:#111;padding:14px;font:inherit}}
body.marked{{background:#397546}}</style>
<h1>{label}</h1><p id="context">Checking browsing context</p><button id="action">Mark this document</button>
<section aria-label="Ordinary resources">
<p id="status">Resources pending</p>
<div id="tile">CSS tile</div>
<div id="asset-row"><div id="script-status">Script pending</div>
<img id="picture" alt="Four-color sample" width="96" height="96">
<div id="fetch-status">Fetch pending</div></div>
</section>
<script>
document.getElementById('context').textContent =
    window.isSecureContext ? 'Secure context' : 'Not a secure context';
const action = document.getElementById('action');
let ready = false;
action.onclick = () => {{
    if (!ready) return;
    document.body.className = 'marked';
    action.textContent = 'Marked';
    document.title = '{label} marked';
}};
window.addEventListener('load', async () => {{
    const base='/assets/{n}/';
    const loadElement = (element, attribute, suffix) => new Promise((ok, no) => {{
        element.onload = ok; element.onerror = no;
        element[attribute] = base + suffix;
        if (!element.parentNode) document.head.appendChild(element);
    }});
    const css = document.createElement('link'); css.rel='stylesheet';
    const script = document.createElement('script');
    const picture = document.getElementById('picture');
    try {{
        const results = await Promise.all([
            loadElement(css, 'href', 'style.css'),
            loadElement(script, 'src', 'script.js'),
            loadElement(picture, 'src', 'picture.png'),
            fetch(base+'status.json').then(r => {{
                if (!r.ok) throw new Error('fetch');
                return r.json();
            }})
        ]);
        const status = results[3];
        if (!window.isSecureContext || window.resourceScriptOrdinal !== {n} ||
            getComputedStyle(document.getElementById('tile')).backgroundColor !== 'rgb(82, 62, 140)' ||
            !picture.complete || picture.naturalWidth !== 96 || picture.naturalHeight !== 96 ||
            status.ordinal !== {n} || status.status !== 'ready')
            throw new Error('resource observation');
        const result=document.getElementById('fetch-status');
        result.textContent='Status '+status.ordinal;
        result.style.backgroundColor='#{STATUS_COLORS[n]}';
        document.getElementById('status').textContent='Resources ready {n}';
        ready=true;
        document.title='{label}';
    }} catch (_) {{
        document.getElementById('status').textContent='Resource check failed';
        document.title='Resource check failed';
    }}
}}, {{once:true}});
</script>""".encode()


class ResourcePages(Pages):
    def __init__(self):
        super().__init__()
        self.assets = []

    def respond(self, method, path):
        if method != "GET" or path not in ROUTES:
            raise ValueError("unexpected fixture request")
        if path in ("/start", "/favicon.ico"):
            return super().respond(method, path)
        if path == "/coop":
            ordinal = 1 + sum(r["path"] == path for r in self.documents)
            if ordinal not in (1, 2):
                raise ValueError("unexpected extra fixture document")
            blob = response("text/html; charset=utf-8", coop_document(ordinal), coop=True)
            self.documents.append({"path": path, "ordinal": ordinal,
                                   "response_sha256": sha256(blob).hexdigest()})
            return blob
        n, name = ASSET_PATHS[path]
        mime, body = asset_body(n, name)
        blob = response(mime, body)
        self.assets.append({"path": path, "ordinal": n, "response_sha256": sha256(blob).hexdigest()})
        return blob

    def expected_assets(self):
        return {r["path"] for r in self.assets} == set(ASSET_PATHS)
