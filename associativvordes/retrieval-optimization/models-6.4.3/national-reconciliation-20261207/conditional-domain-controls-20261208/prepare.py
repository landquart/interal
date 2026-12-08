"""Generate exact reviewed domain inputs from the two previous pinned source scans."""
import argparse,gzip,json,sqlite3
from pathlib import Path
from apply import H,ro,exact_attachment
P=argparse.ArgumentParser()
for n in ('scan','queue','base','out'):P.add_argument('--'+n,type=Path,required=True)
a=P.parse_args();C=sqlite3.connect(ro(a.base),uri=True);S=json.loads(a.scan.read_text())
REG='From regulate + -ion.'
AGENT='From regulate + -or.'
INTER='from inter (“between”) + vallum'
TRIB='from con- + tributarie after Middle French contributaire.'
D={
 ('thromboregulation',0):('regulation',20730,0,1,'185','thrombo-',REG,'https://pubmed.ncbi.nlm.nih.gov/8472890/','The exact title uses thromboregulation for physiological control of platelet reactivity. The domain concerns the documented regulation action, not legal prescription.'),
 ('autoregulation',0):('regulation',20730,6,1,'185','auto-',REG,'https://www.ncbi.nlm.nih.gov/books/NBK54112/','Local maintenance of organ function is a case of physiological feedback, with self acting on the complete regulation noun.'),
 ('autoregulation',1):('regulation',20730,6,1,'185','auto-',REG,'https://journals.physiology.org/doi/full/10.1152/advan.00074.2010','The specialized use maintains local blood flow across pressure changes. It is an independently verified branch of the same physiological regulation noun.'),
 ('osmoregulation',0):('regulation',20730,6,1,'185','osmo-',REG,'https://openstax.org/books/concepts-biology/pages/16-1-homeostasis-and-osmoregulation','Osmotic homeostasis is explicitly linked to physiological regulation, not silently mapped to the rulemaking gloss.'),
 ('immunoregulation',0):('regulation',20730,0,1,'185','immuno-',REG,'https://pubmed.ncbi.nlm.nih.gov/6784666/','The source title names immunoregulation and its description confirms control of immune responses. The directly named regulation action remains the head.'),
 ('riboregulator',0):('regulator',124285,4,0,'189','ribo-',AGENT,'https://pmc.ncbi.nlm.nih.gov/articles/PMC2779765/','The paper uses riboregulator for a naturally occurring RNA gene-expression control unit. This matches the gene-regulation branch rather than an administrative official.'),
 ('deregulator',0):('regulator',124285,2,0,'189','de-',AGENT,'https://www.dictionary.com/browse/deregulator','The published derivation on deregulate and pinned derivation on regulator agree on the prior denominator regulate, with later outer de- or agent -or. No alternative binding is inferred.'),
 ('subinterval',0):('interval',19579,3,2,'343','sub-',INTER,'https://openstax.org/books/calculus-volume-2/pages/3-6-numerical-integration','The exact mathematical usage is a smaller constituent interval within an interval partition. The spatial noun and musical archive gloss share the attested intervallum formation.'),
 ('noncontributory',1):('contributory',179235,1,0,'12244','non-',TRIB,'https://kaikki.org/dictionary/English/meaning/n/no/noncontributory.html','The frozen illustrated clinical context means not contributing information to a result, not a financial or other protected reading. The sibling adjective “tending to contribute to a result” is explicit.')}
OUT={}
for x in map(json.loads,gzip.open(a.queue,'rt')):
 k=x['census_key']+':'+str(x['source'][2]);h=S['children'][k]
 if (h['word'],h['slot']) not in D:continue
 word,line,sp,bridge_slot,mid,pre,quote,url,reason=D[h['word'],h['slot']]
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
assert len(OUT)==9
a.out.write_text(json.dumps(OUT,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
