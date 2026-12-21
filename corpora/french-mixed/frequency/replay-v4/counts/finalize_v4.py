"""Second independent SQL reconciliation; enrich candidate uncertainty and SMS aggregate."""
import bisect,csv,gzip,hashlib,json,sqlite3,sys
from collections import Counter
from pathlib import Path
from reduce_fr import ipm,sha
root=Path(sys.argv[1]);stage=Path(sys.argv[2]);dbname=sys.argv[3] if len(sys.argv)>3 else stage
db=sqlite3.connect(f'file:{root}/replay-{dbname}.sqlite?mode=ro',uri=True)
out=root/f'export-{stage}'
private=root/f'private-{stage}';private.mkdir(exist_ok=True)
assert db.execute('SELECT COUNT(*),SUM(docs),SUM(source_words) FROM block').fetchone()==(1425,233463,46124167)
N,C,U=db.execute('SELECT SUM(N),SUM(counted),SUM(unknown) FROM block').fetchone()
assert C+U==N
assert C==db.execute('SELECT SUM(n) FROM counts').fetchone()[0]
assert U==db.execute('SELECT SUM(n) FROM uncertain').fetchone()[0]
for scope in ('src,genre','src','genre'):
 observed={tuple(x[:-1]):x[-1] for x in db.execute(f'SELECT {scope},SUM(n) FROM uncertain GROUP BY {scope}')}
 expected={tuple(x[:-1]):x[-1] for x in db.execute(f'SELECT {scope},SUM(unknown) FROM denominator GROUP BY {scope}')}
 assert all(expected[k]==observed.get(k,0) for k in expected) and not observed.keys()-expected.keys()
with (private/'french_mixed.unconfirmed_lemma_pos.private.jsonl.gz').open('wb') as f,gzip.GzipFile(filename='',fileobj=f,mode='wb',mtime=0) as g:
 for scope,cols,group in [('source_genre','src,genre','src,genre'),('source',"src,''",'src'),('genre',"genre,''",'genre'),('overall',"'',''",'')]:
  total=0
  for s,a,l,p,n in db.execute(f'SELECT {cols},lemma,pos,SUM(n) FROM uncertain GROUP BY '+(group+',' if group else '')+'lemma,pos ORDER BY 1,2,3,4'):
   g.write((json.dumps(dict(scope=scope,source_or_genre=s or None,genre=a or None,candidate_lemma=l or None,candidate_upos=p or None,unconfirmed_occurrences=n,status='unresolved_model_candidate' if l else 'unresolved_no_candidate',confirmed_frequency_claim=False),ensure_ascii=False)+'\n').encode());total+=n
  assert total==U
lead={}
for l,p,n in db.execute('SELECT lemma,pos,SUM(n) FROM counts GROUP BY lemma,pos'):
 lead.setdefault(l,[]).append((p,n))
u=dict(db.execute("SELECT lemma,SUM(n) FROM uncertain WHERE lemma<>'' GROUP BY lemma"))
rows={}
one=out/'french_mixed.lemma_main_pos.tsv'
with one.open('w') as f:
 w=csv.writer(f,delimiter='\t',lineterminator='\n');w.writerow(['lemma','leading_confirmed_pos','status','confirmed_occurrences_lower_bound','other_confirmed_occurrences','confirmed_ipm_lower_bound'])
 for l,ps in sorted(lead.items()):
  ps.sort(key=lambda t:(-t[1],t[0]));p,n=ps[0];other=sum(x[1] for x in ps[1:]);runner=ps[1][1] if len(ps)>1 else 0
  state='pos_uncertain_possible_flip' if n<=runner+u.get(l,0) else 'conditional_leader_same_candidate_pool_only'
  w.writerow([l,p,state,n,other,ipm(n,N)])
  if state.startswith('conditional'): rows[l]=(p,n)
two=out/'french_mixed.lemma.cleaned_ipm6.json'
ordered=sorted(rows,key=lambda l:(-rows[l][1],l))
# Conditional rank interval among all observed candidate lemmas, including entries
# omitted from the ranked confirmed JSON. Not valid if unresolved lemma assignments change.
floor={l:max(n for _,n in ps) for l,ps in lead.items()}
ceiling={l:floor.get(l,0)+u.get(l,0) for l in floor.keys()|u.keys()}
sorted_floor=sorted((-n,l) for l,n in floor.items() if n)
sorted_ceiling=sorted((-n,l) for l,n in ceiling.items() if n)
with (private/'french_mixed.conditional_rank_bounds.private.tsv').open('w',encoding='utf-8',newline='') as f:
 w=csv.writer(f,delimiter='\t',lineterminator='\n')
 w.writerow(['lemma','reported_lower_count_rank','confirmed_best_pos_lower','same_candidate_pool_upper','conditional_best_rank_including_unresolved_competitors','conditional_worst_rank_including_unresolved_competitors'])
 for rank,l in enumerate(ordered,1):
  lo,hi=floor[l],ceiling[l]
  best=1+bisect.bisect_left(sorted_floor,(-hi,l))
  worst=1+bisect.bisect_left(sorted_ceiling,(-lo,l))-int(hi>lo)
  assert best<=worst
  w.writerow([l,rank,lo,hi,best,worst])

with two.open('w') as f:
 f.write('{\n');f.write(',\n'.join('  '+json.dumps(str(i))+': {'+json.dumps(l,ensure_ascii=False)+': '+ipm(rows[l][1],N)+'}' for i,l in enumerate(ordered,1)));f.write('\n}\n')
sms_removed=db.execute("SELECT COALESCE(SUM(n),0) FROM technical WHERE disposition='lexical_removed'").fetchone()[0]
sms_ineligible=db.execute("SELECT COALESCE(SUM(n),0) FROM technical WHERE disposition='already_ineligible'").fetchone()[0]
assert sms_removed==db.execute("SELECT COALESCE(SUM(n),0) FROM exclusions WHERE reason='source_sms_placeholder'").fetchone()[0]
covpath=out/'coverage.json';cov=json.loads(covpath.read_text())
# Drop implementation-only block keys. No source raw data is exported.
cov['provenance']={k:v for k,v in cov['provenance'].items() if not k.startswith('tech_docs:')}
cov.update(confirmed_frequency_semantics='lower bound, not an estimate of all corpus uses',primary_pos_semantics='only leaders which cannot flip when reallocating unresolved occurrences assigned the same candidate lemma; other unresolved or mislemmatized forms may still change POS; uncertain leaders excluded from ranked JSON',rank_semantics='JSON order ranks attested lower counts only; private rank intervals conditional on retaining model candidate lemmas and the deterministic lexical tiebreak. Candidate-null and mislemmatized observations invalidate unconditional guarantees.',ranked_entries=len(rows),withheld_pos_uncertain=len(lead)-len(rows),source_mask=dict(known_sms_tags=11132,exact_child_tokens_lost_from_N=sms_removed,exact_child_tokens_already_ineligible=sms_ineligible))
covpath.write_text(json.dumps(cov,ensure_ascii=False,indent=2)+'\n')
files=sorted(p for p in out.iterdir() if p.is_file() and p.name!='SHA256SUMS')
(out/'SHA256SUMS').write_text(''.join(f'{sha(p)}  {p.name}\n' for p in files))
with (private/'README.json').open('w') as f:json.dump(dict(N=N,confirmed=C,uncertain=U,meaning='Unverified model candidates, not zero and not a validated list. No source text.'),f,indent=2)
