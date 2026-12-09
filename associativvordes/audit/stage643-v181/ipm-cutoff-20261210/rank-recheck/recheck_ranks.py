#!/usr/bin/env python3
"""Revalidate the historic recorded-pool certificates after source repairs.
No new model membership or global coverage certification.
"""
import argparse,collections as C,hashlib,json,math,sqlite3,sys,shutil,tempfile,os,unicodedata
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
import apply_bounds as rp
BASE="e1ff3b0097af9a3e5615d6b2bf72bfc92940606e16fc65f2394a80231acaea9f"
ORIG="79d722a6206626f1e1b0ede9cea15f09fe8540ab27a557366f1b5e65b088a0ff"
PARENT_LOGICAL="24296777a58d405ae74f4cb3c0e70f864eacddb592cec21d0a25a2c71517569e"
itid="it/sorted.it.lemma.unigrams.cleaned_recommended_min100_ipm6.json"
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False)
def bkey(w):return "".join(x for x in unicodedata.normalize("NFD",w.lower()) if unicodedata.category(x)!="Mn")
def targets(alllost,orig):
    itwords=set()
    for tab,ls in alllost.items():
      for mid,q,nq in ls:
        if q["language"]!="it":continue
        for x,y in zip(q["recorded_competitors"],nq["recorded_competitors"]):
          if x!=y and x[0]=="external":
            w=x[1].split("\\t",1)[0].split("\t",1)[0]
            if w.isalpha():itwords.add(w)
        for raw, in orig.execute("select payload from stage643_prior_frontier_bound where rank_table=? and model=?",(tab,mid)):
          for cand in json.loads(raw).get("origin_candidates",[]):
            if isinstance(cand.get("word"),str) and cand["word"].isalpha():itwords.add(cand["word"])
    return itwords
def lost(orig,finaldb):
    alllost={}
    for tab in rp.RANKS:
      ls=[]
      for mid,raw in orig.execute("select model,payload from stage643_current_recorded_pool where rank_table=? order by model",(tab,)):
        q=json.loads(raw)
        if not q.get("strict_recorded_representative"):continue
        nq=json.loads(finaldb.execute("select payload from stage643_current_recorded_pool where rank_table=? and model=?",(tab,mid)).fetchone()[0])
        if not nq.get("strict_recorded_representative"):ls.append((mid,q,nq))
      rp.need(len(ls)==100,"historical certificate census")
      alllost[tab]=ls
    return alllost
def compute(orig,finaldb,itraw,target_words):
    alllost=lost(orig,finaldb)
    rp.need(targets(alllost,orig)==set(target_words),"exact recorded target roster")
    rp.need(itraw["source_sha256"]=="3a4e5e52a61898b340edf7d7e16ed46db60ec2ad2ecd288a274b2a43f67ec4bd" and itraw["member_sha256"]=="a4e00668355a26380f98b8c5ad12f94ebcbd773e2a6ae6e4e0135a49aacfe138" and (itraw["rows"],itraw["export_count_mass"],itraw["official_tokens"])==(4724603,1909826324,1909826323),"native itWaC census")
    keys={bkey(w) for w in target_words}
    rp.need(set(itraw["buckets"])<=keys,"raw target scope")
    ids=set()
    for k,rs in itraw["buckets"].items():
      for n,w,c in rs:
        rp.need(1<=n<=itraw["rows"] and n not in ids and bkey(w)==k and isinstance(c,int) and c>0,"raw row identity");ids.add(n)
    cfgall={s:{"language":l,"category":k,"sha256":h} for s,l,k,h in finaldb.execute("select id,language,category,sha256 from ipm_source")}
    bylang={l:{s:v for s,v in cfgall.items() if v['language']==l} for l in {v['language'] for v in cfgall.values()}}
    scope=dict(finaldb.execute('select id,lexeme_id from membership'))
    for z,i in finaldb.execute('select id,lexeme_id from ipm_scope'):scope[z]=i
    freq={i:(l,w,lo,hi) for i,l,w,lo,hi in finaldb.execute("select id,language,word,F_lower,F_upper from ipm_lexeme")}
    wordindex=C.defaultdict(list)
    for i,(l,w,lo,hi) in freq.items():wordindex[l,w.casefold()].append(i)
    def raw_it(w):
     if not w.isalpha():return None
     rows=itraw['buckets'].get(bkey(w),[])
     n=max(99,sum(x[2] for x in rows))
     cap=(n*10**12+1909826323-1)//1909826323/1e6
     return cap,rows
    def widen(l,w,cap):
     return max([cap]+[freq[i][3] for i in wordindex[l,w.casefold()]])
    # Require exact historical scope vector and valid arithmetic.
    def prior_vector(l,pr):
     out=[]
     for cand in pr.get('origin_candidates',[]):
      w=cand.get('word');u=cand.get('upper')
      if not isinstance(w,str) or not w or not isinstance(u,(int,float)):return None
      options=[]
      for e in cand.get('evidence',[]):
       v=e.get('IPM')
       if not isinstance(v,dict) or set(v)!=set(bylang[l]):continue
       try:F,_=rp.recalc(bylang[l],v)
       except (ValueError,TypeError):continue
       if abs(F[1]-e.get('F_upper',-1))>1e-8 or F[1]>u+1e-8:continue
       if l=='it':
        r=raw_it(w)
        vv={**v,itid:[0,r[0] if r else None]}
        fu=rp.recalc(bylang[l],vv)[0][1]
        options.append((fu,e,r))
       else:options.append((F[1],e,None))
      if not options:return None
      f,e,rr=min(options,key=lambda z:z[0])
      out.append(dict(word=w,old_upper=u,upper=widen(l,w,f),evidence=e,itwac_raw=rr))
     return out or None
    stats=C.Counter();rankpatch=[];detail=[]
    for tab,ls in alllost.items():
     for mid,q,nq in ls:
      l=q['language']
      r=json.loads(orig.execute(f"select payload from {tab} where model=?",(mid,)).fetchone()[0])
      nr=json.loads(finaldb.execute(f"select payload from {tab} where model=?",(mid,)).fetchone()[0])
      d=orig.execute("select payload from stage643_original_cap_model_disposition where rank_table=? and model=?",(tab,mid)).fetchone()
      disp=json.loads(d[0]) if d else {}
      if r["new_or_changed_model_competitor_coverage_requires_recheck"] or len(q['recorded_competitors'])!=len(nq['recorded_competitors']) or any(x[:3]!=y[:3] for x,y in zip(q['recorded_competitors'],nq['recorded_competitors'])) or {x['lexeme'] for x in r['documented_candidates']}!={x['lexeme'] for x in nr['documented_candidates']}:
       stats[tab,l,'roster_or_prior_coverage_hold']+=1;continue
      changes=[];reasons=[];ordprior=-1
      for ordinal,(x,y) in enumerate(zip(q['recorded_competitors'],nq['recorded_competitors'])):
       kind,ref,original,oldcap=x
       if kind.startswith('prior:'):ordprior+=1
       if x==y:continue
       if y[3]!=100.:reasons.append((ordinal,'unexpected_current_bound'));continue
       proof=None;cap=None;ord_evidence=ordprior
       if ref in scope and kind.startswith('prior:'):
        i=scope[ref]
        if freq[i][0]==l:cap=freq[i][3];proof={'kind':'exact_canonical_scope','scope':ref,'lexeme':i,'F_upper':cap}
       elif kind=='external' and l=='it' and x in disp.get('recorded_competitors',[]) and disp.get('proof_scope','').startswith('conditional bound for frozen recorded spelling'):
        w=ref.split('\t',1)[0].split('\\t',1)[0];rr=raw_it(w)
        # The historic total bound upper-bounds its unchanged subtitle component;
        # discard the old web component and add a new upper bound independently.
        if rr:
         cap=min(100.,oldcap+.5*rp.score(rr[0]))
         cap=widen(l,w,cap)
         proof={'kind':'old_total_bounds_unchanged_subtitles_plus_new_web','historic_scope':disp['proof_scope'],'old_total_upper':oldcap,'word':w,'new_itwac_IPM_upper':rr[0],'raw_rows':rr[1]}
       elif kind.startswith('prior:'):
        p0=orig.execute("select payload from stage643_prior_frontier_bound where rank_table=? and model=? and ordinal=?",(tab,mid,ordprior)).fetchone()
        if mid=='stage643:model:reg:de:latin-pivot:rector' and ordprior in (0,1,2):
         # Recorded prior competitors are a projection: two leading historical
         # rows were removed. Prove the exact three-row crosswalk before use.
         archived=r['prior_frontier_original_competitors']
         projected=r['open_prior_competitors']
         proofrows=[json.loads(z[0]) for z in orig.execute(
             "select payload from stage643_prior_frontier_bound where rank_table=? and model=? order by ordinal",(tab,mid))]
         key=[kind.split(':',1)[1],ref,original]
         if (archived==[['newer_open',None,100]]*2+[['outside_open',None,100]]*3
             and projected==[key]*3
             and [z['ordinal'] for z in proofrows]==[2,3,4]
             and all(z['prior']==archived[z['ordinal']] and z['reconciled']==key
                     and z['reason']=='compatible_origin_envelope' for z in proofrows)
             and len({canon(z['origin_candidates']) for z in proofrows})==1):
          p0=(canon(proofrows[ordprior]),)
          ord_evidence=proofrows[ordprior]['ordinal']
         else:p0=None
        if p0:
         pr=json.loads(p0[0])
         if pr.get('reason')=='compatible_origin_envelope' and pr.get('reconciled')==[kind.split(':',1)[1],ref,original]:
          v=prior_vector(l,pr)
          if v and max(x['old_upper'] for x in v)<=oldcap+1e-8:
           cap=max(x['upper'] for x in v)
           proof={'kind':'recalculated_exact_prior_origin_vectors','ordinal':ord_evidence,'origins':v}
       if cap is None:reasons.append((ordinal,'no_complete_revalidated_competitor_proof'));continue
       changes.append({'ordinal':ordinal,'prior':y,'new_upper':cap,'historic':x,'proof':proof})
      updated=[list(x) for x in nq['recorded_competitors']]
      for ch in changes:updated[ch['ordinal']][-1]=ch['new_upper']
      floor=nq['representative_F_lower'];win=nq['documented_representative']
      restored=bool(not reasons and win and floor is not None and all(x[-1]<floor for x in updated))
      stats[tab,l,'restored' if restored else 'held']+=1
      rankpatch.append(dict(rank_table=tab,model=mid,language=l,changes=changes,unresolved=reasons,
                            representative=win,representative_F_lower=floor,restored=restored,
                            remaining_blockers=sum(x[-1]>=floor for x in updated) if floor is not None else len(updated),
                            prior_rank_sha256=hashlib.sha256(canon(nr).encode()).hexdigest(),
                            prior_pool_sha256=hashlib.sha256(canon(nq).encode()).hexdigest()))
    return rankpatch,stats

def run(base,original,proof,roster,output,receipt,parent_receipt=None):
    rp.need(rp.sha(original)==ORIG and not output.exists(),"original/output lock")
    base_sha=rp.sha(base)
    if base_sha!=BASE:
      rp.need(parent_receipt is not None,"parent lock")
      q=json.loads(parent_receipt.read_text())
      rp.need(q["output_sha256"]==base_sha and q["base_sha256"]=="dce7d85e5d8182c8a2c5dbb0df4dcfb178f2629dd9a8e088db8aed559ab0490f","parent byte lock")
      with sqlite3.connect(base.resolve().as_uri()+"?mode=ro&immutable=1",uri=True) as db:
        rp.need(rp.logical_hash(db,{"ipm_lexeme","ipm_lexeme_source","binding","stage643_frequency_replay","stage643_membership_ipm","direct_preferred_model","stage643_current_recorded_pool",*rp.RANKS,"stage643_ipm_slr_correction"})==PARENT_LOGICAL,"parent logical lock")
    orig=sqlite3.connect(original.resolve().as_uri()+"?mode=ro&immutable=1",uri=True)
    old=sqlite3.connect(base.resolve().as_uri()+"?mode=ro&immutable=1",uri=True)
    patches,stats=compute(orig,old,json.loads(proof.read_text()),json.loads(roster.read_text())["it"])
    rp.need(len(patches)==200,"complete historical recheck")
    mutable={*rp.RANKS,"stage643_current_recorded_pool"}
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
      target=Path(tmp)/"index.sqlite";shutil.copyfile(base,target)
      c=sqlite3.connect(target);c.execute("PRAGMA foreign_keys=ON")
      c.execute("create table stage643_ipm_rank_recheck(rank_table text not null,model text not null,payload text not null,primary key(rank_table,model)) without rowid")
      for patch in patches:
        tab,mid=patch["rank_table"],patch["model"]
        r=json.loads(old.execute(f"select payload from {tab} where model=?",(mid,)).fetchone()[0])
        q=json.loads(old.execute("select payload from stage643_current_recorded_pool where rank_table=? and model=?",(tab,mid)).fetchone()[0])
        rp.need(hashlib.sha256(canon(r).encode()).hexdigest()==patch["prior_rank_sha256"] and hashlib.sha256(canon(q).encode()).hexdigest()==patch["prior_pool_sha256"],"rank identity")
        for ch in patch["changes"]:
          z=q["recorded_competitors"][ch["ordinal"]]
          rp.need(z==ch["prior"] and 0<=ch["new_upper"]<=z[-1],"revalidated bound")
          z[-1]=ch["new_upper"]
        floor=patch["representative_F_lower"];win=patch["representative"]
        holds=[z for z in q["recorded_competitors"] if floor is None or z[-1]>=floor]
        recheck=bool(patch["unresolved"]);poss=q["possible_documented_representatives"]
        status="no_confirmed_candidate" if not poss else "documented_intervals_overlap" if not win else "coverage_recheck_required" if recheck else "recorded_competitor_not_strictly_bounded" if holds else "unique_in_documented_and_current_recorded_pool"
        strict=win if status=="unique_in_documented_and_current_recorded_pool" else None
        rp.need(bool(strict)==patch["restored"],"strict bound result")
        r.update(new_or_changed_model_competitor_coverage_requires_recheck=recheck,current_recorded_pool_status=status,strict_representative_within_documented_and_recorded_residual_pool=strict,global_certified=False,coverage_complete=False)
        q.update(status=status,strict_recorded_representative=strict,unbounded_or_overlapping_recorded_competitors=holds,global_certified=False,coverage_complete=False)
        c.execute(f"update {tab} set payload=? where model=?",(canon(r),mid))
        c.execute("update stage643_current_recorded_pool set payload=? where rank_table=? and model=?",(canon(q),tab,mid))
        c.execute("insert into stage643_ipm_rank_recheck values(?,?,?)",(tab,mid,canon(patch)))
      c.commit()
      rp.need(c.execute("PRAGMA integrity_check").fetchall()==[("ok",)] and not c.execute("PRAGMA foreign_key_check").fetchall(),"database integrity")
      c.execute("attach database ? as prior",(base.resolve().as_uri()+"?mode=ro&immutable=1",));untouched=0
      for t, in old.execute("select name from sqlite_master where type='table' order by name"):
        rp.need(c.execute(f'SELECT count(*) FROM "{t}"').fetchone()==old.execute(f'SELECT count(*) FROM "{t}"').fetchone(),"row census")
        if t not in mutable:
          for a,b in (("main","prior"),("prior","main")):
            rp.need(c.execute(f'SELECT 1 FROM (SELECT * FROM {a}."{t}" EXCEPT SELECT * FROM {b}."{t}") LIMIT 1').fetchone() is None,"immutable table drift: "+t)
          untouched+=1
      summary={}
      for tab in rp.RANKS:
        subset=[x for x in patches if x["rank_table"]==tab]
        statuses=C.Counter(json.loads(x[0])["status"] for x in c.execute("select payload from stage643_current_recorded_pool where rank_table=?",(tab,)))
        summary[tab]={"rechecked":len(subset),"restored":sum(x["restored"] for x in subset),"held":sum(not x["restored"] for x in subset),"all_statuses":dict(statuses),"updated_bounds":sum(len(x["changes"]) for x in subset)}
      result={"base_sha256":BASE,"proof_sha256":rp.sha(proof),"target_sha256":rp.sha(roster),"rank_status":summary,"unchanged_original_tables":untouched,"logical_delta_sha256":rp.logical_hash(c,mutable|{"stage643_ipm_rank_recheck"}),"global_certified":False,"production_changed":False,"complete":False}
      sources={}
      for s,n,points,unknown in c.execute("select source_id,count(*),sum(lexical_point_ipm is not null),sum(ipm_upper is null) from ipm_lexeme_source group by source_id order by source_id"):
        sources[s]={"records":n,"points":points,"unknown_upper":unknown}
      rp.need(len(sources)==23 and sum(x["records"] for x in sources.values())==56650,"final source census")
      result["source_census"]=sources
      result["source_points"]=sum(x["points"] for x in sources.values())
      result["unknown_upper"]=sum(x["unknown_upper"] for x in sources.values())
      c.close();old.close();orig.close()
      rp.need(rp.sha(base)==base_sha,"base mutated")
      result["output_sha256"]=rp.sha(target)
      os.replace(target,output);receipt.write_text(canon(result)+"\n")
      print(canon(result),flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser()
    for k in ("base","original","proof","roster","output","receipt"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--parent-receipt",type=Path);a=p.parse_args()
    run(a.base,a.original,a.proof,a.roster,a.output,a.receipt,a.parent_receipt)
