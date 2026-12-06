from pathlib import Path
import collections,json,sys,gzip,hashlib,re
O=Path(__file__).parent
C=json.loads((O/'census.json').read_text())['eligible']; lang=sys.argv[1]
c={i:q for i,q in C.items() if q['language']==lang and len(q['leads'])==1 and 'tag_split_or_mismatch_FR' not in q['status']}
c={i:q for i,q in c.items() if q["word"] in sys.argv[2:]}
wanted={q['word']:q for q in c.values()}
needle=rb'"word":\s*"('+b'|'.join(re.escape(x.encode()) for x in sorted(wanted))+rb')"'
pattern=re.compile(needle);hits=collections.defaultdict(list)
paths={'es':('206001cbdfc783cf4076789366e2c0cb27860da739ddfcc0189c4c878b189da1','b25cd18584e510c516e4c9afac42a87e5acfd6bc1a13ea96a94057899521a427'),'fr':('33c7b73bc11d2533c9c0e0be6484ded76bd9ff29337065f2070b4f1b7d2e4f3c','224fce45865bad43c4f43f11d0f6fc84e044ffda8407c549609639cfc7d38cc7')}
for P,edition,expect in [(Path(f'review-inputs/stage641-native-sources/{lang}-native.gz'),lang,paths[lang][0]),(Path(f'interal641/kaikki/{lang}.gz'),'en',paths[lang][1])]:
 with P.open('rb') as s:assert hashlib.file_digest(s,'sha256').hexdigest()==expect
 with gzip.open(P,'rb') as f:
  for n,line in enumerate(f,1):
   if not pattern.search(line):continue
   r=json.loads(line);w=r.get('word','')
   if r.get('lang_code')!=lang or w not in wanted:continue
   sk=r.get('senses',[]); text=[j for j,x in enumerate(sk) if x.get('glosses') and not x.get('form_of') and not x.get('alt_of')]
   if not text:continue
   hits[w].append(dict(word=w,line=n,pos=r['pos'],raw_line_sha256=hashlib.sha256(line).hexdigest(),source_sha256=expect,edition=edition,etymology_number=r.get('etymology_number'),exact_slots=text))
out={}
for i,q in c.items():
 w=q['word']; z=[a for a in hits[w] if a['pos']==q['leads'][0][0]]
 if len(z)!=2 or len({a['edition'] for a in z})!=2:continue
 out[i]=dict(q,dictionaries=z)
(O/('validated-'+lang+'.json')).write_text(json.dumps(out,ensure_ascii=False,indent=2,sort_keys=True)+'\n')
print(lang,len(out),[q['word'] for q in out.values()])
