# Stage 6.4.3: EN/DE/RU national morphology checkpoint

Development only; not stage acceptance. Input branch checkpoint:
`d0f591c4af9229902e38e119c0b2849d6386dd5c`. Both projections use their
own input and output checksums. No changes to normative data, memberships,
models, frequency observations, scores or ranked representatives in this
increment.

## Verified changes

- All 36 frozen residual scopes and 23 original archive entries reconciled
  into separate SQLite tables. Fifteen exact owner-resolved scopes already
  had live canonical bindings (EN 12 / DE 2 / RU 1). Twelve archive entries
  are completely covered by those live bindings, six have no active work
  for the preserved hold/exclusion/identity, and five still have genuine
  historical alternatives. No scope was admitted by skipping the hold.
- All existing active memberships, 1510/1358/846, already have a binding.
  Canonical ranked models are 752/543/400. Raw EN model records number 753
  because the pinned ranking already merges the exact Latin uerax/verax alias
  while retaining both original IDs.
- The full national recorded queue contains 4037 distinct relational keys
  in both projections together. Original rows are retained separately, even
  where a diagnostic key has multiple origin/ordinal histories. Across both
  lanes the literal source search sees 3368 EN, 454 DE and 20 RU word/POS
  targets, with unknown POS explicitly flagged. These are lookup targets,
  not certified lexemes, families, candidates or findings.
- All 86 main-lane internal links (19 exact scopes) joined to the current
  research evidence. This includes 10 incidences of exact prior exclusion,
  not a batch re-opening or downstream rank change.
- First external increment retained 160 EN main / 108 conditional exact
  evidence links plus DE 17/6 and RU 3/1 documented formations and RU 2/2
  exact wrong-model links. These certify the cited readings only. They are
  neither authorized admissions nor proof that unresolved homonyms do not
  exist. The four exact FEW historical reviews are separate immutable notes.
- All 58 original tables were independently compared record by record after
  reconciliation, including the partition and all 56,650 source pairs.
  Source observations retain the pinned 23 lists / 8,250,110 rows.
  No corpus scans for IPM were repeated, and no new membership required
  recomputation in this increment.

## Reproduce

Use Python with SQLite 3.46.1 for byte-identical page layout. Work in a
directory with `current/{less,cond}/index.sqlite` and `pos/queue-{less,cond}`
from the predecessor (frontier archive + POS replay kit).
Exact baseline hashes are enforced. Keep archives separate. With this
directory as cwd, store this checkout folder in `national`:

1. Run `python3 national/reconcile_national_formation.py less current/less/index.sqlite national/apply-less.json --apply national/less/index.sqlite`;
   repeat for `cond`. Omit `--apply` for the dry receipt.
2. Run `python3 national/audit_national_formation.py current/less/index.sqlite national/less/index.sqlite national/apply-less.json`;
   repeat for `cond`. Compare the attached audit receipts. The two
   independent reconciliations produced identical SQLite bytes for each lane.
3. Run `python3 national/integrate_national_competitor_evidence.py national/less/index.sqlite less national/first-cycle/reviewed-en.jsonl pos/queue-less/remaining-recorded-competitors.jsonl.gz EN_DUMP receipt-less.json --exclusions OWNER_EXCLUSION_PACKETS --apply national/first-cycle/less/index.sqlite`;
   repeat for `cond`. Supply the pinned EN Wiktextract gzip and both
   historical exclusion packs (`owner-exact-model-decisions*exclusions.jsonl.gz`).
4. Run `python3 national/integrate_national_supplement.py --root . --de-dump DE_DUMP --ru-dump RU_DUMP --packet-dir national/first-cycle --few-pages FEW_IMAGE_DIRECTORY --exclusions OWNER_EXCLUSION_PACKETS --replay --keep OUTPUT_DIR`.
   DE comes from pinned artifact 15495619991. Required FEW page links and
   SHA-256 are in the historical receipt; downloaded scans are not
   included here. Omit `--keep` to validate without saving the derived copies.
5. The census and internal link reports are reproducible with
   `competitor_census.py` and `internal_national_evidence.py`. Run
   `python3 -m unittest discover -s national -p 'test*.py' -v` from the
   baseline root. The production engine was not modified.

The evidence ledger is a checkpoint, not a basis for clearing remaining
competitors or selecting winners wholesale. Another required step is to
distinguish exact admissible lexical identities from unresolved readings
before transferring new cases to frequency/rank. Never use corpus absence
from an incomplete source as a rejection.
