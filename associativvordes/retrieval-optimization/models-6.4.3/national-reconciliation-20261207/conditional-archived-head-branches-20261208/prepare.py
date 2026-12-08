"""Generate exact reviewed scale/domain bridges from named full-head entries."""
import argparse,gzip,json,sqlite3
from pathlib import Path
from apply import H,ro,exact_attachment
P=argparse.ArgumentParser()
for n in ('scan','queue','base','out','rank-expected'):P.add_argument('--'+n,type=Path,required=True)
a=P.parse_args();C=sqlite3.connect(ro(a.base),uri=True);S=json.loads(a.scan.read_text())
D={('accompanable', 'adj', 0): ('accompany', 2284, 4, 0, '12984', '-able', 'from Old French acompagner', 'https://wehd.com/1/Accompanable.html', 'Murray records the French adjective accompagnable from accompagner plus able and attests the precise sociable sense. The frozen surface derivation through English accompany and the historical French route independently retain the older compagnon stem from companio; the French route was preserved and not overwritten by surface analysis.'), ('neuroemotional', 'adj', 0): ('emotional', 54873, 0, 0, '744', 'neuro-', 'From emotion + -al.', 'https://www.netmindbody.com/more-information/meet-the-walkers/', 'The name as given by its originator identifies the exact labeled compound. It builds on the earlier whole emotional adjective; this is only documentary verification of the name, not a medical assessment or recommendation.')}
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
 expected_archived={'accompany':'stage643:model:pan:en:prefix:together:con','emotional':'stage643:model:mov:en:prefix:out:ex'}
 RANK[x['family']+'|'+x['reference']]=dict(target=model,live=[],archived=[expected_archived[word]])
 if word=='accompany':
  assert 'from compaing' in p['etymology'] and model.endswith(':companio')
  parent['bridge']['historical_paths']=dict(citation=url,french_donor='accompagnable',french_base='accompagner',shared_earlier_base='companio')
assert len(OUT)==2
a.out.write_text(json.dumps(OUT,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
a.rank_expected.write_text(json.dumps(RANK,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
