<p align="center">
  <img src="website/assets/images/grove-logo.png" width="180" alt="Grove logo showing three oak trees joined into one canopy">
</p>

<h1 align="center">Grove</h1>

<p align="center"><strong>A lean Python Blossom server for opaque, content-addressed blobs.</strong></p>

<p align="center">
  <a href="https://trbouma.github.io/grove/">Documentation</a> ·
  <a href="https://github.com/hzrd149/blossom">Blossom protocol</a> ·
  <a href="SECURITY.md">Security</a>
</p>

Grove is a lean Python [Blossom](https://github.com/hzrd149/blossom)
server. It stores opaque bytes by SHA-256 hash and uses signed Nostr events to
authorize upload, listing, and deletion.

Grove uses [Stroma](https://github.com/trbouma/stroma) for Nostr service-key
handling and deterministic FIPS IPv6 address derivation.

**Acorn controls and encrypts records. Grove stores the resulting opaque
blobs.** Grove does not need an Acorn private key and cannot interpret
Acorn-encrypted content.

The full operator and integration guide is available at
[trbouma.github.io/grove](https://trbouma.github.io/grove/).

## Implemented protocol surface

- BUD-01: `GET /<sha256>` and `HEAD /<sha256>`, including optional extensions
  and byte-range retrieval.
- BUD-02: streaming `PUT /upload` with unchanged byte storage and standard blob
  descriptors.
- BUD-06: `HEAD /upload` policy preflight.
- BUD-11: strict kind `24242` Nostr authorization.
- BUD-12: owner-authorized `DELETE /<sha256>` and authenticated,
  cursor-paginated `GET /list/<pubkey>`.

Grove intentionally does not yet implement mirroring, media transformation,
payments, reporting, or external object storage.

## Run locally

Python 3.11 through 3.13 and Poetry are supported. Python 3.11 is recommended
to match Acorn deployments:

```bash
poetry install
cp .env.example .env
poetry run grove --host 127.0.0.1 --port 8000 --data-dir ./data
```

Open `http://127.0.0.1:8000/docs` for the generated API documentation.

To run on another local port:

```bash
poetry run grove --host 127.0.0.1 --port 8001 --data-dir ./data
```

Run the tests:

```bash
poetry run pytest
```

## Configuration

| Variable | Default | Meaning |
| --- | --- | --- |
| `GROVE_DATA_DIR` | `./data` | Persistent SQLite metadata and blob files. |
| `GROVE_DATA_PATH` | required | Docker host directory mounted at `/data`. |
| `GROVE_UID` / `GROVE_GID` | `1000` / `1000` | Container process identity; should own the Docker data path. |
| `GROVE_BIND_ADDRESS` | `127.0.0.1` | Docker host address on which the published port listens. |
| `GROVE_PORT` | `8000` | Docker host port mapped to Grove. |
| `GROVE_PUBLIC_URL` | `http://127.0.0.1:8000` | Public base URL used in blob descriptors. |
| `GROVE_SERVER_NAME` | hostname from public URL | Lowercase domain used to validate BUD-11 `server` tags. |
| `GROVE_MAX_BLOB_SIZE` | `104857600` | Maximum blob size in bytes (100 MiB). |
| `GROVE_AUTH_CLOCK_SKEW_SECONDS` | `30` | Permitted future clock skew for authorization events. |
| `GROVE_SERVICE_NSEC` | unset | Stable Nostr service private key, encoded as 32-byte hex or `nsec`. |
| `GROVE_SERVICE_MANAGEMENT` | `independent` | Identity custody mode: `independent` or `mainstay-managed`. |

Production deployments should use an HTTPS reverse proxy and set
`GROVE_PUBLIC_URL` to the externally visible URL. Keep `GROVE_DATA_DIR` on a
persistent volume.

When `GROVE_SERVICE_NSEC` is configured, Grove exposes the derived service
`npub` in its JSON and browser homepages and records that public identity in
`GROVE_DATA_DIR/service-identity.json`. Grove refuses to start if a later
configuration omits or changes the key for that persistent data. The bootstrap
identity is initially uncommissioned and does not replace blob hashes or owner
public keys. The homepages also report the deterministic FIPS `fd00::/8` IPv6
address derived from the service `npub`; this is an address hint, not evidence
that Grove is currently attached to a FIPS node.

For Docker, choose an explicit persistent host directory and ensure it is owned
by the UID and GID used by the container:

```bash
sudo install -d -o "$(id -u)" -g "$(id -g)" /mnt/bitcoin/blossom
```

Then set:

```env
GROVE_DATA_PATH=/mnt/bitcoin/blossom
GROVE_UID=1000
GROVE_GID=1000
```

Use the actual values returned by `id -u` and `id -g` rather than assuming they
are `1000`.

## Storage model

Blob bytes are stored under:

```text
data/blobs/<first-two-hash-characters>/<sha256>
```

`data/grove.db` stores MIME type, size, upload time, and uploader ownership.
If multiple public keys upload the same content, Grove stores one physical
blob and records each owner independently. Deleting one owner's reference does
not remove bytes still owned by another uploader.

The SQLite database uses foreign keys and WAL mode. This is deliberately suited
to a small standalone server or appliance. A future storage adapter can add
PostgreSQL or object storage without changing the Blossom HTTP boundary.

## Authorization policy

Retrieval is public, as expected for ordinary Blossom storage. Upload, list,
and delete require BUD-11 authorization tokens. Grove independently:

- recomputes the Nostr event ID from its canonical fields;
- verifies the BIP-340 Schnorr signature;
- checks kind, creation time, expiration, action and human-readable content;
- enforces optional `server` scope;
- requires the matching `x` hash for upload and deletion; and
- requires a list token to be signed by the public key being listed.

Upload bodies are streamed to a temporary file, hashed as received, flushed to
disk, and moved into content-addressed storage only after the expected digest
and size are verified.

For compatibility with Acorn's current `python-blossom` client, `PUT /upload`
may omit `X-SHA-256` when its signed authorization event contains exactly one
valid `x` hash. Grove treats that signed hash as the expected digest and still
rejects any body that does not match it.

See [SECURITY.md](SECURITY.md) for trust boundaries and residual risks.

[Sponsored Storage and Delegated Upload Authorization](docs/specs/SPONSORED-STORAGE-AND-DELEGATED-UPLOAD-AUTHORIZATION.md)
proposes an optional sponsor check for new uploads. It is not active today.

## Documentation site

Install the documentation dependency group and preview locally:

```bash
poetry install --with docs
poetry run mkdocs serve
```

Open `http://127.0.0.1:8000`. Build the same strict site produced by CI with:

```bash
poetry run mkdocs build --strict
```

## Explicit Docker storage paths

Storage settings in `.env` are required. Both an absent/empty setting and a
missing host directory fail instead of selecting a fallback or creating a new
empty directory. Set the path to the CURRENT data, not an older backup:

```dotenv
GROVE_DATA_PATH=/absolute/path/to/current/grove-data
```

These settings are Docker host paths; internal container paths stay unchanged.
Keep `.env` ignored by Git and backed up with the matching instance secrets.
This configuration does not copy or migrate data. Before converting a deployment
from a named volume, stop all services sharing its database, take a consistent
backup and explicitly migrate the current directory with ownership preserved.
Keep the old copy until the new mounts, identities and application data are
verified. For a fresh installation only, pre-create a directory writable by the
container's configured user. Never create an empty replacement for an existing
instance. The Grove path above is a placeholder; replace it with the actual current directory.

Verify the external drive is mounted before startup (for Beelink, `mountpoint /mnt/lexar`). `create_host_path: false` checks directory existence, not drive
identity; it cannot detect an unmounted drive if a directory already exists
underneath the mount point. This applies to Docker restarts at boot too.

Run `docker compose config --quiet` before deployment and inspect the actual
container mounts afterward. Keep storage selection in `.env` rather than local
Compose edits, so refreshes do not require stashing deployment configuration.

### Refresh readiness contract

Use `./refresh-containers.sh --timeout 300` to pull fast-forward updates and
recreate the full deployment with a bounded readiness wait. The timeout is in
seconds (1–3600); it applies to startup readiness, not image build time. All
required services must pass Docker readiness before success is reported.
Docker Compose with `--wait` and `--wait-timeout` support is required. Failures
report service state, recent health-check output and logs; they do not delete
volumes, reset payment records or attempt an automatic data rollback.
Review diagnostic output for secrets before sharing it.

Standalone refresh defaults to 120 seconds; Mainstay and OakGate full-stack
startup default to 300 seconds. OakGate's `./refresh-app.sh --timeout 120`
remains app-only and leaves Keycloak and Redis running. Application checks
(login, public HTTPS, record retrieval and a small payment) remain separate
from container readiness. Never run two refresh operations concurrently.
