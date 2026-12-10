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
V="vest:de:prefix:direction:in"
TR="trah:de:prefix:direction:ad"
PO="pon:de:prefix:together:con"
SPECS=(
(V,"desinvestition",("Desinvestition","Direktinvestition","Investmentfonds"),{V:12570,V+":postroot:action:tion":12569,"vest:de:english-pivot:investor":12575},
 {127:"0cde0fc3f3013c0d19d88bdec94789d0f1a7ce14bda128b40562004a1836a28d",136:"5d24a2586992d9b60e21aaec775a6703c9982d203c1387120d1530c21078c62f"},
 ("e4b5d0f811823455ba51cbc50ecbe5b12de08fd40fcb9e1ca552a16b80168081","0147cbdffa8d3f17f43853fe9612ba9682e7bc2d78faa719a9e64468e66d1ce7")),
(TR,"attraktivieren",("attraktivieren","attraktivieren","unattraktiv"),{"trah:de:latin-pivot:attractivus":12164},
 {126:"e4885cd4d44e5b4e21237f28cb48250c24ca404a7d36f6f4f83fd43a302c0b62"},
 ("22f07ac1a7e6eaa074769615c731d280ca5ed46901695a0c6eb036fd4e40ba4d","9a272efac9ee85b6553e68dbb84068da71787079267b9c98d2612590e5aa93f6")),
(PO,"dekomponieren",("Hauptkomponente","Komponistin","dekomponieren","durchkomponieren"),{"pon:de:german-pivot:komponist":9162,"pon:de:latin-pivot:componens":9153,"pon:de:latin-pivot:compositio":9155},
 {"base":"3b60d2b0171f6bfe8569bbc4f964f6983f32baf6513441377656cd786df67b94"},
 ("f55e997a1573e4c12a2c240ade118d6f11eb0eebb822fc58ddb748e802d4061d","7a46b9ddd53870e230e05610c017d23483ac1becdee2c4ea5a3f4f4d831c77dd")),
)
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
def archive(c,old,cased,event_pins,orig_pins):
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
  ck(rs==[(m,*ident[s],"de")] and q(c,"select 1 from model where id=? and language='de'",(m,))==[(1,)]
     and not q(c,"select 1 from suspended_experimental_binding where scope=?",(s,)),"live_owner_partition")
 ck(bool(q(c,"select 1 from model where id=?",(old,)))==(old in route.values()),"parent_survival")
 regs={}
 for n,rt in enumerate(T):
  raw=[payload(c,t,"rank_table=? AND model=?",(rt,old)) for t in A]
  ck(sha(raw[0])==orig_pins[n],"original_archive_hash")
  o,h,p=map(js,raw)
  edges=o["recorded_competitors"]
  ck(edges==h["recorded_competitors"]==p["recorded_competitors"] and len({e[1] for e in edges})==len(edges)
     and [head(e[1]) for e in edges]==[x.casefold() for x in cased]
     and all(len(e)==4 and e[0]=="external" and 0<=e[-1]<=e[-2]<=100 for e in edges),"complete_equal_archive_roster")
  ck({z["lexeme"] for z in o["documented_candidates"]}=={v[0] for v in ident.values()},"archive_documented_cohort")
  for e in events:
   r,pool=map(js,e["original_rank"][rt])
   ck(pool["recorded_competitors"]==edges and not r["open_internal_competitors"] and not r["open_prior_competitors"] and
      sorted(map(tuple,r["open_external_competitors"]))==sorted((x[1],x[2]) for x in edges) and
      {z["lexeme"] for z in r["documented_candidates"]}=={z["lexeme"] for z in e["original_admitted_binding_locks"].values()},"owner_archived_competitor_snapshot")
  regs[rt]=(edges,{t:sha(x) for t,x in zip(A,raw,strict=True)})
 return route,ident,regs
def rank(c,m,w,rt,old,route,ident,edges,hashes,key,cap,event_pins):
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
  ck(d["reference"] in byref and d["language"]=="de" and d["family"]==md["family"] and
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
 acaps=[{"edge":e,"maximum_F":min(e[-1],cap) if head(e[1])==key else e[-1],
         "kind":"native_recorded_spelling_upper" if head(e[1])==key else "pinned_historical_cap"} for e in edges]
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
 out=[];skips={}
 for p,key,C,models,ev,pins in SPECS:
  if key not in folded:
   skips.update({P+m:"missing_native_cap:"+key for m in models});continue
  old=P+p
  try: route,ident,regs=archive(c,old,C,ev,pins)
  except (KeyError,ValueError) as e:
   skips.update({P+m:str(e) for m in models});continue
  for m0,n in models.items():
   m=P+m0; rows=[];gates={}
   for t in T:
    try: rows.append(rank(c,m,"et11:lexeme:"+str(n),t,old,route,ident,*regs[t],key,folded[key],ev))
    except (KeyError,ValueError) as e:gates[t]=str(e)
   if gates:skips[m]=gates
   else:out.extend(rows)
 return {"models":out,"skipped":skips,"native_F_upper_caps":folded,"global_certified":False,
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
