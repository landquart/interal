"""Score only after independent labels and scorer-only predictions have been committed."""
import argparse,collections,hashlib,json,math,pathlib,random,re,unicodedata
Z=1.6448536269514722
POS=set('ADJ ADP ADV AUX CCONJ DET INTJ NOUN NUM PART PRON PROPN PUNCT SCONJ SYM VERB X'.split())
def norm(s):return unicodedata.normalize('NFC',s).casefold().replace('’',"'").strip()
def rows(f):
 with open(f) as q:
  for line in q:yield json.loads(line)
def sha(f):
 with open(f,'rb') as q:return hashlib.file_digest(q,'sha256').hexdigest()
def by_id(f):
 out={}
 for r in rows(f):
  assert r['uid'] not in out
  out[r['uid']]=r
 return out
def lab(x):
 if x.get('status')!='decidable':return None
 lem=x.get('lemmas');pos=x.get('upos')
 if not lem or not pos or len(lem)!=len(pos) or set(pos)-POS:return None
 return tuple(map(norm,lem)),tuple(pos)
def wbound(p,n):
 if not n:return 0
 return (p+Z*Z/(2*n)-Z*math.sqrt(p*(1-p)/n+Z*Z/(4*n*n)))/(1+Z*Z/n)
def metric(rows,wcol,seed,nboot):
 rng=random.Random(seed);dims=['lemma','upos','joint','boundary']
 G=collections.defaultdict(lambda:[0.]*5); strata=collections.defaultdict(float)
 for r in rows:
  w=float(r[wcol]);v=G[(r['cluster'],r['stratum'])];v[0]+=w;strata[r['stratum']]+=w
  for i,name in enumerate(dims,1):v[i]+=r['ok'][name]*w
 # A group can span strata; resample the entire group and retain stratum calibration.
 groups=collections.defaultdict(dict)
 for (c,g),v in G.items():groups[c][g]=v
 total=sum(strata.values()); cluster_weights=[sum(v[0] for v in group.values()) for group in groups.values()]
 neff=total**2/sum(w*w for w in cluster_weights) if total else 0
 keys=sorted(groups); draws=[[] for _ in dims]
 raw=[sum(v[i] for v in G.values())/total if total else 0. for i in range(1,5)]
 for _ in range(nboot):
  accum=collections.defaultdict(lambda:[0.]*5)
  for c in rng.choices(keys,k=len(keys)):
   for g,v in groups[c].items():
    b=accum[g]
    for i in range(5):b[i]+=v[i]
  if any(accum[g][0]==0 for g in strata):continue
  for i in range(4):draws[i].append(sum(strata[g]*accum[g][i+1]/accum[g][0] for g in strata)/total)
 ret={}
 for i,k in enumerate(dims):
  d=sorted(draws[i]);b=d[int(.05*len(d))] if d else 0; l=wbound(raw[i],neff)
  ret[k]={'estimate':raw[i],'bootstrap_percentile_lower_95':b,'cluster_effective_wilson_lower_95':l,'conservative_lower_95':min(b,l)}
 return {'positions':len(rows),'clusters':len(groups),'kish_cluster_n_eff':neff,'bootstrap_valid':len(draws[0]),'values':ret}
def main(a):
 K=by_id(a.keys);P=by_id(a.predictions); voters=[by_id(f) for f in a.votes]
 assert len(voters)>=2 and set(P)<=set(K) and all(set(v)<=set(K) for v in voters)
 assert not any(set(x)&{'prediction','target_lemma','target_upos','candidate'} for v in voters for x in v.values())
 ok=[];notes=collections.Counter()
 for uid,k in K.items():
  ballot=[lab(v[uid]) for v in voters if uid in v];cons=collections.Counter(x for x in ballot if x is not None).most_common()
  ref=None
  if cons and cons[0][1]>=2 and cons[0][1]>len(voters)/2:ref=cons[0][0]
  if not ref:notes['unresolved']+=1
  pr=lab(P[uid]) if uid in P else None
  if not pr:notes['missing_prediction']+=1
  same=bool(ref and pr and len(ref[0])==len(pr[0]))
  c={'lemma':bool(same and ref[0]==pr[0]),'upos':bool(same and ref[1]==pr[1]),'boundary':same}
  c['joint']=c['lemma'] and c['upos']
  ok.append({**k,'ok':c,'ref_decidable':bool(ref)})
 result={'evidence':a.evidence,'keys_sha256':sha(a.keys),'prediction_sha256':sha(a.predictions),'sealed_vote_hashes':[sha(f) for f in a.votes],'unresolved_policy':'count unresolved/boundary/missing as failure for the gate; complete-case report secondary','status_counts':notes,'representative_holdout':metric(ok,'weight',a.seed,a.boot),'conditional_on_reference_agreement':metric([r for r in ok if r['ref_decidable']],'weight',a.seed,a.boot)}
 t=result['representative_holdout']['values'];result['numeric_gate_met']=t['lemma']['conservative_lower_95']>=.99 and t['upos']['conservative_lower_95']>=.98
 result['human_acceptance']=bool(a.evidence=='human_in_corpus' and result['numeric_gate_met'])
 pathlib.Path(a.out).write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n')
 print(json.dumps(result,ensure_ascii=False))
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for a in ('keys','predictions','out'):p.add_argument('--'+a,required=True)
 p.add_argument('--votes',nargs='+',required=True);p.add_argument('--evidence',choices=['model_in_corpus','human_in_corpus'],required=True)
 p.add_argument('--seed',type=int,required=True);p.add_argument('--boot',type=int,default=3000);main(p.parse_args())
