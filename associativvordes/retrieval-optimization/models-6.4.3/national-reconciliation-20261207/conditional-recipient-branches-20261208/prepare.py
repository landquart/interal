"""Generate exact reviewed inputs for two recipient-history bridge clusters."""
import argparse,gzip,json,sqlite3
from pathlib import Path
from apply import H,ro,exact_attachment
P=argparse.ArgumentParser()
for n in ('scan','examples','queue','base','out','rank-expected'):P.add_argument('--'+n,type=Path,required=True)
a=P.parse_args()
C=sqlite3.connect(ro(a.base),uri=True)
S=json.loads(a.scan.read_text()); X=json.loads(a.examples.read_text())
# Child → inspected parent word, precise article, archival bound membership, prefix, historical edge.
D={
 'miscorrect':('correct',9076,'9945','mis-','from Latin correctus.'),
 'recorrect':('correct',9076,'9945','re-','from Latin correctus.'),
 'hypercorrection':('correction',21719,'9946','hyper-','from Latin corrēctiō.'),
 'superinject':('inject',119001,'5577','super-','from in- + iaciō (“I throw”).'),
 'reinject':('inject',119001,'5577','re-','from in- + iaciō (“I throw”).')}
RP={};OUT={}
for x in map(json.loads,gzip.open(a.queue,'rt')):
 k=x['census_key']+':'+str(x['source'][2]); h=S['children'][k]
 if h['word'] not in D:continue
 word,line,mid,pre,quote=D[h['word']]
 [p]=[p for p in S['parents'][word] if p['line']==line]
 raw=C.execute('select m.payload,b.model_id from membership m join binding b on m.id=b.membership_id where m.id=?',('et11:membership:'+mid,)).fetchone()
 m,model=json.loads(raw[0]),raw[1]
 assert m['word']==word and m['family']==x['family'] and quote in p['etymology']
 if word=='correct':
  sp=0; bridge_line=9072; bridge_slot=0; bridge_quote='from Latin correctus (“improved, amended, correct”)'
  note='The individually attested use corrects an error, not correct as an adjective. The verb article proves Anglo-Norman correcter from Latin correctus, independently sharing the exact -tus historical branch with the bound adjective; it is not assigned through semantic interchange of the two POS.'
 elif word=='correction':
  sp=h['slot'];bridge_line=21719;bridge_slot=0;bridge_quote=quote
  note=['Linguistic overapplication of a supposed correction rule denotes the corrective operation, in the already established correctio action branch.', 'The nonstandard form is the result of the same corrective operation; the donor article explicitly gives the result/substitution as another sense of the same correctio noun.'][sp]
 else:
  sp=2 if h['word']=='superinject' else [0,6][h['slot']];bridge_line=119001;bridge_slot=5;bridge_quote=quote
  note=({'superinject':'Direct cited administration of an injection following the first; preposed super- acts on the whole inject verb already descended from iniectus/injicio.',
         'reinject':['The composition is literally injecting again, without a new post-root formative.','Cited reinjecting sanity into discussion instantiates the extended “introduce something different or foreign” sense in the same inject verb article.']}[h['word']])
  if isinstance(note,list):note=note[h['slot']]
 t=p['senses'][sp];assert not(t['form_of'] or t['alt_of'])
 [bp]=[v for v in S['parents'][word]if v['line']==bridge_line]
 bt=bp['senses'][bridge_slot]; assert not(bt['form_of'] or bt['alt_of']) and m['gloss'] in bt['glosses'] and bridge_quote in bp['etymology']
 def receipt(p,d,slot,quote):return {z:p[z]for z in ('word','line','edition','raw_sha256','pos')}|dict(attested_gloss=d['glosses'],source_pos_slot=slot,sense_id=d['id'],historical_quote=quote)
 parent=receipt(p,t,sp,quote)
 parent.update(membership_pos=bp['pos'],membership='et11:membership:'+mid,membership_sha256=H(m),first_component=m['documented_first_component'],bridge=receipt(bp,bt,bridge_slot,bridge_quote))
 [eq]=[z for z in h['etymology'].splitlines() if exact_attachment(h['word'],word,pre,z)]
 child={z:h[z]for z in ('edition','line','slot','raw_sha256','source_sense_id','word','pos','glosses')}|{'equation':eq}
 phrase={'miscorrect':'miscorrect Latin words','recorrect':'recorrect all of them','superinject':'"superinject" antitoxin','reinject':'reinject some sanity'}.get(h['word'])
 if phrase and (h['word']!='reinject' or sp==6):
  v=X[str(h['line'])];assert v['hash']==h['raw_sha256'];e=v['senses'][h['slot']]['examples'][0];assert phrase in e['text']
  child['citation']={'excerpt':phrase,'reference':e.get('ref')}
 OUT[k]={'family':x['family'],'reference':x['reference'],'model':model,'prefix':pre,'interpretation':note,'child':child,'parent':parent}
 if word in ('correct','correction'):RP[x['family']+'|'+x['reference']]=dict(target=model,live=['stage643:model:reg:en:prefix:intensive:con'],archived=[])
assert len(OUT)==7
a.out.write_text(json.dumps(OUT,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
a.rank_expected.write_text(json.dumps(RP,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
