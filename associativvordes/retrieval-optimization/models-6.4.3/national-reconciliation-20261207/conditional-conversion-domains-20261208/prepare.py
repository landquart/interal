"""Generate exact discipline-specific noun receipts preserving distinct source senses."""
import argparse,gzip,json,sqlite3
from pathlib import Path
from apply import H,ro,exact_attachment
P=argparse.ArgumentParser()
for n in ('scan','queue','base','out','rank-expected'):P.add_argument('--'+n,type=Path,required=True)
a=P.parse_args()
C=sqlite3.connect(ro(a.base),uri=True)
S=json.loads(a.scan.read_text())
ROOT='et11:membership:12475'
ESTATE='stage64:confirmed-membership:b8af5691b1a06d8733aeb8b9c1b22d760d6a4a46628b193082dc811fc3c16183'
AHD='https://ahdictionary.com/word/search.html?q=conversion'
RADIO='https://www.analog.com/en/resources/technical-articles/full-rf-signal-chains-from-0hz-to-110ghz.html'
D={
 ('coinheritance',0):('co-','inheritance',76014,1,ESTATE,'from enheriter.','https://de.langenscheidt.com/englisch-deutsch/coinheritance','The headword is marked legal; the university law text applies it to joint estate sharing.', 'https://gcris.mef.edu.tr/bitstreams/bc39497e-53c4-43e2-a385-9319af371bff/download#page=25'),
 ('deconversion',0):('de-','conversion',47615,0,ROOT,'from Latin conversiō, from convertō.',AHD,'The noun head denotes the act of converting; the unmarked archived reading explicitly undoes that action.',None),
 ('deconversion',1):('de-','conversion',47615,0,ROOT,'from Latin conversiō, from convertō.',AHD,'The dictionary attests the religious sense with the same historical conversiō source, and the specialist chapter independently attests reversal or abandonment of religious conversion.','https://doi.org/10.1093/oxfordhb/9780195338522.013.012'),
 ('upconversion',0):('up-','conversion',47615,0,ROOT,'from Latin conversiō, from convertō.','https://goldbook.iupac.org/terms/view/U06574','IUPAC specifies the sum-frequency optical process, not an RF mixer. The original source heads the process as a conversion.','https://www.nist.gov/programs-projects/frequency-conversion-interfaces-photonic-quantum-systems'),
 ('upconversion',1):('up-','conversion',47615,0,ROOT,'from Latin conversiō, from convertō.',RADIO,'Engineering documentation calls this a direction of radio frequency conversion; the separate higher-frequency reading is not taken from optical terminology.','https://www.analog.com/media/en/technical-documentation/data-sheets/5552f.pdf#page=15'),
 ('downconversion',0):('down-','conversion',47615,0,ROOT,'from Latin conversiō, from convertō.','https://goldbook.iupac.org/terms/view/DT07362','IUPAC defines splitting a photon into two with conserved energy; NIST locates this reading in the optical frequency conversion domain.','https://www.nist.gov/programs-projects/nonlinear-optics-quantum-information-and-networking'),
 ('downconversion',1):('down-','conversion',47615,0,ROOT,'from Latin conversiō, from convertō.',RADIO,'Radio downconversion is explicitly below the input frequency in frequency conversion, independently of the optics sense.','https://www.analog.com/en/resources/technical-articles/the-changing-landscape-frequency-mixing-components.html')}
RP={};OUT={}
for x in map(json.loads,gzip.open(a.queue,'rt')):
 k=x['census_key']+':'+str(x['source'][2]); h=S['children'][k]
 dd=D.get((h['word'],h['slot']))
 if not dd:continue
 pre,word,line,sp,mid,quote,url,description,extra=dd
 [p]=[p for p in S['parents'][word] if p['line']==line]
 raw=C.execute('select m.payload,b.model_id from membership m join binding b on m.id=b.membership_id where m.id=?',(mid,)).fetchone()
 m,model=json.loads(raw[0]),raw[1]
 assert m['word']==word and m['family']==x['family'] and quote in p['etymology']
 t=p['senses'][sp];assert not(t['form_of'] or t['alt_of'])
 parent={z:p[z]for z in ('word','line','edition','raw_sha256','pos')}|dict(attested_gloss=t['glosses'],source_pos_slot=sp,sense_id=t['id'],historical_quote=quote)
 parent.update(membership_pos=p['pos'],membership=mid,membership_sha256=H(m),first_component=m['documented_first_component'],bridge=parent.copy())
 [eq]=[z for z in h['etymology'].splitlines() if exact_attachment(h['word'],word,pre,z)]
 child={z:h[z]for z in ('edition','line','slot','raw_sha256','source_sense_id','word','pos','glosses')}|{'equation':eq,'citation':{'url':url,'semantic_witness':description,'additional_url':extra}}
 OUT[k]={'family':x['family'],'reference':x['reference'],'model':model,'prefix':pre,'interpretation':('The exact domain reading is warranted independently. '+description+' The outer directional prefix acts on the whole noun '+word+', not on the family root or the base verb.'),'child':child,'parent':parent}
 if word=='conversion':RP[x['family']+'|'+x['reference']]=dict(target=model,live=['stage643:model:vert:en:prefix:together:con'],archived=[])
assert len(OUT)==7
a.out.write_text(json.dumps(OUT,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
a.rank_expected.write_text(json.dumps(RP,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
