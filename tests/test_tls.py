"""Tests for OpenObserve Server TLS handling."""

import io
import os
import pathlib
import tempfile
import unittest
from datetime import UTC, datetime, timedelta

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import NameOID

from pyinfra_openobserve.server import _certificate_domain, _tls_source


def _self_signed_certificate(dns_names: list[str] | None = None, common_name: str = "example.test") -> bytes:
    """Build a self-signed PEM certificate for tests."""
    key = ec.generate_private_key(ec.SECP256R1())
    subject = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, common_name)])
    now = datetime.now(UTC)
    builder = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(subject)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - timedelta(days=1))
        .not_valid_after(now + timedelta(days=1))
    )
    if dns_names is not None:
        builder = builder.add_extension(
            x509.SubjectAlternativeName([x509.DNSName(name) for name in dns_names]),
            critical=False,
        )
    return builder.sign(key, hashes.SHA256()).public_bytes(serialization.Encoding.PEM)


class TlsSourceTest(unittest.TestCase):
    """Tests for the TLS source helper."""

    def test_pem_string_is_treated_as_content(self) -> None:
        """A PEM string is treated as inline contents."""
        pem = "-----BEGIN CERTIFICATE-----\nabc\n-----END CERTIFICATE-----\n"
        source = _tls_source(pem)
        assert isinstance(source, io.StringIO)
        assert source.getvalue() == pem

    def test_multiline_string_is_treated_as_content(self) -> None:
        """Any multi-line string is treated as inline contents."""
        content = "first line\nsecond line\n"
        source = _tls_source(content)
        assert isinstance(source, io.StringIO)
        assert source.getvalue() == content

    def test_bytes_are_treated_as_content(self) -> None:
        """Bytes are treated as inline contents."""
        content = b"-----BEGIN CERTIFICATE-----\nabc\n"
        source = _tls_source(content)
        assert isinstance(source, io.BytesIO)
        assert source.getvalue() == content

    def test_single_line_string_is_treated_as_path(self) -> None:
        """A single-line string without a PEM header is treated as a local path."""
        assert _tls_source("/etc/ssl/cert.pem") == "/etc/ssl/cert.pem"

    def test_pathlike_is_treated_as_path(self) -> None:
        """Path-like values are treated as local paths."""
        path = pathlib.Path("/etc/ssl/cert.pem")
        assert _tls_source(path) == os.fspath(path)


class CertificateDomainTest(unittest.TestCase):
    """Tests for deriving the gRPC TLS server name from a certificate."""

    def test_uses_first_dns_subject_alternative_name(self) -> None:
        """The first DNS SAN is used when present."""
        certificate = _self_signed_certificate(["grpc.example.test", "other.example.test"])
        assert _certificate_domain(certificate) == "grpc.example.test"

    def test_falls_back_to_common_name(self) -> None:
        """The common name is used when the certificate has no DNS SAN."""
        certificate = _self_signed_certificate(common_name="cn.example.test")
        assert _certificate_domain(certificate) == "cn.example.test"

    def test_reads_certificate_from_path(self) -> None:
        """A local file path is accepted."""
        certificate = _self_signed_certificate(["grpc.example.test"])
        with tempfile.NamedTemporaryFile(suffix=".pem") as cert_file:
            cert_file.write(certificate)
            cert_file.flush()
            assert _certificate_domain(cert_file.name) == "grpc.example.test"

    def test_returns_none_for_invalid_pem(self) -> None:
        """Invalid certificate data yields no domain instead of raising."""
        assert _certificate_domain(b"not a certificate") is None


if __name__ == "__main__":
    unittest.main()
