"""Measure each pinned morphology source's contribution to archived formal hits."""
import argparse,collections,json,pathlib,sqlite3,sys,time
HERE=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'evaluation-stage-3.4'))
from artifacts import atomic
from inputs import canonical
def audit(source,formal,out):
 db=sqlite3.connect('file:'+str(source.resolve())+'?mode=ro',uri=True)
 db.execute('ATTACH DATABASE ? AS formal',(str(formal.resolve()),))
 receipt=json.loads(db.execute("SELECT value FROM metadata WHERE key='receipt'").fetchone()[0])
 f=json.loads(db.execute("SELECT value FROM formal.metadata WHERE key='receipt'").fetchone()[0])
 assert receipt['fingerprint']==f['sourceFingerprint']
 inventory={r['id']:r for r in receipt['inventory']}
 # The exact source word IDs are part of the archive crosswalk.
 # Fail closed if reconstruction changes any lemma or language.
 mismatch=db.execute('SELECT count(*) FROM (SELECT DISTINCT word_id,language,lemma FROM formal.paths) p LEFT JOIN words w ON p.word_id=w.id WHERE w.id IS NULL OR w.language!=p.language OR w.lemma!=p.lemma').fetchone()[0]
 assert mismatch==0
 grouped=collections.defaultdict(set)
 # Group by word before processing element memberships: the same spelling
 # can be proposed for multiple normative elements, never merge these.
 counts=collections.Counter();exclusive=collections.Counter();pairs=collections.Counter();by_language=collections.Counter()
 # Aggregate source IDs once for each source-native spelling bucket. Keep the
 # complete occurrence ledger in the pinned DB; the grouping is retrieval only.
 total=0;without_source=0
 sql="""SELECT p.element,p.word_id,w.language,o.artifact
 FROM (SELECT DISTINCT element,word_id FROM formal.paths) p
 JOIN words w ON w.id=p.word_id JOIN occurrences o ON o.word_id=p.word_id
 GROUP BY p.element,p.word_id,w.language,o.artifact
 ORDER BY p.element,p.word_id,w.language,o.artifact"""
 previous=None;src=set()
 def emit(k,sources):
  nonlocal total,without_source
  if k is None:return
  total+=1
  if not sources:without_source+=1
  for source in sources:counts[source]+=1;by_language[(source,k[2])]+=1
  if len(sources)==1:exclusive[next(iter(sources))]+=1
  for a in sorted(sources):
   for b in sorted(sources):
    if a<b:pairs[(a,b)]+=1
 for element,wid,language,artifact in db.execute(sql):
  k=(element,wid,language)
  if k!=previous:emit(previous,src);previous=k;src=set()
  assert artifact in inventory
  src.add(artifact)
 emit(previous,src)
 assert total==f['candidateWords']
 result={'schema':'interal-stage52-morph-source-contribution/1','sourceFingerprint':receipt['fingerprint'],
  'formalCandidates':total,'wordIdMismatches':mismatch,'bySource':{s:{'source':inventory[s],
   'candidateBuckets':counts[s],'exclusiveWithinMorphology':exclusive[s],
   'byLanguage':{l:by_language[(s,l)] for l in ['en','de','fr','es','it','ru']}} for s in sorted(inventory)},
  'pairOverlap':[{'a':a,'b':b,'buckets':n} for (a,b),n in sorted(pairs.items())],
  'scope':'exact archived formal retrieval and rebuilt source occurrence inventory; not scientific membership',
  'independentTestUsed':False,'productionChanged':False}
 atomic(out,canonical(result));db.close()
 print(json.dumps({'formalCandidates':total,'sourceCount':len(inventory),'exclusiveWithinMorphology':dict(exclusive)}))
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=pathlib.Path);p.add_argument('formal',type=pathlib.Path);p.add_argument('output',type=pathlib.Path)
 a=p.parse_args();audit(a.source,a.formal,a.output)
