"""Resumable experimental file-based verifier; never declares stage acceptance or pushes."""
from __future__ import annotations

import argparse
import concurrent.futures
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parent
PACK = ROOT / "closeout-replay-20261206"
OUTPUTS = ("index.sqlite", "remaining.jsonl.gz", "rank/receipt.json",
           "rank/heritage-rank-scenarios.json", "rank/model-audit.jsonl.gz",
           "rank/pending-ranking-impact.jsonl.gz", "plan/plan.json", "plan/work.jsonl.gz",
           "frequency-batch-ledger.json")

def digest(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()

def fingerprints(inputs: list[Path]) -> dict[str, dict[str, str]]:
    # Pinned evidence files are discovered from the replay and its reviewed batch manifest.
    # Exclude generated status summaries so validation/reporting cannot wake a duplicate build.
    runner = ROOT / "replay_stage643_closeout.sh"
    evidence = {runner, PACK / "model-packets.tsv",
                ROOT / "cross-source-model-frontier-ranking.jsonl.gz",
                ROOT / "owner-model-review.jsonl.gz",
                ROOT / "restore_stage643_locked_projection.py",
                ROOT / "apply_stage643_verified_increment.py", Path(__file__).resolve()}
    for name in re.findall(r'["\x27]\$pack/([\w.-]+\.(?:json|gz|py|tsv))["\x27]', runner.read_text()):
        path = PACK / name
        evidence.update([path] if path.exists() else PACK.glob(name + ".part-*"))
    for pattern in ("itwac-replay189-math-contextual-floors.jsonl.gz.part-*", "itwac-replay187-math-contextual-floors.jsonl.gz.part-*", "bnc-five-round-before-lookup.json.gz.part-*", "itwac-replay182-contextual-floors.jsonl.gz.part-*", "es-corpes-curated-combined-179.jsonl.gz.part-*", "bnc-six-document-floors.json.gz.part-*", "fr-mass-curated-polysemy-and-contextualiser.jsonl.gz.part-*", "fr-mass-strict-and-display.jsonl.gz.part-*", "sharoff-exact-remaining-nouns-and-verbs.jsonl.gz.part-*", "dlexdb-v2-eighteen-broad-evidence.json.gz.part-*", "ruwac-exact-adjectives.jsonl.gz.part-*", "fr-ipm-exact.jsonl.gz.part-*", "es-ipm-exact.jsonl.gz.part-*",
                    "ru-ipm-exact.jsonl.gz.part-*", "newmodel-documentary-frontier-overlay.jsonl.gz.part-*", "four-lane-documentary-overlay.jsonl.gz.part-*", "extended-corpus-ceilings.jsonl.gz.part-*", "stage643-itwac-exact-5.jsonl.gz.part-*", "stage643-itwac-exact-6.jsonl.gz.part-*", "stage643-itwac-exact-fused.jsonl.gz.part-*", "stage643-itwac-exact-8.jsonl.gz.part-*"):
        evidence.update(PACK.glob(pattern))
    for line in (PACK / "model-packets.tsv").read_text().splitlines():
        _, name = line.split("\t")
        path = PACK / name
        parts = [path] if path.exists() else list(PACK.glob(name + ".part-*"))
        if not parts:
            raise FileNotFoundError(name)
        evidence.update(parts)
    frequency_manifest = PACK / "frequency-batch-ledger-20261206.json"
    if frequency_manifest.name in runner.read_text():
        ledger = json.loads(frequency_manifest.read_text())
        for batch in ledger['batches']:
            p = batch['delta']
            if not re.fullmatch(r'[0-9a-z_-]+(?:\.[0-9a-z_-]+)*\.gz', p):
                raise ValueError("invalid frequency evidence file")
            files = [PACK / p] if batch['kind'] == 'single' else sorted(PACK.glob(p + ".part-*"))
            if not files or not all(f.is_file() for f in files):
                raise FileNotFoundError(p)
            evidence.update(files)
    # Include code and compressed recovery dependencies, but not generated checkpoint reports.
    evidence.update(ROOT.glob("*.py"))
    evidence.update(ROOT.glob("*.b64.txt"))
    evidence.update(ROOT.glob("*.json.gz"))
    evidence.update(ROOT.glob("*.jsonl.gz"))
    evidence.update(PACK.glob("*.py"))
    return {"build": {str(p.relative_to(ROOT)): digest(p) for p in sorted(evidence)},
            "inputs": {str(i): digest(p) for i, p in enumerate(inputs)}}

def run(inputs: list[Path], journal: Path, first: Path, second: Path) -> dict:
    journal.parent.mkdir(parents=True, exist_ok=True)
    with journal.with_suffix(".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        pins = fingerprints(inputs)
        fingerprint = hashlib.sha256(json.dumps(pins, sort_keys=True).encode()).hexdigest()
        if journal.exists():
            previous = json.loads(journal.read_text())
            if previous["fingerprint"] == fingerprint:
                previous_dir = Path(previous["builds"][0])
                if all((previous_dir / f).exists() and digest(previous_dir / f) == h
                       for f, h in previous["output_sha256"].items()):
                    return previous | {"unchanged": True, "no_progress_is_not_acceptance": True}
        def verify_build(target: Path) -> None:
            marker = target.with_name(target.name + ".input.sha256")
            if target.exists():
                if not marker.exists() or marker.read_text().strip() != fingerprint:
                    raise RuntimeError(f"Existing replay is not pinned to these inputs: {target}")
                return
            marker.write_text(fingerprint + "\n")
            with target.with_name(target.name + ".cycle.log").open("wb") as stream:
                subprocess.run(["bash", str(ROOT / "replay_stage643_closeout.sh"),
                                *map(str, inputs), str(target)], check=True, stdout=stream, stderr=subprocess.STDOUT)
        with concurrent.futures.ThreadPoolExecutor(2) as pool:
            list(pool.map(verify_build, (first, second)))
        if fingerprints(inputs) != pins:
            raise RuntimeError("Inputs changed during replay: keeping the prior verified checkpoint")
        hashes = {f: digest(first / f) for f in OUTPUTS}
        if any(digest(second / f) != h for f, h in hashes.items()):
            raise RuntimeError("Independent replay differs: keeping the prior verified checkpoint")
        rank = json.loads((first / "rank/receipt.json").read_text())
        plan = json.loads((first / "plan/plan.json").read_text())
        if not hashes["index.sqlite"] == rank["inputs"]["index"] == plan["index_sha256"]:
            raise RuntimeError("The plan and ranking are not tied to the verified SQLite")
        result = {"fingerprint": fingerprint, "input_fingerprints": pins, "builds": [str(first), str(second)],
                  "output_sha256": hashes, "open_records": plan["queue_rows"],
                  "global_certifications": rank["counts"]["globally_certified"],
                  "stage_acceptance": "not_decided_by_replay", "unchanged": False,
                  "no_progress_is_not_acceptance": True}
        with tempfile.NamedTemporaryFile(mode="w", dir=journal.parent, delete=False) as tmp:
            json.dump(result, tmp, sort_keys=True, indent=2)
            tmp.write("\n")
            tmp.flush()
            os.fsync(tmp.fileno())
        os.replace(tmp.name, journal)
        return result

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", nargs=5, type=Path)
    parser.add_argument("journal", type=Path)
    parser.add_argument("first_replay", type=Path)
    parser.add_argument("second_replay", type=Path)
    args = parser.parse_args()
    print(json.dumps(run([p.resolve() for p in args.inputs], args.journal.resolve(),
                         args.first_replay.resolve(), args.second_replay.resolve()), sort_keys=True))
