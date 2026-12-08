"""Generate exact reviewed scale/domain bridges from named full-head entries."""
import argparse,gzip,json,sqlite3
from pathlib import Path
from apply import H,ro,exact_attachment
P=argparse.ArgumentParser()
for n in ('scan','queue','base','out','rank-expected'):P.add_argument('--'+n,type=Path,required=True)
a=P.parse_args();C=sqlite3.connect(ro(a.base),uri=True);S=json.loads(a.scan.read_text())
D={('wordprocess', 'verb', 0): ('process', 16169, 1, 0, '2453', 'word-', 'from Latin prōcessus', 'https://www.collinsdictionary.com/de/worterbuch/englisch-deutsch/word-process', 'Collins records the exact verb reading. The frozen compound is a back-formation from wordprocessor. The documented processor noun follows the earlier technical process verb, which independently derives from the existing processus noun reading. This preserves the first component and does not use either the legal homograph or the unrelated procession verb.')}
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
 [n]=[n for n in S['parents']['process'] if n['line']==16168]
 [pr]=[p0 for p0 in S['parents']['processor'] if p0['line']==120568]
 [co]=[p0 for p0 in S['parents']['word processor'] if p0['line']==46584]
 [va]=[p0 for p0 in S['parents']['wordprocessor'] if p0['line']==273482]
 assert n['pos']=='noun' and n['etymology']==p['etymology'] and 'from process + -or.' in pr['etymology'] and va['senses'][0]['alt_of'][0]['word']=='word processor'
 parent['bridge']={r:n[r] for r in ('word','line','edition','raw_sha256','pos')}|dict(attested_gloss=n['senses'][0]['glosses'],source_pos_slot=0,sense_id=n['senses'][0]['id'],historical_quote=quote)
 parent['bridge']['backformation_chain']=dict(chain=['process:noun','process:verb','processor:noun','word processor:noun','wordprocess:verb'],processor=dict(line=120568,sha=pr['raw_sha256'],sense=pr['senses'][1]['id']),compound=dict(line=46584,sha=co['raw_sha256'],sense=co['senses'][1]['id']),variant=dict(line=273482,sha=va['raw_sha256'],points_to='word processor'),urls=['https://www.etymonline.com/word/process','https://www.etymonline.com/word/processor','https://www.etymonline.com/word/word-processor'])
 RANK[x['family']+'|'+x['reference']]=dict(target=model,live=['stage643:model:ced:en:prefix:forward:pro'],archived=[])
assert len(OUT)==1
a.out.write_text(json.dumps(OUT,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
a.rank_expected.write_text(json.dumps(RANK,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
