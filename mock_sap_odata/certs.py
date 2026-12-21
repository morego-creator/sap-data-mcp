"""Create a local CA and a certificate for https://127.0.0.1.

OpenSSL is used because the Python standard library cannot mint X.509
certificates. The key and certificate stay on this machine.
"""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path


class CertificateError(RuntimeError):
    """OpenSSL could not create the local demo CA."""


def ensure_local_ca(directory: Path) -> tuple[Path, Path, Path]:
    """Return ``(ca_pem, server_cert, server_key)``, creating them if needed."""
    directory.mkdir(parents=True, exist_ok=True)
    ca_pem = directory / "mock-ca.pem"
    ca_key = directory / "mock-ca.key"
    server_cert = directory / "mock-server.pem"
    server_key = directory / "mock-server.key"
    if ca_pem.is_file() and server_cert.is_file() and server_key.is_file() and ca_key.is_file():
        return ca_pem, server_cert, server_key

    openssl = shutil.which("openssl")
    if not openssl:
        raise CertificateError(
            "OpenSSL is required to create the local demo CA. "
            "Install it, or on Windows use the openssl.exe shipped with Git, and retry."
        )

    ca_cnf = directory / "ca.cnf"
    server_cnf = directory / "server.cnf"
    server_ext = directory / "server.ext"
    csr = directory / "mock-server.csr"
    ca_cnf.write_text(
        "[req]\n"
        "distinguished_name=dn\n"
        "x509_extensions=v3_ca\n"
        "prompt=no\n"
        "[dn]\n"
        "CN=Iberia Demo Local CA\n"
        "[v3_ca]\n"
        "basicConstraints=critical,CA:TRUE\n"
        "keyUsage=critical,keyCertSign,cRLSign\n"
        "subjectKeyIdentifier=hash\n",
        encoding="utf-8",
    )
    server_cnf.write_text(
        "[req]\n"
        "distinguished_name=dn\n"
        "prompt=no\n"
        "[dn]\n"
        "CN=127.0.0.1\n",
        encoding="utf-8",
    )
    server_ext.write_text(
        "basicConstraints=CA:FALSE\n"
        "keyUsage=digitalSignature,keyEncipherment\n"
        "extendedKeyUsage=serverAuth\n"
        "subjectAltName=DNS:localhost,IP:127.0.0.1\n",
        encoding="utf-8",
    )
    env = os.environ.copy()
    env["OPENSSL_CONF"] = str(ca_cnf)
    try:
        subprocess.run(
            [
                openssl, "req", "-x509", "-newkey", "rsa:2048", "-sha256", "-days", "825",
                "-nodes", "-keyout", str(ca_key), "-out", str(ca_pem), "-config", str(ca_cnf),
            ],
            check=True, capture_output=True, env=env,
        )
        env["OPENSSL_CONF"] = str(server_cnf)
        subprocess.run(
            [
                openssl, "req", "-newkey", "rsa:2048", "-sha256", "-nodes",
                "-keyout", str(server_key), "-out", str(csr), "-config", str(server_cnf),
            ],
            check=True, capture_output=True, env=env,
        )
        subprocess.run(
            [
                openssl, "x509", "-req", "-in", str(csr), "-CA", str(ca_pem), "-CAkey", str(ca_key),
                "-CAcreateserial", "-out", str(server_cert), "-days", "825", "-sha256",
                "-extfile", str(server_ext),
            ],
            check=True, capture_output=True, env=env,
        )
    except subprocess.CalledProcessError as error:
        detail = (error.stderr or b"").decode("utf-8", errors="replace").strip()
        raise CertificateError(f"OpenSSL failed while creating the local demo CA. {detail}") from error
    return ca_pem, server_cert, server_key
