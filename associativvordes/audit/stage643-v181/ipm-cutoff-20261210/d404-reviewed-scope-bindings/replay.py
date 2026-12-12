from collections import Counter
import argparse, hashlib, json, os, shutil, sqlite3
from pathlib import Path

BASE = "ccd5f009fe3cf293ca92c958cef88113455d3d7f0ada74ca2f53f0e6733bfc19"
SOURCE = "stage643_v403_effective_scope_formation"
CENSUS = "stage643_v181_reconciled_census"
NEW = "stage643_v404_reviewed_scope_bindings"
VIEW = "stage643_v404_reviewed_scope_formation"
THIS = Path(__file__).resolve().parent
REVIEW = "39c8460bfb093baa3a2b819f121b6785cf9671c7"
EXPECTED = {(44349,5),(110454,3),(578819,0)}
ALLOWED = {CENSUS,"model","membership","stage643_v335_development_model_registry",
           "stage643_v109_exact_univers_maintain_context","stage643_v23_shared_exact_morphology_cohorts"}
def sha(b): return hashlib.sha256(b).hexdigest()
def file_sha(p):
    with p.open("rb") as f: return hashlib.file_digest(f,"sha256").hexdigest()
def js(x): return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(",",":"))
def hs(x): return sha(x.encode("utf-8"))
def q(n): return '"' + n.replace('"','""') + '"'
def original(p): return p.resolve().as_uri() + '?mode=ro&immutable=1'
def exact(db, table, keys):
    assert table in ALLOWED and set(keys) in ({"id"},{"model","reference","reading"})
    where = ' AND '.join(q(k)+'=?' for k in keys)
    rows = db.execute(f'SELECT payload FROM {q(table)} WHERE {where}',tuple(keys.values())).fetchall()
    assert len(rows)==1,(table,keys)
    return rows[0][0]
def init(db):
    db.execute('pragma temp_store=MEMORY')
    db.execute('pragma foreign_keys=ON')
def get_packet(db,p):
    src = exact(db,CENSUS,{"id":p["census_id"]})
    assert hs(src)==p["census_sha256"]
    j=json.loads(src)
    assert (j["reference"],j["language"],j["family"])==(p["reference"],p["language"],p["family"])
    x=db.execute(f"""WITH s AS MATERIALIZED(SELECT * FROM {SOURCE})
        SELECT original_slot,development_overlay,exact_whole_slot_model,exact_whole_slot_status
        FROM s WHERE census_id=? AND source_slot=?""",(p["census_id"],p["source_slot"])).fetchall()
    assert len(x)==1
    raw,prior,model,status=x[0]
    assert (hs(raw),hs(prior) if prior else None,model,status)==(p["raw_slot_sha256"],p["prior_overlay_sha256"],None,"undecided")
    y=json.loads(raw)
    assert y==j["slots"][p["source_slot"]] and y["source"]==p["source"] and y["holds"]==[]
    assert all(t[0].startswith("https://") for t in p["sources"])
    for table,selectors,h in p["locks"]:
        assert hs(exact(db,table,selectors))==h,(table,selectors)
    model_table=p["locks"][0]
    assert model_table[0] in ('model','stage643_v335_development_model_registry')
    assert model_table[1]=={"id":p["development_model"]}
    locked_model=json.loads(exact(db,*model_table[:2]))
    assert (locked_model['family'],locked_model['language'])==(p['family'],p['language'])
    aux=db.execute("""
        SELECT l.id,m.id FROM lexical_identity l
        LEFT JOIN membership m ON m.lexeme_id=l.id AND m.family=?
        WHERE l.language=? AND lower(l.word)=lower(?)""",(p["family"],p["language"],p["reference"].split("\t")[0])).fetchall()
    assert aux==[],("exact head unexpectedly in lexical_identity; no implicit change",aux)
    return dict(p,raw_glosses=y["glosses"],review_commit=REVIEW,
        disposition="editorial_scope_formation_documented_admission_pending",
        scope_not_raw=True,admission_changed=False,rank_changed=False,frequency_changed=False)
def raw_counts(db):
    rows=db.execute(f"""WITH s AS MATERIALIZED (SELECT * FROM {SOURCE})
        SELECT json_extract(c.payload,'$.language'),count(*) FROM s JOIN {CENSUS} c ON c.id=s.census_id
        WHERE s.exact_whole_slot_status='undecided'
        GROUP BY 1""").fetchall()
    return dict(rows)
def gather(db):
    prospect=json.loads((THIS/"loci.json").read_text())
    assert len(prospect)==3 and {tuple(p['source'][1:3]) for p in prospect}==EXPECTED
    assert len({(p['census_id'],p['source_slot']) for p in prospect})==3
    rows=[get_packet(db,p) for p in prospect]
    counts=raw_counts(db)
    assert counts=={'de':7,'en':18}
    return sorted(rows,key=lambda y:(y["language"],y["census_id"],y["source_slot"])),counts
def install(db,rows):
    db.execute(f"""CREATE TABLE {NEW}(
        census_id TEXT NOT NULL REFERENCES {CENSUS}(id), source_slot INTEGER NOT NULL,
        source_scope TEXT NOT NULL UNIQUE, reviewed_gloss TEXT NOT NULL CHECK(length(reviewed_gloss)>0),
        reviewed_scope_model TEXT NOT NULL, payload TEXT NOT NULL CHECK(json_valid(payload)),
        PRIMARY KEY(census_id,source_slot)
        ) WITHOUT ROWID""")
    for p in rows:
        db.execute(f'INSERT INTO {NEW} VALUES (?,?,?,?,?,?)',(
            p['census_id'],p['source_slot'],':'.join(map(str,p['source'][:4])),p['reviewed_gloss'],
            p['development_model'],js(p)))
    db.execute(f"""CREATE VIEW {VIEW} AS
        WITH base AS MATERIALIZED (SELECT * FROM {SOURCE})
        SELECT c.*, e.reviewed_gloss AS reviewed_gloss,
        e.reviewed_scope_model AS reviewed_scope_model,
        CASE WHEN e.census_id IS NULL THEN c.exact_whole_slot_status
          ELSE 'editorial_scope_formation_documented_admission_pending' END AS reviewed_scope_status
        FROM base c LEFT JOIN {NEW} e
        ON e.census_id=c.census_id AND e.source_slot=c.source_slot""")
def original_tables(db):
    old=db.execute("select type,name,tbl_name,sql from orig.sqlite_master order by type,name").fetchall()
    new=db.execute("select type,name,tbl_name,sql from main.sqlite_master where name not in (?,?,?) order by type,name",
                   (NEW,VIEW,'sqlite_autoindex_'+NEW+'_1')).fetchall()
    # Names for WITHOUT ROWID autoindexes depend on SQLite, so distinguish by owner.
    new=[row for row in new if row[2] not in {NEW,VIEW}]
    assert new==old
    tables=[n for t,n,_,_ in old if t=='table']
    for t in tables:
        name=q(t)
        cols=db.execute(f'PRAGMA orig.table_info({name})').fetchall()
        group=','.join(q(col[1]) for col in cols)
        # Compare grouped rows in both directions, including duplicate multiplicity.
        for a,b in (('main','orig'),('orig','main')):
            lhs=f'SELECT {group},count(*) FROM {a}.{name} GROUP BY {group}'
            rhs=f'SELECT {group},count(*) FROM {b}.{name} GROUP BY {group}'
            assert db.execute(f'SELECT 1 FROM ({lhs} EXCEPT {rhs}) LIMIT 1').fetchone() is None,t
    return len(tables)
def check_install(db,rows):
    assert db.execute(f'SELECT COUNT(*) FROM {NEW}').fetchone()==(3,)
    assert db.execute("pragma main.integrity_check").fetchall()==[('ok',)]
    assert not db.execute("pragma main.foreign_key_check").fetchall()
    delta=db.execute(f"""WITH v AS MATERIALIZED (SELECT * FROM {VIEW}) SELECT
        census_id,source_slot,exact_whole_slot_model,exact_whole_slot_status,reviewed_gloss,
        reviewed_scope_model,reviewed_scope_status
        FROM v WHERE reviewed_gloss IS NOT NULL ORDER BY census_id,source_slot""").fetchall()
    assert delta==sorted((p['census_id'],p['source_slot'],None,'undecided',p['reviewed_gloss'],
        p['development_model'],p['disposition']) for p in rows)
    out=db.execute(f"""WITH v AS MATERIALIZED (SELECT * FROM {VIEW})
        SELECT json_extract(c.payload,'$.language'),count(*) FROM v JOIN {CENSUS} c ON c.id=v.census_id
        WHERE reviewed_scope_status='undecided' GROUP BY 1""").fetchall()
    assert dict(out)=={'de':5,'en':17}
    assert raw_counts(db)=={'de':7,'en':18}
    return dict(out)
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('base',type=Path); parser.add_argument('output',type=Path,nargs='?')
    parser.add_argument('--dry-run',action='store_true'); a=parser.parse_args()
    base=a.base.resolve()
    assert file_sha(base)==BASE,'unexpected input: only pinned immutable unified SQLite is supported'
    with sqlite3.connect(original(base),uri=True) as db:
        init(db); rows,before=gather(db)
    if a.dry_run:
        assert a.output is None
        print(js({'mode':'dry-run','scope_coordinates':sorted(EXPECTED),'raw_open':before,
                  'planned_bindings':len(rows)}))
        return
    assert a.output and a.output.resolve()!=base
    out=a.output.resolve()
    assert not out.exists() and out.parent.is_dir()
    tmp=out.with_name(out.name+'.partial')
    assert not tmp.exists()
    shutil.copyfile(base,tmp)
    try:
        with sqlite3.connect(tmp.resolve().as_uri(),uri=True) as db:
            init(db)
            db.execute('ATTACH DATABASE ? AS orig',(original(base),))
            install(db,rows)
            db.commit()
            after=check_install(db,rows)
            tables=original_tables(db)
        assert file_sha(base)==BASE
        os.replace(tmp,out)
    finally:
        if tmp.exists(): tmp.unlink()
    print(js(dict(raw_open_before=before,raw_open_after=before,reviewed_open_after=after,
        reviewed_scope_bindings=len(rows),existing_tables_preserved=tables,new_view=VIEW,
        legacy_open_status_meaning_unchanged=True,source_glosses_changed=0,canonical_admissions_changed=0,
        classifications_rolled_up=False,frequency_changes=0,rank_changes=0,production_changed=False,
        integration_sha256=hs(js(rows)),output_sha256=file_sha(out),integrity="ok",foreign_keys="ok")))
if __name__=="__main__": main()
