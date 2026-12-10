from pathlib import Path
import json,shutil,sqlite3,sys,tempfile
from compile import compile,need,OLD,TARGET,POOL,EXCLUDED,RANKS
base,source=map(Path,sys.argv[1:])
with tempfile.TemporaryDirectory(dir=base.resolve().parent) as tmp:
    target=Path(tmp)/"candidate.sqlite"
    shutil.copyfile(base,target)
    with sqlite3.connect(target.resolve().as_uri(),uri=True) as db:
        initial=compile(db,source)
        t=RANKS[0]
        q=json.loads(db.execute(f"SELECT payload FROM {POOL} WHERE rank_table=? AND model=?",(t,OLD)).fetchone()[0])
        q["recorded_competitors"]=[z for z in q["recorded_competitors"] if z[1]!="reprosecution"]
        for query,pins,label in (
            (f"DELETE FROM {EXCLUDED} WHERE rank_table=? AND model=?",(t,OLD),"lost exact historical exclusion"),
            (f"UPDATE {POOL} SET payload=? WHERE rank_table=? AND model=?",(json.dumps(q),t,OLD),"bare comparison removed"),
            ("INSERT INTO residual VALUES(?,?,?)",("audit:d188:synthetic",json.dumps({"model":TARGET}),0),"held typed scope"),
        ):
            db.execute("SAVEPOINT control")
            db.execute(query,pins)
            try:compile(db,source)
            except ValueError:print("PASS guarded rejection:",label)
            else:raise ValueError("invalid control accepted: "+label)
            db.execute("ROLLBACK TO control")
            db.execute("RELEASE control")
        need(compile(db,source)==initial,"control altered the proof")
