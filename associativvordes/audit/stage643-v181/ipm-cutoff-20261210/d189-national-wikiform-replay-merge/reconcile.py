"""Apply the national-only slice of a verified parallel frequency replay.
No source research is repeated and no unrelated-language rows are adopted here.
"""
import argparse,collections,gzip,importlib.util,json,math,sqlite3,sys
from pathlib import Path
C=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(C))
from apply_bounds import J,need,apply,logical_hash,RANKS,sha
PARENT="e2106981678c56dcfe79074b818ff049918cc26ebb51799406c7914135f8f420"
PRE_LEDGER="stage643_exact_sequ_prosecutor_archive_d188"
LEDGER="stage643_ipm_exact_national_wikiform_merge_d189"
REV="d182-source-native-wikiform-envelope-v1"
PACK="57987f0da8e21d78f26a259d719b4fbca4ae65e578f4b333b240347bb601a8e6"
UPSTREAM="395eabfe275f3ed6afafa22e3b0453f94ca1326846b80aa6a62c57b30226076b"
MANIFEST="b4991db74c122eace8a6eecf1c565da32a78b61f63a0b5ad5e6ab37cc501b074"
LEIP="de/deu_lemma_rank_word_ipm_corrected.json"
LEIP_RAW="ea90ece2b164b47f5f9916d6d14a748b9ad87ab15111036b8710acc009d09505"
LEIP_APP="ff4cc4c96a64f4b66496b028c723527b6d54f749be30c46b8370af3425f7632a"
LANG={"en","de","ru"}
GOOD="unique_in_documented_and_current_recorded_pool"
KINDS={"source_native_closed_recorded_paradigm_prefix_envelope",
       "archive_display_gloss_lookup_approved_lemma_envelope",
       "positive_native_recorded_head_envelope"}

def ro(p):return sqlite3.connect(p.resolve().as_uri()+"?mode=ro&immutable=1",uri=True)

def upstream():
    path=C.parent.parent/"experimental-index/ipm-recovery-d182-wikiforms/replay.py"
    spec=importlib.util.spec_from_file_location("d182_native_recovery",path)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    return m

def run(a):
    parent=json.loads(a.parent.read_text())
    need(parent["physical_sha256"]==sha(a.base) and parent["logical_sha256"]==PARENT,"national parent build lock")
    need(sha(a.patch)==PACK and sha(a.manifest)==MANIFEST,"upstream patch and source manifest locks")
    proof=json.loads(a.receipt.read_text()); m0=json.loads(a.manifest.read_text())
    need(proof["patch_sha256"]==PACK and proof["logical_delta_sha256"]==UPSTREAM and proof["corrected_pairs"]==180
         and proof["integrity_check"]==proof["foreign_key_check"]=="ok"
         and not proof["global_certified"] and not proof["production_changed"],"upstream replay provenance")
    up=upstream()
    with gzip.open(a.patch,"rt",encoding="utf-8") as f:
        rows=[json.loads(line) for line in f]
    need(len(rows)==180 and len({(z["lexeme"],z["source"]) for z in rows})==180,"upstream pair census")
    retained=[i for i in rows if i["language"] in LANG]
    need(collections.Counter(z["language"] for z in retained)=={"en":28,"de":70,"ru":32},"exact national filter")
    expected={(z["lexeme"],z["source"]):z for z in retained}
    with ro(a.base) as c:
        need(logical_hash(c,{"stage643_current_recorded_pool",*RANKS,PRE_LEDGER})==PARENT,"national proof lock")
        before=c.execute("SELECT count(*) FROM ipm_lexeme_source WHERE ipm_upper IS NULL").fetchone()[0]
        need(before==2902,"input residual census")
        incumbent={}
        for t in RANKS:
            incumbent[t]=c.execute(f"SELECT count(*) FROM {t} WHERE json_extract(payload,'$.language') IN ('en','de','ru') AND json_extract(payload,'$.current_recorded_pool_status')=?",(GOOD,)).fetchone()[0]
        for z in retained:
            need(up.proper_scope(c,z["lexeme"],z["language"],z["word"])==z["proof"]["scope_identity"],"upstream scope drift")
    a.out.mkdir(parents=True,exist_ok=True)
    s=a.out/"bounds.jsonl.gz"
    with s.open("wb") as stream,gzip.GzipFile(fileobj=stream,mode="wb",mtime=0,filename="") as g:
        for i in retained:g.write((J(i)+"\n").encode())
    audit=dict(base_sha256=sha(a.base),source_manifest_sha256=sha(a.manifest),correction_sha256=sha(s),corrections=len(retained),
               upstream_patch_sha256=PACK,upstream_logical_sha256=UPSTREAM,upstream_artifact=16369663920,
               prior_unknown=before,upstream_non_national_untouched=len(rows)-len(retained),
               sources={k:{"changed":v} for k,v in sorted(collections.Counter(z["source"] for z in retained).items())})
    ap=a.out/"source-audit.json";ap.write_text(J(audit)+"\n")
    def auditcheck(x,m,mp):
        need(x==audit and m==m0 and sha(mp)==MANIFEST and sha(a.patch)==PACK,"audit drift")
    def rowcheck(x,r,cfg,m,au,db):
        i,s=x["lexeme"],x["source"]; k=(i,s)
        need(x==expected[k] and r is not None and list(r[:4])==x["prior"] and tuple(r[4:6])==(x["language"],x["word"])
             and cfg[s]["sha256"]==x["approved_sha256"] and cfg[s]["language"]==x["language"],"old source row or identity changed")
        src=(LEIP_RAW,LEIP_APP) if s==LEIP else (m[s]["sha256"],m[s]["adapted_sha256"])
        need(src==(x["original_sha256"],x["approved_sha256"]),"origin or adapted list drift")
        z=x["proof"]
        need(up.proper_scope(db,i,x["language"],x["word"])==z["scope_identity"] and z["kind"] in KINDS
             and not json.loads(r[-1]).get("conflicts") and not z["sense_IPM_certified"]
             and x["new"][0]==x["prior"][0] and x["prior"][1] is None
             and x["prior"][2] is None and x["new"][2] is None and math.isfinite(x["new"][1])
             and x["new"][1]>=x["new"][0] and x["state"]==x["revision"]==REV,
             "proposal exceeds its evidence or prior decision")
    policy=dict(base=sha(a.base),ledger=LEDGER,revision=REV,audit=auditcheck,row=rowcheck)
    out=a.out/"corrected.sqlite"
    rr=apply(a.base,s,ap,a.manifest,out,a.out/"integration-receipt.json",policy=policy)
    need(rr["unknown_upper"]==before-len(retained) and rr["corrected_pairs"]==len(retained)
         and all(z["prior_strict_not_reproduced"]==0 and z["documented_winner_changed_or_lost"]==0 for z in rr["rank_status"].values()),
         "unexpected rank regression or residual census")
    with ro(out) as c:
        after={t:c.execute(f"SELECT count(*) FROM {t} WHERE json_extract(payload,'$.language') IN ('en','de','ru') AND json_extract(payload,'$.current_recorded_pool_status')=?",(GOOD,)).fetchone()[0] for t in RANKS}
    summary=dict(affected_pair_count=len(retained),national_strict_before=incumbent,national_strict_after=after,
                 remaining_upper_unknown=rr["unknown_upper"],global_certified=False,complete=False)
    (a.out/"national-summary.json").write_text(J(summary)+"\n")
    print(J(summary))
    if not a.keep_database:out.unlink()

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("base","parent","patch","receipt","manifest","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--keep-database",action="store_true")
    run(p.parse_args())
