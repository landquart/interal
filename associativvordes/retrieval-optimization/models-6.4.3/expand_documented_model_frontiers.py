"""Screen complete saved search routes in priority model families for actual open contenders."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import gzip
import json
from pathlib import Path
import re,sys
from inventory_model_frequency_scopes import BASE_LOCK,MEMBER_LOCK,dump,sql,digest
from bind_direct_archive_formations import derive,readings

FRONTIERS={
 ("it","fin"):dict(pivot=["finale","finalità","finalis","finalitas"],prefix=("final",),lo=0),
 ("en","san"):dict(pivot=["sanity","sanitary","sanitas","sanitize","sanitise"],prefix=("sanit",),lo=0),
 ("en","nasc"):dict(pivot=["native","nativity","nativus","nativitas"],prefix=("nativ",),lo=0),
 ("fr","strig"):dict(pivot=["restriction","restreindre","restrictif","restringo","restrictio"],prefix=("restr","restre"),lo=24.7529),
 ("fr","regul"):dict(pivot=["règlement","réglementer","règlementer","réglementation"],prefix=("règl","régl"),lo=33.6956)
}
CONTINUITY={"affix","af","compound","com","com+","suffix","suffix+","prefix","prefix+"}
ANCESTRY={"bor","bor+","inh","inh+","der","der+","lbor","lbor+","etyl","etymon"}
PLAIN={"noun","adj","verb","adv"}
def docs(article,pivots):
    terms=set(); templates=[]
    for j,t in enumerate(article["etymology_templates"]):
        n=t["name"]; a=t["args"]
        if n in CONTINUITY:
            for w in pivots:
                for k,other in derive(t,article["language"],w):
                    templates.append((j,k,w,other))
        if n in ANCESTRY:
            for i in ("2","3"):
                s=a.get(i,"")
                if s in pivots:terms.add(s)
    return sorted(terms),templates

def run(work,base,member,old,editions):
    if (digest(base),digest(member))!=(BASE_LOCK,MEMBER_LOCK):raise ValueError("stage inputs diverged")
    sys.path.insert(0,str(old))
    from reopen_six_edition_heads import collect
    pins={k:x["source_lines"] for k,x in json.loads((old/"six-edition-head-reopening-receipt.json").read_text())["by_language"].items()}
    hashes={l:h for l,u,_,h in [x.split("\t") for x in (editions/"sources.tsv").read_text().splitlines()]}
    by=defaultdict(set); words={}; archives={}; provenance={}; frequency={}
    with sql(base) as d,sql(member) as m:
        for (l,f),cfg in FRONTIERS.items():
            q="et11:element:"+f
            route={w for w, in d.execute("SELECT word FROM proposal WHERE query=? AND language=?",(q,l))}
            new={w for w, in m.execute("SELECT word FROM added_search_pair WHERE query=? AND language=?",(q,l))}
            family="et11:family:"+f
            ar=defaultdict(list)
            for i,w,lex,sense,r,status in d.execute("""SELECT id,word,lexeme_id,sense_id,role,status
                  FROM archival_diagnostic WHERE family=? AND language=?""",(family,l)):
                ar[w].append([i,lex,sense,r,status])
            names=route|new|set(ar)
            for w in cfg["pivot"]:
                if w in names:continue
                if l in {"it","fr","en"}: names.add(w) # documentary seed query only
            by[l]|=names;words[l,f]=names;archives[l,f]=ar
            provenance[l,f]=(route,new)
        for l,w,p in d.execute("SELECT language,word,payload FROM spelling_frequency WHERE mode='exact'"):
            if w in by[l]:frequency[l,w]=json.loads(p)["F"]
    print("frontier census",{str(k):len(v) for k,v in words.items()},flush=True)
    articles=defaultdict(list)
    with ProcessPoolExecutor(max_workers=3) as pool:
        fs={l:pool.submit(collect,l,editions/(l+".gz"),hashes[l],pins[l],names) for l,names in by.items()}
        for l,j in fs.items():
            _,data=j.result()
            for a in data:articles[l,a["word"]].append(a)
            print(l,len(data),flush=True)
    out=[];all_candidates=[];stats=Counter()
    for (l,f),cfg in FRONTIERS.items():
        p=set(cfg["pivot"]); prefix=cfg["prefix"]
        route,new=provenance[l,f];ar=archives[l,f]
        for w in sorted(words[l,f]):
            records=articles[l,w];related=[];count=0
            for a in records:
                ordinary=readings(a)
                if a["pos"] not in PLAIN or not ordinary:continue
                chain,tmpl=docs(a,p)
                count+=len(ordinary)
                if chain or tmpl:
                    related.append(dict(current_ordinary_slots=[x["slot"] for x in ordinary],
                       pos=a["pos"],source=[a["pin"],a["line"],a["raw_sha256"]],source_words=chain,
                       structural_templates=tmpl))
            if related:reason="exact_native_heading_with_documentary_pivot_reference"
            elif w in cfg["pivot"]:reason="previously_reviewed_pivot_kept"
            elif not records:reason="no_exact_heading_in_this_dictionary_edition"
            elif not count:reason="no_ordinary_lexical_slot_in_this_dictionary_edition"
            elif w.casefold().startswith(prefix):reason="same_initial_string_not_a_model_proof"
            else:reason="no_documentary_pivot_reference_in_exact_heading"
            stats[l,f,reason]+=1
            anchor=w in p or bool(related) or w.casefold().startswith(prefix)
            row=dict(language=l,family=f,word=w,ordinary_slots=count,status=reason,
                    in_archive_word_scope=ar.get(w,[]),in_initial_search=w in route,in_added_search=w in new,
                    archived_spelling_only_F=frequency.get((l,w)),model_assignment=None,accepted_membership=False,
                    publication_changed=False,article_pivot_options=related)
            all_candidates.append(row)
            if anchor:out.append(row)
    r={"retained_named_frontiers":len(FRONTIERS),"source_search_pairs_reviewed":len(all_candidates),
       "all_pair_result_rows_sha256":dump(work/"model-frontier-search-audit.jsonl.gz",all_candidates),
       "focused_rows":len(out),"focused_rows_sha256":dump(work/"model-frontier-search-focused.jsonl.gz",out),
       "per_model_and_condition":[[l,f,s,n] for (l,f,s),n in sorted(stats.items())],
       "verified_new_reading_memberships":0,"closed_model_pools":0,"production_changed":False}
    (work/"model-frontier-search-receipt.json").write_text(json.dumps(r,sort_keys=True,indent=2)+"\n")
    print(r,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","base","member","old","editions"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args();run(a.work,a.base,a.member,a.old,a.editions)
