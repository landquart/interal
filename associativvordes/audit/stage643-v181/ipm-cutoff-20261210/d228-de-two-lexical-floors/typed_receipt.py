"""Use D225 hashed source extracts to prove two conservative lexical floors."""
import hashlib,json,math,os,sqlite3,sys
from collections import Counter,defaultdict
from decimal import Decimal,ROUND_FLOOR
from pathlib import Path
p=Path(__file__).parent
db=sqlite3.connect(Path(sys.argv[1]).resolve().as_uri()+'?mode=ro&immutable=1',uri=True);db.execute('pragma query_only=ON')
cache=Path(os.environ.get('DLEX_CACHE_DIR',str(p)))
manifest={
 'receipts_and_scanners_sha256':{
  'native-heads-with-roles.json': '55649ac5929f70ab6c37a34c32094a0f6ba0aefd05d0073bd9e7c173e4f486a2',
  'native-lemma.json': 'fc6ecca22ea066b9a85b1c13496193f117b1256223e5cdc3a01a885190b56751',
  'native-pos.json': 'f79f4f9ccfad6d220c02d6505a0a9a84a6e4996c58691ea79891475e42129463'
 }}

def load(n):
 b=(cache/n).read_bytes();assert hashlib.sha256(b).hexdigest()==manifest['receipts_and_scanners_sha256'][n]
 return json.loads(b)
lem,pos,native=map(load,('native-lemma.json','native-pos.json','native-heads-with-roles.json'))
assert (lem['rows'],lem['sha256'])==(1818746,'62d06b766e3c7e890fd9d497fdc7b91608846bc86404f5c3eca8da4283d40fe2')
assert (pos['rows'],pos['sha256'],pos['bytes'],pos['crc32'])==(2732349,'af283aec1c8c7e2953e4db389d014dfd438211ed7216bd8cfb58ad6b547fae37',4582863509,'0x4a166c25')
SID='de/dlexdb.lemma.cleaned_ipm6.json'
N=122322977
words={'Reflektor':('4297','noun',{'nn'},64,'https://www.duden.de/rechtschreibung/Reflektor'),
       'korrektiv':('9967','adj',{'adja','adjd'},11,'https://www.duden.de/rechtschreibung/korrektiv')}
locks={i:json.loads(x)['lock'] for i,x in db.execute("select id,payload from ipm_source where language='de'")}
assert locks[SID]['sha256']=='250342bb0f61447f955253ae2d7941c6507c0bbd81d449ff3f08e49ffc701cd4'
weight=dict(subtitles=.3,normative=.3,web=.3,mixed=.1)
def F(source):
 bag=defaultdict(list)
 for k,a in source.items():bag[locks[k]['category']].append(a)
 total=math.fsum(weight[k] for k in bag)
 score=lambda x:min(100,100*math.log1p(x)/math.log(301))
 categories={k:dict(weight=weight[k]/total,mean_IPM=[math.fsum(x[j] for x in v)/len(v) for j in (0,1)]) for k,v in bag.items()}
 for x in categories.values():x['F']=[score(a) for a in x['mean_IPM']]
 return [math.fsum(x['weight']*x['F'][j] for x in categories.values()) for j in (0,1)],categories
out=[];blocked={}
for w,(n,part,tags,expected,url) in words.items():
 lex,scope,sense=(f'et11:{x}:{n}' for x in ('lexeme','membership','sense'))
 raws=pos['records'].get(w,[]);cnt=Counter()
 for i,typ,tag,k,orig,sha in raws:
  assert abs(float(orig)-k*1e6/N)<1e-6
  cnt[tag]+=k
 if sum(cnt.values())!=lem['records'][w]['count'] or not sum(cnt[t] for t in tags):
  blocked[w]=dict(actual_tags=cnt,why='typed exact-case source does not reproduce original lemma total or no requested POS tokens');continue
 cases=[dict(source=d['sha256'],**a) for d in native for a in d['heads'] if a['word'].casefold()==w.casefold()]
 forms=[a for a in cases if a['word']==w and a['pos']==part and any(not z['form_of'] and not z['alt_of'] for z in a['senses'])]
 assert len(forms)>=1 and len({a['source'] for a in forms})==len(forms)
 local,=([a for a in forms if a['source']==native[1]['sha256']],)
 head,=local
 accepted=[a for a in raws if a[2] in tags and (a[1][0].isupper() if part=='noun' else a[1].islower())]
 accepted_count=sum(a[3] for a in accepted)
 assert accepted_count==expected and len(accepted)<len(raws)
 if w=='korrektiv':
  ctr=pos['records']['Korrektiv']
  assert {x[2] for x in ctr}=={'nn'} and sum(x[3] for x in ctr)==lem['records']['Korrektiv']['count']==82
 lower=float((Decimal(accepted_count)*1_000_000/Decimal(N)).quantize(Decimal('.000001'),rounding=ROUND_FLOOR))
 rows=db.execute("select m.payload,b.model_id,b.F_lower,b.F_upper,b.typed_frequency from membership m join binding b on m.id=b.membership_id where m.id=? and m.lexeme_id=? and m.sense_id=?",(scope,lex,sense)).fetchall()
 (mp,model,lo,hi,typed),=rows
 j=json.loads(mp);assert j['word']==w and j['gloss'] in {g for a in head['senses'] for g in (a['glosses'] or [])}
 assert lo==0 and typed==0
 points={k:[a,b] for k,a,b in db.execute('select source_id,ipm_lower,ipm_upper from ipm_lexeme_source where lexeme_id=?',(lex,))}
 assert points[SID][0]==0 and 0<lower<=points[SID][1]
 before,_=F(points);assert before==[lo,hi] or math.isclose(before[1],hi,abs_tol=1e-12)
 prior=dict(points);points[SID]=[lower,points[SID][1]]
 after,categories=F(points);assert 0<after[0]<=after[1]==hi
 out.append(dict(word=w,lexeme=lex,scope=scope,sense=sense,model=model,live_membership_sha256=hashlib.sha256(mp.encode()).hexdigest(),
   raw_lemma=lem['records'][w],typed_counts=dict(cnt),typed_rows=raws,corpus_source=SID,lexical_lower_IPM=lower,lexical_point_IPM=None,accepted_floor_token_rows=accepted,accepted_floor_token_count=accepted_count,
   source_scope='case-sensitive exact lemma key + reconciled published POS bins; whole documented lexical identity, not sense or every casefold spelling',
   lexical_edition_cases=cases,independent_lexical_article=url,excluded_case_tokens=[a for a in raws if a not in accepted],other_source_intervals_unchanged=True,source_before=prior,source_after=points,old_F=[lo,hi],new_F=after,categories=categories))
print(json.dumps(dict(records=out,blocked=blocked,source_lemma_sha256=lem['sha256'],source_tagged_sha256=pos['sha256'],denominator=N,
  production_changed=False,global_certified=False,sqlite_changed=False,freq_changes_applied=False),ensure_ascii=False,indent=2,sort_keys=True))
