"""Owned resource-page adapter; reuse the original isolated TLS peer unchanged."""
from coop_peer import CoopHttpsPeer
from fixture_pages import HOST
from net_https_transport import NetHttpsPeer
from resource_pages import ROUTES, ResourcePages


class ResourceHttpsPeer(CoopHttpsPeer):
    def __init__(self, workdir):
        super().__init__(workdir)
        self.pages = ResourcePages()

    def _pop_http_request(self, buf):
        # The same exact hostname/method policy as CoopHttpsPeer, plus a fixed
        # fixture-only asset allowlist. No changes to the underlying parser,
        # transport, TLS, trust, guest or original fixture.
        end = buf.find(b"\r\n\r\n")
        if end < 0:
            return None
        headers = [x.partition(b":") for x in buf[:end].split(b"\r\n")[1:]]
        hosts = [v.strip().lower() for k, _, v in headers if k.lower() == b"host"]
        if hosts not in ([HOST.encode()], [(HOST + ":443").encode()]):
            raise ValueError("unexpected fixture HTTP authority")
        request = NetHttpsPeer._pop_http_request(self, buf)
        if request not in {("GET", path) for path in ROUTES}:
            raise ValueError("unexpected HTTPS route")
        return request

    def wait_complete(self, timeout):
        return super().wait_complete(timeout) and self.pages.expected_assets()

    def _finish_exchange(self):
        return {**super()._finish_exchange(), "prepared_assets": self.pages.assets,
                "claim": "server observations only; no browser, process or frame verdict"}
