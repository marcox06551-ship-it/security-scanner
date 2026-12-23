"""TLS certificate inspection.

Opens a raw TLS session (separate from the HTTP fetch) so certificate metadata
is available regardless of HTTP-layer behaviour. Uses `truststore` when
installed for OS-native trust roots, otherwise falls back to `certifi`.
"""

import socket
import ssl
from datetime import datetime, timezone

from cryptography import x509
from cryptography.hazmat.primitives import hashes

from app.core.config import get_settings
from app.core.logging import get_logger
from app.schemas import Status, TLSInfo

logger = get_logger(__name__)

try:  # Optional but recommended: OS trust store instead of bundled CA list.
    import truststore

    _TRUSTSTORE = truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
except Exception:  # pragma: no cover - depends on environment
    _TRUSTSTORE = None


def _expiry_status(days_left: int | None) -> Status:
    if days_left is None:
        return "INFO"
    if days_left < 0:
        return "FAIL"
    if days_left <= 14:
        return "WARNING"
    return "PASS"


def inspect_certificate(hostname: str, port: int | None = None) -> TLSInfo:
    """Connect to the target and read its leaf certificate metadata."""
    settings = get_settings()
    port = port or 443
    host = hostname

    try:
        context = _TRUSTSTORE or ssl.create_default_context()
        context.check_hostname = True
        context.verify_mode = ssl.CERT_REQUIRED
        with socket.create_connection((host, port), timeout=settings.scan_connect_timeout_seconds) as sock:
            with context.wrap_socket(sock, server_hostname=host) as tls:
                tls_version = tls.version()
                der = tls.getpeercert(binary_form=True)
        if not der:
            return TLSInfo(status="ERROR", error="No certificate was presented by the server.")

        cert = x509.load_der_x509_certificate(der)
        not_before = cert.not_valid_before_utc
        not_after = cert.not_valid_after_utc
        days_left = (not_after - datetime.now(timezone.utc)).days

        issuer_cn = _name_attribute(cert.issuer, x509.NameOID.COMMON_NAME) or "Unknown issuer"
        subject_cn = _name_attribute(cert.subject, x509.NameOID.COMMON_NAME) or host
        hash_name = cert.signature_hash_algorithm.name.upper() if cert.signature_hash_algorithm else None
        weak_hash = hash_name in {"MD5", "SHA1"} if hash_name else False

        return TLSInfo(
            status=_expiry_status(days_left) if not weak_hash else "FAIL",
            issuer=issuer_cn,
            subject=subject_cn,
            valid_from=not_before.date().isoformat(),
            valid_until=not_after.date().isoformat(),
            days_until_expiry=days_left,
            tls_version=tls_version,
            error=None if not weak_hash else f"Weak signature hash in use ({hash_name}).",
        )
    except ssl.SSLCertVerificationError as exc:
        logger.info("Certificate verification failed for %s: %s", host, exc.verify_message or exc)
        return TLSInfo(
            status="FAIL",
            error="The TLS certificate could not be verified (self-signed, expired, or wrong hostname).",
        )
    except (socket.timeout, TimeoutError):
        return TLSInfo(status="ERROR", error="Timed out while negotiating TLS.")
    except OSError as exc:
        return TLSInfo(status="ERROR", error=f"TLS connection failed: {exc.__class__.__name__}.")
    except Exception as exc:  # noqa: BLE001 - defensive: never abort the scan
        logger.warning("Unexpected TLS inspection failure for %s: %s", host, exc)
        return TLSInfo(status="ERROR", error="TLS inspection failed unexpectedly.")


def _name_attribute(name: x509.Name, oid: x509.ObjectIdentifier) -> str | None:
    values = name.get_attributes_for_oid(oid)
    return values[0].value if values else None
