"""Install a reviewed, strictly contextual itWaC lexical floor batch; default is isolation in RAM."""
import argparse,gzip,json,os,sqlite3,tempfile
from decimal import Decimal,ROUND_DOWN
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from automatic_frequency import canon,digest,dbread,intersect,recalc
P=argparse.ArgumentParser(description=__doc__)
for k in ('index','delta'):P.add_argument('--'+k,type=Path,required=True)
P.add_argument('--receipt',type=Path)
P.add_argument('--delta-sha',required=True);P.add_argument('--out',type=Path);A=P.parse_args()
assert digest(A.delta)==A.delta_sha
assert A.receipt or A.out
if A.receipt is None:A.receipt=A.out.with_suffix('.json')
S='it/sorted.it.lemma.unigrams.cleaned_recommended_min100_ipm6.json'
PIN='aa1dc78b2bcf1eb34c47c34a47c315933b2ea914e4059281321efdfb531493a1'
RAW=dict(raw_archive_sha256='3a4e5e52a61898b340edf7d7e16ed46db60ec2ad2ecd288a274b2a43f67ec4bd',raw_member_sha256='a4e00668355a26380f98b8c5ad12f94ebcbd773e2a6ae6e4e0135a49aacfe138',rows=4724603,tokens=1909826324)
DEN=1559249022
old=dbread(A.index)
locks={s:json.loads(p)['lock'] for s,p in old.execute("select id,payload from ipm_source where language='it'")}
assert locks[S]['sha256']==PIN
def cqlcheck(x):
 url=urlsplit(x['url']);q=parse_qs(url.query)
 assert url.scheme=='https' and url.netloc=='bellatrix.sslmit.unibo.it' and url.path=='/bonito/public/run.cgi/view'
 assert q.get('corpname')==['itwac_full'] and q.get('asyn')==['0'] and q.get('q')==['q'+x['q']] and x['finished']==1
 assert len(x['response_sha256'])==64 and x['kwic_count']>0
with gzip.open(A.delta,'rt') as f:rows=list(map(json.loads,f))
seen=set()
for r in rows:
 k,w=r['lexeme'],r['lemma'];s=r['exact_unchanged_binding']; b=r['corpus_context'];v=r['completed_corresponding_original_aggregate']
 assert k not in seen;seen.add(k)
 assert r['schema']=='stage643-itwac-original-replay195-contextual-floors/1' and r['language']=='it' and r['source']==S and r['source_sha256']==PIN
 assert r['fixed_normalization_denominator']==DEN and r['approved_original_source']==RAW and r['official_corpus_token_count']==RAW['tokens']-1
 assert not r['sense_IPM_certified'] and not r['lexical_IPM_point_certified'] and r['certifies_no_absence']
 assert r['editorial_gloss_bridge'] and r['publisher_original_url'].startswith('https://') and any(x['loci'] for x in r['reviewed_frozen_recipient_loci'])
 assert w not in ('facsimile','settore','locazione')
 cqlcheck(b);cqlcheck(v)
 assert v['q']==f'[lemma="(?i){w}"]'
 forms=r['independently_verified_inflection_subset']
 if w=='esclamare':
  assert len(forms['forms'])==35 and len(forms['loci'])==45 and {z[1] for z in forms['loci']}==set(forms['forms'])
  assert forms['member_sha256']=='705da3220c8b7dafa0731f057303da0c474efe248abe6d7ae331d1e470fd55fa'
  assert all(z[0]>0 and z[2]==w and z[3].startswith('VER:') for z in forms['loci'])
  assert f'[word="{chr(124).join(forms["forms"])}" & lemma="esclamare" & tag="VER:fin"]' in b['q'] and b['q'].startswith('[word="[!?]"] ')
 else:assert forms is None and f'word="{w}" & lemma="{w}" & tag="' in b['q']
 orig=r['original_raw_loci'];lower=[x for x in orig if x[1]==w]
 assert len(lower)==1 and all(x[0]>0 and x[1].casefold()==w for x in orig) and sum(x[2] for x in orig)==v['count'] and 0<b['count']<lower[0][2]
 exact=r['case_exact_lowercase_control']
 if len(orig)>1 or r['spelling_state']=='normalization_or_alias_not_closed':assert exact
 if exact:
  cqlcheck(exact)
  assert exact['q']==f'[lemma="{w}"]' and exact['count']==lower[0][2]
 lo,hi=r['proposed_IPM_interval'];assert lo>0 and (hi is None or lo<hi) and Decimal(str(lo))==(Decimal(b['count'])*1000000/Decimal(DEN)).quantize(Decimal('.000001'),rounding=ROUND_DOWN)
 observed,state,payload=old.execute("select observed_ipm,state,payload from ipm_spelling where source_id=? and language='it' and word=?",(S,w)).fetchone()
 assert observed==r['original_approved_spelling_IPM'] and state==r['spelling_state'] and abs(float(Decimal(v['count'])*1000000/DEN)-observed)<=0.0000005
 assert hi==observed and state=='spelling_aggregate_not_lexeme'
 assert r['rank_plan_sha256']=='8a4a7b350f5cba827daeb6f37a18a20e7e84de34d4e00ec98268a165381b458f'
 target=r['rank_strict_thresholds']['admitted_pool']; assert b['count']>=max(2,target['minimum_context_count_for_strict_lower_F']) and r['F_projected'][0]>target['maximum_rival_F']
 assert old.execute("select id from ipm_lexeme where language='it' and lower(word)=lower(?)",(w,)).fetchall()==[(k,)]
 assert old.execute('select m.id,m.sense_id,m.family,b.model_id from membership m join binding b on b.membership_id=m.id where m.lexeme_id=?',(k,)).fetchall()==[(s['scope'],s['sense'],s['family'],s['model'])]
 assert not old.execute('select 1 from residual where id=? and protected=1',(s['scope'],)).fetchone()
 assert not old.execute('select 1 from owner_model_resolution where scope=?',(s['scope'],)).fetchone()
with tempfile.TemporaryDirectory(dir=A.out.parent,prefix='.itwac-195-context-') if A.out else tempfile.TemporaryDirectory(prefix='.itwac-195-context-memory-') as td:
 if A.out: assert not A.out.exists()
 local=Path(td)/'index.sqlite'
 c=sqlite3.connect(local if A.out else ':memory:');old.backup(c);c.execute('pragma foreign_keys=on');results=[]
 with c:
  for r in rows:
   k=r['lexeme']; lo,hi,p=c.execute('select F_lower,F_upper,payload from ipm_lexeme where id=?',(k,)).fetchone();v=json.loads(p)
   assert not v['conflicts']
   e=r['evidence_id']
   existing=[x for x in v['source_evidence'] if x.get('evidence_id')==e]
   if existing:
    assert existing==[r] and v['IPM'][S]==r['proposed_IPM_interval'];continue
   meta,point,sl,su=c.execute('select evidence,lexical_point_ipm,ipm_lower,ipm_upper from ipm_lexeme_source where lexeme_id=? and source_id=?',(k,S)).fetchone()
   assert point is None and [sl,su]==v['IPM'][S]==r['source_bound_previous']
   z=intersect(v['IPM'][S],r['proposed_IPM_interval']);assert z==r['proposed_IPM_interval'] and z[0]>sl and z[1]==su
   m=json.loads(meta);assert not m['sense_IPM_certified'];m['proofs'].append(r)
   c.execute("update ipm_lexeme_source set ipm_lower=?,ipm_upper=?,state='verified_exact_contextual_lexical_floor',evidence=? where lexeme_id=? and source_id=?",(*z,canon(m),k,S))
   v['IPM'][S]=z; v['source_evidence'].append(r)
   v['source_F'],v['categories']=recalc(locks,v['IPM']);v['F']=v['source_F']
   for _,prior in v['legacy_F_constraints']:v['F']=intersect(v['F'],prior)
   assert v['F'] and v['F'][0]>=lo-1e-10 and v['F'][1]<=hi+1e-10
   if [lo,hi]==r['F_before']: assert v['F']==r['F_projected']
   v['typed_frequency']=True
   c.execute('update ipm_lexeme set F_lower=?,F_upper=?,payload=? where id=?',(*v['F'],canon(v),k))
   c.execute('update binding set F_lower=?,F_upper=?,typed_frequency=1 where membership_id in (select id from membership where lexeme_id=?)',(*v['F'],k))
   results.append(dict(lexeme=k,word=r['lemma'],before_F=[lo,hi],after_F=v['F'],IPM=z))
 assert c.execute('pragma integrity_check').fetchall()==[('ok',)] and not c.execute('pragma foreign_key_check').fetchall()
 from itertools import zip_longest
 for q in ['select * from '+t+' order by 1,2' for t in ('membership','lexical_identity','residual','owner_model_resolution','ipm_spelling','ipm_source','model')]+['select membership_id,model_id from binding order by 1,2']:
  assert all(a==b for a,b in zip_longest(c.execute(q),old.execute(q))),q
 c.close()
 if A.out:os.replace(local,A.out)
receipt={'input_sha256':digest(A.index),'delta_sha256':A.delta_sha,'output_sha256':digest(A.out) if A.out else None,
 'counts':{'lexemes':len(results),'raised_F':sum(v['after_F'][0]>v['before_F'][0] for v in results),'new_positive_F':sum(v['after_F'][0]>0==v['before_F'][0] for v in results),'membership_changes':0,'model_binding_changes':0,'protected_changes':0,'IPM_points':0},'applied':results}
A.receipt.write_text(canon(receipt)+'\n');print(receipt['counts'],digest(A.receipt))
