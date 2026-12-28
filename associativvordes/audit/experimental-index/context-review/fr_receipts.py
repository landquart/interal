"""Conservative sense floor, no corpus snippets exported."""
import json,hashlib
from pathlib import Path
from conservative_stop import interval
here=Path(__file__).parent
x=json.load(open(here/'fr-nas-lun-mar.PRIVATE.json'));N=x['N']
pos={
'mer':[0,1,6,7,9,10,12,13,14,15,19,20,21],
'lune':[1,2,3,5,6,8,9,10,11,12,14,16,17,18,19,20,23,25,26,28,31,32,33,36,37,38,39,41,44,47,48,49,51,52,54,56],
'nez':[1,3,4,5,7,8,10,11,12,13,16,18,20,21,22,23,24,26,27,29,32,33,35,37,41,42,45,46,47,48,49,52,54,57,59,62,63,66,69,74,75,76,77,80,81,83,84]}
scope={'mer':'physical sea, saltwater body; no metalinguistic example, lexicalized idiom or lunar sea','lune':'Earth natural satellite; exclude other planets moons, lunar-month/idioms and names','nez':'anatomical nose, excludes metaphor, idioms, profession, aircraft'}
out={}
for w,z in pos.items():
 s=sorted(x['hits'][w],key=lambda r:hashlib.sha256(json.dumps(['R-context-alt-fixed96-v1',w,r[0]],ensure_ascii=False,separators=(',',':')).encode()).digest())[:96]
 assert len(s)==96 and len(set(tuple(r[0]) for r in s))==96
 low,_=interval(len(z),0,96,len(x['hits'][w])*1e6/N)
 assert low>=3
 out[w]={'language':'fr','lemma':w,'pos':'noun','scope':scope[w],'corpus_N':N,'frame_M':len(x['hits'][w]),'sample_n':96,'positive_rows':z,'lower_ipm':low,'address_sha':hashlib.sha256(json.dumps([r[0] for r in s],ensure_ascii=False,separators=(',',':')).encode()).hexdigest(),'source_corpus_sha':x['src'],'verified_blocks':len(x['blocks']),'blocks_sha':hashlib.sha256(json.dumps(x['blocks'],sort_keys=True,separators=(',',':')).encode()).hexdigest(),'seed':'R-context-alt-fixed96-v1'}
print(json.dumps(out,indent=2))
