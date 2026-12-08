"""Generate exact reviewed historical sense bridges from pinned source and bound parent."""
import argparse,gzip,json,sqlite3
from pathlib import Path
from apply import H,ro,exact_attachment
P=argparse.ArgumentParser()
for n in ('scan','queue','base','out','rank-expected'):P.add_argument('--'+n,type=Path,required=True)
a=P.parse_args();C=sqlite3.connect(ro(a.base),uri=True);S=json.loads(a.scan.read_text())
COMP='from Latin compensātiōnem'
PROC='from Latin prōcessus'
D={
 ('decompensation',0):('compensation',34078,0,34078,1,'8812','de-',COMP,'https://www.ahdictionary.com/word/search.html?q=decompensation','The bodily loss of compensation is independently stated in the current dictionary and does not borrow the archival recompense gloss. The directly named action noun remains in the compensātiō recipient branch.'),
 ('decompensation',1):('compensation',34078,0,34078,1,'8812','de-',COMP,'https://dictionary.apa.org/decompensation','The APA defines the breakdown of functioning and defense mechanisms independently; it is the loss of compensatory function and the precise frozen origin names the action noun compensation.'),
 ('decompensate',0):('compensate',31351,3,31351,2,'8811','de-','from Latin compēnsātus','https://fadavispt.mhmedical.com/content.aspx?bookid=3587&sectionid=299234673','The independent medical dictionary analyzes the verb through compensare, agreeing with the earlier compensate branch despite a different presentation of the negative formative.'),
 ('preprocess',0):('process',16169,1,16168,0,'2453','pre-',PROC,'https://csrc.nist.gov/glossary/term/Data_Processing','The advance-processing meaning is within general process action, including documented data processing, not the separate liturgical verb retroformed from procession.'),
 ('overprocess',0):('process',16169,0,16168,0,'2453','over-',PROC,'https://en.wiktionary.org/wiki/overprocess','The lexical usage example concerns food that has been processed too far; the head is the verb that performs a process, not the separate verb of walking in procession.'),
 ('reincorporate',0):('incorporate',8166,0,8166,5,'3030','re-','from Late Latin incorporātus','https://dictionary.cambridge.org/us/dictionary/english/reincorporate','The general and company senses are independently illustrated and the same exact historical incorporate verb includes both. Later re- applies to the whole verb.'),
 ('disinvent',0):('invent',19988,0,19988,2,'1002','dis-','from Latin inventus','https://www.ahdictionary.com/word/search.html?q=invent','The modern invent-creation verb shares the attested Latin invenīre route with the distinct find/discover reading. The frozen term nullifies an invention.'),
 ('adventual',0):('advent',19210,0,19210,0,'988','-ual','Borrowed from Latin adventus','https://wehd.com/2/Adventual.html','Both Chambers and OED-derived records support the seasonal use via adventus. The frozen English Advent analysis and the historical French/Latin route agree on the prior adventus formation.'),
 ('nonautomotive',0):('automotive',109286,1,109286,0,'753','non-','From auto- + motive.','https://www.ahdictionary.com/word/search.html?q=automobile','The adjective specifically negates the automobile-related branch. The exact frozen automotive adjective separately records that meaning and self-propulsion under the same earlier auto + motive formation.')}
ARCH={'compensation':'stage643:model:pend:en:prefix:together:con','advent':'stage643:model:ven:en:prefix:direction:ad'}
LIVE={'process':'stage643:model:ced:en:prefix:forward:pro'}
OUT={};RANK={}
for x in map(json.loads,gzip.open(a.queue,'rt')):
 k=x['census_key']+':'+str(x['source'][2]);h=S['children'][k]
 if (h['word'],h['slot']) not in D:continue
 word,line,sp,bl,bs,mid,pre,quote,url,note=D[h['word'],h['slot']]
 [p]=[p for p in S['parents'][word] if p['line']==line];[bp]=[p for p in S['parents'][word] if p['line']==bl]
 raw=C.execute('select m.payload,b.model_id from membership m join binding b on m.id=b.membership_id where m.id=?',('et11:membership:'+mid,)).fetchone()
 m,model=json.loads(raw[0]),raw[1]
 assert m['family']==x['family'] and m['word']==word and quote.casefold() in p['etymology'].casefold()
 def receipt(z,s):
  dd=z['senses'][s]
  assert not(dd['form_of'] or dd['alt_of'])
  return {r:z[r]for r in ('word','line','edition','raw_sha256','pos')}|dict(attested_gloss=dd['glosses'],source_pos_slot=s,sense_id=dd['id'],historical_quote=quote)
 parent=receipt(p,sp)
 parent.update(membership_pos=bp['pos'],membership='et11:membership:'+mid,membership_sha256=H(m),first_component=m['documented_first_component'],bridge=receipt(bp,bs))
 [eq]=[z for z in h['etymology'].splitlines() if exact_attachment(h['word'],word,pre,z)]
 child={z:h[z]for z in ('edition','line','slot','raw_sha256','source_sense_id','word','pos','glosses')}|{'equation':eq,'citation':{'url':url,'semantic_witness':note}}
 OUT[k]={'family':x['family'],'reference':x['reference'],'model':model,'prefix':pre,'interpretation':note,'child':child,'parent':parent}
 if word in ARCH or word in LIVE:RANK[x['family']+'|'+x['reference']]=dict(target=model,live=[LIVE[word]] if word in LIVE else [],archived=[ARCH[word]] if word in ARCH else [])
assert len(OUT)==9
a.out.write_text(json.dumps(OUT,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
a.rank_expected.write_text(json.dumps(RANK,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
