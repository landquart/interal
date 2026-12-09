#!/usr/bin/env python3
"""Source-locked correction of V181 frequency assignments. No membership or model decisions.

Native annotated lexical aggregates are conditional on source annotations; never
certify sense frequency. Raw form counts are not lemma frequency. Unknowns retain
their category/source weight. Previous proofs and rank payloads remain recoverable.
"""
import argparse, collections, hashlib, json, math, os, shutil, sqlite3, unicodedata
from pathlib import Path
from decimal import Decimal
from fractions import Fraction
BASE="79d722a6206626f1e1b0ede9cea15f09fe8540ab27a557366f1b5e65b088a0ff"
WEIGHTS={"subtitles":.30,"normative":.30,"web":.30,"mixed":.10}
VERSION="ipm-reconstruction-v181-20261209"
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False)
def sha(p):
    with open(p,"rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def F(x):return 100.0 if x is None else min(100.,100*math.log1p(x)/math.log(301))
def scores(cfg,values):
    from decimal import localcontext
    by=collections.defaultdict(list)
    for s,iv in values.items():by[cfg[s]["category"]].append(iv)
    # Use exact rational weights. Decimal logarithms use guard precision; published
    # binary endpoints are rounded outwards, not toward a threshold.
    weights={"subtitles":Fraction(3,10),"normative":Fraction(3,10),"web":Fraction(3,10),"mixed":Fraction(1,10)}
    weight=sum(weights[k] for k in by)
    def outward(x,upper):
        if x is None:return None
        if x==0:return 0.
        f=float(x)
        return math.nextafter(f,math.inf if upper else -math.inf)
    def dd(x):return Decimal(x.numerator)/Decimal(x.denominator)
    def fd(x):
        return Decimal(100) if x is None or x>=300 else Decimal(100)*(1+dd(x)).ln()/Decimal(301).ln()
    cats={}; weighted=[Fraction(0),Fraction(0)]; fs=[Decimal(0),Decimal(0)]
    with localcontext() as ctx:
        ctx.prec=55
        for k,ivs in sorted(by.items()):
            n=len(ivs)
            lo=sum(Fraction(iv[0]) for iv in ivs)/n
            hi=None if any(iv[1] is None for iv in ivs) else sum(Fraction(iv[1]) for iv in ivs)/n
            ww=weights[k]/weight
            lf,hf=fd(lo),fd(hi)
            cats[k]={"mean_IPM":[outward(lo,False),outward(hi,True)],"F":[max(0.,outward(lf,False)),min(100.,outward(hf,True))],"weight":float(ww),"source_count":n}
            weighted[0]+=ww*lo
            weighted[1]=None if hi is None or weighted[1] is None else weighted[1]+ww*hi
            fs[0]+=dd(ww)*lf;fs[1]+=dd(ww)*hf
        return [max(0.,outward(fs[0],False)),min(100.,outward(fs[1],True))],cats,[outward(weighted[0],False),outward(weighted[1],True)]
def rounding(v):
    x=Decimal(v);half=Decimal(5).scaleb(x.as_tuple().exponent-1)
    lo=max(Decimal(0),x-half);hi=x+half
    return [max(0.,math.nextafter(float(lo),-math.inf)),math.nextafter(float(hi),math.inf)]
def count_iv(n,N):
    x=Fraction(n*1000000,N);f=float(x)
    return [f if Fraction(f)<=x else math.nextafter(f,-math.inf),
            f if Fraction(f)>=x else math.nextafter(f,math.inf)]
def source_kind(s):
    if any(x in s for x in ('/hermit_','/bnc-','/es_wordlist')):return "surface_form_counts"
    if '/sorted.' in s:return "native_lemma_counts"
    if '/rnc-' in s or '/ruwac.' in s:return "native_lemma_POS_counts"
    if '/lifcach_' in s:return "native_lemma_POS_counts_and_published_IPM"
    if any(x in s for x in ('/corpes_','/lexique','/lexik.')):return "native_lemma_POS_published_IPM"
    if '/dlexdb' in s:return "native_lemma_published_IPM"
    raise ValueError(s)
def proof_tag(p,source,i,word,spec,scope_ids):
    if p.get("source")!=source or p.get("lexeme")!=i or p.get("word")!=word:return None
    if p.get("source_sha256")!=spec["adapted_sha256"]:return None
    if (p.get("raw_sha256") or p.get("original_sha256"))!=spec["sha256"]:return None
    tag=p.get("raw_tag")
    if not tag or not any(x[0] in scope_ids for x in p.get("scope_proofs",[]) if isinstance(x,list) and len(x)==2):return None
    return tag
def head_routes(old,folder):
    h=json.loads((folder/"head-inventory.json").read_text())
    heads={(l,w):x for l,w,x in h["heads"]}
    forms={(l,w):x for l,w,x in h["competing_forms"]}
    lex=list(old.execute("select id,language,word from ipm_lexeme"))
    wc=collections.Counter((l,w) for _,l,w in lex)
    members=collections.defaultdict(list)
    for i,scope,p in old.execute("select m.lexeme_id,m.id,m.payload from membership m join binding b on m.id=b.membership_id"):
        members[i].append((scope,json.loads(p)))
    def single(xs):
        return len(xs)==1 and xs[0]["exact_target"] and xs[0]["lexical"]>0 and xs[0]["senses"]==xs[0]["lexical"] and xs[0]["pos"] in ("noun","verb","adj","adv") and xs[0]["etymology_number"] in (None,1) and not xs[0]["entry_is_form_or_alias"]
    out={}
    for i,l,w in lex:
        by=heads.get((l,w),{}); native=by.get(l,[]);eng=by.get("en",[]);ms=members[i]
        if wc[l,w]!=1 or not single(native) or (l!="en" and (not single(eng) or native[0]["pos"]!=eng[0]["pos"])):continue
        pos=native[0]["pos"]
        if not any(x["etymology_present"] for x in native+eng):continue
        if any(x["pos"]!=pos or x["form_or_alias_senses"] or x["entry_is_form_or_alias"] or x["etymology_number"] not in (None,1) for xs in by.values() for x in xs):continue
        if forms.get((l,w)) or not ms or any(p.get("pos") and p["pos"]!=pos for _,p in ms):continue
        match=[scope for scope,p in ms if any(x["raw_sha256"] in canon(p) for xs in by.values() for x in xs)]
        if not match:continue
        out[i]={"pos":pos,"scopes":sorted(match),"dictionary_loci":[x for k,xs in sorted(by.items()) for x in xs]}
    return out
def annotated_native_route(s,rows,report,head):
    if not head or not rows:return None
    pos=head["pos"]
    if '/corpes_' in s: tag={"noun":"N","verb":"V","adj":"A","adv":"R"}.get(pos)
    elif '/lifcach_' in s:tag={"noun":"N","verb":"V","adj":"AJ","adv":"AV"}.get(pos)
    elif '/lexique' in s:tag={"noun":"NOM","verb":"VER","adj":"ADJ","adv":"ADV"}.get(pos)
    elif '/lexik.' in s:tag={"noun":"NOUN","verb":"VERB","adj":"ADJ","adv":"ADV"}.get(pos)
    elif '/dlexdb' in s or '/sorted.it.' in s:tag=None
    else:return None
    selected=[r for r in rows if r[1]==tag]
    # No automatic combination of categories or repeated analyses.
    if len(selected)!=1:return None
    r=selected[0]
    if '/lifcach_' in s:
        N=report["totals"].get("publisher_denominator")
        if not N or report["totals"]["count_mass"]!=N:return None
        # The source provides a count and printed IPM. Check its precision.
        printed=Decimal(r[4]["published_ipm"].replace(",",""))
        if abs(Decimal(r[2])*1000000/N-printed)>Decimal(5).scaleb(printed.as_tuple().exponent-1):return None
        iv=count_iv(int(r[2]),N);annotation=str(printed)
    elif '/dlexdb' in s:
        N=report["totals"]["count_mass"]
        # Denominator matches the publisher's lemma frequency; this is a source-native
        # lemma count, not a reconstruction of surface counts.
        n=r[4]["count"];published=Decimal(r[2])
        if abs(Decimal(n)*1000000/N-published)>Decimal(5).scaleb(published.as_tuple().exponent-1)+Decimal("1e-10"):return None
        iv=count_iv(n,N);annotation=r[2]
    elif '/sorted.it.' in s:
        # Official corpus denominator corroborated by the locked previous itWaC
        # same-corpus proofs, and independently matched original member hash.
        N=1909826323
        if report["totals"].get("member_sha256")!="a4e00668355a26380f98b8c5ad12f94ebcbd773e2a6ae6e4e0135a49aacfe138" or report["totals"]["count_mass"]!=N+1:return None
        iv=count_iv(int(r[2]),N);annotation=str(float(Fraction(int(r[2])*1000000,N)))
    elif r[3]=="publisher_ipm":
        iv=rounding(r[2]);annotation=r[2]
    else:return None
    return {"IPM":iv,"state":"source_annotated_lexical_head_interval","native_POS":tag,
            "annotated_IPM":annotation,"native_head_evidence":head,
            "original_row_locus":r,"proof_ids":["source-native-unique-head-route"]}

def classify(s,i,word,rows,report,proofs,conflicts,scope_ids,head=None):
    result={"IPM":[0.,None],"state":"unknown_lexical_IPM","proof_ids":[],
            "annotated_IPM":None,"native_POS":None,"source_annotation_certified_as_true":False}
    if report is None:result["state"]="original_source_unavailable";return result
    if conflicts:result["state"]="conflicting_previous_proofs_held";return result
    spec=report["source"];kind=source_kind(s)
    # Documented same-corpus lower bounds; retain exact raw counts, not old normalized value.
    floors=[]
    if '/sorted.it.' in s:
        for p in proofs:
            raw=p.get("approved_original_source",{})
            if (p.get("lexeme")==i and p.get("source")==s and
                raw.get("raw_archive_sha256")==spec["sha256"] and
                raw.get("raw_member_sha256")==report["totals"].get("member_sha256") and
                p.get("official_corpus_token_count")==1909826323 and
                p.get("official_corpus_info_sha256") and
                p.get("corpus_context",{}).get("finished")==1 and
                p.get("exact_unchanged_binding",{}).get("scope") in scope_ids):
                n=p["corpus_context"].get("count")
                if isinstance(n,int) and n>=0:
                    floors.append((count_iv(n,1909826323)[0],p.get("evidence_id"),n))
    if floors:
        lo,pid,n=max(floors,key=lambda x:x[0]);result.update(IPM=[lo,None],state="verified_contextual_lower_bound",proof_ids=[pid],context_count=n,denominator=1909826323)
    if kind=="surface_form_counts":
        result["state"]="surface_count_requires_same_corpus_context"
        result["previous_contextual_count_proofs"]=[p.get("evidence_id") for p in proofs if p.get("strict_lower_bound_typed_count")]
        return result
    if not rows:return result
    candidates=[]
    # Only the previous scoped, source-pinned, unique-head proofs qualify for native
    # lexical aggregates. Raw POS evidence without unique-head mapping remains separate.
    for p in proofs:
        tag=proof_tag(p,s,i,word,spec,scope_ids)
        if not tag:continue
        matched=[r for r in rows if r[1]==tag]
        if len(matched)!=1:continue # no implicit summation of duplicate analyses
        row=matched[0]
        if row[3]=="publisher_ipm":iv=rounding(row[2]);pub=row[2]
        elif '/lifcach_' in s and report["totals"].get("publisher_denominator") and row[3]=="native_count":
            N=report["totals"]["publisher_denominator"];iv=count_iv(int(row[2]),N);pub=str(float(Fraction(int(row[2])*1000000,N)))
        else:continue # denominator for other count-only exports not certified here
        # The source-native POS aggregate remains separately visible even when
        # homonym separation cannot be demonstrated.
        candidates.append((tag,iv,pub,p.get("evidence_id"),
                           bool(p.get("lexical_point") and p.get("unique_POS_dictionary_head"))))
    if candidates:
        keys={(a,tuple(b),c) for a,b,c,_,_ in candidates}
        if len(keys)==1:
            tag,iv,pub,_,_=candidates[0];result.update(native_POS=tag,annotated_IPM=pub,
                proof_ids=sorted({p[3] for p in candidates if p[3]}))
            if all(p[4] for p in candidates):
                result.update(IPM=iv,state="source_annotated_lexical_head_interval")
            else:
                result["state"]="POS_observation_homonym_unresolved"
        else:result["state"]="conflicting_native_POS_routes"
    # dlex: require a verified literal lemma and its typed contributors, matching
    # the complete original count; old adaptation alone is not evidence.
    if '/dlexdb' in s and len(rows)==1:
        row=rows[0];rawcount=row[4]["count"]
        for p in proofs:
            rl=p.get("raw_lemma_line");typed=p.get("raw_typed_rows")
            if (p.get("lexeme")==i and p.get("word")==word and rl and len(rl)>=4 and
                rl[1]==word and rl[2]==rawcount and str(rl[3])==str(row[2]) and typed and
                p.get("competing_head_distinguished_by_case_or_pos") and
                p.get("lexical_identity_bridge") and
                sum(t[4] for t in typed if len(t)>=6)==rawcount and
                all(t[2]==word and t[5]==rawcount for t in typed) and
                any(b[0] in scope_ids for b in p.get("fixed_bindings",[]))):
                iv=count_iv(rawcount,report["totals"]["count_mass"])
                result.update(IPM=iv,state="source_annotated_lexical_head_interval",
                    annotated_IPM=row[2],proof_ids=[p["evidence_id"]])
                break
    if result["state"] in ("unknown_lexical_IPM","verified_contextual_lower_bound"):
        route=annotated_native_route(s,rows,report,head)
        if route:
            if result["IPM"][0]>route["IPM"][1]:
                result["state"]="native_head_context_conflict_held"
            else:
                result.update(route)
    return result
def run(base,folder,out):
    if sha(base)!=BASE:raise ValueError("base lock mismatch")
    if out.exists():raise FileExistsError(out)
    lock_path=folder/"native-report-lock.json"
    if sha(lock_path)!="28aac1249cce92dd4d67b4fb215c5e9f1b85045dfff0bd0da2b989b13c94e936":raise ValueError("report lock mismatch")
    locks=json.loads(lock_path.read_text())
    if sha(folder/"source-manifest.json")!=locks["manifest_sha256"] or sha(folder/"head-inventory.json")!=locks["head_inventory_sha256"]:raise ValueError("replay input mismatch")
    manifest=json.loads((folder/"source-manifest.json").read_text())
    reports={}
    for path in sorted((folder/"native").glob("*.json")):
        if sha(path)!=locks["reports"].get(path.name):raise ValueError("source replay digest mismatch")
        r=json.loads(path.read_text());s=r["source_id"]
        if r["source"]!=manifest[s]:raise ValueError("source lock mismatch")
        if s in reports:raise ValueError("duplicate source")
        reports[s]=r
    if set(reports)!=set(manifest):raise ValueError("incomplete raw replay")
    old=sqlite3.connect(base.resolve().as_uri()+"?mode=ro",uri=True)
    old.row_factory=sqlite3.Row
    cfg={r["id"]:{"language":r["language"],"category":r["category"],"sha256":r["sha256"]} for r in old.execute("select * from ipm_source")}
    for s,spec in manifest.items():
        if cfg[s]["sha256"]!=spec["adapted_sha256"] or cfg[s]["language"]!=spec["language"] or cfg[s]["category"]!=spec["category"]:raise ValueError("adapted source lock mismatch")
    tmp=out.with_suffix(".tmp.sqlite")
    if tmp.exists():raise FileExistsError(tmp)
    shutil.copyfile(base,tmp)
    c=sqlite3.connect(tmp);c.execute("pragma foreign_keys=on");c.execute("pragma journal_mode=delete")
    c.executescript("""
    create table ipm_reconstruction_meta(key text primary key,payload text not null) without rowid;
    create table ipm_original_source(source_id text primary key references ipm_source(id),payload text not null) without rowid;
    create table ipm_original_observation(source_id text references ipm_source(id),word text,payload text not null,primary key(source_id,word)) without rowid;
    create table ipm_original_lexeme_route(lexeme_id text,source_id text,payload text not null,primary key(lexeme_id,source_id),foreign key(lexeme_id,source_id) references ipm_lexeme_source(lexeme_id,source_id)) without rowid;
    create table ipm_previous_rank(rank_table text,model text,payload text not null,primary key(rank_table,model)) without rowid;
    create table ipm_previous_source_values(lexeme_id text,source_id text,ipm_lower real,ipm_upper real,lexical_point_ipm real,observed_spelling_ipm real,state text,primary key(lexeme_id,source_id)) without rowid;
    insert into ipm_previous_source_values select lexeme_id,source_id,ipm_lower,ipm_upper,lexical_point_ipm,observed_spelling_ipm,state from ipm_lexeme_source;
    """)
    verified_heads=head_routes(old,folder)
    scopes=collections.defaultdict(set)
    for i,m in old.execute("select lexeme_id,id from membership"):scopes[i].add(m)
    fold={}
    for s,v in sorted(cfg.items()):
        r=reports.get(s)
        payload={"status":"original_replayed" if r else "original_unavailable","source_lock":manifest.get(s),"totals":r["totals"] if r else None,"kind":source_kind(s) if r else None,"export_count_mass_is_not_corpus_denominator":True}
        c.execute("insert into ipm_original_source values(?,?)",(s,canon(payload)))
        ff=collections.defaultdict(list)
        if r:
            for word,rows in sorted(r["heads"].items()):
                c.execute("insert into ipm_original_observation values(?,?,?)",(s,word,canon(rows)))
                ff[word.casefold()].append(word)
        fold[s]=ff
    stats=collections.Counter();freq={};rows_by=collections.defaultdict(dict)
    for r in old.execute("select * from ipm_lexeme_source order by lexeme_id,source_id"):
        i,s,word=r["lexeme_id"],r["source_id"],r["word"];report=reports.get(s)
        rawrows=report["heads"].get(unicodedata.normalize("NFC",word),[]) if report else []
        ev=json.loads(r["evidence"])
        v=classify(s,i,word,rawrows,report,ev.get("proofs",[]),ev.get("conflicts",[]),scopes[i],verified_heads.get(i))
        iv=v["IPM"];v.update(lexeme=i,source=s,word=word,original_row_count=len(rawrows),
           exact_original_word=unicodedata.normalize("NFC",word),
           other_casefold_observations=sorted(w for w in fold[s].get(word.casefold(),[]) if w!=word),
           sense_IPM_certified=False,previous_values=[r["ipm_lower"],r["ipm_upper"]],previous_state=r["state"])
        ev["frequency_reconstruction"]=v
        # Keep historical observed_spelling_ipm in original spelling tables and old
        # values. It cannot be used as a new verified lexical bound.
        c.execute("update ipm_lexeme_source set ipm_lower=?,ipm_upper=?,lexical_point_ipm=?,observed_spelling_ipm=NULL,state=?,evidence=? where lexeme_id=? and source_id=?",
            (*iv,None,v["state"],canon(ev),i,s))
        c.execute("insert into ipm_original_lexeme_route values(?,?,?)",(i,s,canon(v)))
        rows_by[i][s]=iv
        stats[(r["language"],v["state"])]+=1
        stats[(r["language"],"pair_count")]+=1
        stats[(r["language"],"exact_original_row_present")]+=bool(rawrows)
        stats[(r["language"],"previous_point_withdrawn")]+=r["lexical_point_ipm"] is not None
    for r in old.execute("select * from ipm_lexeme order by id"):
        i=r["id"];values=rows_by[i]
        if set(values)!={s for s,v in cfg.items() if v["language"]==r["language"]}:raise ValueError("source coverage")
        f,cats,weighted=scores(cfg,values)
        p=json.loads(r["payload"]);p["frequency_before_reconstruction"]={k:p.get(k) for k in ("F","source_F","IPM","categories","typed_frequency","legacy_F_constraints")}
        p.update(F=f,source_F=f,IPM=values,categories=cats,weighted_IPM=weighted,
            typed_frequency=all(x[1] is not None for x in values.values()),
            legacy_F_constraints=[],frequency_revision=VERSION,sense_IPM_certified=False,
            representative_recalculation_required=True)
        freq[i]=(f,p["typed_frequency"])
        c.execute("update ipm_lexeme set F_lower=?,F_upper=?,payload=? where id=?",(*f,canon(p),i))
        c.execute("update stage643_frequency_replay set payload=? where lexeme_id=?",(canon({k:p[k] for k in ("F","IPM","categories","language","word","source_F","typed_frequency","weighted_IPM","frequency_revision")}|{"lexeme":i}),i))
    c.execute("update binding set F_lower=(select l.F_lower from membership m join ipm_lexeme l on l.id=m.lexeme_id where m.id=binding.membership_id),F_upper=(select l.F_upper from membership m join ipm_lexeme l on l.id=m.lexeme_id where m.id=binding.membership_id),typed_frequency=(select json_extract(l.payload,'$.typed_frequency') from membership m join ipm_lexeme l on l.id=m.lexeme_id where m.id=binding.membership_id)")
    for r in old.execute("select scope,lexeme_id,payload from direct_preferred_model"):
        if r["lexeme_id"] not in freq:continue
        f,_=freq[r["lexeme_id"]];p=json.loads(r["payload"]);p["prior_F"]=p.get("F");p.update(F=f,F_upper=f[1],frequency_revision=VERSION,frequency_recalculation_required=True)
        c.execute("update direct_preferred_model set F_lower=?,F_upper=?,payload=? where scope=?",(*f,canon(p),r["scope"]))
    c.execute("delete from stage643_membership_ipm")
    c.execute("insert into stage643_membership_ipm select b.membership_id,s.source_id,s.lexeme_id,s.ipm_lower,s.ipm_upper,s.lexical_point_ipm,s.observed_spelling_ipm,s.state from binding b join membership m on b.membership_id=m.id join ipm_lexeme_source s on m.lexeme_id=s.lexeme_id order by 1,2")
    # Explicitly invalidate old frequency-dependent winners and rank proof caches.
    # Preserve all old model data; no new model selection in this phase.
    for t in ("stage643_model_rank","stage643_working_rank"):
        for mid,p in old.execute("select model,payload from "+t+" order by model"):
            c.execute("insert into ipm_previous_rank values(?,?,?)",(t,mid,p))
            r=json.loads(p)
            for x in r.get("documented_candidates",[]):
                x["F"],x["typed_frequency"]=freq.get(x["lexeme"],([0,100],False))
            candidates=r.get("documented_candidates",[])
            r.update(documented_representative=None,possible_documented_representatives=sorted({x["lexeme"] for x in candidates}),
                frequency_bounds=[max((x["F"][0] for x in candidates),default=0),max((x["F"][1] for x in candidates),default=100)],
                captured_representative_with_previous_coverage=None,strict_representative_within_documented_and_recorded_residual_pool=None,
                global_certified=False,coverage_complete=False,new_or_changed_model_competitor_coverage_requires_recheck=True,
                current_recorded_pool_status="stale_after_IPM_reconstruction",frequency_revision=VERSION,recorded_pool_proof_table=None)
            c.execute("update "+t+" set payload=? where model=?",(canon(r),mid))
    receipt={"version":VERSION,"base_sha256":BASE,"original_sources":len(reports),"locked_sources":len(cfg),"lexemes":len(freq),"source_pairs":sum(len(x) for x in rows_by.values()),"raw_rows":sum(r["totals"]["parsed_rows"] for r in reports.values()),"stats":{l:{k:n for (a,k),n in sorted(stats.items()) if a==l} for l in sorted({v["language"] for v in cfg.values()})},"frequency_completion":False,"rank_certificates_current":False,"production_changed":False,"source_report_hashes":{s:sha(folder/"native"/(s.replace("/","__")+".json")) for s in reports}}
    c.execute("insert into ipm_reconstruction_meta values(?,?)",("revision",canon(receipt)))
    c.commit()
    assert c.execute("pragma integrity_check").fetchall()==[("ok",)]
    assert not c.execute("pragma foreign_key_check").fetchall()
    for t in ("membership","model","lexical_identity","ipm_source","ipm_spelling","owner_model_resolution","evidence_event"):
        cols=len(old.execute("pragma table_info("+t+")").fetchall())
        q="select * from "+t+" order by "+",".join(map(str,range(1,cols+1)))
        import itertools
        assert all(tuple(a)==tuple(b) for a,b in itertools.zip_longest(old.execute(q),c.execute(q))),t
    assert [tuple(r) for r in old.execute("select membership_id,model_id from binding order by 1")]==c.execute("select membership_id,model_id from binding order by 1").fetchall()
    assert c.execute("select count(*) from ipm_lexeme_source").fetchone()[0]==receipt["source_pairs"]
    c.close();old.close();assert sha(base)==BASE
    os.replace(tmp,out)
    receipt["output_sha256"]=sha(out)
    (folder/"integration-receipt.json").write_text(canon(receipt)+"\n")
    print(canon(receipt),flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--base",type=Path,required=True);p.add_argument("--folder",type=Path,required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args();run(a.base,a.folder,a.out)
