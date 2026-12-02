"""Propagate an already evidenced first model only through re-bound later derivation."""
from argparse import ArgumentParser
from collections import Counter,defaultdict,deque
from hashlib import sha256
import gzip
import json
from pathlib import Path
from inventory_model_frequency_scopes import sql,dump
from bind_direct_archive_formations import derive,normal,readings,POS
from model_frequency_proof_gate import current_template_status

def read(work,name,receipt,field,sub=""):
    y=work/sub
    b=gzip.decompress((y/name).read_bytes())
    if sha256(b).hexdigest()!=json.loads((y/receipt).read_text())[field]:raise ValueError("input proof drift: "+name)
    return list(map(json.loads,b.splitlines()))

def run(work,member):
    scope_fields=read(work,"archive-model-article-options.jsonl.gz","archive-model-article-receipt.json","uncompressed_sha256")
    all_articles=read(work,"model-target-and-base-source-articles.jsonl.gz","archive-model-article-receipt.json","source_word_articles_sha256")
    pairs=read(work,"reviewed-first-model-formations-13.jsonl.gz","reviewed-first-model-formations-receipt.json","output_sha256")
    more=read(work,"reviewed-corroborated-formations-18.jsonl.gz","reviewed-corroborated-formations-receipt.json","sha256")
    fr=read(work,"fr-strig-re-prefix-model-profiles.jsonl.gz","fr-strig-re-prefix-model-receipt.json","output_scope_sha256")
    de=read(work,"german-exact-case-model-profiles-5.jsonl.gz","german-exact-case-model-receipt.json","sha256")
    articles=defaultdict(list)
    for a in all_articles:articles[a["language"],a["word"]].append(a)
    corroborated={x["archive_id"] for x in more if x["first_component"]}
    seeds={}
    for r in pairs:
        if r["first_documented_component"] is not None:
            seeds[r["archive_id"]]=(r["family"],r["language"],r["word"],r["first_documented_component"])
    for r in more:
        x=r["archive_id"]
        if x in corroborated:
            new=(r["family"],r["language"],r["word"],r["first_component"])
            if x in seeds and seeds[x]!=new:raise ValueError("incompatible existing documentary models")
            seeds[x]=new
    for r in fr+de:
        x=r["scope"];k="first_independent_prefix" if "first_independent_prefix" in r else "first_component"
        new=(r["family"],r["language"],r["word"],r[k])
        if x in seeds and seeds[x]!=new:raise ValueError("incompatible current exact formation")
        seeds[x]=new
    doc={}
    with sql(member) as d:
        for aid,f,l,w,x,s,pp,p in d.execute("""SELECT a.id,c.family,c.language,c.word,c.lexeme,c.sense,a.pos,a.document_json
              FROM archive_evidence a JOIN development_archive_crosswalk c ON a.id=c.archive_id
              WHERE a.archive_status='confirmed' AND c.linkage IN ('exact_archival_scope','exact_archival_scope_with_editorial_note')"""):
            doc["et11:membership:"+aid]=(f,l,w,x,s,POS.get(pp.lower()),json.loads(p)["sense"])
    by_case=defaultdict(list)
    for i,(f,l,w,*_) in doc.items():by_case[f,l,w].append(i)
    possible=defaultdict(list);status=Counter()
    for r in scope_fields:
        i=r["archive_id"];target=doc.get(i)
        if target is None:status["exact_scope_unavailable"]+=1;continue
        f,l,w,x,s,pos,gloss=target
        bindings=[(a,o) for a in r["article_options"] if a["pos"]==pos for o in readings(a)
                  if normal(gloss) in {normal(u) for u in o["glosses"]}]
        if len(bindings)!=1:status["target_not_uniquely_bound"]+=1;continue
        t,v=bindings[0]
        if current_template_status(t.get("etymology_text",""),True,False)=="modern_reanalysis_needs_historical_branch":
            status["surface_equivalence_does_not_establish_derivational_order"]+=1;continue
        options=[]
        for k,tpl in enumerate(t["etymology_templates"]):
            args=tpl.get("args",{})
            forms={args.get("2"),args.get("3")}
            for bw in sorted(z for z in forms if z and z!=w and not z.startswith("-") and not z.endswith("-")):
                for src in by_case[f,l,bw]:
                    par=doc[src];op=par[5];g=par[6]
                    cert=[(a,o) for a in articles[l,bw] if a["pos"]==op for o in readings(a) if normal(g) in {normal(u) for u in o["glosses"]}]
                    if len(cert)!=1:continue
                    parent,slot=cert[0]
                    for typ,comp in derive(tpl,l,bw):
                        if typ=="prefix":continue
                        options.append((src,{"direct_later_component":comp,"later_type":typ,
                           "parent_scope":src,"parent_article":[parent["pin"],parent["line"],slot["slot"],parent["raw_sha256"]],
                           "new_scope":i,"new_article":[t["pin"],t["line"],v["slot"],t["raw_sha256"]],
                           "tgt_template_slot":k}))
        byedges={(src,x["direct_later_component"],x["later_type"]) for src,x in options}
        if len(byedges)!=1:
            status["multiple_or_no_independent_later_formation_edges"]+=1;continue
        parent,witness=options[0]
        if i==parent:raise ValueError("self derivation")
        possible[parent].append((i,witness))
        status["one_exact_documentary_later_formation_edge"]+=1
    assignments=defaultdict(dict);conflicts=set()
    for start,scope in seeds.items():
        todo=deque([(start,[])]);seen={start}
        while todo:
            current,path=todo.popleft()
            for i,item in possible[current]:
                if i in seen:continue
                seen.add(i)
                route=[*path,item];todo.append((i,route))
                if i in seeds and seeds[i][3]!=scope[3]:conflicts.add(i)
                assignments[i].setdefault(scope[3],{"origin_scope":start,"first_component":scope[3],
                    "language":scope[1],"family":scope[0],"path":route})
    result=[]
    for i,c in sorted(assignments.items()):
        f,l,w,x,s,_,_=doc[i]
        state="alternative_first_models_conflict" if len(c)!=1 or i in conflicts else "documented_later_derivative_preserves_earliest_component"
        result.append({"archive_id":i,"family":f,"language":l,"word":w,"lexeme":x,"sense":s,"state":state,
                       "candidate_models":list(c.values()),"representative_approved":False,"production_changed":False})
    report={"verified_seed_scope_count":len(seeds),"direct_edge_audit":dict(status),"propagated_scope_counts":dict(Counter(x["state"] for x in result)),
       "propagated_sha256":dump(work/"documented-later-model-derivations.jsonl.gz",result),
       "max_path_steps":max((len(x["path"]) for e in result for x in e["candidate_models"]),default=0),"production_changed":False}
    (work/"documented-later-model-derivations-receipt.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
    print(report,flush=True)

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","member"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args();run(a.work,a.member)
