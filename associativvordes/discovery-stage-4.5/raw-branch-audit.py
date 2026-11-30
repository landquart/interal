"""One-hop proposals from open development seeds; never traverse unreviewed claims."""
import json,sqlite3,sys,unicodedata
from pathlib import Path
raw,formal,plan,out=sys.argv[1:];db=sqlite3.connect('file:'+raw+'?mode=ro',uri=True);db.row_factory=sqlite3.Row;f=sqlite3.connect('file:'+formal+'?mode=ro',uri=True)
receipt=json.loads(db.execute("select value from metadata where key='receipt'").fetchone()[0]);inventory={x['id']:x for x in receipt['inventory']};ref=json.load(open(plan))['reference'];paths=[];attested=0
for s in ref:
 element,l,lemma=s['elementId'],s['language'],s['lemma'];w=db.execute('select id from words where language=? and lemma=?',(l,unicodedata.normalize('NFC',lemma))).fetchone()
 if not w:continue
 attested+=1;wid=w['id']
 def append(target,source,locator,claim):
  target=unicodedata.normalize('NFC',target);t=db.execute('select id from words where language=? and lemma=?',(l,target)).fetchone();tid=t['id'] if t else None
  has=bool(tid is not None and f.execute('select 1 from paths where element=? and word_id=? limit 1',(element,tid)).fetchone())
  paths.append({'elementId':element,'language':l,'seedDevelopmentId':s['id'],'seedLemma':lemma,'lemma':target,'wordId':tid,'formalCandidate':has,'source':source,'locator':locator,'claim':claim,'status':'unreviewed_relation_proposal','establishesMembership':False,'establishesCorrespondence':False})
 for side,other in [('left','right'),('right','left')]:
  for r in db.execute(f'select g.*,w.lemma target from glemm g join words w on w.id=g.{other}_id where g.{side}_id=? order by g.artifact,g.physical',(wid,)):
   a=inventory[r['artifact']];append(r['target'],r['artifact'],{'artifactSha256':a['sha256'],'line':r['physical'],'rawSHA256':r['raw_sha'],'seedEndpoint':side},{'kind':'morphological_relatedness','direction':'unknown','parameters':json.loads(r['parameters'])})
 for r in db.execute('select edition,physical,raw_sha,payload from wiki where word_id=? order by edition,physical',(wid,)):
  a=inventory['Wiktextract:'+r['edition']];p=json.loads(r['payload'])
  for field in ('derived','related'):
   for i,x in enumerate(p[field]):
    if isinstance(x.get('word'),str) and x['word'].strip():append(x['word'],'Wiktextract:'+r['edition'],{'artifactSha256':a['sha256'],'line':r['physical'],'rawSHA256':r['raw_sha'],'field':field,'slot':i},{'kind':field,'direction':'unverified','parameters':x})
keys=lambda rs:{(x['elementId'],x['language'],x['lemma']) for x in rs}
summary={'seedScopes':len(ref),'attestedSeedScopes':attested,'paths':len(paths),'candidateWords':len(keys(paths)),'additionalToFormal':len(keys(paths)-keys(x for x in paths if x['formalCandidate'])),'additionalWithSourceWord':len(keys(x for x in paths if x['wordId'] is not None and not x['formalCandidate'])),'newConfirmedMemberships':0}
result={'schema':'interal-stage45-raw-branch-audit/1','scope':'one-hop source proposals from 54 open development positives, not reviewed edges or independent evaluation','sourceFingerprint':receipt['fingerprint'],'summary':summary,'paths':paths,'productionChanged':False,'independentTestUsed':False}
with open(out,'x') as h:json.dump(result,h,ensure_ascii=False,indent=2);h.write('\n')
print(summary)
