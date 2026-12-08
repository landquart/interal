"""Generate exact reviewed scale/domain bridges from named full-head entries."""
import argparse,gzip,json,sqlite3
from pathlib import Path
from apply import H,ro,exact_attachment
P=argparse.ArgumentParser()
for n in ('scan','queue','base','out','rank-expected'):P.add_argument('--'+n,type=Path,required=True)
a=P.parse_args();C=sqlite3.connect(ro(a.base),uri=True);S=json.loads(a.scan.read_text())
D={('photocompose', 'verb', 0): ('compose', 16790, 8, 7, '9134', 'photo-', 'as an adaptation of Latin componere', 'https://patents.google.com/patent/US2699101A/en', 'The historical industry document explicitly connects photocomposing to composing printed characters. The frozen parent separate verb slot is typesetting, not arranging a photograph.'), ('photocomposition', 'noun', 0): ('composition', 41945, 12, 0, '9135', 'photo-', 'from Latin compositiō', 'https://patents.google.com/patent/US3041930A/en', 'The historical industry document explicitly defines the noun photocomposition for photographic typesetting. Frozen composition has the exact typesetting noun slot under the already documented compositio branch; not a new composition of photo with a bare root or a reuse of the compose verb comparison.'), ('crossvalidate', 'verb', 0): ('validate', 44369, 1, 0, '12347', 'cross-', 'from Medieval Latin validātus', 'https://scikit-learn.org/stable/modules/cross_validation.html', 'The official technical terminology independently attests cross_validate in the sense of validating by the cross-validation procedure. The frozen documentary equation uses the whole validate verb and its exact verification sense. A mere spelling resemblance or unproved nominal back-formation is not the reason for the association.')}
OUT={};RANK={}
for x in map(json.loads,gzip.open(a.queue,'rt')):
 k=x['census_key']+':'+str(x['source'][2]);h=S['children'][k]
 if (h['word'],h['pos'],h['slot']) not in D:continue
 word,line,sp,bs,mid,pre,quote,url,note=D[h['word'],h['pos'],h['slot']]
 [p]=[p for p in S['parents'][word] if p['line']==line]
 raw=C.execute('select m.payload,b.model_id from membership m join binding b on m.id=b.membership_id where m.id=?',('et11:membership:'+mid,)).fetchone()
 m,model=json.loads(raw[0]),raw[1]
 assert m['family']==x['family'] and m['word']==word and quote.casefold() in p['etymology'].casefold()
 def receipt(s):
  dd=p['senses'][s]
  assert not(dd['form_of'] or dd['alt_of'])
  return {r:p[r]for r in ('word','line','edition','raw_sha256','pos')}|dict(attested_gloss=dd['glosses'],source_pos_slot=s,sense_id=dd['id'],historical_quote=quote)
 parent=receipt(sp)
 parent.update(membership_pos=p['pos'],membership='et11:membership:'+mid,membership_sha256=H(m),first_component=m['documented_first_component'],bridge=receipt(bs))
 [eq]=[z for z in h['etymology'].splitlines() if exact_attachment(h['word'],word,pre,z)]
 child={z:h[z]for z in ('edition','line','slot','raw_sha256','source_sense_id','word','pos','glosses')}|{'equation':eq,'citation':{'url':url,'semantic_witness':note}}
 OUT[k]={'family':x['family'],'reference':x['reference'],'model':model,'prefix':pre,'interpretation':note,'child':child,'parent':parent}
 if word=='composition':RANK[x['family']+'|'+x['reference']]=dict(target=model,live=['stage643:model:pon:en:prefix:together:con'],archived=[])
assert len(OUT)==3
a.out.write_text(json.dumps(OUT,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
a.rank_expected.write_text(json.dumps(RANK,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
