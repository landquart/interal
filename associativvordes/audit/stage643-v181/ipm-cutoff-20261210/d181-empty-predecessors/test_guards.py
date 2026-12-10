"""Negative replay controls use an isolated copy, never the source DB."""
import json,shutil,sqlite3,sys,tempfile
from pathlib import Path
from compile import compile,need,ARCH,RANKS,POOL

def candidates(c):return {p["model"]:p for p in compile(c,only_terminal="--terminal" in sys.argv[2:],only_routed="--routed" in sys.argv[2:],only_retained="--retained" in sys.argv[2:])["models"]}

def test(path):
    with tempfile.TemporaryDirectory(dir=path.resolve().parent) as tmp:
        target=Path(tmp)/"candidate.sqlite"
        shutil.copyfile(path,target)
        with sqlite3.connect(target.resolve().as_uri(),uri=True) as db:
            before=candidates(db)
            need(bool(before),"no control target")
            model,proof=next(iter(before.items()))
            parent=proof["predecessor"]
            scope=next(iter(proof["exact_scopes"]))
            t=RANKS[0]
            key="audit:d181:synthetic"
            r=json.loads(db.execute(f"SELECT payload FROM {ARCH} WHERE rank_table=? AND model=?",(t,parent)).fetchone()[0])
            r["recorded_competitors"]=[["external","synthetic",100,100]]
            q=json.loads(db.execute(f"SELECT payload FROM {POOL} WHERE rank_table=? AND model=?",(t,model)).fetchone()[0])
            q["recorded_competitors"]=[["external","synthetic",q["representative_F_lower"],q["representative_F_lower"]]]
            trials=[
                (f"UPDATE {ARCH} SET payload=? WHERE rank_table=? AND model=?",(json.dumps(r),t,parent),"nonempty archive"),
                (f"UPDATE {POOL} SET payload=? WHERE rank_table=? AND model=?",(json.dumps(q),t,model),"current competitor equal to floor"),
                ("INSERT INTO residual VALUES(?,?,?)",(key,json.dumps({"model":model}),0),"held typed scope"),
                ("UPDATE binding SET model_id=? WHERE membership_id=?",(parent,scope),"missing routed binding or reappearing parent"),
            ]
            if "--routed" in sys.argv[2:] or "--retained" in sys.argv[2:]:
                v=proof["recorded_opponent_routes"][t][0]
                o=v["retained"]
                m=v["typed_model"]
                to=json.loads(db.execute(f"SELECT payload FROM {POOL} WHERE rank_table=? AND model=?",(t,m)).fetchone()[0])
                to["recorded_competitors"].remove(o)
                trials.append((f"UPDATE {POOL} SET payload=? WHERE rank_table=? AND model=?",(json.dumps(to),t,m),"routed rival lost from destination"))
            for sql,args,name in trials:
                db.execute("SAVEPOINT control")
                db.execute(sql,args)
                need(model not in candidates(db),"accepted invalid control: "+name)
                db.execute("ROLLBACK TO control")
                db.execute("RELEASE control")
                print("PASS guarded rejection:",name)
            need(candidates(db)==before,"control did not roll back")

if __name__=="__main__":
    test(Path(sys.argv[1]))
