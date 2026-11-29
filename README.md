# pyinfra-openobserve

This pyinfra deploy package provides two simple deploy targets for OpenObserve:

- `deploy_openobserve_agent`: Installs the OpenObserve Agent on a target host
- `deploy_openobserve_server`: Installs the OpenObserve Server on a target host

## Inventory Defaults

Check [src/pyinfra_openobserve/defaults.py](src/pyinfra_openobserve/defaults.py) for the
defaults values. You can override these in the inventory file.

### Overriding Templates

You can override a default template by putting a modified version of it in your 
custom template path.

The `primary_templates_path` argument tells deploy functions to prioritize your
modified templates (if those exist), falling back to the default template if does not.

## deploy_openobserve_agent

### Arguments

| Key | Default | Description |
| --- | --- | --- |
| `otel_url` | | OpenObserve OTEL endpoint URL |
| `username` | | OpenObserve username |
| `password` | | OpenObserve password |
| `primary_templates_path` | None | Load templates from this path before falling back to the default templates path |

## deploy_openobserve_server

### Arguments

| Key | Default | Description |
| --- | --- | --- |
| `root_user_email` | | OpenObserve root user email |
| `root_user_password` | | OpenObserve root user password |
| `primary_templates_path` | None | Load templates from this path before falling back to the default templates path |
| `tls_certificate` | None | TLS certificate: a local file path, PEM contents as a string, or PEM bytes. Must be set together with `tls_private_key` |
| `tls_private_key` | None | TLS private key: a local file path, PEM contents as a string, or PEM bytes. Must be set together with `tls_certificate` |
| `tls_min_version` | None | Minimum TLS version (`"1.2"` or `"1.3"`). Requires the certificate and private key |
| `tls_cert_domain` | None | Expected TLS server name for gRPC. Defaults to the certificate's first DNS SAN (or common name) |

This installs a single-node OpenObserve Server from the official release binaries at
`downloads.openobserve.ai`, verifies the tarball's SHA256, and runs it as the `openobserve`
systemd service listening on `o2_server_bind_addr:o2_server_http_port` (default `0.0.0.0:5080`)
with data stored in `o2_server_data_dir`.

The root user credentials are only used by OpenObserve on first startup; changing them
afterwards does not change the existing root user's password.

### HTTPS and gRPC TLS

Providing `tls_certificate` and `tls_private_key` enables TLS for the HTTP API
(`ZO_HTTP_TLS_ENABLED=true`) and for the gRPC port (`ZO_GRPC_TLS_ENABLED=true`, port `5081`
by default), so the server is reached over `https://` and secure gRPC. Both values accept a
local file path, PEM contents as a string, or PEM bytes:

```python
import os

# From local files
deploy_openobserve_server(
    root_user_email="root@example.com",
    root_user_password="**********************",
    tls_certificate="/local/path/to/fullchain.pem",
    tls_private_key="/local/path/to/privkey.pem",
    tls_min_version="1.2",  # optional
    tls_cert_domain="openobserve.example.com",  # optional; also used for gRPC TLS
)

# Inline as strings, e.g. loaded from a secret store or read at runtime
deploy_openobserve_server(
    root_user_email="root@example.com",
    root_user_password="**********************",
    tls_certificate=os.environ["TLS_CERT"],
    tls_private_key=os.environ["TLS_KEY"],
)
```

A `str` is treated as inline contents when it contains a newline or a PEM header
(`-----BEGIN`); otherwise it is treated as a path to a local file. `bytes` values are
always treated as inline contents. `pathlib.Path` values are always treated as paths.

The certificate and private key are uploaded to
`o2_server_home/etc/tls/server.crt` (mode `0644`) and `o2_server_home/etc/tls/server.key`
(mode `0600`), owned by the `openobserve-server` user. The private key never appears in
`openobserve.env`; the env file only references its path. When TLS is enabled the agent
must ship to an `https://` OTLP URL.

The gRPC server name (`ZO_GRPC_TLS_CERT_DOMAIN`) is taken from `tls_cert_domain` when
provided, otherwise from the first DNS subject alternative name (or common name) of the
certificate. Pass `tls_cert_domain` explicitly if the certificate has multiple names and
the first one is not the name gRPC clients use.

### Edition

The server defaults to the Open Source (`opensource`) edition. Set `o2_server_edition: "enterprise"`
in your inventory to install the Enterprise build instead.

SHA256 sums for each edition, OS and architecture are listed in `o2_server_sha256sums`. If you
override `o2_server_version`, also override `o2_server_sha256sums` with the values from the
official `<tarball>.sha256sum` files, otherwise the checksum verification is skipped.

### Security notes

The rendered `openobserve.env` (containing the root user password) is written with mode `0640` and owned by the `openobserve-server` user and group. The TLS private key is uploaded with mode `0600` and owned by the same user. Never commit real `root_user_password` values, TLS private keys, or inventory files in git.


## Development

Run the test suite with:

```sh
uv run python -m unittest discover -s tests
```

## NOTICE

Inspired by: https://github.com/grantstephens/pyinfra-prometheus
