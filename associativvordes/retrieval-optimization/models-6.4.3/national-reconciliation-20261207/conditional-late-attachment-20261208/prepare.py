"""Generate exact reviewed inputs from the two pinned source scans and membership anchor."""
import argparse,gzip,json,sqlite3
from pathlib import Path
from apply import H,J,ro,exact_attachment
P=argparse.ArgumentParser()
for n in ('scan','examples','queue','base','out'):P.add_argument('--'+n,type=Path,required=True)
a=P.parse_args()
C=sqlite3.connect(ro(a.base),uri=True)
S=json.loads(a.scan.read_text()); X=json.loads(a.examples.read_text())
# parent word, line, slot, approved membership ID, approved POS, prefix, required etymology
D={
 'supramental':('mental',2790,0,'7023','adj','supra-','Latin mēns (“mind”)'),
 'amortal':('mortal',28088,0,'913','adj','a-','Latin mortālis, from mors (“death”)'),
 'impredictable':('predictable',60985,0,'3660','adj','im-','From predict + -able.'),
 'rededicate':('dedicate',42141,2,'3656','verb','re-','from Latin dēdicātus, the perfect passive participle of dēdicō'),
 'extrasensitive':('sensitive',45725,1,'826','adj','extra-','From Middle French sensitif, from Medieval Latin sensitivus.'),
 'countertransport':('transport',16189,0,'9236','verb','counter-','+ portō'),
 'magnetotransport':('transport',16189,0,'9236','verb','magneto-','+ portō'),
 'nonmanufacturing':('manufacturing',86468,1,None,'noun','non-',None)}
REASON={
 'supramental':'The stated frame of normal thought requires mental “of the mind”, not the homographic adjective for the chin; supra- is outside the already formed mental head.',
 'amortal':'Both exact meanings refer to susceptibility to ordinary death, not to the unrelated “causing death” reading. The derivative is a- plus the established mortālis head.',
 'impredictable':'Direct negation of the exact “able to be predicted” adjective. The initial praedicere branch and the prior ability formative are not replaced by the later im-.',
 'rededicate':'The primary source attests re- plus dedicate, with a cited instance of committing oneself to principles again. The earlier exact dedicating/committing branch is preserved.',
 'extrasensitive':'The cited usage is skin irritated by certain ingredients. This anchors excessive responsiveness to physical stimuli rather than confidential information. Extra- acts outside sensitive.',
 'countertransport':'Transport of chemicals across a membrane in opposite directions is a spatial transfer, not emotion or conveyances. Counter- acts on the independently attested spatial transport noun.',
 'magnetotransport':'The physical movement of electrons through material is spatial transport, not a homographic noun reading. Magneto- acts on the full nominal head.',
 'nonmanufacturing':'The documented head is the industry sense of manufacturing. The same source article has contiguous process and industry senses, and a cited use opposes manufacturing employment to service/research employment. Non- attaches to the full compound; it does not change either family-specific internal compound boundary.'}
OUT={}
for x in map(json.loads,gzip.open(a.queue,'rt')):
 k=x['census_key']+':'+str(x['source'][2]); h=S['children'][k]
 if h['word'] not in D:continue
 word,line,slot,mid,mpos,pre,quote=D[h['word']]
 if h['word']=='countertransport' and h['pos']!='noun':continue
 if mid is None:mid={'et11:family:manu':'40','et11:family:fac':'1167'}[x['family']]
 [p]=[p for p in S['parents'][word] if p['line']==line]
 raw=C.execute('select m.payload,b.model_id from membership m join binding b on m.id=b.membership_id where m.id=?',('et11:membership:'+mid,)).fetchone()
 m,model=json.loads(raw[0]),raw[1]
 assert m['word']==word and m['family']==x['family'] and (not quote or quote in p['etymology'])
 t=p['senses'][slot];assert not(t['form_of'] or t['alt_of'])
 parent={z:p[z]for z in ('word','line','edition','raw_sha256','pos')}
 parent.update(membership_pos=mpos,membership='et11:membership:'+mid,membership_sha256=H(m),first_component=m['documented_first_component'],attested_gloss=t['glosses'],source_pos_slot=slot,sense_id=t['id'],historical_quote=quote)
 if word=='transport':
  [verb]=[z for z in S['parents']['transport'] if z['line']==16188]
  assert quote in verb['etymology']
  parent['verb_witness']={z:verb[z] for z in ('edition','line','raw_sha256','pos')}|{'attested_gloss':verb['senses'][0]['glosses']}
 if word=='manufacturing':
  historical=m['source']['archive_formal_chain']
  assert ('manufacture + -ing' in historical) and t['glosses']==['The industry in which such products are made.']
  parent['historical_quote']=historical
  parent['adjacent_process_gloss']=p['senses'][0]['glosses']
 [eq]=[z for z in h['etymology'].splitlines() if exact_attachment(h['word'],word,pre,z)]
 child={z:h[z]for z in ('edition','line','slot','raw_sha256','source_sense_id','word','pos','glosses')}|{'equation':eq}
 if h['word'] in ('extrasensitive','rededicate','nonmanufacturing'):
  e=X[str(h['line'])]['senses'][h['slot']]['examples'][0]
  phrase={'extrasensitive':'irritating to extrasensitive skin','rededicate':'rededicate ourselves to the principles','nonmanufacturing':'the number of nonmanufacturing jobs'}[h['word']]
  assert phrase in e['text']
  child['citation']={'excerpt':phrase,'reference':e['ref']}
 OUT[k]={'family':x['family'],'reference':x['reference'],'model':model,'prefix':pre,'interpretation':REASON[h['word']], 'child':child,'parent':parent}
assert len(OUT)==10
a.out.write_text(json.dumps(OUT,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
