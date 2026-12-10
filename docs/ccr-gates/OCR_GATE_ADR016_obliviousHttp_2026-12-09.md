# CCR Gate Review: ADR-016 Oblivious HTTP and the outside-hosts register

> **Verdict:** **HELD.** The documents now say only what the code supports, and the register has checks that fail on faults. Cumulative score is under the 95% gate because of two things only Matt can settle: whether to spend on the gateway and relay before anything attendee-facing can use them, and four brain or governance edits that are his. Holds are in section F.
> **Reviewed:** 2026-12-09
> **Reviewer:** CCR run, three loops, scrum lenses: Dr of Security, drift auditor, backend architect, SDET/SRE, product owner, QA automation, architect.
> **Method:** each lens read the repos read-only (OCR-docs on the PR 241 branch, ourSharedEvents on main). Findings that changed the documents were re-checked by the lead against the code before being written in (greps are quoted in PR 241).

## A. Scope

ADR-016 (Proposed), `ocr-docs-brain/outside-hosts.yaml`, its level 2 checks, the ADR-017 and ADR-018 wording that cites the Fastly exception, and the OSE stand-in tests. No OSE shim or gateway code exists, by design.

## B. Loop 1, Critical: invariants, documentation, code

| Pass | Lens scores | What was found |
|------|-------------|----------------|
| First | 50 (security), 35 (drift), 25 to 45 (backend) | Check-in listed as covered but it needs the `ose_anon` cookie and has no replay protection (`forms.ts` 449-482). Every limiter keys on the IP header. QR scan is a first page load. Register described rules but enforced nothing. Stale tense. Invariant 3 wording narrowed to fit the code. |
| Second | 53, 65, 65 | The vote pass is minted at `/q` over HTTPS with a stable per-voter key, so a vote over OHTTP is matchable to the `/q` IP by the operator that runs the gateway. Limiter wording was wrong. IP reads were undercounted. No attendee page calls the map API. |
| Third (strict) | 90 on verified items, 95 after the last two fixes and the lead's own check of the OSE claims | Remaining items were wording. |

**Loop 1 final: 95.** One verifier could not read across repos, so the lead ran the OSE greps and confirmed: seven files read the IP header, no page calls `/api/v2/events/map`, and `/api/v2/events` is fetched only by display, poster and shared-report.

## C. Loop 2, Conservative: CI/CD, test pyramid, smallest honest version

- **CI/pyramid lens: 95.** `brain-validate.yml` runs the brain pyramid on `ocr-docs-brain/**` and `docs/adr/**`, for pull requests and for main. The OSE stand-in spec is named by the mobile workflow, so it counts.
- **Product-owner lens: 40.** Phase 1 (map and events reads) protects almost no attendee traffic, so paying for Cloudflare's gateway add-on and the Fastly agreement before a credential issued over OHTTP exists buys little. This is a decision, not a defect. Recommended plan: accept the direction, spend nothing until the later credential ADR is accepted and a limiter design exists, then buy.

**Loop 2: 67.5 (mean).**

## D. Loop 3, Recursive: test results, reporting, shared brain

- **Reporting lens: 70 before fixes.** No durable record of born-red for the new checks; no readable report; no check that a live row rests on an Accepted ADR. Fixed in this PR: this worksheet, a plain-words step summary in `brain-validate.yml`, and the check `outside_host_built_rests_on_accepted_adr`. Projected after fixes: 100 minus the unreviewed workflow change.
- **Brain lens: 61.** Open items, all outside this PR or Matt's: the 27 Nov rule lives only in ADR-016 and the register (no invariant, no VISION line); no GDPR standard exists though the register says it serves as the processor list; OSE `AGENTS.md` invariant 3 says no `CF-IP*` header is read while seven files read one; bare "ADR-016" in two OSE test comments; spokes carry no outside-hosts pointer. Six role cards are stale in `check-role-cards.mjs --strict` (not caused by this work).

## E. Born-red evidence (planted fault, `[FAIL]` line seen, fault removed)

1. A row with `status: built` and agreement "Not yet: data processing agreement..." gave `[FAIL] outside_host_built_has_agreement:fastly-ohttp-relay`.
2. A reference to `ADR-999` gave `[FAIL] outside_host_reference_exists:stripe-payments:ADR-999 no such ADR file`.
3. Agreement text "Waiting. Not yet: closed beta..." on a built row, then "TBD with sales; closed beta..." gave `[FAIL] outside_host_built_has_agreement:cloudflare-ohttp-gateway`.
4. Fastly relay set to `built` with a made-up signed agreement gave `[FAIL] outside_host_built_rests_on_accepted_adr:fastly-ohttp-relay:ADR-016 ADR-016 is Proposed`. This check also caught a real mistake: the Cloudflare edge row cited ADR-016 although it long predates it, so it now cites ADR-008.

Result with the real file: level 2 is 1609 pass, 0 fail; the whole pyramid is 10 of 10 levels (`python3 ocr-docs-brain/tests/run_all.py`).

## F. Holds that convert HELD to PASS

1. **Matt decides the spend plan** (product-owner finding). Recommended: no gateway or relay spend until the credential ADR is accepted and a limiter design exists; keep the Fastly inquiry open, it costs nothing.
2. **Matt reviews the four brain and governance edits** he owns: one invariant or standard for the outside-host rule; one VISION line; a GDPR processor-list pointer in the standards index; outside-hosts pointer lines in the spokes' `CLAUDE.md` and OSE `AGENTS.md`, plus the invariant 3 rewording in `AGENTS.md` (needs 5+ loops and a human gate per its own rules).
3. **Small OSE change** (no Matt needed beyond the normal chain): "OCR-docs ADR-016" in `tests/playwright/vote-network-conditions.spec.ts` line 4 and `helpers/network-profiles.ts` line 11.
4. **A human reviews PR 241** (governance edit; CI is green but that is not review).
5. **Nice to have:** an OSE test that scans pages or the CSP for outside hosts, which would turn the register's rule into a check.
