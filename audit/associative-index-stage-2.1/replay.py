#!/usr/bin/env python3
"""Replay bounded diagnostics against pinned, unmodified Interal inputs."""

import argparse
import hashlib
import json
from pathlib import Path
import resource
import subprocess
import sys
import tempfile
import time
import zipfile


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def run_measured(arguments):
    start = time.perf_counter()
    result = subprocess.run(arguments, capture_output=True, text=True)
    return {
        "exit": result.returncode,
        "elapsed_s": round(time.perf_counter() - start, 4),
        "peak_rss_kib": resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss,
        "stdout_tail": result.stdout.splitlines()[-20:],
        "stderr_tail": result.stderr.splitlines()[-20:],
    }


def invoke(arguments):
    # Each probe gets a fresh resource counter. The reported RSS unit is Linux KiB.
    result = subprocess.run(
        [sys.executable, __file__, "--measure", *arguments],
        capture_output=True, text=True, check=True,
    )
    return json.loads(result.stdout)


def tree(directory):
    return {
        path.relative_to(directory).as_posix(): sha256(path)
        for path in sorted(directory.rglob("*")) if path.is_file()
    }


def inspect_etalon(archive):
    with zipfile.ZipFile(archive) as contents:
        manifest = json.loads(contents.read("MANIFEST_SHA256.json"))
        if isinstance(manifest, dict) and "files" in manifest:
            manifest = manifest["files"]
        if isinstance(manifest, list):
            manifest = {row["path"]: row["sha256"] for row in manifest}
        differences = []
        for name, expected in manifest.items():
            if isinstance(expected, dict):
                expected = expected["sha256"]
            with contents.open(name) as stream:
                actual = hashlib.file_digest(stream, "sha256").hexdigest()
            if actual != expected:
                differences.append(name)
        report = json.loads(contents.read("independent-decisions/report.json"))
        return {"sha256": sha256(archive), "checked": len(manifest),
                "differences": differences, "decision_report": report}


def replay():
    source = Path("associativvordes/frequency lists/de/dlexdb.lemma.cleaned_ipm6.json")
    frequency_root = source.parent.parent
    args = [
        "node", "scripts/build-associative-candidate-index.mjs",
        "--languages=de", f"--input-root={frequency_root}", f"--source-file={source.name}",
    ]
    output = {
        "source": str(source), "source_bytes": source.stat().st_size,
        "source_sha256": sha256(source), "runs": {},
    }
    with tempfile.TemporaryDirectory(prefix="interal-stage21-") as scratch:
        for label, limit in (("a", 10000), ("b", 10000), ("scale", 40000)):
            directory = Path(scratch) / label
            measurement = invoke([*args, f"--max-records={limit}", f"--output-root={directory}"])
            files = tree(directory)
            manifest_path = directory / "manifest.json"
            if manifest_path.is_file():
                manifest = json.loads(manifest_path.read_text())
                measurement["manifest_keys"] = sorted(manifest)
                measurement["language"] = manifest["languages"]["de"]
                manifest.pop("generated_at", None)
                canonical = json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode()
                measurement["manifest_without_timestamp"] = hashlib.sha256(canonical).hexdigest()
                measurement["output_bytes"] = sum(
                    path.stat().st_size for path in directory.rglob("*") if path.is_file()
                )
            measurement.update(limit=limit, file_count=len(files))
            measurement["payload_sha256"] = hashlib.sha256(
                json.dumps(files, sort_keys=True, separators=(",", ":")).encode()
            ).hexdigest()
            output["runs"][label] = measurement
            if label == "a":
                first = files
            if label == "b":
                output["different_files"] = [
                    name for name in sorted(first.keys() | files.keys())
                    if first.get(name) != files.get(name)
                ]
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--etalon", type=Path)
    parser.add_argument("--skip-build", action="store_true")
    args = parser.parse_args()
    result = {
        "commit": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
        "node": subprocess.check_output(["node", "--version"], text=True).strip(),
        "python": sys.version.split()[0],
        "frequency_files": tree(Path("associativvordes/frequency lists")),
        "selected_hashes": {},
    }
    for name in (
        "package-lock.json", "vercel.json", "associativvordes/script.js",
        "associativvordes/family-index-v5/manifest.json",
        "associativvordes/family-index-v5/repository-provenance.json",
        "associativvordes/search-index/manifest.json",
        "associativvordes/js/config-frequency-sources.js",
        "data/morphology-evidence/sources/source-lock.json",
        "audit/associative-family-v5-baseline/SOURCE-LOCK.json",
    ):
        path = Path(name)
        if path.is_file():
            result["selected_hashes"][name] = sha256(path)
    if not args.skip_build:
        result["replay"] = replay()
    if args.etalon:
        result["etalon"] = inspect_etalon(args.etalon)
    print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
    if result.get("etalon", {}).get("differences"):
        raise SystemExit(1)
    if any(run["exit"] for run in result.get("replay", {}).get("runs", {}).values()):
        raise SystemExit(1)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--measure"]:
        print(json.dumps(run_measured(sys.argv[2:])))
    else:
        main()
