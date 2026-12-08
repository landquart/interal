"""Generate exact reviewed scale/domain bridges from named full-head entries."""
import argparse,gzip,json,sqlite3
from pathlib import Path
from apply import H,ro,exact_attachment
P=argparse.ArgumentParser()
for n in ('scan','queue','base','out','rank-expected'):P.add_argument('--'+n,type=Path,required=True)
a=P.parse_args();C=sqlite3.connect(ro(a.base),uri=True);S=json.loads(a.scan.read_text())
D={('superinjection', 'noun', 0): ('injection', 96312, 0, 0, '5578', 'super-', 'from Latin iniectio', 'https://en.wiktionary.org/wiki/superinjection', 'The frozen dictionary exact entry gives the temporal repeated-action meaning and a distinct cited usage. The earlier parent is the full injection action noun. This is a lexical observation, not a medical procedure.'), ('superinjection', 'noun', 1): ('injection', 96312, 0, 0, '5578', 'super-', 'from Latin iniectio', 'https://chemistry-europe.onlinelibrary.wiley.com/doi/full/10.1002/1439-7641%2820010917%292%3A8/9%3C500%3A%3AAID-CPHC500%3E3.0.CO%3B2-X', "The researcher's Nobel lecture uses the exact second specialist noun of semiconductor physics. This has the earlier full process noun injection and differs semantically from the temporal meaning without changing the prior nominal first formative. Only terminology is used."), ('biomanipulation', 'noun', 0): ('manipulation', 62255, 0, 0, '35', 'bio-', 'from Latin manipulus', 'https://www.fao.org/4/x7580e/X7580E04.htm', 'The FAO terminology explicitly records the ecological application of manipulation to living communities. It is an extension of the earlier whole manipulation action noun, distinct from social persuasion.')}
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
 if word=='injection':
  RANK[x['family']+'|'+x['reference']]=dict(target=model,live=['stage643:model:jac:en:prefix:direction:in'],archived=[])
assert len(OUT)==3
a.out.write_text(json.dumps(OUT,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
a.rank_expected.write_text(json.dumps(RANK,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
