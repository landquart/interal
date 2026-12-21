"""Cross-check every sensitivity row from the separately serialized export-B, using integer ratios. No SQLite or pipeline modules."""
import collections,csv,gzip,hashlib,json,sys,unicodedata
from pathlib import Path
C=collections.Counter
nfc=lambda s:unicodedata.normalize('NFC',s).casefold().replace('’',"'").replace('‑','-').replace('‐','-') if s else ''
def six(n,d):
 i,r=divmod(n*10**12,d)
 if r*2>d or (r*2==d and i&1):i+=1
 return '%d.%06d'%(i//10**6,i%10**6)
def records(p):
 with gzip.open(p,'rt',encoding='utf-8',newline='') as f:yield from csv.DictReader(f,delimiter='\t')
def verify(out,export,priv,partial=False):
 s=json.loads((out/'summary.json').read_text());cov=json.loads((export/'coverage.json').read_text())
 assert s['N']==cov['overall']['N'] and s['blocks']==cov['block_count']
 if not partial:assert s['blocks']==1425 and s['mode']=='verified_full_R4'
 else:assert s['mode']=='PARTIAL_PREFIX_NOT_A_CORPUS_RATE'
 N=s['N']; ds={kind:{x['name']:x['N'] for x in cov['scopes'] if x['scope']==kind} for kind in ('source','genre')}
 wanted={x['projected_D415_surface'] for x in records(out/'D415_all_memberships.private.tsv.gz')}
 all_n={}; parts={tag:collections.defaultdict(dict) for tag in ds};targetn=collections.defaultdict(C);targetu=collections.defaultdict(C)
 for row in records(export/'french_mixed.lemma_pos.scopes.tsv.gz'):
  kind,l,p=row['scope'],row['lemma'],row['upos'];k=l,p
  if kind=='overall':
   assert k not in all_n
   all_n[k]=int(row['n'])
   if nfc(l) in wanted:targetn[nfc(l)][p]+=all_n[k]
  elif kind in ds:
   g=row['source_or_genre'];assert g not in parts[kind][k] and ds[kind][g]==int(row['N']);parts[kind][k][g]=int(row['n'])
  else:assert kind=='source_genre'
 for line in gzip.open(priv/'french_mixed.unconfirmed_lemma_pos.private.jsonl.gz','rt',encoding='utf-8'):
  u=json.loads(line)
  if u['scope']=='overall' and nfc(u['candidate_lemma']) in wanted:
   assert u['confirmed_frequency_claim'] is False
   targetu[nfc(u['candidate_lemma'])][u['candidate_upos']]+=u['unconfirmed_occurrences']
 checks=C();rows=0
 for row in records(out/'leave_one_out.private.tsv.gz'):
  k=row['lemma'],row['UPOS'];n=all_n.pop(k);rows+=1
  assert n==int(row['confirmed_n']) and six(n,N)==row['global_lower_IPM']
  for kind,Ng in ds.items():
   count=parts[kind].pop(k)
   assert n==sum(count.values())
   low=row['omit_'+kind+'_for_minimum'];hi=row['omit_'+kind+'_for_maximum']
   elig={x for x in Ng if 0<Ng[x]<N}
   if not elig:assert not low and not hi;continue
   assert low in elig and hi in elig
   A,B=n-count.get(low,0),N-Ng[low];X,Y=n-count.get(hi,0),N-Ng[hi]
   assert six(A,B)==row['minimum_'+kind+'_LOO_IPM'] and six(X,Y)==row['maximum_'+kind+'_LOO_IPM']
   # Verify both claimed extrema against every single potential omission, independently of generator tie logic.
   for g in elig:
    a,b=n-count.get(g,0),N-Ng[g]
    assert A*b<=a*B and X*b>=a*Y
    checks[kind]+=1
 assert not all_n and not any(parts[k] for k in parts)
 targetrows=0
 for row in records(out/'D415_all_memberships.private.tsv.gz'):
  k,p=row['projected_D415_surface'],row['UPOS_exact_match'];t,u=targetn[k],targetu[k]
  assert t[p]==int(row['confirmed_same_lemma_UPOS_lower_count']) and u[p]==int(row['unverified_same_candidate_UPOS']) and sum(t.values())-t[p]==int(row['confirmed_other_UPOS']) and sum(u.values())-u[p]==int(row['unverified_other_UPOS'])
  targetrows+=1
 assert targetrows==s['D415']['checked_memberships']==1364 and rows==s['pooled_confirmed_lemma_POS']
 return dict(language='fr',comparison='independently serialized export-B against all SQL sensitivity/target rows; independent full direct raw-token recount performed upstream',confirmed_lemma_UPOS=rows,checked_omissions=dict(checks),checked_index_rows=targetrows,verified=True)
if __name__=='__main__':
 args=sys.argv[1:]; partial='--partial' in args;args=[x for x in args if x!='--partial'];print(json.dumps(verify(*map(Path,args),partial=partial),sort_keys=True))
