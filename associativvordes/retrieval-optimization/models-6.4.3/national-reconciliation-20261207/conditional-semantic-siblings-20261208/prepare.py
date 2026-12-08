"""Generate exact sense-bridge receipts from already pinned physical source lines."""
import argparse,gzip,json,sqlite3
from pathlib import Path
from apply import H,ro,exact_attachment
P=argparse.ArgumentParser()
for n in ('scan','queue','base','out','rank-expected'):P.add_argument('--'+n,type=Path,required=True)
a=P.parse_args()
C=sqlite3.connect(ro(a.base),uri=True)
S=json.loads(a.scan.read_text())
# Child → full parent, exact source line and senses by source slot, legacy witness, outside prefix.
D={
 'misrecognize':('recognize',38507,[0,2],'2858',0,'mis-','from Latin recognoscere'),
 'derecognize':('recognize',38507,[1],'2858',0,'de-','from Latin recognoscere'),
 'overinterpret':('interpret',60349,[1,0],'341',1,'over-','from interpres'),
 'underemotional':('emotional',54873,[1],'744',0,'under-','From emotion + -al.'),
 'overemotional':('emotional',54873,[5],'744',0,'over-','From emotion + -al.'),
 'hypoemotional':('emotional',54873,[4],'744',0,'hypo-','From emotion + -al.'),
 'superemotional':('emotional',54873,[1],'744',0,'super-','From emotion + -al.'),
 'nonemotional':('emotional',54873,[0],'744',0,'non-','From emotion + -al.'),
 'hyperemotional':('emotional',54873,[5],'744',0,'hyper-','From emotion + -al.'),
 'pseudoemotional':('emotional',54873,[5],'744',0,'pseudo-','From emotion + -al.')}
REASON={
 'misrecognize':['Recognizing a perceived identity in error, not renewed cognition; the source locates this in the older borrowed recognition verb.','Deliberate non-acknowledgment is the opposite of acknowledgment as having a status or quality, a distinct sense of the same borrowed recognize lexeme, not the re- plus cognize homograph.'],
 'derecognize':['The continued recognition that is withdrawn is acknowledgment of existence, validity or status. This is a separate sense in the same historical recognize article; it does not use the literal “cognize again” homograph.'],
 'overinterpret':['Giving an excessive interpretation instantiates explaining or construing a meaning.','Attaching undue importance proceeds from the contextual use of interpreting a topic or inference; both source senses explicitly depend on the same interpret head.'],
 'underemotional':['Insufficient emotion contrasts with being characterized by emotion; the degree prefix is outside the already formed adjective.'],
 'overemotional':['Excess display is a degree alteration of the readily displaying emotion sense, not merely an inference from the relational archive gloss.'],
 'hypoemotional':['Reduced response stands on the sensitivity/reactivity sense of the same explicitly derived adjective, rather than a new root or a use of the noun emotional.'],
 'superemotional':['The heightened property is being characterized by emotion, not an independent use of the family root as a prefix host.'],
 'nonemotional':['The explicit “unrelated to emotion” wording selects the linked relational adjective, which is independently the archived scope; the negation comes outside emotional.'],
 'hyperemotional':['Excess exhibition is a degree modification of the display sense, which shares the same earlier emotion + -al formation.'],
 'pseudoemotional':['Apparent display contrasts with real emotional display, formed from the whole adjective and not from a different historical homograph.']}
RP={};OUT={}
for x in map(json.loads,gzip.open(a.queue,'rt')):
 k=x['census_key']+':'+str(x['source'][2]); h=S['children'][k]
 if h['word'] not in D:continue
 word,line,slots,mid,bs,pre,quote=D[h['word']]
 [p]=[p for p in S['parents'][word] if p['line']==line]
 raw=C.execute('select m.payload,b.model_id from membership m join binding b on m.id=b.membership_id where m.id=?',('et11:membership:'+mid,)).fetchone()
 m,model=json.loads(raw[0]),raw[1]
 assert m['word']==word and m['family']==x['family'] and quote in p['etymology']
 sp=slots[h['slot']];t=p['senses'][sp];bt=p['senses'][bs];assert not(t['form_of'] or t['alt_of'] or bt['form_of'] or bt['alt_of'])
 def receipt(p,d,slot,quote):return {z:p[z]for z in ('word','line','edition','raw_sha256','pos')}|dict(attested_gloss=d['glosses'],source_pos_slot=slot,sense_id=d['id'],historical_quote=quote)
 parent=receipt(p,t,sp,quote)
 parent.update(membership_pos=p['pos'],membership='et11:membership:'+mid,membership_sha256=H(m),first_component=m['documented_first_component'],bridge=receipt(p,bt,bs,quote))
 [eq]=[z for z in h['etymology'].splitlines() if exact_attachment(h['word'],word,pre,z)]
 child={z:h[z]for z in ('edition','line','slot','raw_sha256','source_sense_id','word','pos','glosses')}|{'equation':eq}
 OUT[k]={'family':x['family'],'reference':x['reference'],'model':model,'prefix':pre,'interpretation':REASON[h['word']][h['slot']],'child':child,'parent':parent}
 if word=='emotional':RP[x['family']+'|'+x['reference']]=dict(target=model,live=[],archived=['stage643:model:mov:en:prefix:out:ex'])
assert len(OUT)==12
a.out.write_text(json.dumps(OUT,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
a.rank_expected.write_text(json.dumps(RP,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
