"""Owned offline developer pages. A prepared HTTP response is not a guest result."""
from hashlib import sha256

HOST = "https.du.net.test"
ORIGIN = "https://" + HOST
EXPECTED = ["/start", "/coop", "/coop"]


class Pages:
    def __init__(self):
        self.documents = []

    def respond(self, method, path):
        if method != "GET" or path not in ("/start", "/coop", "/favicon.ico"):
            raise ValueError(f"unplanned fixture request: {method} {path}")
        if path == "/favicon.ico":
            return b"HTTP/1.1 204 No Content\r\nCache-Control: no-store\r\n\r\n"
        ordinal = 1 + sum(row["path"] == path for row in self.documents)
        start = path == "/start"
        label = "Start" if start else f"COOP {ordinal}"
        color = "#14629b" if start else "#a84a1a"
        control = ('<a href="/coop">Open the next document</a>' if start else
                   '<button id="action">Mark this document</button>')
        body = f"""<!doctype html><meta charset=utf-8><title>{label}</title>
<link rel=icon href="data:,">
<style>body{{margin:32px;background:{color};color:white;font:28px sans-serif}}
a,button{{display:inline-block;background:white;color:#111;padding:14px;font:inherit}}
body.marked{{background:#397546}}</style>
<h1>{label}</h1><p id="context">Checking browsing context</p>{control}
<script>
document.getElementById('context').textContent =
    window.isSecureContext ? 'Secure context' : 'Not a secure context';
const action = document.getElementById('action');
if (action) action.onclick = () => {{
    document.body.className = 'marked';
    action.textContent = 'Marked';
    document.title = '{label} marked';
}};
</script>""".encode("utf-8")
        headers = ["HTTP/1.1 200 OK", "Content-Type: text/html; charset=utf-8",
                   "Cache-Control: no-store", f"Content-Length: {len(body)}"]
        if not start:
            headers.append("Cross-Origin-Opener-Policy: same-origin")
        response = ("\r\n".join(headers) + "\r\n\r\n").encode("ascii") + body
        self.documents.append({"path": path, "ordinal": ordinal,
                               "response_sha256": sha256(response).hexdigest()})
        return response

    def expected_documents(self):
        return [r["path"] for r in self.documents] == EXPECTED
