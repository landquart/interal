"""Join every modelled archive lexeme and its prior family bases to exact modern articles."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import gzip
import json
from pathlib import Path
import sys
from inventory_model_frequency_scopes import sql,dump

def run(work,model_input,old,editions):
    sys.path.insert(0,str(old))
    from reopen_six_edition_heads import collect
    data=gzip.decompress((work/"archival-model-scopes-4362.jsonl.gz").read_bytes())
    p=json.loads((work/"scope-intake-receipt.json").read_text())
    if sha256(data).hexdigest()!=p["scope_sha256"]:raise ValueError("model intake changed")
    met=json.loads((old/"six-edition-head-reopening-receipt.json").read_text())["by_language"]
    locks={l:h for l,u,_,h in [x.split("\t") for x in (editions/"sources.tsv").read_text().splitlines()]}
    scopes={}; bases=defaultdict(list); wanted=defaultdict(set)
    for r in map(json.loads,data.splitlines()):
        for x in r["archive_scope_rows"]:
            scopes[x["id"]]=(r["family"],r["language"],x["word"],x["lexeme"],x["sense"],r["model_id"])
            wanted[r["language"]].add(x["word"])
    with sql(model_input) as d:
        for i,f,l,w,lex,sense,role,scope in d.execute("""SELECT id,family,language,word,lexeme_id,sense_id,role,status
                FROM archival_diagnostic WHERE family IS NOT NULL AND role='base'"""):
            bases[f,l].append({"id":i,"word":w,"lexeme":lex,"sense":sense,"state":scope})
            wanted[l].add(w)
    print("INPUT",len(scopes),sum(len(v) for v in bases.values()),{l:len(w) for l,w in wanted.items()},flush=True)
    by=defaultdict(list); cells={}
    with ProcessPoolExecutor(max_workers=4) as pool:
        jobs={l:pool.submit(collect,l,editions/f"{l}.gz",locks[l],met[l]["source_lines"],names) for l,names in wanted.items()}
        for l,j in jobs.items():
            _,r=j.result()
            for a in r:by[l,a["word"]].append(a)
            cells[l]={"word_requests":len(wanted[l]),"article_rows":len(r),"source_pin":locks[l]}
            print(l,cells[l],flush=True)
    rows=[];stats=Counter()
    for i,(f,l,w,lex,sense,mid) in sorted(scopes.items()):
        r={"archive_id":i,"family":f,"language":l,"word":w,"lexeme":lex,"sense":sense,
           "archive_model_id":mid,"article_options":by[l,w],"registered_bases":bases[f,l]}
        stats[l,len(r["article_options"])]+=1;rows.append(r)
    status={"archive_scopes":len(rows),"source_statistics":cells,
         "scopes_by_article_count":[[l,n,c] for (l,n),c in sorted(stats.items())],
         "source_word_articles_sha256":dump(work/"model-target-and-base-source-articles.jsonl.gz",
                [a for k,v in sorted(by.items()) for a in v]),
         "uncompressed_sha256":dump(work/"archive-model-article-options.jsonl.gz",rows),
         "validated_membership_or_model_by_retrieval":False,"production_changed":False}
    (work/"archive-model-article-receipt.json").write_text(json.dumps(status,sort_keys=True,indent=2)+"\n")
    print("RESULT",status,flush=True)

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","model-input","old","editions"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args()
    run(a.work,a.model_input,a.old,a.editions)
