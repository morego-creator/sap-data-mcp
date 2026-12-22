"""HTTPS OData mock for the private-cloud FI/CO, SD and MM tools.

Bind address is loopback only. Certificate verification in shared/odata.py is
unchanged: point SAP_API_CA_BUNDLE at the CA this process writes.
"""

from __future__ import annotations

import argparse
import base64
import hmac
import json
import re
import shutil
import socket
import ssl
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from mock_sap_odata import DEFAULT_HOST, DEFAULT_PORT, MOCK_CLIENT, MOCK_LANGUAGE, MOCK_PASSWORD, MOCK_USERNAME
from mock_sap_odata.catalog import build_catalog, match_service
from mock_sap_odata.certs import CertificateError, ensure_local_ca
from mock_sap_odata.query import QueryError, apply_query
from mock_sap_odata.sample_data import YEAR, build_rows


_TRIAL = re.compile(
    r"C_TRIALBALANCE\(P_FromPostingDate=datetime'(\d{4}-\d{2}-\d{2})T00:00:00',"
    r"P_ToPostingDate=datetime'(\d{4}-\d{2}-\d{2})T00:00:00'\)/Results"
)
_DEMO_START = f"{YEAR}-01-01"
_DEMO_END = f"{YEAR}-12-31"


class RunningMock:
    """A loopback HTTPS server started in a background thread."""

    def __init__(self, host: str, port: int, ca_pem: Path, httpd: ThreadingHTTPServer, thread: threading.Thread):
        self.host = host
        self.port = port
        self.ca_pem = ca_pem
        self.base_url = f"https://{host}:{port}"
        self._httpd = httpd
        self._thread = thread

    def stop(self) -> None:
        self._httpd.shutdown()
        self._httpd.server_close()
        self._thread.join(timeout=5)


def _metadata(entities: set[str]) -> bytes:
    sets = "\n".join(
        f'        <EntitySet Name="{name}" EntityType="Demo.{name}"/>'
        for name in sorted(entities)
    )
    xml = (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<edmx:Edmx Version="1.0" xmlns:edmx="http://schemas.microsoft.com/ado/2007/06/edmx">\n'
        '  <edmx:DataServices xmlns:m="http://schemas.microsoft.com/ado/2007/08/dataservices/metadata" m:DataServiceVersion="2.0">\n'
        '    <Schema Namespace="Demo" xmlns="http://schemas.microsoft.com/ado/2008/09/edm">\n'
        '      <EntityContainer Name="Container">\n'
        f"{sets}\n"
        "      </EntityContainer>\n"
        "    </Schema>\n"
        "  </edmx:DataServices>\n"
        "</edmx:Edmx>\n"
    )
    return xml.encode("utf-8")


def _odata_error(code: str, message: str) -> bytes:
    return json.dumps(
        {"error": {"code": code, "message": {"lang": "en", "value": message}}},
        ensure_ascii=False,
    ).encode("utf-8")


def _authorized(header: str) -> bool:
    if not header.startswith("Basic "):
        return False
    try:
        decoded = base64.b64decode(header[6:].strip(), validate=True).decode("utf-8")
    except (ValueError, UnicodeDecodeError):
        return False
    username, separator, password = decoded.partition(":")
    if not separator:
        return False
    return hmac.compare_digest(username, MOCK_USERNAME) and hmac.compare_digest(password, MOCK_PASSWORD)


class _SecureHTTPServer(ThreadingHTTPServer):
    """Accept in the main thread and finish the TLS handshake in the worker.

    Wrapping the socket inside ``get_request`` would stall the accept loop
    whenever a client closed during the handshake.
    """

    def __init__(self, server_address, request_handler, context: ssl.SSLContext):
        self.ssl_context = context
        super().__init__(server_address, request_handler)

    def process_request(self, request, client_address):
        def run() -> None:
            try:
                request.settimeout(10)
                ssl_sock = self.ssl_context.wrap_socket(request, server_side=True)
            except OSError:
                request.close()
                return
            try:
                self.finish_request(ssl_sock, client_address)
            except Exception:
                self.handle_error(ssl_sock, client_address)
            finally:
                self.shutdown_request(ssl_sock)

        threading.Thread(target=run, daemon=True).start()


class _Handler(BaseHTTPRequestHandler):
    catalog: dict = {}
    rows: dict = {}
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt: str, *args) -> None:
        return

    def do_GET(self) -> None:  # noqa: N802
        if not _authorized(self.headers.get("Authorization", "")):
            self._send(401, _odata_error("401", "Logon failed."), "application/json;charset=utf-8",
                       {"WWW-Authenticate": 'Basic realm="Iberia Demo"'})
            return
        parsed = urlsplit(self.path)
        path = unquote(parsed.path)
        params = {key: values[-1] for key, values in parse_qs(parsed.query, keep_blank_values=True).items()}
        matched = match_service(path, self.catalog)
        if matched is None:
            self._send(404, _odata_error("404", "Unknown OData service."), "application/json;charset=utf-8")
            return
        version, technical, entity = matched
        if entity in {"", "$metadata"}:
            body = _metadata(self.catalog[technical]["entities"])
            self._send(200, body, "application/xml;charset=utf-8")
            return
        count_only = entity.endswith("/$count")
        if count_only:
            entity = entity[: -len("/$count")]
        try:
            rows = self._rows(technical, entity)
            page, total = apply_query(rows, params)
        except QueryError as error:
            self._send(400, _odata_error("400", str(error)), "application/json;charset=utf-8")
            return
        if count_only:
            self._send(200, str(total).encode("ascii"), "text/plain;charset=utf-8")
            return
        include_count = params.get("$count", "").lower() == "true"
        if version == "v4":
            payload: dict = {"value": page}
            if include_count:
                payload["@odata.count"] = total
        else:
            payload = {"d": {"results": page}}
            if include_count:
                payload["d"]["__count"] = str(total)
        self._send(200, json.dumps(payload, ensure_ascii=False).encode("utf-8"), "application/json;charset=utf-8")

    def _rows(self, technical: str, entity: str) -> list[dict]:
        trial = _TRIAL.fullmatch(entity)
        if technical == "C_TRIALBALANCE_CDS" and trial:
            start, end = trial.group(1), trial.group(2)
            if start > _DEMO_END or end < _DEMO_START:
                return []
            entity = "C_TRIALBALANCEResults"
        found = self.rows.get((technical, entity))
        if found is None:
            if entity not in self.catalog[technical]["entities"] and not (
                technical == "C_TRIALBALANCE_CDS" and entity == "C_TRIALBALANCEResults"
            ):
                raise QueryError(f"Entity {entity[:80]} is not in this service.")
            return []
        return found

    def _send(self, status: int, body: bytes, content_type: str, extra: dict | None = None) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Connection", "close")
        for name, value in (extra or {}).items():
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(body)


def start_server(host: str = DEFAULT_HOST, port: int = 0, certificate_dir: Path | None = None) -> RunningMock:
    """Start the mock and return when the listening socket is open."""
    if host not in {DEFAULT_HOST, "localhost"}:
        raise ValueError("The mock SAP server binds to 127.0.0.1 only.")
    bind_host = DEFAULT_HOST
    directory = certificate_dir or (ROOT / "mock_sap_odata" / ".local" / "certs")
    ca_pem, server_cert, server_key = ensure_local_ca(directory)
    handler = type("MockHandler", (_Handler,), {"catalog": build_catalog(), "rows": build_rows()})
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    context.load_cert_chain(certfile=str(server_cert), keyfile=str(server_key))
    httpd = _SecureHTTPServer((bind_host, port), handler, context)
    thread = threading.Thread(target=httpd.serve_forever, name="mock-sap-odata", daemon=True)
    thread.start()
    running = RunningMock(bind_host, httpd.server_address[1], ca_pem, httpd, thread)
    _wait_until_ready(running)
    return running


def _wait_until_ready(running: RunningMock) -> None:
    """Return once the listener answers one HTTPS request."""
    context = ssl.create_default_context(cafile=str(running.ca_pem))
    request = (
        f"GET / HTTP/1.1\r\nHost: {running.host}\r\nConnection: close\r\n\r\n"
    ).encode()
    deadline = time.monotonic() + 5
    while time.monotonic() < deadline:
        try:
            with socket.create_connection((running.host, running.port), timeout=0.5) as raw:
                with context.wrap_socket(raw, server_hostname=running.host) as tls:
                    tls.sendall(request)
                    if tls.recv(16):
                        return
        except OSError:
            time.sleep(0.05)
    running.stop()
    raise TimeoutError(f"{running.base_url} did not accept a verified TLS connection.")


def _env_block(port: int) -> str:
    return (
        f"SAP_API_BASE_URL=https://{DEFAULT_HOST}:{port}\n"
        "SAP_API_AUTH=basic\n"
        f"SAP_API_USERNAME={MOCK_USERNAME}\n"
        f"SAP_API_PASSWORD={MOCK_PASSWORD}\n"
        f"SAP_API_CLIENT={MOCK_CLIENT}\n"
        f"SAP_API_LANGUAGE={MOCK_LANGUAGE}\n"
        "SAP_API_CA_BUNDLE=config/certs/mock-sap-ca.pem\n"
    )


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Local fictitious SAP FI/CO, SD and MM OData server (loopback HTTPS).")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    args = parser.parse_args(argv)
    try:
        running = start_server(port=args.port)
    except (CertificateError, OSError) as error:
        sys.stderr.write(f"{error}\n")
        sys.exit(1)
    destination = ROOT / "private_cloud" / "odata" / "config" / "certs" / "mock-sap-ca.pem"
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(running.ca_pem, destination)
    sys.stdout.write(
        "Mock SAP FI/CO, SD y MM OData escuchando en "
        f"{running.base_url} (solo 127.0.0.1).\n"
        f"CA escrita en {destination}\n\n"
        "Copie este bloque en private_cloud/odata/.env (no lo suba al repositorio):\n\n"
        f"{_env_block(running.port)}\n"
        "Ctrl+C detiene el servidor. Los datos son ficticios (sociedad ES10).\n"
    )
    sys.stdout.flush()
    try:
        running._thread.join()
    except KeyboardInterrupt:
        running.stop()


if __name__ == "__main__":
    main()
