"""Private maps for national verification; publish only aggregates and evidence hashes per exact scope."""
from r22_bound_dictionary import load_lexical,PINS
import ast,collections,functools,hashlib,itertools,json,pathlib,re,sqlite3,sys,time,unicodedata
a=ast.parse(pathlib.Path(__file__).with_name('r29_sense_routes.py').read_text());exec(compile(ast.Module([n for n in a.body if isinstance(n,ast.FunctionDef) and n.name in ('norm','calc')],[]),'distance','exec'))
norm=functools.lru_cache(maxsize=200000)(norm)
@functools.lru_cache(maxsize=200000)
def ok(x,y):
 a,b=norm(x),norm(y);z=max(len(a),len(b));m=min(2,z//4)
 if a==b:return True
 if min(len(a),len(b))<4 or abs(len(a)-len(b))>m or sum((collections.Counter(a)-collections.Counter(b)).values())>m:return False
 return bool(calc(a,b)[2])
c=sqlite3.connect(sys.argv[1]);targets={x[0] for x in c.execute('select target from r59_remaining_national_word_lookups')};targets.update(x[0] for x in c.execute("select distinct target_synset from current_candidate_source_disposition where latest_disposition='individual_source_sense_review_outstanding'"))
words,p,w=load_lexical();groups={t:{l:set() for l in w} for t in targets}
for l,mp in w.items():
 for (form,pos),ss in mp.items():
  for t in ss & targets:groups[t][l].add(form)
rows=[];private={}
for t,langs in sorted(groups.items()):
 forms=sorted({w for ws in langs.values() for w in ws if w.isalpha()},key=lambda x:(x.casefold(),x));best=[];b=0
 for x in forms:
  v=sum(any(ok(x,y) for y in ws if y.isalpha()) for ws in langs.values())
  if v>b:best=[];b=v
  if v==b:best.append(x)
 li={k:sorted(v) for k,v in sorted(langs.items())}
 private[t]=dict(lemmas=li,best=best,agreement=b)
 rows.append((t,sum(map(bool,li.values())),b,hashlib.sha256(json.dumps(li,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()))
pathlib.Path('r60-private-national-words.local.json').write_text(json.dumps(private,ensure_ascii=False,sort_keys=True))
pathlib.Path('r60-national-lookup-receipts.json').write_text(json.dumps(rows,sort_keys=True,separators=(',',':'))+'\n');print('exact scopes',len(rows),'nearest observed complete word supports',collections.Counter(x[2] for x in rows))
