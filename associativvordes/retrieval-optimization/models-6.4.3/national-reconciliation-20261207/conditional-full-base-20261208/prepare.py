"""Generate exact reviewed built-head input from the pinned English scan and current index."""
import argparse,gzip,json,sqlite3
from pathlib import Path
from apply import H,ro,exact_attachment
P=argparse.ArgumentParser()
for n in ('scan','queue','base','out'):P.add_argument('--'+n,type=Path,required=True)
a=P.parse_args()
C=sqlite3.connect(ro(a.base),uri=True)
S=json.loads(a.scan.read_text())
MOT='https://dictionary.cambridge.org/us/dictionary/english/motivated'
AHD='https://ahdictionary.com/word/search.html?q=spectacles'
HER='stage64:confirmed-membership:970a92950c06e9223c71e2a82b6bf24ce62afe978e9134975560a1ebc80ad79e'
D={
 'supermotivated':('motivated',150534,0,'et11:membership:737','super-',MOT,'Very high motivation applies a degree marker to the whole motivated adjective.'),
 'overmotivated':('motivated',150534,0,'et11:membership:737','over-',MOT,'An excessive degree of motivation uses the motivational state of the complete adjective.'),
 'nonmotivated':('motivated',150534,0,'et11:membership:737','non-','https://dictionary.cambridge.org/dictionary/english/unmotivated','The frozen explicit synonym is unmotivated; the outer non- negates motivation without creating a different historical root.'),
 'hypermotivated':('motivated',150534,0,'et11:membership:737','hyper-',MOT,'High motivation is an increased degree of the already constituted motivated adjective.'),
 'undermotivated':('motivated',150534,0,'et11:membership:737','under-',MOT,'Insufficient motivation decreases the degree of the already constituted adjective.'),
 'overprescribe':('prescribe',14802,0,'et11:membership:472','over-','https://dictionary.cambridge.org/dictionary/english/overprescribe','The publisher explicitly bridges to the medical ordering sense of the same prescribe verb, whose source derives both rule-making and medical orders from praescrībere.'),
 'resubscribe':('subscribe',36221,2,'et11:membership:481','re-','https://kaikki.org/dictionary/English/meaning/r/re/resubscribe.html','Renewing a subscription uses the publication or paid-service sense, both independently covered in the subscrībere verb article; re- modifies the entire head.'),
 'spectaclemaker':('spectacle',36107,3,'et11:membership:10961','maker',AHD,'Eyeglasses are an independently attested plural of the same historical spectaculum dictionary head; maker attaches to the complete optical term.'),
 'spectaclemaking':('spectacle',36107,3,'et11:membership:10961','making',AHD,'The optical craft uses the eyeglasses scope, not the public display sense; the compound retains the earlier spectaculum formation.'),
 'nonheritable':('heritable',154763,0,HER,'non-','https://www.legis.la.gov/legis/Law.aspx?d=110831','The legal denial of inheritability is independently attested; biomedical nonheritable has the same explicitly documented separate genetic sense of the historical head.')}
def get(w,line):return next(z for z in S['parents'][w]if z['line']==line)
def anchor(p,slot,quote=None):
 d=p['senses'][slot]
 return dict(word=p['word'],line=p['line'],pos=p['pos'],edition=p['edition'],raw_sha256=p['raw_sha256'],sense_id=d['id'],glosses=d['glosses'],slot=slot,quote=quote)
OUT={}
for x in map(json.loads,gzip.open(a.queue,'rt')):
 k=x['census_key']+':'+str(x['source'][2]);h=S['children'][k]
 if h['word'] not in D:continue
 word,line,sp,mid,pre,url,note=D[h['word']]
 p=get(word,line)
 raw=C.execute('select m.payload,b.model_id from membership m join binding b on m.id=b.membership_id where m.id=?',(mid,)).fetchone()
 m,model=json.loads(raw[0]),raw[1]
 assert m['family']==x['family']
 parent={z:p[z]for z in ('word','line','edition','raw_sha256','pos')}|dict(attested_gloss=p['senses'][sp]['glosses'],source_pos_slot=sp,sense_id=p['senses'][sp]['id'])
 if word=='motivated':
  motive=get('motive',35355);motivate=get('motivate',94508)
  mq='neuter of motivus';vq='From motive + -ate (verb-forming suffix).'
  assert mq in motive['etymology'] and vq in motivate['etymology'] and m['word']=='motive'
  bridge={'motive':anchor(motive,1,mq),'motive_archival':anchor(motive,0,mq),'motivate':anchor(motivate,0,vq),'participle':anchor(get('motivated',150533),0)}
  quote=motive['etymology'].splitlines()[-1]
 else:
  assert m['word']==word and p['etymology'];quote=p['etymology'].splitlines()[-1]
  bridge={}
  if word=='heritable':bridge['genetic']=anchor(p,1,quote)
  if word=='spectacle':bridge={'plural':anchor(get('spectacles',24613),0),'eyeglasses':anchor(get('spectacles',24614),0)}
  if word=='prescribe':bridge['regulatory']=anchor(p,1,quote)
  if word=='subscribe':bridge['service']=anchor(p,3,quote)
 parent.update(membership_pos=p['pos'],membership=mid,membership_head=m['word'],membership_sha256=H(m),first_component=m['documented_first_component'],historical_quote=quote,bridge=bridge)
 [eq]=[z for z in h['etymology'].splitlines() if exact_attachment(h['word'],word,pre,z)]
 child={z:h[z]for z in ('edition','line','slot','raw_sha256','source_sense_id','word','pos','glosses')}|{'equation':eq,'citation':{'url':url,'semantic_witness':note}}
 if word=='heritable': child['citation']['additional_url']='https://bioinformatics.ccr.cancer.gov/class_manager/file/class_file/download/36482db9ec31c563ae5aad790cafae72#page=12'
 if word=='spectacle': child['citation']['additional_url']='https://www.whipplemuseum.cam.ac.uk/files/mcconnell_glass_monograph.pdf#page=56'
 OUT[k]={'family':x['family'],'reference':x['reference'],'model':model,'prefix':pre,'interpretation':note,'child':child,'parent':parent}
assert len(OUT)==10
a.out.write_text(json.dumps(OUT,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
