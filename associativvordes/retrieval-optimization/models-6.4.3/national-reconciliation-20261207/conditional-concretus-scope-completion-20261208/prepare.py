"""Generate exact reviewed scale/domain bridges from named full-head entries."""
import argparse,gzip,json,sqlite3
from pathlib import Path
from apply import H,ro,exact_attachment
P=argparse.ArgumentParser()
for n in ('scan','queue','base','out','rank-expected'):P.add_argument('--'+n,type=Path,required=True)
a=P.parse_args();C=sqlite3.connect(ro(a.base),uri=True);S=json.loads(a.scan.read_text())
D={('concretize', 'verb', 0): ('concrete', 3581, 0, 2, '3202', '-ize', 'Borrowed from Latin concrētus', 'https://www.ahdictionary.com/word/search.html?q=concretize', 'Reuse the exact V114 transitive proof on the earlier adjective concrete; the archived member concrete is the distinct coalescence verb and remains unchanged. The frozen adjective and verb records explicitly share Latin concretus from concrescere, so the first documented formative converges without treating the two POS readings as interchangeable.'), ('concretize', 'verb', 1): ('concrete', 3581, 0, 2, '3202', '-ize', 'Borrowed from Latin concrētus', 'https://images.shulcloud.com/13617/uploads/Shabbat/EikevETZHAYIM.pdf#page=21', 'The published source Etz Hayim p. 1055 independently verifies the cited intransitive example: the subject takes form around a representation, without a direct object. The V114 hold is retained as history; new direct verification applies to this exact slot only. The already formed concrete adjective provides the same earlier concretus branch.')}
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
 [v]=[v for v in S['parents']['concrete'] if v['line']==3583]
 assert v['pos']=='verb' and v['etymology']==p['etymology'] and 'coalesce' in v['senses'][2]['glosses'][0]
 parent['bridge']={r:v[r] for r in ('word','line','edition','raw_sha256','pos')}|dict(attested_gloss=v['senses'][2]['glosses'],source_pos_slot=2,sense_id=v['senses'][2]['id'],historical_quote=quote)
 RANK[x['family']+'|'+x['reference']]=dict(target=model,live=[],archived=['stage643:model:cresc:en:prefix:together:con'])
assert len(OUT)==2
a.out.write_text(json.dumps(OUT,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
a.rank_expected.write_text(json.dumps(RANK,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
