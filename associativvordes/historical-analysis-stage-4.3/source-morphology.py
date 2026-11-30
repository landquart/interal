"""Verify locked MorphyNet/UDer rows and project exact development matches."""
from base64 import b64encode
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha1, sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "associativvordes/importers"))
from morphology_import import (LANGUAGES, SCHEMA, VERSION, binary_stream, checked_path, digest,
                               dumps, hash_file, nfc, parse, validate_lock)

LOCK_DIR = ROOT / "data/morphology-evidence/sources/locks"
MANIFEST_DIR = ROOT / "audit/associative-external-preparation/import-validation"


def project(path, artifact, targets):
    a = dict(artifact, language=LANGUAGES[artifact["language"]])
    counts = dict(read=0, accepted=0, rejected=0, claims=0, inflections=0)
    selected, native_ids = [], set()
    with binary_stream(checked_path(path, a["path"]), a) as stream:
        for line, raw in enumerate(stream, 1):
            if not raw.strip() or (a["format"] == "derinet2" and raw.lstrip().startswith(b"#")):
                continue
            counts["read"] += 1
            row_sha = sha256(raw).hexdigest()
            try:
                text = raw.decode("utf-8", "strict")
                if a["format"] == "derinet2" and not text.endswith("\n"):
                    raise ValueError("truncated DeriNet row")
                fields, normalized = parse(a, text.rstrip("\n").removesuffix("\r").split("\t"), row_sha)
                if a["format"] == "derinet2":
                    native = fields["id"]
                    if native in native_ids:
                        raise ValueError("repeated native ID")
                    native_ids.add(native)
            except (ValueError, KeyError, TypeError):
                counts["rejected"] += 1
                continue
            claims, inflection = normalized["claims"], normalized.get("inflection")
            counts["accepted"] += 1
            counts["claims"] += len(claims)
            counts["inflections"] += int(inflection is not None)
            forms = [nfc(x["lemma"]) for x in normalized["lexemes"]]
            if inflection:
                forms.append(nfc(inflection["form"]))
            if not targets.intersection(forms):
                continue
            evidence = "evidence:" + digest([a["id"], a["revision"], a["sha256"], a.get("member_sha256"), line, row_sha, VERSION])
            body = dict(source=a["source"], resource=a["resource"], revision=a["revision"],
                        artifact=a["id"], language=a["language"],
                        raw_locator=dict(line=line, raw_sha256=row_sha, artifact_sha256=a["sha256"], member=a.get("member")),
                        raw_fields=fields, original_line_base64=b64encode(raw).decode("ascii"),
                        normalized=normalized, review_status="unreviewed", establishes_membership=False)
            selected.append(dict(schema_version=SCHEMA, id=evidence, body=body))
    return a["id"], counts, selected


def main(raw_root, output):
    raw_root, output = Path(raw_root).resolve(), Path(output).resolve()
    if output.is_relative_to(ROOT):
        raise ValueError("Selected raw rows must stay outside the repository")
    sources = ["uder", *("morphynet-" + x for x in ("deu", "eng", "fra", "ita", "rus", "spa"))]
    dev_path = ROOT / "associativvordes/experimental-stage-3.2/reviewed-cases.json"
    dev_bytes = dev_path.read_bytes()
    dev_hash = sha1(b"blob " + str(len(dev_bytes)).encode() + b"\0" + dev_bytes).hexdigest()
    lock = json.loads((ROOT / "associativvordes/lexical-identity-stage-4.2/input-lock.json").read_text())
    assert dev_hash == next(x["gitBlobSha"] for x in lock["inputs"] if x["path"].endswith("/reviewed-cases.json"))
    targets = {l: set() for l in ("en", "de", "fr", "es", "it", "ru")}
    for row in json.loads(dev_bytes)["rows"]:
        assert row["role"] == "development_diagnostic"
        targets[row["language"]].add(nfc(row["lemma"]))
    counts = []
    with ProcessPoolExecutor(max_workers=4) as pool:
        jobs = []
        for name in sources:
            lock_path = LOCK_DIR / (name + ".json")
            lock = json.loads(lock_path.read_text())
            validate_lock(lock, raw_root)
            previous = {v["artifact"]: v for v in json.loads((MANIFEST_DIR / (name + "-manifest.json")).read_text())["reports"]}
            for artifact in lock["artifacts"]:
                jobs.append((artifact, previous[artifact["id"]], pool.submit(project,raw_root,artifact,targets[LANGUAGES[artifact["language"]]])))
        partial = output.with_suffix(".partial")
        try:
            with partial.open("x",encoding="utf-8") as out:
                for artifact, previous, job in jobs:
                    id_, stats, selected = job.result()
                    assert stats == {k:previous[k] for k in stats}, (id_,stats,previous)
                    counts.append(dict(id=id_,sha256=artifact["sha256"],language=artifact["language"],counts=stats,selected=len(selected)))
                    out.writelines(dumps(row) + "\n" for row in selected)
            partial.rename(output)
        finally:
            partial.unlink(missing_ok=True)
    print(json.dumps(dict(scope="full locked source parser counters; exact NFC development record projection",
                           developmentGitBlob=dev_hash, inputs=counts, projectedSHA256=hash_file(output)),ensure_ascii=False,indent=2))


if __name__ == "__main__":
    main(*sys.argv[1:])
