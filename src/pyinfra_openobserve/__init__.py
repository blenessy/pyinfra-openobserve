"""Contains high-level deploy functions for OpenObserve."""

import os

from pyinfra.api import deploy

from .agent import configure_openobserve_agent, install_openobserve_agent
from .server import configure_openobserve_server, install_openobserve_server


@deploy("Deploy OpenObserve Agent")
def deploy_openobserve_agent(
    otel_url: str,
    username: str,
    password: str,
    primary_templates_path: str | None = None,
) -> None:
    """Deploy the OpenObserve Agent on the host."""
    install_openobserve_agent()
    configure_openobserve_agent(
        otel_url=otel_url,
        username=username,
        password=password,
        primary_templates_path=primary_templates_path,
    )


@deploy("Deploy OpenObserve Server")
def deploy_openobserve_server(  # noqa: PLR0913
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
    Deploy the OpenObserve Server on the host.

    Pass ``tls_certificate`` and ``tls_private_key`` to serve the HTTP API over
    HTTPS and enable TLS on the gRPC port. Each value may be a local file path,
    PEM contents as a string, or PEM contents as bytes. Both must be provided
    together.

    ``tls_cert_domain`` is the expected TLS server name for gRPC. It defaults to
    the first DNS subject alternative name (or common name) of the certificate.
    """
    install_openobserve_server()
    configure_openobserve_server(
        root_user_email=root_user_email,
        root_user_password=root_user_password,
        primary_templates_path=primary_templates_path,
        tls_certificate=tls_certificate,
        tls_private_key=tls_private_key,
        tls_min_version=tls_min_version,
        tls_cert_domain=tls_cert_domain,
    )
