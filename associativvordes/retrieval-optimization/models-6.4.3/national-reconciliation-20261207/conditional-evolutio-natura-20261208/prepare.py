"""Generate exact reviewed scale/domain bridges from named full-head entries."""
import argparse,gzip,json,sqlite3
from pathlib import Path
from apply import H,ro,exact_attachment
P=argparse.ArgumentParser()
for n in ('scan','queue','base','out','rank-expected'):P.add_argument('--'+n,type=Path,required=True)
a=P.parse_args();C=sqlite3.connect(ro(a.base),uri=True);S=json.loads(a.scan.read_text())
EV='Borrowed from Latin ēvolūtiō'
NAT='from Latin nātūrālis'
NATZ='From Middle French naturalisation.'
D={
 ('metaevolution',0):('evolution',24498,8,0,'12810','meta-',EV,'https://www.sciencedirect.com/science/article/pii/1061736195900330','First-hand study uses metaevolution for evolution of evolving processes. The several frozen clauses are all explicitly applications or levels of the same evolutionary development process.'),
 ('neuroevolution',0):('evolution',24498,8,0,'12810','neuro-',EV,'https://doi.org/10.1145/1388969.1389080','The computing head names the evolution of neural networks. Artificial evolution is an occurrence of the broadly documented change-over-iterations reading, not the historical military maneuver.'),
 ('antievolution',0):('evolution',24498,9,0,'12810','anti-',EV,'https://www.nationalacademies.org/read/11790/chapter/21','The attested modifier opposes teaching evolutionary theory. The biological sense is explicit in the parent and the historically first nominal formative remains in it.'),
 ('macroevolution',0):('evolution',24498,9,0,'12810','macro-',EV,'https://pmc.ncbi.nlm.nih.gov/articles/PMC5661017/','Scientific primary context confirms large scale and origins of evolutionary novelties. The case extends the scale of the biological head rather than creating a different nominal donor.'),
 ('seminatural',0):('natural',11406,3,16,'7904','semi-',NAT,'https://www.collinsdictionary.com/dictionary/english/seminatural','The domain relates to conditions made by nature rather than artificial construction. The partial-degree mark applies to the complete adjective in its independently recorded not-artificial sense.'),
 ('connatural',0):('natural',11406,1,16,'7904','con-',NAT,'https://india.oup.com/wp-content/uploads/2024/10/orangic_living.pdf#page=10','The Latin direct route connaturalis and the English surface equation both retain the already constituted naturalis head. Similarity of natures selects the property-related sense.'),
 ('connatural',1):('natural',11406,0,16,'7904','con-',NAT,'https://www.lawfulpath.com/ref/webstersUnabridged_1913_gutenberg%282014%29.pdf#page=2817','The primary historical dictionary attests the exact inborn/inherent reading. The direct Latin route is compatible with the earlier naturalis/natura analysis; it does not become an alternative bare root.'),
 ('denaturalization',1):('naturalization',140214,0,0,'7912','de-',NATZ,'https://www.uscis.gov/policy-manual/volume-12-part-l-chapter-2','The official term means revoking a naturalization. This matches the explicit approved citizenship-granting action; the sibling change-of-nature reading remains open.')}
OUT={};RANK={}
for x in map(json.loads,gzip.open(a.queue,'rt')):
 k=x['census_key']+':'+str(x['source'][2]);h=S['children'][k]
 if (h['word'],h['slot']) not in D:continue
 word,line,sp,bs,mid,pre,quote,url,note=D[h['word'],h['slot']]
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
 if word=='evolution':RANK[x['family']+'|'+x['reference']]=dict(target=model,live=['stage643:model:volu:en:prefix:out:ex'],archived=[])
assert len(OUT)==8
a.out.write_text(json.dumps(OUT,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
a.rank_expected.write_text(json.dumps(RANK,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
