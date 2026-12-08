# Token Contract Standard — OCR Org-Level

> **Status:** PROPOSED (follows ADR-018 Decision 12, 8 Dec 2026). It becomes binding when this PR is merged by a human.
> **Applies to:** the identity service on each side of the wall (OSE side, OW side) and every app that accepts its tokens.
> **Decision behind it:** ADR-018 (two sign-ins, never joined; an opaque id, a brand and a role only). Requirements R1, R2, R9, R10 are tested by the fixtures below.
> **Not covered:** how a person signs in (R3, R5, R6, R11, R12), cookies (R4), and the credentials between apps (R13). This standard is only the token.

**One idea:** each side issues its own token, and the contract is written once so both sides' tests check the same wall. A token is valid on one side only. No fixture in section 4 may ever be accepted by an app on the other side.

## 1. The token

A signed JSON Web Token. Each side has its own issuer, its own keys and its own audiences. Names in `<>` are set in that side's config, never in this document.

| Part | Rule |
|---|---|
| `alg` (header) | One algorithm, `ES256`, pinned by the app. Anything else is refused, including `none` and any symmetric algorithm. (Choice of ES256 is for Jon to confirm.) |
| `kid` (header) | Required. Must name a key in the app's own side key set. A token with an embedded key or a key address in its header (`jwk`, `jku`, `x5u`) is refused. |
| `iss` | The side's identity origin, `<ose-issuer>` or `<ow-issuer>`. An app accepts exactly one issuer. |
| `aud` | One string, exactly one app: OSE side `ose`; OW side `ow`, `oa` or `osr`. An array is refused. |
| `sub` | The opaque id: 128 random bits, hex, one per person per side. Never an email, name or anything derived from one. Different on each side. |
| `brand` | One brand id, or absent (a person with no brand). Never a list. |
| `role` | One of `admin`, `junior_admin`, `read_only`, for that brand. Never `super_admin`: staff do not sign in through this token. Absent when there is no brand. |
| `designations` | OW side only; an array of `contributor`, `creator`, `dj`. Person-level, not brand-scoped. Absent on the OSE side. |
| `iat`, `nbf`, `exp` | `exp - iat` is 600 seconds or less. `nbf` is not after `exp`. |
| `jti` | Required, unique per token. |
| anything else | Refused. The token holds exactly the parts above and nothing more. |

Also required of the issuer: no token, session id or opaque id in any log (R9).

## 2. What an app does, in this order

1. Read the header; refuse any header that breaks the `alg` or `kid` rule above.
2. Verify the signature with the key named by `kid`, from the app's own side key set at its pinned address (and no other source).
3. Check `iss`, `aud`, `nbf`, `exp` and the 600-second limit against the current time.
4. Refuse any claim outside section 1, and any value outside the sets named there.
5. Check the "tokens valid after" time for `sub` (R1): a token issued (`iat`) before it is refused. The check runs on every request; a cached answer is at most 60 seconds old.
6. On any by-id request, compare `brand` to the request's brand and refuse a mismatch (R10).

A refusal says only that the token is not accepted, never which rule failed.

## 3. Keys

Each side has its own signing secret and custody. Keys rotate with an overlap: during it, tokens signed by the old and the new key both verify; after it, the old key's tokens are refused. An app never loads the other side's keys.

## 4. Fixtures

Both sides' tests load these cases and sign each with the named test key. `now` is fixed so results never depend on a clock. Test keys: `ow-1` and `ow-2` (OW side, overlap pair), `ose-1` (OSE side), `attacker-1` (a key in neither set). The `expect` field is what an app **on the named side** must do.

The cases are the fenced block below, between the markers `# fixtures:begin` and `# fixtures:end`. A spoke's test extracts that block.

```yaml
# fixtures:begin
now: 1800000000          # fixed time used by every case
fixtures:
  # ---- accepted ----
  - {id: ow_valid_admin,        side: ow,  key: ow-1, header: {alg: ES256, kid: ow-1}, claims: {iss: ow-issuer, aud: ow, sub: "a1b2c3d4e5f60718293a4b5c6d7e8f90", brand: brand-a, role: admin, iat: 1799999900, nbf: 1799999900, exp: 1800000400, jti: j1}, request_brand: brand-a, expect: accept}
  - {id: ow_valid_no_brand,     side: ow,  key: ow-1, header: {alg: ES256, kid: ow-1}, claims: {iss: ow-issuer, aud: ow, sub: "0f1e2d3c4b5a69788796a5b4c3d2e1f0", designations: [contributor, creator], iat: 1799999900, nbf: 1799999900, exp: 1800000400, jti: j2}, expect: accept}
  - {id: ose_valid_junior,      side: ose, key: ose-1, header: {alg: ES256, kid: ose-1}, claims: {iss: ose-issuer, aud: ose, sub: "11223344556677889900aabbccddeeff", brand: brand-a, role: junior_admin, iat: 1799999900, nbf: 1799999900, exp: 1800000400, jti: j3}, request_brand: brand-a, expect: accept}
  - {id: ow_overlap_old_key,    side: ow,  key: ow-1, key_state: overlap, header: {alg: ES256, kid: ow-1}, claims: {iss: ow-issuer, aud: ow, sub: "a1b2c3d4e5f60718293a4b5c6d7e8f90", brand: brand-a, role: read_only, iat: 1799999900, nbf: 1799999900, exp: 1800000400, jti: j4}, request_brand: brand-a, expect: accept}
  - {id: ow_overlap_new_key,    side: ow,  key: ow-2, key_state: overlap, header: {alg: ES256, kid: ow-2}, claims: {iss: ow-issuer, aud: ow, sub: "a1b2c3d4e5f60718293a4b5c6d7e8f90", brand: brand-a, role: read_only, iat: 1799999900, nbf: 1799999900, exp: 1800000400, jti: j5}, request_brand: brand-a, expect: accept}
  # ---- refused: header and signature ----
  - {id: alg_none,              side: ow,  key: none,  header: {alg: none}, base: ow_valid_admin, expect: reject}
  - {id: alg_hs256_key_confusion, side: ow, key: ow-1-public-as-secret, header: {alg: HS256, kid: ow-1}, base: ow_valid_admin, expect: reject}
  - {id: header_embedded_key,   side: ow,  key: attacker-1, header: {alg: ES256, kid: ow-1, jwk: embedded}, base: ow_valid_admin, expect: reject}
  - {id: header_key_address,    side: ow,  key: attacker-1, header: {alg: ES256, kid: ow-1, jku: "https://attacker.example/keys"}, base: ow_valid_admin, expect: reject}
  - {id: unknown_kid,           side: ow,  key: attacker-1, header: {alg: ES256, kid: unknown}, base: ow_valid_admin, expect: reject}
  - {id: wrong_signing_key,     side: ow,  key: attacker-1, header: {alg: ES256, kid: ow-1}, base: ow_valid_admin, expect: reject}
  - {id: overlap_ended_old_key, side: ow,  key: ow-1, key_state: after_overlap, header: {alg: ES256, kid: ow-1}, base: ow_valid_admin, expect: reject}
  # ---- refused: issuer, audience, time ----
  - {id: wrong_issuer,          side: ow,  key: ow-1, base: ow_valid_admin, claims_set: {iss: other-issuer}, expect: reject}
  - {id: wrong_audience,        side: ow,  key: ow-1, base: ow_valid_admin, claims_set: {aud: oa}, app: ow, expect: reject}
  - {id: audience_array,        side: ow,  key: ow-1, base: ow_valid_admin, claims_set: {aud: [ow, oa]}, expect: reject}
  - {id: expired,               side: ow,  key: ow-1, base: ow_valid_admin, claims_set: {exp: 1799999999}, expect: reject}
  - {id: not_yet_valid,         side: ow,  key: ow-1, base: ow_valid_admin, claims_set: {nbf: 1800000100}, expect: reject}
  - {id: lifetime_too_long,     side: ow,  key: ow-1, base: ow_valid_admin, claims_set: {iat: 1799999900, exp: 1800000501}, expect: reject}
  - {id: missing_jti,           side: ow,  key: ow-1, base: ow_valid_admin, claims_remove: [jti], expect: reject}
  # ---- refused: the two sides never mix ----
  - {id: ose_token_on_ow,       side: ow,  key: ose-1, header: {alg: ES256, kid: ose-1}, base: ose_valid_junior, app: ow, expect: reject}
  - {id: ow_token_on_ose,       side: ose, key: ow-1,  header: {alg: ES256, kid: ow-1}, base: ow_valid_admin, app: ose, expect: reject}
  - {id: forged_matching_audience_on_ow, side: ow, key: ose-1, header: {alg: ES256, kid: ow-1}, base: ow_valid_admin, expect: reject}
  - {id: forged_matching_audience_on_ose, side: ose, key: ow-1, header: {alg: ES256, kid: ose-1}, base: ose_valid_junior, expect: reject}
  # ---- refused: contents ----
  - {id: extra_claim_email,     side: ow,  key: ow-1, base: ow_valid_admin, claims_add: {email: someone@example.com}, expect: reject}
  - {id: extra_claim_name,      side: ow,  key: ow-1, base: ow_valid_admin, claims_add: {name: Someone}, expect: reject}
  - {id: extra_claim_tier,      side: ow,  key: ow-1, base: ow_valid_admin, claims_add: {tier: paid}, expect: reject}
  - {id: extra_claim_count,     side: ose, key: ose-1, base: ose_valid_junior, claims_add: {events_attended: 7}, expect: reject}
  - {id: brand_list,            side: ow,  key: ow-1, base: ow_valid_admin, claims_set: {brand: [brand-a, brand-b]}, expect: reject}
  - {id: super_admin_role,      side: ow,  key: ow-1, base: ow_valid_admin, claims_set: {role: super_admin}, expect: reject}
  - {id: unknown_role,          side: ose, key: ose-1, base: ose_valid_junior, claims_set: {role: owner}, expect: reject}
  - {id: unknown_designation,   side: ow,  key: ow-1, base: ow_valid_no_brand, claims_set: {designations: [curator]}, expect: reject}
  - {id: designations_on_ose,   side: ose, key: ose-1, base: ose_valid_junior, claims_add: {designations: [dj]}, expect: reject}
  - {id: sub_is_email,          side: ow,  key: ow-1, base: ow_valid_admin, claims_set: {sub: someone@example.com}, expect: reject}
  # ---- refused: request context ----
  - {id: brand_mismatch,        side: ow,  key: ow-1, base: ow_valid_admin, request_brand: brand-b, expect: reject}
  - {id: revoked_by_valid_after, side: ow, key: ow-1, base: ow_valid_admin, valid_after: 1799999950, expect: reject}
  - {id: not_revoked_before_stamp, side: ow, key: ow-1, base: ow_valid_admin, valid_after: 1799999800, request_brand: brand-a, expect: accept}
# fixtures:end
```

How to read a case: `base` means "start from that case's claims, then apply `claims_set` (replace), `claims_add` (add) or `claims_remove`". A case with a `key` other than the named side's current key is signed by that key, so the signature check is what refuses it. A case with `app` names which app on the side receives it. A case with no `request_brand` is checked without a brand comparison.

## 5. How a spoke uses it

- The identity service's tests mint every case and check that its own verifier gives the stated result. Each side's app tests do the same with its own side's keys.
- A new claim, role, designation or audience is added here first, in a human-reviewed OCR-docs PR, with its fixture. A spoke adds no claim of its own.
- Born red: before a verifier is trusted, each refusal case is watched failing against a verifier with that one check removed.
- Number in this document: 36 fixtures. Method: parse the fenced block as YAML and count `fixtures` (6 accepted, 30 refused).

## 6. Open points for Jon

- Whether `ES256` is the right pinned algorithm for both sides.
- Whether 128 random bits is the right `sub` length.
