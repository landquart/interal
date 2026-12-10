import argparse,collections,hashlib,json,math,sqlite3
from pathlib import Path
R=("stage643_model_rank","stage643_working_rank")
LOG="53a8fdf438505fa75283c4467d59c6c88376ba2018b32f375adfd3c3112883e0"
def sha(p):
 with open(p,"rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def H(p):return hashlib.sha256(p.encode()).hexdigest()
def compute(c):
 D=collections.defaultdict(list)
 for o,r,raw in c.execute("select legacy_model,revision,payload from stage643_owner_postroot_batch_model_split_history order by revision"):
  if o.split(":")[3] in ("en","de","ru"): D[o].append((r,H(raw),json.loads(raw)))
 live={m:(l,s,w,b) for m,l,s,w,b in c.execute("select m.id,m.lexeme_id,m.sense_id,i.word,b.model_id from membership m join binding b on m.id=b.membership_id join lexical_identity i on i.id=m.lexeme_id")}
 out=[]
 def raw(t,o,rt=None):
  ans=c.execute(f"select payload from {t} where model=?"+(" and rank_table=?" if rt else ""),(o,rt) if rt else (o,)).fetchall()
  return ans[0][0] if len(ans)==1 else None
 for o,ev in sorted(D.items()):
  cert={}
  for t in R:
   ars=(raw(t,o),raw("stage643_current_recorded_pool",o,t),raw("stage643_original_cap_model_disposition",o,t))
   if not all(s is not None for s in ars):break
   a,b,h=map(json.loads,ars)
   floor=b["representative_F_lower"]; prev=h["recorded_competitors"]; curr=b["recorded_competitors"]; win=b["documented_representative"]
   if not(a["new_or_changed_model_competitor_coverage_requires_recheck"] and b["status"]=="coverage_recheck_required" and win==a["documented_representative"] and win and b["strict_recorded_representative"] is None):break
   if prev!=curr or floor is None or any(x[0]!="external" or not math.isfinite(x[-1]) or not x[-1]<floor for x in curr):break
   if any(a[k] for k in ("open_internal_competitors","open_prior_competitors")) or sorted(map(tuple,a["open_external_competitors"]))!=sorted((x[1],x[2]) for x in curr):break
   route={}; ok=True
   for n,e_sha,e in ev:
    old_rank,old_pool=map(json.loads,e["original_rank"][t])
    lock=e["original_admitted_binding_locks"]; move=e["exact_scope_routing"]
    if not (e["authority"]=="user_direct_correction" and e["legacy_model_survives"] and not any(e[k] for k in ("archived_original_competitors_require_scope_routing","comparator_arrays_copied_to_children","strict_or_global_certification_preserved","suspended_scope_locks_kept_on_legacy")) and old_pool["recorded_competitors"]==prev): ok=False;break
    if set(lock)!=set(move) or {v["lexeme"] for v in lock.values()}!={v["lexeme"] for v in old_rank["documented_candidates"]} or (route and {k for k,m in route.items() if m==o}!=set(move)):ok=False;break
    if any((v["lexeme"],v["sense"],v["word"])!=live.get(k,())[:3] for k,v in lock.items()):ok=False;break
    route.update(move)
   if not ok or not route or any(k not in live or live[k][3]!=m for k,m in route.items()):break
   stays={k for k,v in live.items() if v[3]==o}
   if stays!={k for k,m in route.items() if m==o} or {live[k][0] for k in stays}!={v["lexeme"] for v in a["documented_candidates"]}:break
   cands={v["lexeme"]:v["F"] for v in a["documented_candidates"]}
   if win not in cands or floor!=cands[win][0] or any(not v[1]<floor for k,v in cands.items() if k!=win):break
   cert[t]=dict(legacy=o,winner=win,lower=floor,recorded=curr,active_member_ids=sorted(stays),all_route=route,
      owner_seals=[[r,h] for r,h,_ in ev],rank_sha256=H(ars[0]),current_pool_sha256=H(ars[1]),archive_pool_sha256=H(ars[2]))
  if len(cert)==2:out.append(dict(legacy=o,projections=cert))
 return out
if __name__=="__main__":
 p=argparse.ArgumentParser()
 for n in ("base","parent"):p.add_argument(n,type=Path)
 a=p.parse_args()
 parent=json.loads(a.parent.read_text())
 if parent["logical_sha256"]!=LOG or parent["physical_sha256"]!=sha(a.base):raise ValueError("D175 input lock")
 c=sqlite3.connect(a.base.resolve().as_uri()+"?mode=ro&immutable=1",uri=True)
 out=compute(c)
 print(json.dumps({"parent_logical_sha256":LOG,"scope":"owner retained national recorded roster only","models":out},sort_keys=True,ensure_ascii=False,indent=2))

