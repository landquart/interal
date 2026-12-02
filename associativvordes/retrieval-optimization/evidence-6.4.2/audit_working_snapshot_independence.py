"""Audit read-only evidence overlay vs frozen source snapshot and the signed intake."""
from argparse import ArgumentParser
import itertools
import gzip
from hashlib import sha256,file_digest
import json
from pathlib import Path
import sqlite3
from audit_integrated_scope_runtime import audit

LAYERS=("proposal","owner_proposal","chain.delta","glemm.delta")
def ro(p):
    return p.resolve().as_uri()+"?mode=ro&immutable=1"

def run(work,snapshot):
    with sqlite3.connect(ro(snapshot/"base.sqlite"),uri=True) as d,sqlite3.connect(ro(work/"experimental-evidence.sqlite"),uri=True) as a:
        for alias in ("chain","glemm"):d.execute(f"ATTACH DATABASE ? AS {alias}",(ro(snapshot/f"{alias}.sqlite"),))
        overlaps={}
        for x,y in itertools.combinations(LAYERS,2):
            sql=f"SELECT count(*) FROM {y} b WHERE EXISTS(SELECT 1 FROM {x} a WHERE a.query=b.query AND a.language=b.language AND a.word=b.word)"
            (overlaps[f"{x}:{y}"],)=d.execute(sql).fetchone()
        if any(overlaps.values()):raise ValueError("original universe has duplicate canonical candidate keys")
        intake=work/"intake"
        ap=gzip.decompress((intake/"scoped-owner-decisions.jsonl.gz").read_bytes())
        source=[r for r in map(json.loads,ap.splitlines()) if r.get("entry_id")]
        expect={(r["id"],r["family"],r["language"],r["word"],r["lexeme_id"],r["sense_id"],r["status"]) for r in source}
        got=set(a.execute("SELECT id,exact_family,language,word,lexeme,sense,status FROM original_owner_decision"))
        if len(expect)!=103 or got!=expect:raise ValueError("exact signed prior intake changed")
        scope=audit(a)
        keys=("exact_family","language","word","archive_sha","line","slot")
        all_articles=set(); by={}
        for t in ("source_article_slot","english_affix_reading","extended_article_reading"):
            batch=set(a.execute(f"SELECT {','.join(keys)} FROM {t}"))
            if all_articles&batch:raise ValueError("distinct review pools unexpectedly overlap by exact source slot")
            all_articles.update(batch);by[t]=len(batch)
        if len(all_articles)!=503:raise ValueError("exact source scope census drift")
        (max_group,)=d.execute("SELECT max(number) FROM (SELECT count(*) AS number FROM proposal GROUP BY query,language)").fetchone()
    locks={}
    for layer in ("base","chain","glemm"):
        with (snapshot/f"{layer}.sqlite").open("rb") as f:locks[layer]=file_digest(f,"sha256").hexdigest()
    src_sha=sha256(ap).hexdigest()
    report={"original_input_checksums":locks,"prior_owner_intake_uncompressed_sha256":src_sha,
            "original_key_overlap_counts":overlaps,"original_max_candidates_in_query_language":max_group,
            "distinct_current_exact_article_scopes":by,"actual_scope_regression":scope,
            "published_memberships_changed":0,"production_changed":False}
    (work/"frozen-input-independence-audit.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
    print(report,flush=True)

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","snapshot"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args();run(a.work,a.snapshot)
