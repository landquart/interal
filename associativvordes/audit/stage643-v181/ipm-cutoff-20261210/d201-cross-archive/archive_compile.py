#!/usr/bin/env python3
"""Read-only scoped replay for new native upper F bounds. No assignments."""
import hashlib,json,math,sqlite3,sys
from pathlib import Path
P="stage643:model:"
T=("stage643_model_rank","stage643_working_rank")
POOL="stage643_current_recorded_pool"
A=("stage643_original_cap_model_disposition","stage643_archive_head_disposition","stage643_archive_POS_disposition")
EV="stage643_owner_postroot_batch_model_split"
HIST=EV+"_history"
SPECS=(
("son:de:prefix:back:re",("kernresonanzspektroskopie",),("Kernresonanzspektroskopie",),{"son:de:latin-pivot:resonans":10908},
 {126:"5a65b71f76581eb3b8e5ec7473f5a95b3e29ce821991e5551779b074b27b98b2",146:"b42becafd5afdaaecf2a98c8f710574983d6016e5b04d02e0b12a75e16b68005"},
 ("cf3664cb958f86329bda5c5211a5d8ff7015f441d604e5e2fea6d71172ebd965","c4850037756daa7690efc8109e84a82012a164c39c26b7bf959ac6aa2c00da62"),()),
("tribu:en:prefix:together:con",("contributorily","noncontributory"),("contributive","contributorily","noncontributory"),{"tribu:en:latin-pivot:contributio":12234},
 {127:"33c5b14b14e41b3fa4ebdc4b001899b63e17547a644c0ffb6bd38feeca86710d"},
 ("d9058ee402b1ce87b87522b8e2838720a00f0da71d96e0cc3ac49f7492b377a8","6efb3b152d5fd3203a55168c28229983a75010ad108b3d29fd14cced84b3dc9b"),()),
("sequ:en:prefix:together:con",("consequentness",),("consequentness",),{"sequ:en:latin-pivot:consequens":10538},
 {159:"e180f8b3f637863459a805f3202c0154ace030dde7d9d3f7ff706b867e94fc6c"},
 ("a93ac2e5ed3d0dc5a29e66c1bf74ffabca507db09860ba2b9502384ddc6436f5","4d106434d518fafc3224ed927899fffaacca7382600274b759256c6c60bd1dd1"),()),
("port:de:prefix:back:re",("regenbogenreporter",),("Bildreporter","Regenbogenreporter","Reportage","Reporterin"),{"port:de:english-pivot:reporter":9263},
 {127:"0481625c128c16d6a848c871887f8736cd5142ab2fc738cf9617145e009d7823"},
 ("00798b57cadf9f11b4e57e74325c64e76c1459aa4a685e4bb1fe85577965869e","13c33765e282cd29e38ae9e0c07c7748dfa10db7108c88761d6a40c79adac60c"),()),
("sign:en:prefix:direction:ad",("assigner","misassignment"),("assignable","assigner","assignor","misassignment","reassign","reassignment"),{"sign:en:french-pivot:assignement":10634},
 {130:"aeb5c3adbfbad7e62a2b33e1ed36c7ae4f7afcd7f25011699d42bd88850230d5"},
 ("873f1e63a027d90ace8e67a48914f778e1289c8186295db066c07bc6eb1b0f94","3d97a45ee568125199c192db3ee9fa041baa9d60720b10f54fe047d2d4a236fa"),()),
("dic:en:prefix:against:contra",("self-contradiction","self-contradictory"),("contradictoriness","self-contradiction","self-contradictory"),{"dic:en:latin-pivot:contradictio":3662},
 {126:"0764b321d8a388fb23a38db45985121779275fe76831a47c5dacfe0313cb2204",142:"81f3d7f84c34c63c7482a514a2ab81fd5dc43b18a96b5d50f2f4a1ff2a678b80"},
 ("746bb37bf5e15e8137f939b7f10040f17fa4b6796323f678ff7ab3bc831dc284","7bac0d9668ffcd9667c2b73423ffadabedff51553e5ebb11c6000f5a2ad0424c"),
 (("et11:membership:3655",18.166713012646404),)),
)
SON_HEAD="kernresonanzspektroskopie"
SON_TAB="stage643_exact_de_recorded_native_batch_d193"
SON_MODEL=P+"spec:de:latin-pivot:spectrum"
SON_EXPECTED=33.85463992146533
def sha(x):return hashlib.sha256(x.encode()).hexdigest()
def ck(v,gate):
 if not v:raise ValueError(gate)
def js(x):return json.loads(x)
def q(c,sql,args=()):return c.execute(sql,args).fetchall()
def cell(c,sql,args):
 rs=q(c,sql,args);ck(len(rs)==1,"one_exact_record");return rs[0][0]
def payload(c,tab,where,args):return cell(c,f"SELECT payload FROM {tab} WHERE {where}",args)
def head(x):return x.replace(chr(92)+"t",chr(9)).split(chr(9),1)[0].casefold()
def ro(path):return sqlite3.connect(Path(path).resolve().as_uri()+"?mode=ro&immutable=1",uri=True)
def archive(c,old,cased,event_pins,orig_pins,internal,lang):
 hist=q(c,f"SELECT revision,payload FROM {HIST} WHERE legacy_model=? ORDER BY revision",(old,))
 if "base" in event_pins:
  ck(not hist,"unexpected_owner_revision")
  hist=[("base",payload(c,EV,"legacy_model=?",(old,)))]
 ck({i:sha(p) for i,p in hist}==event_pins,"owner_event_hash")
 route={};ident={}; events=[]
 for _,raw in hist:
  d=js(raw); r=d["exact_scope_routing"]; locks=d["original_admitted_binding_locks"]
  ck(d["authority"]=="user_direct_correction" and not d["comparator_arrays_copied_to_children"] and not d["suspended_scope_locks_kept_on_legacy"] and d["no_historical_membership_or_frequency_mutation"] and
     d["legacy_model_survives"]==(old in r.values()) and r.keys()==locks.keys(),"owner_authority_and_exact_scope")
  if route:ck(set(r)=={s for s,m in route.items() if m==old},"owner_event_continuation")
  for s,a in locks.items():
   v=(a["lexeme"],a["sense"],a["word"])
   ck(a["scope"]==s and ident.get(s,v)==v,"owner_identity_lock");ident[s]=v
  route.update(r);events.append(d)
 for s,m in route.items():
  rs=q(c,"""select b.model_id,m.lexeme_id,m.sense_id,i.word,m.language from binding b join membership m on b.membership_id=m.id
             join lexical_identity i on i.id=m.lexeme_id where m.id=?""",(s,))
  ck(rs==[(m,*ident[s],lang)] and q(c,"select 1 from model where id=? and language=?",(m,lang))==[(1,)]
     and not q(c,"select 1 from suspended_experimental_binding where scope=?",(s,)),"live_owner_partition")
 ck(bool(q(c,"select 1 from model where id=?",(old,)))==(old in route.values()),"parent_survival")
 regs={}
 for n,rt in enumerate(T):
  raw=[payload(c,t,"rank_table=? AND model=?",(rt,old)) for t in A]
  ck(sha(raw[0])==orig_pins[n],"original_archive_hash")
  o,h,p=map(js,raw)
  edges=o["recorded_competitors"]
  ck(edges==h["recorded_competitors"]==p["recorded_competitors"] and len({e[1] for e in edges})==len(edges)
     and [head(e[1]) for e in edges if e[0]=="external"]==[x.casefold() for x in cased] and tuple((e[1],e[-1]) for e in edges if e[0]=="internal")==internal
     and all(len(e)==4 and e[0] in ("external","internal") and 0<=e[-1]<=e[-2]<=100 for e in edges),"complete_equal_archive_roster")
  ck({z["lexeme"] for z in o["documented_candidates"]}=={v[0] for v in ident.values()},"archive_documented_cohort")
  for ref,_ in internal:
   ck(q(c,"select kind,lexeme_id from ipm_scope where id=? order by kind",(ref,))==[(k,ref.replace(":membership:",":lexeme:")) for k in ("admitted_unbound","archive")]
      and not q(c,"select 1 from binding where membership_id=?",(ref,))
      and not q(c,"select 1 from suspended_experimental_binding where scope=?",(ref,)),"archive_internal_scope_changed")
  for e in events:
   r,pool=map(js,e["original_rank"][rt])
   ck(pool["recorded_competitors"]==[v for v in edges if v[0]=="external"] and not r["open_internal_competitors"] and not r["open_prior_competitors"] and
      sorted(map(tuple,r["open_external_competitors"]))==sorted((x[1],x[2]) for x in edges if x[0]=="external") and
      {z["lexeme"] for z in r["documented_candidates"]}=={z["lexeme"] for z in e["original_admitted_binding_locks"].values()},"owner_archived_competitor_snapshot")
  regs[rt]=(edges,{t:sha(x) for t,x in zip(A,raw,strict=True)})
 return route,ident,regs
def rank(c,m,w,rt,old,route,ident,edges,hashes,caps,event_pins,lang):
 ck(not q(c,"select 1 from suspended_experimental_binding where model_id=?",(m,)),"suspended_scope")
 for t in ("residual","direct_model_review","direct_preferred_model"):
  ck(not q(c,f"select 1 from {t} where instr(payload,?)>0 limit 1",('"'+m+'"',)),f"held_scope:{t}")
 md=js(payload(c,"model","id=?",(m,)))
 ck((m==old or md["historical_superseded_model"]==old) and not md.get("unassigned_intake_competitors"),"successor_model_identity")
 byref={e[1]:e for e in edges}
 census=q(c,"select id,payload from stage643_v181_reconciled_census where instr(payload,?)>0",('"'+m+'"',))
 census_pins={}
 for i,x in census:
  d=js(x)
  ck(d["reference"] in byref and d["language"]==lang and d["family"]==md["family"] and
     not any(v.get("holds") for v in d["slots"]+d["supplementary_slots"]),"census_refs_or_held_slots")
  census_pins[i]=sha(x)
 rb=payload(c,rt,"model=?",(m,))
 pb=payload(c,POOL,"rank_table=? AND model=?",(rt,m))
 r,p=js(rb),js(pb)
 live=p["recorded_competitors"]
 ck(len({e[1] for e in live})==len(live) and all(byref.get(e[1])==e for e in live) and not r["open_internal_competitors"] and not r["open_prior_competitors"]
    and sorted(map(tuple,r["open_external_competitors"]))==sorted((e[1],e[2]) for e in live),"unaccounted_live_edge")
 ck(not r["global_certified"] and not p["global_certified"] and not r["coverage_complete"] and not p["coverage_complete"] and
    r["strict_representative_within_documented_and_recorded_residual_pool"] is None and p["strict_recorded_representative"] is None,"existing_certification_or_coverage")
 actual=q(c,"select membership_id,F_lower,F_upper from binding where model_id=?",(m,))
 own={s for s,dest in route.items() if dest==m}
 cand={z["lexeme"]:z["F"] for z in r["documented_candidates"]}
 ck({s for s,_,_ in actual}==own and set(cand)=={ident[s][0] for s in own}
    and len(cand)==len(r["documented_candidates"]) and all(cand[ident[s][0]]==[lo,hi] for s,lo,hi in actual),"child_documented_binding_roster")
 F=[max(z[j] for z in cand.values()) for j in (0,1)]
 ck(cand[w][0]==F[0] and F==r["frequency_bounds"] and p["representative_F_lower"]==F[0] and
    r["documented_representative"]==p["documented_representative"]==w
    and r["possible_documented_representatives"]==p["possible_documented_representatives"]==[w],"candidate_ambiguity")
 acaps=[{"edge":e,"maximum_F":min(e[-1],caps[head(e[1])]) if e[0]=="external" and head(e[1]) in caps else e[-1],
         "kind":"native_recorded_spelling_upper" if e[0]=="external" and head(e[1]) in caps else "pinned_historical_cap"} for e in edges]
 top=max([z["maximum_F"] for z in acaps]+[v[1] for x,v in cand.items() if x!=w])
 ck(top<F[0],f"strict_margin:{top}>={F[0]}")
 return dict(rank_table=rt,model=m,winner=w,F=F,maximum_possible_F=top,archive_all_caps=acaps,archive_pins=hashes,predecessor=old,
     owner_event_pins={str(k):v for k,v in event_pins.items()},exact_scopes={s:list(ident[s]) for s in sorted(own)},
     routed_out_scopes={s:{"destination":d,"identity":ident[s],"comparison":False} for s,d in sorted(route.items()) if s not in own},
     current_retained=live,census_pins=census_pins,rank_payload_sha256=sha(rb),current_recorded_pool_sha256=sha(pb))

def compile_db(c,caps):
 folded={}
 for k,v in caps.items():
  ck(isinstance(k,str) and k.casefold() not in folded and not isinstance(v,bool) and isinstance(v,(int,float)) and math.isfinite(v) and 0<=v<=100,"invalid_or_duplicate_native_cap")
  folded[k.casefold()]=float(v)
 out=[];skips={};sources={}
 for p,keys,C,models,ev,pins,internal in SPECS:
  old=P+p;lang=p.split(":")[1]
  used={k:folded[k] for k in keys if k in folded}
  if SON_HEAD in keys:
   rs=[]
   for rt in T:
    raw=payload(c,SON_TAB,"rank_table=? AND model=?",(rt,SON_MODEL))
    z=js(raw)
    ref=next(e[1] for e in z["original_competitors"] if e[0]=="external" and head(e[1])==SON_HEAD)
    ck(z["rank_table"]==rt and z["model"]==SON_MODEL and z["candidate_native_uppers"][ref]==SON_EXPECTED,"source_D193_scope_and_cap")
    if rt==T[0]:
     ck(sha(raw)=="00b2ea15eb177d0e0137c1feb4925e6f758d23b36714f817929c3c69ac75fb23","source_D193_pin")
    rs.append(dict(rank_table=rt,model=SON_MODEL,reference=ref,row_sha256=sha(raw)))
   used[SON_HEAD]=SON_EXPECTED
   sources[SON_HEAD]=rs
  missing=set(keys)-used.keys()
  if missing:
   skips.update({P+m:"missing_native_cap:"+",".join(sorted(missing)) for m in models});continue
  try: route,ident,regs=archive(c,old,C,ev,pins,internal,lang)
  except (KeyError,ValueError) as e:
   skips.update({P+m:str(e) for m in models});continue
  for m0,n in models.items():
   m=P+m0; rows=[];gates={}
   for t in T:
    try: rows.append(rank(c,m,"et11:lexeme:"+str(n),t,old,route,ident,*regs[t],used,ev,lang))
    except (KeyError,ValueError) as e:gates[t]=str(e)
   if gates:skips[m]=gates
   else:out.extend(rows)
 return {"models":out,"skipped":skips,"native_F_upper_caps":folded,"reused_source_pins":sources,"global_certified":False,
         "scope":"frozen archive and live pools only; supplied native upper F inputs must be validated by the caller"}
if __name__=="__main__":
 if len(sys.argv) not in (3,4):raise SystemExit("usage: archive_compile.py INPUT.sqlite CAPS.json [OUTPUT.json]")
 with ro(sys.argv[1]) as db:
  db.execute("PRAGMA query_only=ON")
  data=compile_db(db,json.loads(Path(sys.argv[2]).read_text()))
 s=json.dumps(data,ensure_ascii=False,sort_keys=True,allow_nan=False,indent=2)+"\n"
 if len(sys.argv)>3:
  with Path(sys.argv[3]).open("x",encoding="utf-8") as f:f.write(s)
 else: print(s,end="")
