#!/usr/bin/env python3
"""Count immutable v5 shards without importing the original dictionary."""

from collections import Counter
import gzip
import json
from pathlib import Path
import resource
import time


def main():
    started = time.perf_counter()
    root = Path("associativvordes/family-index-v5")
    manifest = json.loads((root / "manifest.json").read_bytes())
    family_sources = Counter()
    alias_fanout = Counter()
    members = Counter()
    total_bytes = 0
    files = 0
    for path in sorted(root.rglob("*.json.gz")):
        relative = path.relative_to(root)
        total_bytes += path.stat().st_size
        files += 1
        with gzip.open(path, "rb") as stream:
            data = json.load(stream)
        if relative.parts[0] == "families":
            family_sources.update(row.get("source") or "unknown" for row in data.values())
        elif relative.parts[0] == "aliases":
            alias_fanout.update(map(len, data.values()))
        else:
            members[relative.parts[1]] += sum(len(rows) for rows in data.values())
    print(json.dumps({
        "version": manifest["version"], "files": files, "compressed_bytes": total_bytes,
        "families": sum(family_sources.values()), "family_sources": dict(family_sources),
        "aliases": sum(alias_fanout.values()), "alias_fanout_histogram": dict(alias_fanout),
        "aliases_above_runtime_limit": sum(n for k, n in alias_fanout.items() if k > 25),
        "memberships_total": sum(members.values()), "memberships_language": dict(members),
        "elapsed_s": round(time.perf_counter() - started, 3),
        "peak_rss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
    }, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
