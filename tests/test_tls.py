"""Tests for OpenObserve Server TLS handling."""

import io
import os
import pathlib
import unittest

from pyinfra_openobserve.server import _tls_source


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


if __name__ == "__main__":
    unittest.main()
