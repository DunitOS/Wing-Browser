"""Isolated guest TLS peer adapter. Use PYTHONPATH=$DUNIT_OS/tools."""
from threading import Event

from net_https_transport import NetHttpsPeer
from fixture_pages import HOST, Pages


class EndOfFrames(Exception):
    """QEMU closed the peer stream between complete Ethernet frames."""


class CoopHttpsPeer(NetHttpsPeer):
    """Retains stock real TLS/DNS/E1000; changes only the developer responses."""
    def __init__(self, workdir):
        super().__init__(workdir)
        self._contexts = {443: self._contexts[443]}
        self.pages = Pages()
        self._documents_ready = Event()

    def _pop_http_request(self, buf):
        end = buf.find(b"\r\n\r\n")
        if end < 0:
            return None
        headers = [x.partition(b":") for x in buf[:end].split(b"\r\n")[1:]]
        hosts = [v.strip().lower() for k, _, v in headers if k.lower() == b"host"]
        if hosts not in ([HOST.encode()], [(HOST + ":443").encode()]):
            raise ValueError("unexpected fixture HTTP authority")
        request = super()._pop_http_request(buf)
        if request not in {("GET", "/start"), ("GET", "/coop"), ("GET", "/favicon.ico")}:
            raise ValueError("unexpected HTTPS route")
        return request

    def _handle_http(self, method, path):
        response = self.pages.respond(method, path)
        if self.pages.expected_documents():
            self._documents_ready.set()
        return response

    def _read(self, connection, length):
        value = super()._read(connection, length)
        # Stock _read raises separately on partial/truncated frames; only
        # clean EOF between frames ends this browser-specific peer normally.
        if length == 4 and value is None:
            raise EndOfFrames
        return value

    def _exchange(self, connection):
        try:
            self._serve(connection)
        except EndOfFrames:
            pass
        finally:
            self._done.set()

    def wait_complete(self, timeout):
        return (self._documents_ready.wait(timeout) and not self.errors
                and self.pages.expected_documents()
                and {"dns_resolved", "tls_handshake_ok"}.issubset(self._stages))

    def _finish_exchange(self):
        if not self.wait_complete(0):
            self.errors.append("expected authenticated developer page sequence incomplete")
        return {**super()._finish_exchange(),
                "prepared_responses": self.pages.documents,
                "claim": "server observations only; no browser, process or frame verdict"}
