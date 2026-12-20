#!/usr/bin/env python3
"""Verify the downloadable release and reproduce its standalone frequency JSON."""
import argparse
import csv
import hashlib
import io
import json
from collections import Counter, defaultdict
from pathlib import Path
import tempfile
import zipfile


def sha(data):
    return hashlib.sha256(data).hexdigest()


def ipm(n, denom):
    micros, rem = divmod(n * 10**12, denom)
    micros += int(2 * rem > denom or (2 * rem == denom and micros % 2 == 1))
    return f"{micros // 10**6}.{micros % 10**6:06d}"


def exact_record(data, rec):
    if (len(data), sha(data)) != (rec['bytes'], rec['sha256']):
        raise ValueError(f"Hash or size mismatch for {rec.get('file', 'archive member')}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", nargs="?", type=Path, default=Path(__file__).parent)
    parser.add_argument("--full-profiles", action="store_true", help="Check all compressed source/genre rows (requires the zstandard module).")
    parser.add_argument("--output", type=Path, help="Optionally write the verified full ZIP here (will not overwrite).")
    args = parser.parse_args()
    base = args.directory
    release = json.loads((base / "RELEASE_PARTS.json").read_bytes())
    meta = json.loads((base / "STAGE8_EXPORT_MANIFEST.json").read_bytes())
    d = meta["opportunities_and_list"]["IPM_denominator_excluding_PUNCT_and_SYM"]
    with tempfile.TemporaryFile() as temp:
        for i, part in enumerate(release["parts"], 1):
            if part["file"] != f"archive/part-{i:02d}.bin":
                raise ValueError("Unexpected archive part kind or ordering")
            b = (base / part["file"]).read_bytes()
            exact_record(b, part)
            temp.write(b)
        temp.seek(0)
        exact_record(temp.read(), release["archive"])
        temp.seek(0)
        with zipfile.ZipFile(temp) as z:
            p = json.loads(z.read("STAGE8_EXPORT_MANIFEST.json"))
            if p != meta:
                raise ValueError("Standalone manifest and archive manifest differ")
            if set(z.namelist()) != (set(release["member_sha256"]) | {"SHA256SUMS"}) or len(set(z.namelist())) != len(z.namelist()):
                raise ValueError("Unexpected archive members")
            expected = "".join(f"{r['sha256']}  {f}\n" for f, r in sorted(release["member_sha256"].items()))
            if z.read("SHA256SUMS") != expected.encode():
                raise ValueError("Invalid archive checksum list")
            for f, rec in release["member_sha256"].items():
                exact_record(z.read(f), rec)
            src = defaultdict(dict)
            with io.TextIOWrapper(z.open("accepted-lemma-pos.tsv"), encoding="utf-8") as tsv:
                for r in csv.DictReader(tsv, delimiter="\t"):
                    l, pos, cnt = r["lemma"], r["upos"], int(r["count"])
                    if cnt <= 0 or r["ipm"] != ipm(cnt, d) or pos in src[l]:
                        raise ValueError("Invalid lemma/UPOS row")
                    src[l][pos] = cnt
            ordered = sorted(src, key=lambda l: (-max(src[l].values()), l))
            reconstructed = "{\n" + ",\n".join(
                f"  {json.dumps(str(i))}: {{{json.dumps(l, ensure_ascii=False)}: {ipm(max(src[l].values()), d)}}}"
                for i, l in enumerate(ordered, 1)
            ) + "\n}\n"
            f = "english_mixed.lemma.cleaned_ipm6.json"
            if reconstructed.encode() != z.read(f) or reconstructed.encode() != (base / f).read_bytes():
                raise ValueError("The frequency list does not match the independent aggregate reconstruction")
            count = 0
            with io.TextIOWrapper(z.open("accepted-headwords.tsv"), encoding="utf-8") as tsv:
                for r in csv.DictReader(tsv, delimiter="\t"):
                    l = ordered[count]
                    totals = src[l]
                    n, m = sum(totals.values()), max(totals.values())
                    tied = "|".join(sorted(pos for pos, k in totals.items() if k == m))
                    if (r["lemma"], int(r["count"]), r["ipm"], r["dominant_upos"], int(r["dominant_count"]), r["dominant_ipm"]) != (l, n, ipm(n,d), tied, m, ipm(m,d)):
                        raise ValueError("Headword table mismatch")
                    count += 1
            q = meta["opportunities_and_list"]
            pol = sum(len(v) for v in src.values())
            n = sum(sum(v.values()) for v in src.values())
            if (count, len(src), pol, n) != (q["accepted_lemmas"], q["accepted_lemmas"], q["lemma_POS_pairs"], q["dictionary_confirmed_numerator"]):
                raise ValueError("Wrong number of rows or lexical matches")
            stats = json.loads(z.read("subcorpus-statistics.json"))
            if (sum(stats["denominators"]["source"].values()), sum(stats["denominators"]["genre"].values())) != (d, d):
                raise ValueError("Denominators do not reconcile")
            checked = 0
            if args.full_profiles:
                import zstandard
                totals = Counter()
                rows = Counter()
                previous = None
                with z.open("profiles-by-genre-source.tsv.zst") as stream:
                    with io.TextIOWrapper(zstandard.ZstdDecompressor().stream_reader(stream), encoding="utf-8") as tsv:
                        for r in csv.DictReader(tsv, delimiter="\t"):
                            scope, sub, lemma, pos = (r[k] for k in ("scope", "subcorpus", "lemma", "upos"))
                            key = (scope, sub, lemma, pos)
                            n1, d1 = int(r["count"]), int(r["D"])
                            if ((previous is not None and key <= previous) or not 0 < n1 <= src.get(lemma, {}).get(pos, 0)
                                or d1 != stats["denominators"][scope][sub] or r["ipm"] != ipm(n1,d1)):
                                raise ValueError("Invalid genre/source row")
                            previous = key
                            rows[scope] += 1
                            totals[scope] += n1
                            checked += 1
                if rows != Counter(stats["profile_rows"]) or totals != Counter({"genre":n, "source":n}):
                    raise ValueError("Profiles do not reconcile")
        if args.output:
            temp.seek(0)
            with args.output.open("xb") as f:
                while b := temp.read(1 << 20):
                    f.write(b)
    print(json.dumps({"lemma": len(src), "lemma_POS": pol, "IPM_D": d, "annotated_matches": n,
        "profile_rows_checked": checked, "json_sha256": sha(reconstructed.encode()),
        "zip_sha256": release["archive"]["sha256"]}, sort_keys=True))


if __name__ == "__main__":
    main()
