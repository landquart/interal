"""Generate exact reviewed perception and response inputs from pinned original articles."""
import argparse,gzip,json,sqlite3
from pathlib import Path
from apply import H,ro,exact_attachment
P=argparse.ArgumentParser()
for n in ('scan','queue','base','out'):P.add_argument('--'+n,type=Path,required=True)
a=P.parse_args();C=sqlite3.connect(ro(a.base),uri=True);S=json.loads(a.scan.read_text())
U='https://dictionary.cambridge.org/dictionary/english/ultra-sensitive'
B='https://www.ahdictionary.com/word/search.html?q=supersensible'
E='https://www.collinsdictionary.com/us/dictionary/english/supersensual'
D={
 ('supersensual','adj',0):('sensual',39597,1,1,'837','super-','From Late Latin sensualis',E,'Above the range of sensory experience presupposes sensual in the physical-senses sense. This branch is distinguished from either pleasurable sensation or heightened response.'),
 ('supersensual','adj',1):('sensual',39597,2,1,'837','super-','From Late Latin sensualis','https://en.wiktionary.org/wiki/supersensual','The exact adjective gloss and the distinct sensual source slot both describe provoking strong sense reactions. This is the degree meaning of super-, not the beyond-perception slot.'),
 ('supersensible','adj',0):('sensible',44777,2,3,'836','super-','From Latin sēnsibilis',B,'Beyond perception selects the attested perceptible adjective sense, not practical or judicious sensible.'),
 ('supersensible','adj',1):('sensible',44777,4,3,'836','super-','From Latin sēnsibilis','https://en.wiktionary.org/wiki/supersensible','Extreme receptiveness attaches to the documented easily affected sense of the same adjective, as contrasted with the separate senses of reasoning or being beyond perception.'),
 ('ultrasensitive','adj',0):('sensitive',45725,1,0,'826','ultra-','from Medieval Latin sensitivus',U,'The independent headword includes ultrasensitive without a hyphen and explicitly includes exceptional stimulus responsiveness. The frozen adjective is a degree modifier on the entire established sensitive head.'),
 ('osmosensor','noun',0):('sensor',76669,0,0,'827','osmo-','from sentiō (“to feel”) + -tor','https://journals.asm.org/doi/reader/tables/10.1128/ecosalplus.5.4.5','The specialized glossary explicitly relates osmosensor to detection of environmental water changes. This is a domain sense of the whole already constituted sensor noun.'),
 ('immunoreactive','adj',0):('reactive',105423,0,0,'1554','immuno-','From react + -ive.','https://www.collinsdictionary.com/dictionary/english/immunoreactive','An immunological class of responsive/reactive adjective uses the established reactive head, with the immune-domain former outside the whole adjective. The separate noun reading remains unresolved.')}
OUT={}
for x in map(json.loads,gzip.open(a.queue,'rt')):
 k=x['census_key']+':'+str(x['source'][2]);h=S['children'][k]
 if (h['word'],h['pos'],h['slot']) not in D:continue
 word,line,sp,bridge_slot,mid,pre,quote,url,reason=D[h['word'],h['pos'],h['slot']]
 [p]=[p for p in S['parents'][word] if p['line']==line]
 raw=C.execute('select m.payload,b.model_id from membership m join binding b on m.id=b.membership_id where m.id=?',('et11:membership:'+mid,)).fetchone()
 m,model=json.loads(raw[0]),raw[1]
 assert m['family']==x['family'] and m['word']==word and quote in p['etymology']
 ps=p['senses'][sp];p0=p['senses'][bridge_slot];assert not(ps['form_of'] or ps['alt_of'] or p0['form_of'] or p0['alt_of'])
 parent={z:p[z]for z in ('word','line','edition','raw_sha256','pos')}|dict(attested_gloss=ps['glosses'],source_pos_slot=sp,sense_id=ps['id'])
 parent.update(membership_pos=p['pos'],membership='et11:membership:'+mid,membership_head=m['word'],membership_sha256=H(m),first_component=m['documented_first_component'],historical_quote=quote,bridge={'archival_head':p0['glosses'],'archival_head_slot':bridge_slot,'archival_sense':p0['id']})
 [eq]=[z for z in h['etymology'].splitlines() if exact_attachment(h['word'],word,pre,z)]
 child={z:h[z]for z in ('edition','line','slot','raw_sha256','source_sense_id','word','pos','glosses')}|{'equation':eq,'citation':{'url':url,'semantic_witness':reason}}
 OUT[k]={'family':x['family'],'reference':x['reference'],'model':model,'prefix':pre,'interpretation':reason,'child':child,'parent':parent}
assert len(OUT)==7
a.out.write_text(json.dumps(OUT,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
