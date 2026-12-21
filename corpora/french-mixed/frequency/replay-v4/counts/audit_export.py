"""Independent integer rational scope/release check; no text input or references."""
import argparse,gzip,collections,json,re,hashlib
from decimal import Decimal
from pathlib import Path
C=collections.Counter
def units(n,N):
 q,r=divmod(n*10**12,N)
 return q+int(2*r>N or (2*r==N and q%2))
def check(d):
 cov=json.loads((d/'coverage.json').read_text())
 assert cov['language']=='fr'
 groups={ (x['scope'],x['name'],x['genre']):x for x in cov['scopes']}
 table=d/'french_mixed.lemma_pos.scopes.tsv.gz'
 truth=C(); actual=C(); summed=C(); pos_by_lemma={}
 with gzip.open(table,'rt',encoding='utf-8') as f:
  assert next(f).rstrip()=='scope\tsource_or_genre\tgenre\tlemma\tupos\tn\tN\tIPM'
  for line in f:
   k,a,b,l,p,n_,N_,v=line.rstrip('\n').split('\t');n,N=int(n_),int(N_)
   assert N==groups[k,a,b]['N'] and n>0 and n<=N
   assert re.fullmatch(r'\d+\.\d{6}',v) and Decimal(v)*1000000==units(n,N)
   summed[k,a,b]+=n
   if k=='source_genre':
    truth['source',a,'',l,p]+=n;truth['genre',b,'',l,p]+=n;truth['overall','','',l,p]+=n
   else:
    tag=k,a,b,l,p
    assert tag not in actual
    actual[tag]=n
   if k=='overall':pos_by_lemma.setdefault(l,{})[p]=n
 assert truth==actual
 for k,x in groups.items():assert x['N']-x['unconfirmed']==summed[k]
 data=json.loads((d/'french_mixed.lemma.cleaned_ipm6.json').read_text(),parse_float=Decimal)
 possible={}
 for l,x in pos_by_lemma.items():
  values=sorted(x.values(),reverse=True)
  if len(values)==1 or values[0]>values[1]:possible[l]=values[0]
 if 'ranked_entries' in cov:
  with (d/'french_mixed.lemma_main_pos.tsv').open() as f:
   assert 'confirmed_occurrences_lower_bound' in next(f)
   accepted={}
   for ln in f:
    l,pos,st,n,other,v=ln.rstrip('\n').split('\t')
    n=int(n)
    assert l in pos_by_lemma and pos_by_lemma[l][pos]==n
    assert n==max(pos_by_lemma[l].values()) and Decimal(v)*1000000==units(n,cov['overall']['N'])
    if st=='conditional_leader_same_candidate_pool_only':
     assert possible[l]==n
     accepted[l]=n
    else:assert st=='pos_uncertain_possible_flip'
  assert len(accepted)==cov['ranked_entries'] and len(pos_by_lemma)-len(accepted)==cov['withheld_pos_uncertain']
  possible=accepted
 assert list(data)==[str(i+1) for i in range(len(data))]
 seq=[]
 for rank,x in data.items():
  assert len(x)==1
  l,val=next(iter(x.items())); n=possible.pop(l)
  assert val*1000000==units(n,cov['overall']['N'])
  seq.append((-n,l))
 assert not possible and seq==sorted(seq)
 for ln in (d/'SHA256SUMS').read_text().splitlines():
  h,p=ln.split('  ',1)
  with (d/p).open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==h
 print(json.dumps({'arithmetic':'integer-rational independent','scope_identities':'all_exact','verified_export_ranks':len(data),'uncertainty_accounted':True,'hashes':'all match','root_status':cov['status']},indent=2))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('export_dir',type=Path);check(p.parse_args().export_dir)
