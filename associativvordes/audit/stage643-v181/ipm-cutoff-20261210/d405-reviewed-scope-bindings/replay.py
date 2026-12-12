"""Append one owner-approved editorial scope on a reproduced D404 database."""
from pathlib import Path
import argparse, importlib.util, json, os, shutil, sqlite3, sys

HERE = Path(__file__).resolve().parent
REPO_D404 = HERE.parent / "d404-reviewed-scope-bindings" / "replay.py"
spec = importlib.util.spec_from_file_location("d404", REPO_D404 if REPO_D404.exists() else HERE.parent / "replay.py")
old = importlib.util.module_from_spec(spec)
sys.dont_write_bytecode = True
spec.loader.exec_module(old)
OLD = old.VIEW
NEW = "stage643_v405_reviewed_scope_bindings"
VIEW = "stage643_v405_reviewed_scope_formation"
MODEL_STATUS = "editorial_scope_formation_documented_admission_pending"
EXPECTED_D404_LOGICAL = "792c2d3b36e7aa1b6479639bff02617d6dc841f7b8be69a48622ce27425751b7"

def counts(db, view, column):
    return dict(db.execute(f"""WITH s AS MATERIALIZED(SELECT * FROM {view})
        SELECT json_extract(c.payload,'$.language'),count(*) FROM s JOIN {old.CENSUS} c ON c.id=s.census_id
        WHERE {column}='undecided' GROUP BY 1"""))

def gather(db):
    p=json.loads((HERE/"loci.json").read_text())
    assert p["source"][1:3]==[408413,1]
    census=old.exact(db, old.CENSUS, {"id":p["census_id"]})
    assert old.hs(census)==p["census_sha256"]
    j=json.loads(census)
    assert (j["reference"],j["language"],j["family"])==("Beißreflex\tnoun","de","et11:family:flex")
    rows=db.execute(f"""WITH v AS MATERIALIZED(SELECT * FROM {OLD})
        SELECT source_slot,original_slot,development_overlay,exact_whole_slot_model,exact_whole_slot_status,
               reviewed_gloss,reviewed_scope_model,reviewed_scope_status FROM v WHERE census_id=? ORDER BY 1""",
        (p["census_id"],)).fetchall()
    assert [r[0] for r in rows]==[0,1,2]
    for slot,raw,overlay,model,status,gloss,reviewed_model,reviewed_status in rows:
        assert json.loads(raw)==j["slots"][slot] and reviewed_status==status
        assert gloss is None and reviewed_model is None
        if slot==1:
            assert old.hs(raw)==p["raw_slot_sha256"] and not any((overlay,model))
            assert status=="undecided" and not json.loads(raw)["holds"]
            assert json.loads(raw)["source"]==p["source"]
        else:
            assert old.hs(overlay)==p["sibling_overlay_hashes"][str(slot)]
            assert model==p["model"] and status=="documented_formation_admission_separate"
    model=old.exact(db,"model",{"id":p["model"]})
    anchor=old.exact(db,"membership",{"id":p["anchor"]})
    assert old.hs(model)==p["model_sha256"] and old.hs(anchor)==p["anchor_sha256"]
    assert json.loads(model)["first_postroot_formative"]=="result noun / Latin reflexus"
    assert json.loads(anchor)["documented_model"]==p["model"]
    assert not db.execute("SELECT id FROM lexical_identity WHERE language='de' AND lower(word)=lower('Beißreflex')").fetchall()
    prior=[json.loads(r[0]) for r in db.execute(f"SELECT payload FROM {old.NEW} ORDER BY census_id,source_slot")]
    prior.sort(key=lambda y:(y["language"],y["census_id"],y["source_slot"]))
    assert len(prior)==3 and old.hs(old.js(prior))==EXPECTED_D404_LOGICAL
    assert counts(db,OLD,"reviewed_scope_status")=={"en":17,"de":5}
    return dict(p, prior_integration_sha256=EXPECTED_D404_LOGICAL, corrected_scope_only=True,
       original_or_membership_changed=False, frequency_or_rank_changed=False, reviewed_scope_status=MODEL_STATUS)

def install(db,p):
    db.execute(f"""CREATE TABLE {NEW}(census_id TEXT NOT NULL REFERENCES {old.CENSUS}(id),
       source_slot INTEGER NOT NULL CHECK(source_slot=1), payload TEXT NOT NULL CHECK(json_valid(payload)),
       PRIMARY KEY(census_id,source_slot)) WITHOUT ROWID""")
    db.execute(f'INSERT INTO {NEW} VALUES (?,1,?)',(p['census_id'],old.js(p)))
    db.execute(f"""CREATE VIEW {VIEW} AS WITH base AS MATERIALIZED(SELECT * FROM {OLD})
      SELECT b.census_id,b.source_slot,b.reference,b.original_slot,b.development_overlay,
         b.exact_whole_slot_model,b.exact_whole_slot_status,
         coalesce(json_extract(e.payload,'$.reviewed_gloss'),b.reviewed_gloss) AS reviewed_gloss,
         coalesce(json_extract(e.payload,'$.model'),b.reviewed_scope_model) AS reviewed_scope_model,
         coalesce(json_extract(e.payload,'$.reviewed_scope_status'),b.reviewed_scope_status) AS reviewed_scope_status
      FROM base b LEFT JOIN {NEW} e USING(census_id,source_slot)""")

def verify(db,p):
    assert db.execute("pragma main.integrity_check").fetchall()==[("ok",)]
    assert not db.execute("pragma main.foreign_key_check").fetchall()
    assert db.execute(f"SELECT COUNT(*) FROM {NEW}").fetchone()==(1,)
    assert db.execute(f"""WITH b AS MATERIALIZED(SELECT * FROM {OLD}), n AS MATERIALIZED(SELECT * FROM {VIEW})
        SELECT b.census_id,b.source_slot,n.exact_whole_slot_status,n.reviewed_scope_status,n.reviewed_gloss,n.reviewed_scope_model
        FROM b JOIN n USING(census_id,source_slot)
        WHERE (b.reviewed_gloss,b.reviewed_scope_model,b.reviewed_scope_status)
          IS NOT (n.reviewed_gloss,n.reviewed_scope_model,n.reviewed_scope_status)""").fetchall()==[
        (p["census_id"],1,"undecided",MODEL_STATUS,p["reviewed_gloss"],p["model"])]
    for a,b in ((OLD,VIEW),(VIEW,OLD)):
        cols="census_id,source_slot,reference,original_slot,development_overlay,exact_whole_slot_model,exact_whole_slot_status"
        assert not db.execute(f"SELECT {cols} FROM {a} EXCEPT SELECT {cols} FROM {b}").fetchall()
    assert counts(db,VIEW,"reviewed_scope_status")=={"en":17,"de":4}
    assert counts(db,VIEW,"exact_whole_slot_status")=={"en":18,"de":7}
    old.NEW,old.VIEW=NEW,VIEW
    return old.original_tables(db)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base",type=Path);parser.add_argument("output",type=Path,nargs="?")
    parser.add_argument("--dry-run",action="store_true")
    a=parser.parse_args(); base=a.base.resolve(); baseline_sha=old.file_sha(base)
    with sqlite3.connect(old.original(base),uri=True) as db:
        old.init(db);p=gather(db)
    if a.dry_run:
        assert a.output is None
        print(old.js(dict(planned_bindings=1,coordinate=p["source"][1:3],prior_reviewed_open={"en":17,"de":5})))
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
    print(old.js(dict(unchanged_legacy_tables=n,reviewed_open_before={"en":17,"de":5},
        reviewed_open_after={"en":17,"de":4},raw_open={"en":18,"de":7},new_binding_source=p["source"][1:3],
        model=p["model"],integration_sha256=old.hs(old.js(p)),output_sha256=old.file_sha(out),
        canonical_admission_changes=0,original_rows_changed=0,frequency_changes=0,rank_changes=0,
        production_changed=False, integrity="ok",foreign_keys="ok")))
if __name__=="__main__":main()
