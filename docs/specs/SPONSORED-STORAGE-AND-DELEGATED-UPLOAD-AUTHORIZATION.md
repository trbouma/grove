# Sponsored Storage and Delegated Upload Authorization

**17 December 2026 · Design proposal · No deployed change**

A Grove operator wants to provide storage to OakGate users without maintaining
a list of every Acorn public key. The operator approves OakGate’s service
public key (`npub`) once. OakGate decides which uploads it will sponsor.
Grove makes the final decision on each write.

This is the storage example of Mainstay’s
[Sponsored Capabilities design](https://github.com/trbouma/mainstay/blob/main/docs/SPONSORED-CAPABILITIES-DESIGN-NOTE.md).
The proposed credential is a Grove extension. No new Blossom standard,
event kind, HTTP header or environment variable is claimed here.

## What changes

Today both `HEAD /upload` and `PUT /upload` require signed
[BUD-11 authorization](https://github.com/hzrd149/blossom/blob/master/buds/11.md).
Grove verifies the kind 24242 event and checks the uploaded bytes against
the expected SHA-256 digest. Anyone able to generate a key can sign an
upload. That proves control of a key but says little about who should be
allowed to use a particular server’s storage.

| Admission policy | Evidence required for a new upload |
| --- | --- |
| Existing signed uploads | Valid uploader authorization and current Grove checks |
| Proposed sponsored uploads | All existing checks plus a matching grant signed by a sponsor trusted by this Grove |

Keep the existing policy as the upgrade default. An operator explicitly
selects sponsored admission and pins permitted service keys. An empty or
invalid sponsor configuration in that mode must block writes. Never fall
back to accepting any signer. Existing objects need no retroactive sponsor.
Retrieval, listing and owner deletion retain their existing policies.

## Example · Alice saves a record attachment

1. OakGate checks Alice’s current session, wallet binding, storage eligibility
   and allowance. Acorn encrypts the attachment and selects the actual
   signing key for this upload. An attachment or transfer key can differ
   from the personal wallet key.
2. Acorn supplies the destination, uploader public key, ciphertext digest
   and byte count to OakGate through a narrow application interface.
   OakGate verifies that the authenticated operation controls this key
   and destination. It must never sign arbitrary browser-supplied claims.
3. OakGate signs one short-lived storage grant with its service key.
   Acorn signs the usual upload authorization with the uploader key.
   Neither private key crosses that interface.
4. The client sends both proofs directly to the intended Grove over HTTPS.
   Keep the standard Nostr authorization header intact. Carry the grant in
   a separate bounded header. Keep both proofs out of URLs, redirects,
   relay publications and logs.
5. Grove verifies both proofs locally against its policy, reserves capacity,
   streams and verifies the bytes, and commits the owner reference and
   sponsorship accounting. It returns the normal Blossom descriptor.
   Alice’s uploader key remains the owner. OakGate receives no list, read
   or delete authority through sponsorship.

A new wallet requires no configuration change at Grove. Grove still records
owner keys for stored objects and sponsor attribution for accounting.

## Proposed grant contents

Use a purpose-specific signed Nostr event, separate from the uploader’s
BUD-11 event. Agree on the event kind, canonical tags, encoding and header
with Acorn before implementation. Use shared Stroma signing and verification
primitives and publish test vectors before enabling the policy.

| Signed field | Validation |
| --- | --- |
| Purpose and version | Accept only the supported Grove storage grant version and the upload operation. No further delegation. |
| Issuer | Verify the event ID and signature. Match the signer to a locally enabled sponsor key. |
| Audience | Match Grove’s configured service key and intended server name. Require a configured Grove identity for this mode. |
| Subject | Exactly match the public key that signed the uploader authorization. |
| Object | One SHA-256 digest of the exact uploaded bytes, normally ciphertext, and the exact byte length. |
| Validity | Signed issue and expiry times. Start with a five-minute maximum lifetime, bounded clock skew and no acceptance after expiry. |
| Grant ID | Unique random identifier scoped to the sponsor. Persist consumption to prevent replay across restarts. |

Require exactly one value for each mandatory field. Reject ambiguous,
oversized or unsupported grants. Match keys by their decoded public key
bytes. Never accept an issuer merely because the grant names it.

## Admission, retries and accounting

- **Preflight.** Validate the grant, BUD-11 proof, requested digest,
  declared size and policy on `HEAD /upload`. A successful check neither
  consumes the grant nor guarantees future capacity.
- **Upload.** Repeat all checks on `PUT /upload`, including for an already
  stored digest. With no `X-SHA-256`, require the existing single signed
  `x` value. Reject conflicting sizes and hashes. Apply the lower of local
  and sponsor limits before accepting a body. Bound streamed bytes even
  when Content-Length is absent. Verify final length and digest.
- **Concurrency.** Reserve the grant ID and bytes atomically before writing.
  Count pending reservations against the sponsor budget. Limit request
  rate, concurrent uploads and object count as well as bytes. Many tiny
  objects can exhaust resources even when storage use remains low.
- **Completion.** Recheck eligibility at commit. Record the owner link,
  grant outcome and quota charge in one database transaction. Handle
  filesystem placement separately with recoverable staging. Reconcile
  interrupted writes before releasing uncertain reservations. Never remove
  a shared object while cleaning up a failed upload.
- **Retries.** A matching authenticated retry after a lost response may
  return the original outcome without creating a new link or charge.
  Concurrent attempts cannot both commit. A consumed grant cannot recreate
  a subsequently deleted object. A new upload after deletion needs a new
  grant. Keep replay evidence through at least the acceptance window.
- **Deduplication.** Count physical payload bytes once per digest in
  Grove’s public statistics. For sponsor quotas, charge logical bytes once
  per new owner–digest link. An existing link retains its original sponsor.
  Releasing one link releases only its charge. Two owners sharing one blob
  can therefore account for more logical bytes than Grove stores physically.

## Abuse response and privacy

A grant authorizes storage. It makes no claim about the safety, legality
or contents of a file. Grove serves objects publicly to anyone with the
digest. Existing encryption and client-side content handling still matter.
A ciphertext hash block cannot identify a freshly encrypted copy.

OakGate can stop issuing grants to an account. Unexpired grants remain
usable until expiry unless Grove blocks them. Grove can suspend a sponsor
immediately for new admissions, including outstanding grants. Suspension
does not automatically delete existing files. Define a separate operator
process for reports, quarantine, removal and review, including shared blobs
and downstream caches. Keep sponsor and owner associations off public
statistics. Avoid account names, emails and personal wallet identifiers
in grants. Document retention and access to the private audit trail.

## Pilot and acceptance

Start with one Grove, one OakGate service key and disposable Acorns.
Use a per-object grant before considering standing access. Confirm the
normal client path supports the extra header and that older clients still
work on servers using the existing policy.

Test mixed signing keys, missing grants, swapped subjects, wrong server,
expired grants, malformed proofs, body mismatches and revoked sponsors.
Race the last available quota against concurrent uploads. Repeat preflight,
lose a success response, restart during staging, retry after deletion and
remove one of two shared owners. Verify that rejected requests add no
owner, quota charge or orphaned payload. Rehearse rollback without deleting
existing objects or silently reopening admission.
