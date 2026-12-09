#!/usr/bin/env python3
"""Correct source-native lexical frequency bounds on the exact historical V181.
The normalized approved list observations are never overwritten. Only positively
identified original lemma/POS rows, exact prior lexical-head evidence, and the
verified itWaC corpus denominator can change a lexical interval. No sense counts
or absent-word zeros are invented.
"""
import argparse,collections,decimal,gzip,hashlib,json,math,sqlite3,unicodedata
from pathlib import Path
D=decimal.Decimal; Q=D("0.000001")
BASE="79d722a6206626f1e1b0ede9cea15f09fe8540ab27a557366f1b5e65b088a0ff"
IT="it/sorted.it.lemma.unigrams.cleaned_recommended_min100_ipm6.json"
IT_N=1909826323
IT_OLD_N=1559249022
POS={"noun","verb","adj","adv"}
TAGS={
 "es/corpes_xxi.lemma.cleaned_ipm6.json":{"noun":"N","verb":"V","adj":"A","adv":"R"},
 "es/lifcach_1.1_all.lemma.cleaned_ipm6.json":{"noun":"N","verb":"V","adj":"AJ","adv":"AV"},
 "fr/lexique383.livres.lemma.cleaned_ipm6.json":{"noun":"NOM","verb":"VER","adj":"ADJ","adv":"ADV"},
 "fr/lexik.wikipedia.lemma.cleaned_ipm6.json":{"noun":"NOUN","verb":"VERB","adj":"ADJ","adv":"ADV"},
 "ru/rnc-orig.out.lpos-clean2-biwt.cleaned_ipm6.json":{"noun":"s","verb":"v","adj":"a","adv":"a"},
 "ru/ruwac.out.gz.lpos-clean2-biwt.cleaned_recommended_min100_ipm6.json":{"noun":"n","verb":"v","adj":"a","adv":"r"}
}
HIST_N={"ru/rnc-orig.out.lpos-clean2-biwt.cleaned_ipm6.json":64241339,
        "ru/ruwac.out.gz.lpos-clean2-biwt.cleaned_recommended_min100_ipm6.json":1464816263}
DLEX="de/dlexdb.lemma.cleaned_ipm6.json"
def J(o):return json.dumps(o,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False)
def sha(p):
 with open(p,"rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def need(x,msg):
 if not x:raise ValueError(msg)
def broad(w):
 return "".join(c for c in unicodedata.normalize("NFD",w.lower()) if unicodedata.category(c)!="Mn")
def fl(x):return float(x.quantize(Q,rounding=decimal.ROUND_FLOOR))
def ce(x):return float(x.quantize(Q,rounding=decimal.ROUND_CEILING))
def rd(x):return float(x.quantize(Q,rounding=decimal.ROUND_HALF_UP))
def count_ipm(n,N):return D(n)*1000000/N
def close(a,b,tol=1.1e-6):return a is not None and b is not None and abs(a-b)<=tol
def collect_heads(c,heads,records):
    """Match POS to canonical scopes, not to the spelling alone.
    Previously pinned head proofs supply identity; their old frequency is not
    transferred. A same-spelling canonical ID is not a shared head by default."""
    ms=collections.defaultdict(dict); byword=collections.defaultdict(set)
    lex={i:(l,w) for i,l,w in c.execute("select id,language,word from ipm_lexeme")}
    for i,(l,w) in lex.items():byword[l,broad(w)].add(i)
    for i,s,p in c.execute("select lexeme_id,id,payload from membership"):
        ms[i][s]=json.loads(p)
    pos=collections.defaultdict(lambda:collections.defaultdict(set))
    origins=collections.defaultdict(lambda:collections.defaultdict(set))
    unique=collections.defaultdict(set)
    native={(l,w):x for l,w,x in heads["heads"]}
    forms={(l,w):x for l,w,x in heads["competing_forms"]}
    def add(i,s,p,origin):
        if i not in lex or p not in POS or not isinstance(s,str):return
        pos[i][s].add(p);origins[i][s].add(origin)
    for s,raw in c.execute("select id,payload from intake_identity"):
        x=json.loads(raw);i=x.get("lexeme_id")
        if i in lex and (x.get("language"),x.get("word"))==lex[i]:
            add(i,s,x.get("pos"),"intake:"+s)
    for i,scopes in ms.items():
        l,w=lex[i]; inventory=native.get((l,w),{})
        byhash={h["raw_sha256"]:h for hs in inventory.values() for h in hs}
        for s,x in scopes.items():
            add(i,s,x.get("pos"),"membership:"+s)
            # Exact pinned article locator already attached to this scope.
            source=x.get("source") or {}
            if not isinstance(source,dict):continue
            for z in source.get("locked_source_locators_for_same_scope",[]):
                if not isinstance(z,dict):continue
                h=byhash.get(z.get("raw_sha256"))
                if h and h["lexical"]>0 and not h["entry_is_form_or_alias"]:
                    add(i,s,h["pos"],"dictionary:"+h["raw_sha256"])
    for i,sid,ev in records:
        l,w=lex[i]
        if ev.get("conflicts"):continue
        for p in ev.get("proofs",[]):
            if p.get("lexeme") not in (None,i) or p.get("word") not in (None,w):continue
            if p.get("source") not in (None,sid):continue
            oid=p.get("evidence_id") or str(p.get("lane","prior-scope"))
            for entry in p.get("scope_proofs",[]):
                if isinstance(entry,list) and len(entry)==2 and isinstance(entry[1],dict):
                    s,q=entry
                    if q.get("matched_records") or q.get("explicit_POS") or q.get("archive_POS_proof"):
                        add(i,s,q.get("pos"),oid)
            hs=p.get("dictionary_head_inventory",[])
            # These inventories were already certified by the earlier exact
            # canonical replay. Only use their lexical identity, not their IPM.
            if isinstance(hs,list) and hs and all(isinstance(h,dict) for h in hs):
                ps={h.get("pos") for h in hs}
                if len(ps)==1 and next(iter(ps)) in POS:
                    P=next(iter(ps))
                    if all(h.get("lexical",0)>0 and not h.get("entry_is_form_or_alias") and not h.get("form_or_alias_senses") for h in hs):
                        for s in p.get("matched_memberships",[]):add(i,s,P,oid)
                        if p.get("scope","").find("lexical_head_aggregate")>=0 and p.get("matched_memberships"):
                            unique[i].add((P,oid))
            uh=p.get("unique_POS_dictionary_head")
            if isinstance(uh,list) and uh:
                ps={h.get("pos") for h in uh if isinstance(h,dict)}
                if len(ps)==1 and next(iter(ps)) in POS and p.get("lexical_point"):
                    unique[i].add((next(iter(ps)),oid))
            dh=p.get("dictionary_heads")
            if isinstance(dh,list) and dh:
                ps={h.get("pos") for h in dh if isinstance(h,dict)}
                if len(ps)==1 and next(iter(ps)) in POS:
                    P=next(iter(ps))
                    for b in p.get("archived_bindings",[]):
                        if isinstance(b,dict) and b.get("scope"):add(i,b["scope"],P,oid)
                    if p.get("scope") in ("verified_lexeme_not_sense","verified_lexeme_POS_subtotal_not_sense") and p.get("archived_bindings"):
                        unique[i].add((P,oid))
            r=p.get("original_record")
            if isinstance(r,dict) and r.get("scope") and r.get("word")==w and r.get("head_evidence"):
                add(i,r["scope"],r.get("POS"),oid)
    result={}
    for i,sp in pos.items():
        l,w=lex[i]
        # All active scopes must agree; exclude contradictory POS. For a held
        # non-member an exact archive/intake scope is sufficient for a cap.
        allp=set().union(*sp.values())
        if len(allp)!=1 or not set(ms.get(i,{}))<=set(sp):continue
        P=next(iter(allp))
        uq=[o for p,o in unique[i] if p==P]
        # A previously documented unique head remains unique only if no
        # other canonical reading of the same normalized spelling is unresolved.
        # The exact native dictionary inventory is a second independent check.
        inventory=native.get((l,w),{})
        same=[h for hs in inventory.values() for h in hs if h.get("pos")==P]
        if same:
            cnt=collections.Counter(h["edition"] for h in same)
            if any(n>1 for n in cnt.values()) or any(h.get("entry_is_form_or_alias") or h.get("form_or_alias_senses") or h.get("lexical",0)==0 for h in same):
                uq=[]
        if forms.get((l,w)):uq=[]
        result[i]={"pos":P,"scopes":{s:sorted(origins[i][s]) for s in sorted(sp)},"unique_prior_head_proofs":sorted(uq)}
    shared={i:json.loads(p) for i,p in c.execute("select lexeme_id,payload from stage643_shared_head_identity")}
    for i,v in result.items():
        l,w=lex[i]
        for j in byword[l,broad(w)]-{i}:
            other=result.get(j)
            if other and other["pos"]!=v["pos"]:continue
            sh=shared.get(i,{})
            if not (sh.get("same_head_not_sum") and j in sh.get("ids",[]) and other and other["pos"]==v["pos"]):
                v["unique_prior_head_proofs"]=[];break
    return result
def pub_amount(s,r,report):
    if r[3]=="publisher_ipm":return D(r[2])
    if "/lifcach_" in s:
        N=report["totals"].get("publisher_denominator")
        need(N==451339902 and report["totals"]["count_mass"]==N,"LIFCACH denominator")
        n=int(r[2]);actual=count_ipm(n,N);printed=D(r[4]["published_ipm"].replace(",",""))
        need(abs(actual-printed)<=D("0.00005")+D("0.000000001"),"LIFCACH printed normalization")
        return actual
    if s in HIST_N:return count_ipm(int(r[2]),HIST_N[s])
    raise ValueError(s)
def native_pos_patch(s,w,prior,head,report,obs,ev):
    if not head or ev.get("conflicts"):return None
    tag=TAGS[s].get(head["pos"])
    if not tag:return None
    rs=report["heads"].get(unicodedata.normalize("NFC",w),[])
    selected=[r for r in rs if r[1]==tag]
    if len(selected)!=1:return None
    # The complete case-fold bucket must not contain a second possible row
    # of the same POS. Distinct POS and proper-name rows are not summed.
    for q in report.get("folded",{}).get(w.casefold(),[]):
        if q!=w and any(r[1]==tag for r in report["heads"][q]):return None
    r=selected[0];value=pub_amount(s,r,report)
    if value<=0:return None
    if s in HIST_N:
        # Historical cleaned-list denominator is not asserted as full corpus
        # size. Reconcile the entire raw group to the exact approved bucket.
        if len(obs.get("exact_rows",[]))!=1 or obs.get("variant_rows"):return None
        a=obs.get("observed_exact_spelling_IPM")
        vals=sum((pub_amount(s,x,report) for x in rs if x[1] in (set("navmprsciq") if "/ruwac." in s else set("abcinpsv"))),D(0))
        if not close(rd(vals),a):return None
    lo,hi,pt=prior[:3]
    upper=ce(value)
    # Exact unique source-native lemma/POS head; use the publisher's printed
    # precision, or count/N rounded to 6 digits. Never certify a sense.
    is_unique=bool(head["unique_prior_head_proofs"]) and list(TAGS[s].values()).count(tag)==1
    point=rd(value) if is_unique else None
    if point is not None:
        # A pre-existing independent verified context or lexical proof cannot
        # be silently contradicted. For historical aggregate points only, the
        # more specific positive source-native POS row supersedes the adapter.
        if pt is not None and prior[3] in ("verified_point","shared_head_point") and not close(pt,point):return None
        if lo>upper+1e-6 and pt is None:return None
        z=[point,point,point]
    else:
        if pt is not None:return None
        if lo>upper+1e-6:return None
        z=[lo,min(hi,upper) if hi is not None else upper,None]
    if z==list(prior[:3]):return None
    return {"new":z,"state":"native_pos_lexical_head_point" if point is not None else "native_pos_upper",
            "proof":{"tag":tag,"source_row":r,"head":head,"source_native_value":str(value),
                     "historical_approved_normalizer":HIST_N.get(s),
                     "sense_IPM_certified":False,"original_token_level_POS_certified":False}}
def dlex_patch(s,w,prior,head,report,obs,ev):
    if not head or not head["unique_prior_head_proofs"] or ev.get("conflicts"):return None
    rs=report["heads"].get(w,[])
    if len(rs)!=1 or len(report.get("folded",{}).get(w.casefold(),[]))!=1:return None
    r=rs[0];N=report["totals"]["count_mass"]
    need(N==122322977,"Dlex denominator")
    n=r[4]["count"];actual=count_ipm(n,N)
    printed=D(r[2]);tol=D(5).scaleb(printed.as_tuple().exponent-1)
    if abs(actual-printed)>tol+D("1e-10"):return None
    v=rd(actual)
    lo,hi,pt=prior[:3]
    if v<=0 or (pt is not None and prior[3] in ("verified_point","shared_head_point") and not close(pt,v)) or (pt is None and lo>v+1e-6):return None
    z=[v,v,v]
    if z==list(prior[:3]):return None
    return {"new":z,"state":"native_dlex_lexical_head_point","proof":{"source_row":r,"count":n,"denominator":N,"head":head,"sense_IPM_certified":False}}
def it_patch(i,w,prior,head,env,ev):
    if ev.get("conflicts"):return None
    raw=env["buckets"].get(broad(w),[])
    # Missing entries in an export with unverified exhaustive lexical
    # coverage remain unknown; a positive bucket can bound the annotated
    # lemma but is never asserted to enumerate its untagged meanings.
    if not raw:return None
    exact=[r for r in raw if r[1]==w]
    fold=[r for r in raw if r[1].casefold()==w.casefold()]
    total=sum(r[2] for r in raw)
    N=IT_N
    upper=ce(count_ipm(total,N))
    lo,hi,pt,state=prior
    floors=[];floor_ids=[];same_head=False;original_point_proofs=[]
    for p in ev.get("proofs",[]):
        if p.get("lexeme")!=i:continue
        if p.get("source") not in (None,IT):continue
        o=p.get("approved_original_source",{})
        if o.get("raw_archive_sha256")==env["source_sha256"] and o.get("raw_member_sha256")==env["member_sha256"] and p.get("official_corpus_token_count")==N and p.get("official_corpus_info_sha256"):
            q=p.get("corpus_context",{})
            if q.get("finished")==1 and isinstance(q.get("count"),int) and q["count"]>=0 and p.get("exact_unchanged_binding",{}).get("scope"):
                floors.append(fl(count_ipm(q["count"],N)));floor_ids.append(p.get("evidence_id"))
        if (p.get("raw_archive_sha256")==env["source_sha256"] and p.get("raw_member_sha256")==env["member_sha256"]
            and p.get("body_and_corpus_info",{}).get("public_tagged_token_count")==N
            and p.get("corpus_pos_subset_verified") and p.get("context_query_snapshot",{}).get("finished")
            and isinstance(p.get("corpus_tagged_context_count"),int)
            and p["context_query_snapshot"].get("actual")==p["corpus_tagged_context_count"]):
            floors.append(fl(count_ipm(p["corpus_tagged_context_count"],N)));floor_ids.append(p.get("evidence_id"))
        # Preserve a directly verified original exclusive-head point only if
        # its raw count reconciles with the exact source row(s), without a
        # denominator assumption. Adapter-only points need the same test.
        if p.get("scope") in ("verified_lexeme_not_sense","verified_lexeme_POS_subtotal_not_sense") or str(p.get("evidence_id","")).startswith("stage643-itwac-exclusive-lexical:"):
            original_point_proofs.append(p.get("evidence_id") or p.get("scope"))
    # Denominator-only repair of an existing proved lexical allocation.
    # Its historical positive count must match a unique integer sum of
    # actual locked raw rows at the old printed precision. The previous
    # lexical identity is preserved; no other accented/case variant is
    # newly assigned to that head.
    counts={sum(r[2] for r in exact),sum(r[2] for r in fold),total}
    if pt is not None and pt>0 and ev.get("proofs"):
        ns={n for n in counts if n>0 and rd(count_ipm(n,IT_OLD_N))==pt}
        if len(ns)==1:
            n=next(iter(ns));value=rd(count_ipm(n,N))
            if floors and max(floors)>value+1e-6:return None
            z=[value,value,value]
            if z==list(prior[:3]):return None
            return {"new":z,"state":"native_itwac_lexical_head_point",
                    "proof":{"rows":raw,"count":n,"denominator":N,"old_denominator":IT_OLD_N,
                             "prior_original_head_proofs":original_point_proofs,"head":head,
                             "old_point_count_reconciled":True,
                             "official_context_floor_proofs":floor_ids,"sense_IPM_certified":False}}
    # Prior context proofs are re-evaluated directly against the official
    # count, never by multiplying an already-rounded IPM.
    lower=max(floors,default=0.)
    # Do not silently erase an exact prior head proof that cannot be
    # reconciled with the raw envelope. Keep that conflict for further review.
    if pt is not None and pt>0:return None
    if lo>0 and not floors:
        # For a lower bound from another verified count, a smaller denominator
        # could have been used. Conservatively rescale only if the previous
        # proof explicitly gives the old normalization denominator.
        if any(p.get("denominator")==IT_OLD_N or p.get("fixed_normalization_denominator")==IT_OLD_N for p in ev.get("proofs",[])):
            lower=max(lower,fl(D(str(lo))*D(IT_OLD_N)/N))
        else:return None
    if lower>upper:return None
    z=[lower,upper,None]
    if z==list(prior[:3]):return None
    return {"new":z,"state":"native_itwac_lemma_envelope",
            "proof":{"rows":raw,"count":total,"denominator":N,"old_denominator":IT_OLD_N,
                     "official_context_floor_proofs":floor_ids,"sense_IPM_certified":False}}
def build(base,folder,manifest_path,dest):
    need(sha(base)==BASE,"base SHA")
    manifest=json.loads(manifest_path.read_text())
    c=sqlite3.connect(base.resolve().as_uri()+"?mode=ro&immutable=1",uri=True)
    cfg={s:{"language":l,"category":k,"sha256":h} for s,l,k,h in c.execute("select id,language,category,sha256 from ipm_source")}
    need(len(cfg)==23 and len(manifest)==22,"source census")
    reports={}
    for p in sorted((folder/"native").glob("*.json")):
        r=json.loads(p.read_text());s=r["source_id"]
        need(s in manifest and r["source"]==manifest[s] and cfg[s]["sha256"]==manifest[s]["adapted_sha256"],"source lock")
        f=collections.defaultdict(list)
        for w in r["heads"]:f[w.casefold()].append(w)
        r["folded"]=f;reports[s]=r
    need(set(reports)==set(manifest) and sum(r["totals"]["parsed_rows"] for r in reports.values())==52071253,"native row census")
    env=json.loads((folder/"itwac-envelope.json").read_text())
    need(env["source_sha256"]==manifest[IT]["sha256"] and env["official_tokens"]==IT_N and env["member_sha256"]==reports[IT]["totals"]["member_sha256"] and env["rows"]==4724603 and env["export_count_mass"]==IT_N+1,"itWaC original census")
    # Verify official N against prior same-corpus context records in the exact base.
    nproofs=set()
    for ev, in c.execute("select evidence from ipm_lexeme_source where source_id=?",(IT,)):
        for p in json.loads(ev).get("proofs",[]):
            if p.get("official_corpus_token_count")==IT_N and p.get("approved_original_source",{}).get("raw_member_sha256")==env["member_sha256"] and p.get("official_corpus_info_sha256"):
                nproofs.add(p["official_corpus_info_sha256"])
    need(nproofs=={"254da720b56d5624a8ed1d761e0a7f98b1f1fe1b667c322edff9647766cd53b4","05f0a6d5e2faf4841a428b2425beaadf3bc836e20c6fd3eff1edd9bfc6d76612"},"official denominator proof")
    records=[(i,s,json.loads(ev)) for i,s,ev in c.execute("select lexeme_id,source_id,evidence from ipm_lexeme_source")]
    heads=collect_heads(c,json.loads((folder/"head-inventory.json").read_text()),records)
    del records
    patches=[];stats=collections.Counter();aud=collections.defaultdict(collections.Counter)
    sql="""select a.lexeme_id,a.source_id,a.language,a.word,a.ipm_lower,a.ipm_upper,a.lexical_point_ipm,a.state,a.evidence,b.payload
    from ipm_lexeme_source a join stage643_ipm_rescan b using(lexeme_id,source_id) order by a.lexeme_id,a.source_id"""
    for i,s,l,w,lo,hi,pt,st,ev,ob in c.execute(sql):
        prior=[lo,hi,pt,st];ev=json.loads(ev);ob=json.loads(ob)
        need(ob.get("source_sha256")==cfg[s]["sha256"],"adapted evidence lock")
        aud[s]["pairs"]+=1
        aud[s]["previous_unknown_upper"]+=hi is None
        aud[s]["previous_points"]+=pt is not None
        if s in reports:
            aud[s]["native_exact_positive"]+=any(D(r[2])>0 for r in reports[s]["heads"].get(w,[]))
        else:aud[s]["original_unavailable"]+=1
        h=heads.get(i);p=None
        if s==IT:p=it_patch(i,w,prior,h,env,ev)
        elif s in TAGS:p=native_pos_patch(s,w,prior,h,reports[s],ob,ev)
        elif s==DLEX:p=dlex_patch(s,w,prior,h,reports[s],ob,ev)
        if p:
            a,b,z=p["new"];need(a>=0 and (b is None or a<=b) and (z is None or a==b==z),"patch interval")
            p.update(lexeme=i,source=s,language=l,word=w,prior=prior,approved_sha256=cfg[s]["sha256"],original_sha256=manifest[s]["sha256"],revision="native-lemma-correction-v1")
            if s==IT:p["proof"]["official_corpus_info_sha256"]=sorted(nproofs)
            patches.append(p)
            aud[s]["changed"]+=1;stats[p["state"]]+=1
            aud[s]["new_points"]+=z is not None and pt is None
            aud[s]["unknown_upper_resolved"]+=hi is None and b is not None
            aud[s]["point_removed"]+=pt is not None and z is None
            aud[s]["upper_increased"]+=hi is not None and (b is None or b>hi+1e-6)
            aud[s]["lower_decreased"]+=a<lo-1e-6
        else:aud[s]["retained"]+=1
    need(sum(a["pairs"] for a in aud.values())==56650,"pair census")
    dest.mkdir(parents=True,exist_ok=True)
    f=dest/"corrections.jsonl.gz"
    with f.open("wb") as fp,gzip.GzipFile(filename="",fileobj=fp,mode="wb",mtime=0,compresslevel=9) as g:
        for x in patches:g.write((J(x)+"\n").encode())
    receipt={"base_sha256":BASE,"lexemes":14440,"pairs":56650,"approved_sources":23,"original_sources":22,
        "native_rows":52071253,"source_report_sha256":{s:sha(folder/"native"/(s.replace("/","__")+".json")) for s in sorted(reports)},
        "source_manifest_sha256":sha(manifest_path),"head_inventory_sha256":sha(folder/"head-inventory.json"),
        "itwac_envelope_sha256":sha(folder/"itwac-envelope.json"),"verified_POS_scopes":len(heads),
        "unique_prior_head_scopes":sum(bool(h["unique_prior_head_proofs"]) for h in heads.values()),
        "corrections":len(patches),"correction_sha256":sha(f),"by_state":dict(stats),
        "sources":{s:dict(a) for s,a in sorted(aud.items())},
        "sense_IPM_certified":False,"production_changed":False,"complete":False}
    (dest/"source-audit.json").write_text(J(receipt)+"\n")
    print(J(receipt),flush=True)
if __name__=="__main__":
 p=argparse.ArgumentParser();p.add_argument("--base",type=Path,required=True);p.add_argument("--folder",type=Path,required=True);p.add_argument("--manifest",type=Path,required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args();build(a.base,a.folder,a.manifest,a.out)
