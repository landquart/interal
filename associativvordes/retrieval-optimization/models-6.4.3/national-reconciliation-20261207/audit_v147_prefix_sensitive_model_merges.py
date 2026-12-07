#!/usr/bin/env python3
"""Read-only shortlist of already merged exact scopes with unlike prior prefix labels."""
import argparse,collections,hashlib,json,sqlite3
from pathlib import Path
from reconcile_national_formation import canon,digest,require
N={'en','de','ru'}
DA={'et11:membership:3462':'stage643:model:da:ru:documented-postroot:traditio',
'et11:membership:3463':'stage643:model:da:ru:documented-postroot:extradition',
'et11:membership:3406':'stage643:model:da:en:latin-pivot:traditio',
'stage64:confirmed-membership:ff87410ce3918c70662b1f25e02db52b5558e2fbfdcce08a1fd9ca851715a950':'stage643:model:da:en:french-pivot:extradition'}
def anchor_class(m):
 if ':prefix:' in m:return str(m.split(':prefix:',1)[1].split(':postroot:',1)[0].split(':')[-1])
 return None
def run(p,l,root,out):
 meta=json.loads((root/f'active-handoff-v147/{l}/{l}-receipt.json').read_text())
 require(digest(p)==meta['database_sha256'],'current exact output not the audited projection')
 c=sqlite3.connect(p.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
 for s,m in DA.items():
  q,=c.execute('select model_id from binding where membership_id=?',(s,))
  require(q[0]==m,'current exact owner model distinction was not applied')
 actual=collections.defaultdict(list)
 query="""select m.id,m.sense_id,m.family,m.language,m.lexeme_id,f.word,b.model_id,m.payload,r.legacy_model,r.revision
  from stage643_owner_postroot_batch_scope_route_history r join binding b on r.scope=b.membership_id
  join membership m on m.id=r.scope join ipm_lexeme f on f.id=m.lexeme_id
  where m.language in ('de','en','ru') order by r.revision,r.scope"""
 for s,i,f,l0,x,w,m,b,o,v in c.execute(query):
  k=anchor_class(o)
  if k is None:continue
  p0=json.loads(b)
  actual[m].append(dict(scope=s,sense=i,word=w,family=f,language=l0,prior_model=o,prior_prefix_label=k,current_model=m,
    exact_gloss=p0.get('gloss'),observed_revision=v,subsequent_current_route_differs=(s in DA and m==DA[s])))
 rows=[]
 for m,x in sorted(actual.items()):
  # A previous prefix label only identifies work to verify, not a normative word-formation distinction.
  # Never queue the just-resolved owner distinction as a questionable residual.
  if not any(j['scope']in DA for j in x) and len({j['prior_prefix_label']for j in x})>1:
   rows.append(dict(current_model=m,exact_current_scopes=x,observed_alternative_previous_prefix_labels=sorted({j['prior_prefix_label']for j in x}),
     automatic_reclassification=False,potentially_significant_first_formative_must_be_verified_in_methodology_and_sources=True))
 out.mkdir(exist_ok=True,parents=True); r=out/f'{l}-matched-differently-prefixed-prior-models.jsonl'
 r.write_text(''.join(canon(x)+'\n'for x in rows))
 receipt=dict(review_size=len(rows),different_old_prefix_labels_are_not_error_count=True,pinned_sqlite_sha256=meta['database_sha256'],
   exact_owner_dA_contrast_verified=True,scope_comparison_only_no_change_in_index=True,digest=digest(r))
 (out/f'{l}-matched-differently-prefixed-prior-models-receipt.json').write_text(canon(receipt)+'\n')
 print(canon(receipt))
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('index','root','out'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--lane',choices=['less','cond'],required=True)
 a=p.parse_args();run(a.index,a.lane,a.root,a.out)
