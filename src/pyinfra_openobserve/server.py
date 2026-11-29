"""Contains low-level OpenObserve Server deploy functions."""

import io
import os

from cryptography import x509
from cryptography.x509.oid import NameOID
from pyinfra import host
from pyinfra.api import deploy
from pyinfra.facts.files import Sha256File
from pyinfra.facts.server import Arch, Os
from pyinfra.operations import files, python, server, systemd

from .agent import find_template, raise_deploy_error
from .defaults import DEFAULTS

# maps o2_server_edition to the download directory and the tarball name prefix
O2_SERVER_EDITIONS = {
    "opensource": ("openobserve", "openobserve"),
    "enterprise": ("o2-enterprise", "openobserve-ee"),
}


@deploy("Install OpenObserve Server", data_defaults=DEFAULTS)
def install_openobserve_server() -> None:
    """Install the OpenObserve Server using the official OpenObserve binary."""
    if not host.data.o2_server_version:
        raise_deploy_error("o2_server_version is not set for this host")
    if host.data.o2_server_edition not in O2_SERVER_EDITIONS:
        raise_deploy_error(
            "o2_server_edition must be one of {}, got {!r}".format(
                ", ".join(O2_SERVER_EDITIONS),
                host.data.o2_server_edition,
            ),
        )

    # set host data
    host.data.o2_server_arch = {
        "x86_64": "amd64",
        "aarch64": "arm64",
    }.get(host.get_fact(Arch), host.get_fact(Arch))
    host.data.o2_server_os = host.get_fact(Os).lower()
    download_dir, tarball_prefix = O2_SERVER_EDITIONS[host.data.o2_server_edition]
    host.data.o2_server_dir_name = "{}-v{}-{}-{}".format(
        tarball_prefix,
        host.data.o2_server_version,
        host.data.o2_server_os,
        host.data.o2_server_arch,
    )
    host.data.o2_server_tarball_name = "{}.tar.gz".format(
        host.data.o2_server_dir_name,
    )
    host.data.o2_server_download_url = "{}/{}/v{}/{}".format(
        host.data.o2_server_download_base_url,
        download_dir,
        host.data.o2_server_version,
        host.data.o2_server_tarball_name,
    )
    host.data.o2_server_cache_dir = os.path.join(
        host.data.o2_server_home,
        ".cache",
        "openobserve-server",
    )
    host.data.o2_server_tarball_path = os.path.join(
        host.data.o2_server_cache_dir,
        host.data.o2_server_tarball_name,
    )
    host.data.o2_server_bin_cache_dir = os.path.join(
        host.data.o2_server_cache_dir,
        host.data.o2_server_dir_name,
    )

    server.group(
        name="Create the openobserve-server group",
        group=host.data.o2_server_group,
    )

    server.user(
        name="Create the openobserve-server user",
        user=host.data.o2_server_user,
        group=host.data.o2_server_group,
        shell=host.data.o2_server_shell,
        home=host.data.o2_server_home,
        create_home=True,
    )

    files.directory(
        name=f"Ensure that {host.data.o2_server_bin_cache_dir} exists",
        path=host.data.o2_server_bin_cache_dir,
        user=host.data.o2_server_user,
        group=host.data.o2_server_group,
    )

    files.download(
        name="Download OpenObserve server",
        src=host.data.o2_server_download_url,
        dest=host.data.o2_server_tarball_path,
        user=host.data.o2_server_user,
        group=host.data.o2_server_group,
    )

    expected_sha256 = (
        host.data.o2_server_sha256sums.get(host.data.o2_server_edition, {})
        .get(host.data.o2_server_os, {})
        .get(host.data.o2_server_arch)
    )
    if expected_sha256:
        actual_sha256 = host.get_fact(
            Sha256File,
            path=host.data.o2_server_tarball_path,
        )
        python.call(
            name="Check OpenObserve server SHA256",
            function=lambda: raise_deploy_error(
                f"OpenObserve server SHA256 mismatch: expected {expected_sha256}, got {actual_sha256}!",
            ),
            _if=lambda: expected_sha256 != actual_sha256,
        )

    files.directory(
        name=f"Ensure that {host.data.o2_server_cache_dir} exists",
        path=host.data.o2_server_cache_dir,
        user=host.data.o2_server_user,
        group=host.data.o2_server_group,
    )

    files.unarchive(
        name="Extract OpenObserve server",
        src=host.data.o2_server_tarball_path,
        dest=host.data.o2_server_bin_cache_dir,
        creates=os.path.join(host.data.o2_server_bin_cache_dir, "openobserve"),
        remote_src=True,
        user=host.data.o2_server_user,
        group=host.data.o2_server_group,
    )

    files.link(
        name="Create openobserve symlink",
        path=os.path.join(host.data.o2_server_home, "bin", "openobserve"),
        target=os.path.join(host.data.o2_server_bin_cache_dir, "openobserve"),
        create_remote_dir=True,
        user=host.data.o2_server_user,
        group=host.data.o2_server_group,
    )

    files.directory(
        name=f"Ensure that {host.data.o2_server_data_dir} exists",
        path=host.data.o2_server_data_dir,
        user=host.data.o2_server_user,
        group=host.data.o2_server_group,
    )


def _tls_source(value: str | bytes | os.PathLike[str]) -> str | io.StringIO | io.BytesIO:
    """Return a ``files.put`` source for TLS contents or a local file path."""
    if isinstance(value, os.PathLike):
        return os.fspath(value)
    if isinstance(value, bytes):
        return io.BytesIO(value)
    # Multi-line strings and PEM blocks are treated as inline contents; anything
    # else is a path to a local file. This lets callers pass PEM data directly.
    if "-----BEGIN" in value or "\n" in value:
        return io.StringIO(value)
    return value


def _tls_pem_bytes(value: str | bytes | os.PathLike[str]) -> bytes:
    """Return the PEM contents of a TLS value (inline contents or a local file path)."""
    source = _tls_source(value)
    if isinstance(source, io.StringIO):
        return source.getvalue().encode()
    if isinstance(source, io.BytesIO):
        return source.getvalue()
    with open(source, "rb") as pem_file:
        return pem_file.read()


def _certificate_domain(certificate: str | bytes | os.PathLike[str]) -> str | None:
    """Return the first DNS SAN (or common name) of a PEM certificate."""
    try:
        cert = x509.load_pem_x509_certificate(_tls_pem_bytes(certificate))
    except ValueError:
        return None

    try:
        san = cert.extensions.get_extension_for_class(x509.SubjectAlternativeName).value
    except x509.ExtensionNotFound:
        san = None
    if san is not None:
        dns_names = san.get_values_for_type(x509.DNSName)
        if dns_names:
            return dns_names[0]

    common_names = cert.subject.get_attributes_for_oid(NameOID.COMMON_NAME)
    if common_names:
        value = common_names[0].value
        return value.decode() if isinstance(value, bytes) else value
    return None


@deploy("Configure OpenObserve Server", data_defaults=DEFAULTS)
def configure_openobserve_server(  # noqa: PLR0913
    root_user_email: str,
    root_user_password: str,
    primary_templates_path: str | None = None,
    *,
    tls_certificate: str | bytes | os.PathLike[str] | None = None,
    tls_private_key: str | bytes | os.PathLike[str] | None = None,
    tls_min_version: str | None = None,
    tls_cert_domain: str | None = None,
) -> None:
    """
    Configure the OpenObserve Server on the host.

    Pass ``tls_certificate`` and ``tls_private_key`` to serve the HTTP API over
    HTTPS and enable TLS on the gRPC port. Each value may be a local file path,
    PEM contents as a string, or PEM contents as bytes. Both must be provided
    together.

    ``tls_cert_domain`` is the expected TLS server name for gRPC. It defaults to
    the first DNS subject alternative name (or common name) of the certificate.
    """
    if bool(tls_certificate) != bool(tls_private_key):
        raise_deploy_error("tls_certificate and tls_private_key must be provided together to enable TLS")

    tls_enabled = bool(tls_certificate) and bool(tls_private_key)
    if tls_min_version and not tls_enabled:
        raise_deploy_error("tls_min_version requires tls_certificate and tls_private_key")
    if tls_min_version and tls_min_version not in {"1.2", "1.3"}:
        raise_deploy_error(f"tls_min_version must be '1.2' or '1.3', got {tls_min_version!r}")
    if tls_cert_domain and not tls_enabled:
        raise_deploy_error("tls_cert_domain requires tls_certificate and tls_private_key")

    grpc_tls_cert_domain = (tls_cert_domain or "").strip() or None
    if tls_enabled and grpc_tls_cert_domain is None and tls_certificate is not None:
        grpc_tls_cert_domain = _certificate_domain(tls_certificate)
        if grpc_tls_cert_domain is None:
            raise_deploy_error(
                "Could not determine the gRPC TLS certificate domain from tls_certificate; "
                "pass tls_cert_domain explicitly",
            )

    changed_ops = []
    tls_dir = os.path.join(host.data.o2_server_home, "etc", "tls")
    tls_cert_path = os.path.join(tls_dir, "server.crt")
    tls_key_path = os.path.join(tls_dir, "server.key")

    if tls_enabled:
        files.directory(
            name=f"Ensure that {tls_dir} exists",
            path=tls_dir,
            mode="0750",
            user=host.data.o2_server_user,
            group=host.data.o2_server_group,
        )

        changed_ops.append(
            files.put(
                name="Upload the OpenObserve TLS certificate",
                src=_tls_source(tls_certificate),
                dest=tls_cert_path,
                mode="0644",
                user=host.data.o2_server_user,
                group=host.data.o2_server_group,
            ),
        )

        changed_ops.append(
            files.put(
                name="Upload the OpenObserve TLS private key",
                src=_tls_source(tls_private_key),
                dest=tls_key_path,
                mode="0600",
                user=host.data.o2_server_user,
                group=host.data.o2_server_group,
            ),
        )

    env_file = os.path.join(host.data.o2_server_home, "etc", "openobserve.env")

    env_config = files.template(
        name="Upload openobserve.env",
        src=find_template("openobserve.env", primary_templates_path=primary_templates_path),
        dest=env_file,
        o2_server_root_user_email=root_user_email,
        o2_server_root_user_password=root_user_password,
        o2_server_data_dir=host.data.o2_server_data_dir,
        o2_server_bind_addr=host.data.o2_server_bind_addr,
        o2_server_http_port=host.data.o2_server_http_port,
        o2_server_telemetry=host.data.o2_server_telemetry,
        o2_server_tls_enabled=tls_enabled,
        o2_server_tls_cert_path=tls_cert_path,
        o2_server_tls_key_path=tls_key_path,
        o2_server_tls_min_version=tls_min_version,
        o2_server_grpc_tls_cert_domain=grpc_tls_cert_domain,
        host_data=host.data,  # allow the template to reference host data
        mode="0640",
        user=host.data.o2_server_user,
        group=host.data.o2_server_group,
    )
    changed_ops.extend([env_config])

    service_config = files.template(
        name="Upload openobserve.service",
        src=find_template("openobserve.service", primary_templates_path=primary_templates_path),
        dest="/etc/systemd/system/openobserve.service",
        o2_server_home=host.data.o2_server_home,
        o2_server_user=host.data.o2_server_user,
        o2_server_group=host.data.o2_server_group,
        o2_server_env_file=env_file,
        host_data=host.data,  # allow the template to reference host data
    )
    changed_ops.append(service_config)

    systemd.service(
        name="Ensure that openobserve service is running and enabled",
        service="openobserve",
        running=True,
        enabled=True,
    )

    systemd.service(
        name="Restart the openobserve service",
        service="openobserve",
        running=True,
        enabled=True,
        daemon_reload=True,
        restarted=True,
        _if=lambda: any(operation.did_change() for operation in changed_ops),
    )

    # TODO: wait for service to be running but dont use netstat
