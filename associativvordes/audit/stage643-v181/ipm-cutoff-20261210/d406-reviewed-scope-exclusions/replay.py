"""Supersede one D405 review decision without changing the historical D405 row."""
from pathlib import Path
import argparse, importlib.util, json, os, shutil, sqlite3, sys

HERE=Path(__file__).resolve().parent
REPO_D404=HERE.parent/"d404-reviewed-scope-bindings"/"replay.py"
spec=importlib.util.spec_from_file_location("d404",REPO_D404 if REPO_D404.exists() else HERE.parent/"replay.py")
old=importlib.util.module_from_spec(spec)
sys.dont_write_bytecode=True
spec.loader.exec_module(old)
OLD="stage643_v405_reviewed_scope_formation"
D405_BINDINGS="stage643_v405_reviewed_scope_bindings"
NEW="stage643_v406_reviewed_scope_exclusions"
VIEW="stage643_v406_reviewed_scope_formation"
BOUND="editorial_scope_formation_documented_admission_pending"
EXCLUDED="owner_excluded_reviewed_scope"

def counts(db,view,column,status):
    return dict(db.execute(f"""WITH s AS MATERIALIZED(SELECT * FROM {view})
        SELECT json_extract(c.payload,'$.language'),count(*) FROM s JOIN {old.CENSUS} c ON c.id=s.census_id
        WHERE {column}=? GROUP BY 1""",(status,)))

def gather(db):
    p=json.loads((HERE/"locus.json").read_text())
    assert p["source"][1:3]==[408413,1] and p["disposition"]==EXCLUDED
    prior=db.execute(f"SELECT census_id,source_slot,payload FROM {D405_BINDINGS}").fetchall()
    assert len(prior)==1
    identifier,slot,payload=prior[0]
    assert (identifier,slot,old.hs(payload))==(p["census_id"],1,p["prior_packet_sha256"])
    j=json.loads(payload)
    assert (j["source"],j["model"],j["reviewed_scope_status"])==(p["source"],p["prior_development_model"],BOUND)
    census=json.loads(old.exact(db,old.CENSUS,{"id":identifier}))
    assert (census["reference"],census["language"],census["family"])==("Beißreflex\tnoun","de",p["target_family"])
    rows=db.execute(f"""WITH v AS MATERIALIZED(SELECT * FROM {OLD})
       SELECT source_slot,original_slot,exact_whole_slot_model,exact_whole_slot_status,
       reviewed_scope_model,reviewed_scope_status FROM v WHERE census_id=? ORDER BY 1""",(identifier,)).fetchall()
    assert [r[0] for r in rows]==[0,1,2]
    for slot,raw,model,status,reviewed_model,reviewed_status in rows:
        parsed=json.loads(raw)
        assert parsed==census["slots"][slot]
        if slot==1:
            assert (old.hs(raw),parsed["source"],model,status,reviewed_model,reviewed_status)==(
                p["raw_slot_sha256"],p["source"],None,"undecided",p["prior_development_model"],BOUND)
        else:
            assert (model,status,reviewed_model,reviewed_status)==(
                p["prior_development_model"],"documented_formation_admission_separate",None,
                "documented_formation_admission_separate")
    assert counts(db,OLD,"reviewed_scope_status","undecided")=={"en":17,"de":4}
    assert counts(db,OLD,"reviewed_scope_status",BOUND)=={"en":1,"de":3}
    assert not db.execute("SELECT id FROM lexical_identity WHERE language='de' AND lower(word)=lower('Beißreflex')").fetchall()
    return dict(p,scope_only=True,new_model=None,original_or_membership_changed=False,frequency_or_rank_changed=False)

def install(db,p):
    db.execute(f"""CREATE TABLE {NEW}(census_id TEXT NOT NULL REFERENCES {old.CENSUS}(id),
      source_slot INTEGER NOT NULL CHECK(source_slot=1),payload TEXT NOT NULL CHECK(json_valid(payload)),
      PRIMARY KEY(census_id,source_slot)) WITHOUT ROWID""")
    db.execute(f'INSERT INTO {NEW} VALUES (?,1,?)',(p['census_id'],old.js(p)))
    db.execute(f"""CREATE VIEW {VIEW} AS WITH base AS MATERIALIZED(SELECT * FROM {OLD})
      SELECT b.census_id,b.source_slot,b.reference,b.original_slot,b.development_overlay,
         b.exact_whole_slot_model,b.exact_whole_slot_status,b.reviewed_gloss,
         CASE WHEN e.census_id IS NULL THEN b.reviewed_scope_model ELSE NULL END AS reviewed_scope_model,
         coalesce(json_extract(e.payload,'$.disposition'),b.reviewed_scope_status) AS reviewed_scope_status
      FROM base b LEFT JOIN {NEW} e USING(census_id,source_slot)""")

def verify(db,p):
    assert db.execute("pragma main.integrity_check").fetchall()==[("ok",)]
    assert not db.execute("pragma main.foreign_key_check").fetchall()
    assert db.execute(f"SELECT COUNT(*) FROM {NEW}").fetchone()==(1,)
    assert db.execute(f"""WITH b AS MATERIALIZED(SELECT * FROM {OLD}), n AS MATERIALIZED(SELECT * FROM {VIEW})
        SELECT b.census_id,b.source_slot,n.exact_whole_slot_status,b.reviewed_scope_status,n.reviewed_scope_status,
               b.reviewed_scope_model,n.reviewed_scope_model
        FROM b JOIN n USING(census_id,source_slot)
        WHERE (b.reviewed_scope_model,b.reviewed_scope_status)
          IS NOT (n.reviewed_scope_model,n.reviewed_scope_status)""").fetchall()==[
        (p["census_id"],1,"undecided",BOUND,EXCLUDED,p["prior_development_model"],None)]
    for a,b in ((OLD,VIEW),(VIEW,OLD)):
        cols="census_id,source_slot,reference,original_slot,development_overlay,exact_whole_slot_model,exact_whole_slot_status,reviewed_gloss"
        assert not db.execute(f"SELECT {cols} FROM {a} EXCEPT SELECT {cols} FROM {b}").fetchall()
    assert counts(db,VIEW,"reviewed_scope_status","undecided")=={"en":17,"de":4}
    assert counts(db,VIEW,"exact_whole_slot_status","undecided")=={"en":18,"de":7}
    assert counts(db,VIEW,"reviewed_scope_status",BOUND)=={"en":1,"de":2}
    assert counts(db,VIEW,"reviewed_scope_status",EXCLUDED)=={"de":1}
    old.NEW,old.VIEW=NEW,VIEW
    return old.original_tables(db)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base",type=Path);parser.add_argument("output",type=Path,nargs="?")
    parser.add_argument("--dry-run",action="store_true")
    a=parser.parse_args();base=a.base.resolve();baseline_sha=old.file_sha(base)
    with sqlite3.connect(old.original(base),uri=True) as db:
        old.init(db);p=gather(db)
    if a.dry_run:
        assert a.output is None
        print(old.js(dict(planned_exclusions=1,coordinate=p["source"][1:3],prior_reviewed_open={"en":17,"de":4})))
        return
    assert a.output and a.output.resolve()!=base
    out=a.output.resolve();tmp=out.with_name(out.name+".partial")
    assert not (out.exists() or tmp.exists()) and out.parent.is_dir()
    shutil.copyfile(base,tmp)
    try:
        with sqlite3.connect(tmp.resolve().as_uri(),uri=True) as db:
            old.init(db);db.execute("attach database ? as orig",(old.original(base),))
            install(db,p);db.commit();n=verify(db,p)
        assert old.file_sha(base)==baseline_sha
        os.replace(tmp,out)
    finally:
        if tmp.exists():tmp.unlink()
    print(old.js(dict(unchanged_legacy_tables=n,reviewed_open_before={"en":17,"de":4},
        reviewed_open_after={"en":17,"de":4},raw_open={"en":18,"de":7},active_binding_before=4,
        active_binding_after=3,new_binding_count=0,new_exclusion_source=p["source"][1:3],disposition=EXCLUDED,
        integration_sha256=old.hs(old.js(p)),output_sha256=old.file_sha(out),canonical_admission_changes=0,
        original_rows_changed=0,frequency_changes=0,rank_changes=0,production_changed=False,integrity="ok",foreign_keys="ok")))
if __name__=="__main__":main()
