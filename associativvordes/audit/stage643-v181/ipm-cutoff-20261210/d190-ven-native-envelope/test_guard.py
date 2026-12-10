from copy import deepcopy
from pathlib import Path
import json,shutil,sqlite3,sys,tempfile
from compile import compile,need,OLD,POOL,RANKS
base,proof=map(Path,sys.argv[1:])
src=json.loads(proof.read_text())["native_sources"]
with tempfile.TemporaryDirectory(dir=base.resolve().parent) as tmp:
    target=Path(tmp)/"candidate.sqlite"
    shutil.copyfile(base,target)
    with sqlite3.connect(target.resolve().as_uri(),uri=True) as db:
        initial=compile(db,src)
        for label,key,val in (("unverified zero","web_upper",0),("overlapping widest bound","sub_upper",10000)):
            obj=deepcopy(src);obj[key]=val
            try:compile(db,obj)
            except ValueError:print("PASS guarded rejection:",label)
            else:raise ValueError("invalid scope accepted")
        t=RANKS[0];q=json.loads(db.execute(f"SELECT payload FROM {POOL} WHERE rank_table=? AND model=?",(t,OLD)).fetchone()[0]);q["recorded_competitors"]=[]
        db.execute("SAVEPOINT control")
        db.execute(f"UPDATE {POOL} SET payload=? WHERE rank_table=? AND model=?",(json.dumps(q),t,OLD))
        try:compile(db,src)
        except ValueError:print("PASS guarded rejection: lost historic reference")
        else:raise ValueError("lost old comparison accepted")
        db.execute("ROLLBACK TO control")
        db.execute("RELEASE control")
        need(compile(db,src)==initial,"control altered original proof")
