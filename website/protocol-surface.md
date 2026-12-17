---
title: Protocol Surface
description: Grove's implemented Blossom endpoints and authorization behavior.
---

# Protocol surface

Grove implements a bounded subset of the
[Blossom Upgrade Documents](https://github.com/hzrd149/blossom).

| Method | Path | Authorization | Behavior |
| --- | --- | --- | --- |
| `GET` | `/<sha256>[.ext]` | Public | Retrieve exact bytes; supports byte ranges. |
| `HEAD` | `/<sha256>[.ext]` | Public | Retrieve headers without the body. |
| `PUT` | `/upload` | Signed `upload` event | Stream and store a hash-verified blob. |
| `HEAD` | `/upload` | Signed `upload` event | Validate hash, size, type, and policy before upload. |
| `GET` | `/list/<pubkey>` | Signed `list` event from that pubkey | Return cursor-paginated owner descriptors. |
| `DELETE` | `/<sha256>[.ext]` | Signed `delete` event | Remove the caller's owner reference. |
| `GET` | `/statistics` | Public | Show the number of stored objects and their total size in MB. |
| `GET` | `/health` | Public | Return `{"status":"ok"}`. |
| `GET` | `/` | Public | Return the browser homepage or JSON server information according to `Accept`. |

Browser requests that accept `text/html` receive the Grove instance page.
Protocol clients continue to receive the server name, version, and implemented
BUD identifiers as JSON.

The homepage links to **Statistics**. A background task summarizes the
SQLite blob index hourly, saving the latest summary and eight days of
aggregate storage totals in `grove.db`.
On startup Grove reuses a fresh summary, or collects one in the background
if missing or due. No scheduler or external monitoring service is required.
Page views only render the in-memory snapshot. Uploads and deletions
appear at the next collection. Until the first successful collection the
page shows a pending message. If collection fails, Grove retains the last
summary, marks overdue figures and retries in an hour.

Each digest counts once, regardless of how many owners share it. Size is
the sum of recorded object sizes in decimal MB (1 MB = 1,000,000 bytes).
It excludes metadata, temporary files and filesystem overhead. The page
shows the collection time in UTC and exposes no owner keys or object names.

### Reading the statistics

- **Distinct uploader keys** counts public keys with at least one current
  ownership link. A person can use more than one key.
- **New objects** counts new digests added in the preceding 24 hours.
  Uploading an existing object again adds nothing. Deleting an object
  does not subtract its upload. Adding it again after removal counts as a
  new object. Grove keeps recent removal counts by original upload second
  for this calculation. Deletions before the upgrade cannot be recovered.
- **Net storage change** compares the current byte total with the latest
  sample at or before the seven-day mark, allowing up to an hour of drift.
  A missing baseline displays as pending. Deletions can make growth negative.
- **Objects by size** groups unique objects into decimal size bands.
  Lower bounds are inclusive. Each bar shows a fraction of the object count.
- **Share of stored bytes** attributes an equal portion of each object to
  each current owner key. The top five include the largest uploader. With
  fewer than five keys the combined figure covers all owners. With zero
  stored bytes there is no percentage to report.

## Authorization

Authenticated endpoints use:

```http
Authorization: Nostr <base64-encoded-kind-24242-event>
```

Grove validates:

- canonical event-ID reconstruction;
- BIP-340 Schnorr signature;
- kind `24242`;
- creation time and one expiration tag;
- exactly the required `t` action;
- an optional `server` scope matching the configured hostname;
- lowercase SHA-256 values in `x` tags; and
- action-specific ownership and hash requirements.

Authorization tokens are bearer values until they expire. Clients should keep
their lifetime short and include the `server` tag to prevent cross-server
replay.

## Upload compatibility

`X-SHA-256` is accepted when supplied. For compatibility with Acorn's current
`python-blossom` client, Grove also accepts an upload without that header when
the signed authorization contains exactly one valid `x` hash. The body is still
independently hashed and rejected if it differs.

## Blob descriptor

A successful upload returns:

```json
{
  "url": "https://grove.example/<sha256>.pdf",
  "sha256": "<64 lowercase hexadecimal characters>",
  "size": 12345,
  "type": "application/pdf",
  "uploaded": 1786200000
}
```

## Deliberately absent

Grove does not currently implement BUD-04 mirroring, BUD-05 media
transformation, BUD-07 payments, BUD-09 reports, quotas, or an object-storage
backend. These omissions keep the first implementation small and auditable.
