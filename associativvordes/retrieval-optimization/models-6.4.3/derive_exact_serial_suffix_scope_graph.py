"""Propose a shared earliest model only after exact target and donor lexical readings."""
from argparse import ArgumentParser
from collections import Counter,defaultdict,deque
from pathlib import Path
from hashlib import sha256
import gzip,json,re
from inventory_model_frequency_scopes import MEMBER_LOCK,digest,dump,sql
from bind_direct_archive_formations import derive,normal,readings,POS
from model_frequency_proof_gate import HISTORICAL_WORDING,MODERN_EQUIVALENCE
from propagate_documented_first_models import read
from verify_english_gcide_first_models import load
from inventory_stage643_exact_remaining_work import locked

ALLOWED={"exact_confirmed_archive_scope","prior_owner_working_scope","owner_accepted"}
CONFLICT_ID={"et11:membership:"+x for x in ("4432","11876","664")}
ALTERN=re.compile(r"\b(?:possibly|probably|perhaps|forse|potrebbe|posiblemente|quizás|eventualmente|peut-être|probablement|возможно|предположительно|vermutlich|möglicherweise)\b",re.I)
def run(w,member,native=None,development_only=False):
    if digest(member)!=MEMBER_LOCK:raise ValueError("archived membership drift")
    permitted=({r["id"] for q in locked(w,"archival-model-scopes-4362.jsonl.gz","scope-intake-receipt.json","scope_sha256")
                for r in q["archive_scope_rows"] if r["input_partition"]=="development"} if development_only else None)
    q={a["scope"]:a for a in load(w,"integrated-model-scope-evidence","scope_sha256")
       if permitted is None or a["scope"] in permitted}
    native=native or w
    a=read(native,"archive-model-article-options.jsonl.gz","archive-model-article-receipt.json","uncompressed_sha256")
    all_articles=read(native,"model-target-and-base-source-articles.jsonl.gz","archive-model-article-receipt.json","source_word_articles_sha256")
    u=defaultdict(list)
    for doc in all_articles:u[doc["language"],doc["word"]].append(doc)
    with sql(member) as db:
        if permitted is not None:
            sql_text="""SELECT a.id,a.pos,a.document_json FROM archive_evidence a JOIN json_each(?) p
                        ON a.id=p.value WHERE a.archive_status='confirmed'"""
            source=db.execute(sql_text,(json.dumps(sorted(i.split(":")[-1] for i in q)),))
        else:
            source=db.execute("SELECT id,pos,document_json FROM archive_evidence WHERE archive_status='confirmed'")
        desc={f"et11:membership:{i}":(POS.get(p.lower()),normal(json.loads(b).get("sense",""))) for i,p,b in source}
    canonical={}; by_word=defaultdict(list)
    for k,r in q.items():
        if r["authority"] not in ALLOWED or k not in desc or not r["family"]:continue
        p,g=desc[k]
        if not p or not g:continue
        docs=[(doc,s) for doc in u[r["language"],r["word"]] if doc["pos"]==p for s in readings(doc)
                if g in {normal(t) for t in s["glosses"]}]
        if len(docs)!=1:continue
        d,t=docs[0]; canonical[k]=[d["pin"],d["line"],t["slot"],d["raw_sha256"]]
        by_word[r["family"],r["language"],r["word"]].append(k)
    edges=defaultdict(list);states=Counter()
    for source in a:
        target=source["archive_id"]; t=q.get(target)
        if not t or target not in canonical or t["role"]=="base" or target in CONFLICT_ID:continue
        l=t["language"]; f=t["family"]; wrd=t["word"]; pos,gloss=desc[target]
        args=[(doc,s) for doc in source["article_options"] if doc["pos"]==pos for s in readings(doc)
              if gloss in {normal(z) for z in s["glosses"]}]
        if len(args)!=1:states["no_exact_reading_for_current_word"]+=1;continue
        doc,slot=args[0]; prose=doc.get("etymology_text") or ""
        txt=" ".join(prose) if isinstance(prose,list) else prose
        if (not txt or ALTERN.search(txt) or (MODERN_EQUIVALENCE.search(txt) and HISTORICAL_WORDING.search(txt))):
            states["explicit_uncertainty_or_synchronic_reanalysis"]+=1;continue
        if canonical[target]!=[doc["pin"],doc["line"],slot["slot"],doc["raw_sha256"]]:
            states["reopened_reading_did_not_match_pinned_archive_locus"]+=1;continue
        options=set()
        has_earlier_donor=any(z.get("name") in {"bor","bor+","der","der+","inh","inh+","lbor","lbor+"} and
                      z.get("args",{}).get("2") not in {None,l} for z in doc.get("etymology_templates",[]))
        if has_earlier_donor:
            states["documented_external_ancestor_can_change_first_formation"]+=1;continue
        for idx,tpl in enumerate(doc.get("etymology_templates",[])):
            aa=tpl.get("args",{})
            for word in {aa.get("2"),aa.get("3")}:
                if not isinstance(word,str) or not word or word==wrd or word.startswith("-") or word.endswith("-"):continue
                ancestors=by_word[f,l,word]
                if len(ancestors)!=1:continue
                for kind,aff in derive(tpl,l,word):
                    if kind=="suffix":options.add((ancestors[0],aff,idx))
        paths={(src,m) for src,m,_ in options}
        if len(paths)!=1:states["no_single_exact_later_suffix"]+=1;continue
        src,m=next(iter(paths)); side=sorted(idx for p,c,idx in options if (p,c)==(src,m))
        if target==src:raise ValueError("cycle starts at identical lexical identity")
        edges[src].append(dict(target=target,affix=m,target_publication_locus=canonical[target],
            source_publication_locus=canonical[src],literal_suffix_template_slots=side))
    seeds={r["scope"]:r for r in q.values() if r["documented_model"] and r["authority"] in ALLOWED and r["scope"] in canonical}
    reached=defaultdict(dict);clashes=set()
    for start,origin in sorted(seeds.items()):
        queue=deque([(start,[])]);seen={start}
        while queue:
            cur,path=queue.popleft()
            for e in edges[cur]:
                dest=e["target"]
                if dest in seen:continue
                seen.add(dest)
                if dest in seeds and seeds[dest]["documented_model"]!=origin["documented_model"]:
                    clashes.add(dest);continue
                step=path+[e]
                if dest not in seeds:
                    reached[dest].setdefault(origin["documented_model"],[start,origin["documented_first_component"],step])
                queue.append((dest,step))
    out=[]
    for k,r in sorted(reached.items()):
        t=q[k]; multiple=len(r)!=1
        out.append(dict(archive_id=k,language=t["language"],family=t["family"],word=t["word"],lexeme=t["lexeme"],sense=t["sense"],
           proposed_reading_paths=r,conflicting_earliest_paths=multiple,new_normative_membership=False,
           cannot_use_template_without_exact_two_current_lexical_readings=True,model_not_promoted_yet=True))
    result=dict(development_only=development_only,protected_validation_labels_accessed=False if development_only else None,exact_current_head_scopes_pinned=len(canonical),formal_documentary_seed_scopes=len(seeds),
       exact_direct_later_suffix_edges=sum(map(len,edges.values())),unbound_proposals=len(out),potential_seed_conflicts=len(clashes),
       audit_states=dict(states),source_scopes_digest=sha256(json.dumps(sorted(seeds)).encode()).hexdigest(),
       output_sha256=dump(w/"exact-native-serial-suffix-model-proposals.jsonl.gz",out),production_changed=False)
    (w/"exact-native-serial-suffix-model-proposals-receipt.json").write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
    print(result,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for r in ("work","member"):p.add_argument("--"+r,type=Path,required=True)
    p.add_argument("--native",type=Path)
    p.add_argument("--development-only",action="store_true")
    a=p.parse_args();run(a.work,a.member,a.native,a.development_only)
