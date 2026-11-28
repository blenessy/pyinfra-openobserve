"""Default host.data values for OpenObserve Agent and Server deployments."""

DEFAULTS = {
    "o2_agent_otelcol_version": "0.111.0",
    "o2_agent_otelcol_download_base_url": "https://github.com/open-telemetry/opentelemetry-collector-releases/releases/download",
    "o2_agent_otelcol_sha256sums": {
        "linux": {
            "amd64": "bce8ab7431d25529fb8820f0729c8b60b090d0d7e36b9b668aec88698b64439a",
            "arm64": "67fc192833823dbd4586e10dcfa803ac5c8f82e918785b55fc8684c002e325c5",
        },
        "darwin": {
            "arm64": "e56bf2cb535b6c089915415d2ab5e477c98628d03f3376aaf9124fa4f8b24f97",
        },
    },
    "o2_agent_user": "openobserve-agent",
    # NOTE: this is works for Ubuntu/Debian-based system but may need adjustment for other distributions
    "o2_agent_groups": ["adm", "systemd-journal"],
    "o2_agent_shell": "/bin/sh",
    "o2_agent_home": "/opt/openobserve-agent",
    # OpenObserve Server defaults
    "o2_server_version": "1.2.0",
    # NOTE: "opensource" is the AGPL build; "enterprise" is the Enterprise build (free up to 50 GB/day ingestion)
    "o2_server_edition": "opensource",
    "o2_server_download_base_url": "https://downloads.openobserve.ai/releases",
    # SHA256 sums from the official <tarball>.sha256sum files, keyed by edition, OS and arch
    "o2_server_sha256sums": {
        "opensource": {
            "linux": {
                "amd64": "8a86819ec6969bcc98080e05286ef364b4f650df1dc3f45ade645a6a41c77e0d",
                "arm64": "f5f4b49eb76f0f7b2243e947d27af4c1f0c07127363bbb77f7409c089269ab55",
            },
            "darwin": {
                "arm64": "be508411b50430e237ade7bc7ace6628dc9b6b0f73ea03d49a5eae696a3f21d1",
            },
        },
        "enterprise": {
            "linux": {
                "amd64": "400d7d6d50a66f18c02fb7c9df706f3479e229bf312853160f9381b4a53c9437",
                "arm64": "6c048e949be867adea16a62842cd78346d5eea493120fcfa0b7a7117078bc3b4",
            },
            "darwin": {
                "arm64": "8a723f5137d921923f7afae44a78fcad791f0691bed386d6bb562b6c282920cd",
            },
        },
    },
    "o2_server_user": "openobserve-server",
    "o2_server_group": "openobserve-server",
    "o2_server_shell": "/bin/sh",
    "o2_server_home": "/opt/openobserve-server",
    "o2_server_data_dir": "/opt/openobserve-server/data",
    # NOTE: binding to all interfaces is intentional for a network server
    "o2_server_bind_addr": "0.0.0.0",  # noqa: S104
    "o2_server_http_port": 5080,
    "o2_server_telemetry": "true",
}
