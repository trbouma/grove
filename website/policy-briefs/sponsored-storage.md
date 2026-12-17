---
title: Sponsored Storage
description: How Grove could admit uploads from an OakGate community without keeping a membership list.
---

# Sponsored storage

**Proposal · Grove does not currently enforce sponsorship.**

Suppose a community runs a Grove server for everyone who uses its
OakGate wallet service. When Alice joins, should the storage operator
have to add her wallet key by hand? What happens if she uses a different
key for an attachment?

The operator could approve OakGate’s public service key once. Each time
Alice saves an attachment, Grove would check two signatures.

- **Alice’s Acorn** authorizes the exact upload and retains ownership of
  the stored object.
- **OakGate** agrees to sponsor those bytes on that particular Grove for
  a short time.

Grove can check both signatures without calling OakGate. It still decides
how much storage to offer and can stop accepting new uploads from a sponsor.
The operator maintains a list of sponsors. Individual owner keys are still
recorded for objects they store.

## What this would protect

Someone generating thousands of new keys would still need sponsorship.
Storage limits would bound how much space a sponsor could consume.
Stopping sponsorship would leave existing records in place.

A signed upload can still contain harmful material. Grove cannot reliably
inspect encrypted files. Operators still need a way to receive reports
and respond to abuse. Anyone with an object’s digest can retrieve it under
Grove’s current policy.

[Read the technical proposal](https://github.com/trbouma/grove/blob/main/docs/specs/SPONSORED-STORAGE-AND-DELEGATED-UPLOAD-AUTHORIZATION.md)
or review [Grove’s current security model](../security.md).
