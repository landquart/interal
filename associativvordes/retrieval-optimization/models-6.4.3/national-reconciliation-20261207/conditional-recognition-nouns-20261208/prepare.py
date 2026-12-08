"""Generate exact reviewed noun case inputs from pinned source and parent head."""
import argparse,gzip,json,sqlite3
from pathlib import Path
from apply import H,ro,exact_attachment
P=argparse.ArgumentParser()
for n in ('scan','queue','base','out','rank-expected'):P.add_argument('--'+n,type=Path,required=True)
a=P.parse_args();C=sqlite3.connect(ro(a.base),uri=True);S=json.loads(a.scan.read_text())
Q='Latin recognitiōnem (accusative of recognitiō)'
AHD='https://www.ahdictionary.com/word/search.html?q=recognition'
D={
 ('rerecognition','noun'):(2,'re-','https://doi.org/10.1215/00141801-2821670','The original title independently confirms renewed governmental recognition; a second pinned usage concerns identifying a previously known illness. The American Heritage Dictionary lists the official and cognitive readings in the same recognitiō head.'),
 ('nonrecognition','noun'):(0,'non-','https://www.cambridge.org/core/books/abs/cambridge-handbook-of-constitutional-theory/recognition/51F9B65E6DDB01DF24DC2FF48E9EE711','The generic gloss explicitly negates recognition. A professionally attested context of political acknowledgment is a distinct ordinary use of the same recognized noun, not the base recognize verb.'),
 ('nonrecognition','adj'):(1,'non-','https://www.irs.gov/instructions/i8288','The official source independently uses nonrecognition attributively for provisions that do not treat particular gains or losses as recognized. The exact noun source contains acceptance as valid, a sibling sense of the same recognitiō lineage.')}
[p]=[p for p in S['parents']['recognition'] if p['line']==52464];assert Q in p['etymology']
raw=C.execute('select m.payload,b.model_id from membership m join binding b on m.id=b.membership_id where m.id=?',('et11:membership:2859',)).fetchone()
m,model=json.loads(raw[0]),raw[1]
OUT={};RANK={}
for x in map(json.loads,gzip.open(a.queue,'rt')):
 k=x['census_key']+':'+str(x['source'][2]);h=S['children'][k]
 if (h['word'],h['pos']) not in D:continue
 assert m['family']==x['family'] and m['word']=='recognition'
 sp,pre,url,note=D[h['word'],h['pos']]
 def receipt(s):
  dd=p['senses'][s]
  assert not(dd['form_of'] or dd['alt_of'])
  return {z:p[z]for z in ('word','line','edition','raw_sha256','pos')}|dict(attested_gloss=dd['glosses'],source_pos_slot=s,sense_id=dd['id'],historical_quote=Q)
 parent=receipt(sp)
 parent.update(membership_pos='noun',membership='et11:membership:2859',membership_sha256=H(m),first_component=m['documented_first_component'],bridge=receipt(0))
 [eq]=[z for z in h['etymology'].splitlines() if exact_attachment(h['word'],'recognition',pre,z)]
 child={z:h[z]for z in ('edition','line','slot','raw_sha256','source_sense_id','word','pos','glosses')}|{'equation':eq,'citation':{'url':url,'semantic_witness':note,'additional_url':AHD}}
 OUT[k]={'family':x['family'],'reference':x['reference'],'model':model,'prefix':pre,'interpretation':note,'child':child,'parent':parent}
 RANK[x['family']+'|'+x['reference']]=dict(target=model,live=['stage643:model:cogn:en:prefix:back:re'],archived=[])
assert len(OUT)==3
a.out.write_text(json.dumps(OUT,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
a.rank_expected.write_text(json.dumps(RANK,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
