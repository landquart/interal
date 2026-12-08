"""Generate exact sense-bridge receipts from already pinned physical source lines."""
import argparse,gzip,json,sqlite3
from pathlib import Path
from apply import H,ro,exact_attachment
P=argparse.ArgumentParser()
for n in ('scan','queue','base','out','rank-expected'):P.add_argument('--'+n,type=Path,required=True)
a=P.parse_args()
C=sqlite3.connect(ro(a.base),uri=True)
S=json.loads(a.scan.read_text())
# parent word, exact source line and senses by child slot; independent archived anchor;
# literal affix and historical clause to be checked against the exact entry.
D={
 'overcorrect':('correct',9076,[0],'9945',9072,0,'over-','from Latin correctus.','from Latin correctus (“improved, amended, correct”)'),
 'prerecession':('recession',8452,[2],'2457',8452,0,'pre-','Borrowed from Latin recessiō, from recēdō',None),
 'preresolve':('resolve',27838,[3],'10823',27838,0,'pre-','a learned borrowing of Latin resolvō',None),
 'redissolve':('dissolve',46060,[4],'10821',46060,4,'re-','from Latin dissolvere',None),
 'hyperextend':('extend',44422,[4],'11845',44422,1,'hyper-','from Latin extendō',None),
 'superextensive':('extensive',19779,[0,3],'11847',19779,0,'super-','from Late Latin extensīvus, from Latin extensus',None),
 'resolutionist':('resolution',53081,[0,7],'10824',53081,0,'-ist','from Latin resolūtiō',None)}
CITES={
 ('overcorrect',0):('https://dictionary.cambridge.org/dictionary/english/overcorrect','The publisher records an explicit steering correction example; the object is the swerve, and the corrective steering exceeds what was needed.'),
 ('prerecession',0):('https://dictionary.cambridge.org/us/dictionary/english/pre-recession','Unhyphenated spelling is attested with an economic peak before a downturn. American Heritage recession¹ records the economic reading and the Latin recessiō source in the same article.','https://ahdictionary.com/word/search.html?q=recession'),
 ('preresolve',0):('https://m.egwwritings.org/en/book/1843.598007','Webster’s 1828 entry records pre and resolve for determining something beforehand.'),
 ('redissolve',0):('https://nvlpubs.nist.gov/nistpubs/jres/088/2/v88-2.pdf#page=31','A primary National Bureau of Standards paper uses the verb of a precipitate going back into solution.'),
 ('hyperextend',0):('https://www.collinsdictionary.com/dictionary/english/hyperextend','The publisher defines extension of a joint past its normal range. The pinned extend verb has an expressly distinguished limb-extension sense.'),
 ('superextensive',1):('https://arxiv.org/pdf/cond-mat/0403012#page=5','The authors call the entropy superextensive where joint entropy exceeds the sum of separate entropies; the pinned extensive adjective defines the equality case.')}
REASON={
 'overcorrect':['The driving use corrects a course deviation, not an adjective operation. The same correct verb article covers correcting what is wrong; its distinctive immediate donor path is AN correcter from Latin correctus.'],
 'prerecession':['Economic recession is independently attested in the same recessiō article as physical receding; it is not the different homograph formed from recede “cede back”. Pre- attaches to the full economic noun.'],
 'preresolve':['The pertinent verb has its own “determine or decide” slot inside the same Latin resolvō lineage, not a transfer based merely on the archived solving gloss. The chronological prefix follows that whole verb.'],
 'redissolve':['The repeated solution of a previously dissolved substance uses the exact archived chemical reading. The early dis- branch is untouched by external re-.'],
 'hyperextend':['The physical affect of straightening a limb is an explicit sense of the same historically aligned extend verb. Hyper- adds excess of range, not a new suffix after the root.'],
 'superextensive':['The ordinary vast/intensive adjective uses the exact vast reading of extensive, from extensīvus and extensus.','The entropy inequality is the technical extension of the extensive adjective sense of entropy additivity. The dictionary explicitly connects both senses to the same extensive head, with the same prior extensīvus/extensus route.'],
 'resolutionist':['One making a firm decision is an agent of the first exact noun reading. The suffix follows the already constituted nominal resolūtiō branch.','One solving a problem is an agent of “the act or process of resolving: solving”, another explicit reading of the same resolūtiō noun. This does not substitute the base resolve verb for the source’s named resolution noun.']}
RP={};OUT={}
for x in map(json.loads,gzip.open(a.queue,'rt')):
 k=x['census_key']+':'+str(x['source'][2]); h=S['children'][k]
 if h['word'] not in D:continue
 word,line,slots,mid,bl,bs,pre,quote,bq=D[h['word']]
 [p]=[p for p in S['parents'][word] if p['line']==line]
 [bp]=[v for v in S['parents'][word]if v['line']==bl]
 raw=C.execute('select m.payload,b.model_id from membership m join binding b on m.id=b.membership_id where m.id=?',('et11:membership:'+mid,)).fetchone()
 m,model=json.loads(raw[0]),raw[1]
 assert m['word']==word and m['family']==x['family'] and quote in p['etymology'] and (bq or quote) in bp['etymology']
 sp=slots[h['slot']];t=p['senses'][sp];bt=bp['senses'][bs];assert not(t['form_of'] or t['alt_of'] or bt['form_of'] or bt['alt_of'])
 def receipt(p,d,slot,quote):return {z:p[z]for z in ('word','line','edition','raw_sha256','pos')}|dict(attested_gloss=d['glosses'],source_pos_slot=slot,sense_id=d['id'],historical_quote=quote)
 parent=receipt(p,t,sp,quote)
 parent.update(membership_pos=bp['pos'],membership='et11:membership:'+mid,membership_sha256=H(m),first_component=m['documented_first_component'],bridge=receipt(bp,bt,bs,bq or quote))
 [eq]=[z for z in h['etymology'].splitlines() if exact_attachment(h['word'],word,pre,z)]
 child={z:h[z]for z in ('edition','line','slot','raw_sha256','source_sense_id','word','pos','glosses')}|{'equation':eq}
 if c:=CITES.get((h['word'],h['slot'])):child['citation']={'url':c[0],'semantic_witness':c[1],'additional_url':c[2] if len(c)>2 else None}
 OUT[k]={'family':x['family'],'reference':x['reference'],'model':model,'prefix':pre,'interpretation':REASON[h['word']][h['slot']],'child':child,'parent':parent}
 old={'correct':'stage643:model:reg:en:prefix:intensive:con','recession':'stage643:model:ced:en:prefix:back:re','extensive':'stage643:model:tend:en:prefix:outward:ex','resolution':'stage643:model:solu:en:prefix:back:re'}.get(word)
 if old:RP[x['family']+'|'+x['reference']]=dict(target=model,live=[old],archived=[])
assert len(OUT)==9
a.out.write_text(json.dumps(OUT,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
a.rank_expected.write_text(json.dumps(RP,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
