import argparse,json,gzip,sqlite3,collections,re,sys,zipfile
from propagate_confirmed_suffix_models import check,dbread
from pathlib import Path
parser=argparse.ArgumentParser(description='Exact cross-language historical anchor search')
for name in ('work','latin','index','queue','archive','cache','out'):parser.add_argument('--'+name,type=Path,required=True)
a=parser.parse_args()
for p,h in [(a.index,'2a7f0d568a234b7088e7cbb91416d7bdbc6dd5f70a11c3669bcb7288633cc1e6'),(a.queue,'5d1c12a049493ab5caa3f4f9ef720624b06400f34c196220ba43a2acaee31bff'),(a.archive,'8bac5bd17fe1ad3e8d7fd7fc6c0b63c99605c871ca771651a1280d2b2f00e5b1'),(a.cache,'903025ad6c4126663c007487b19ebbb0ee242d9d063d3c33c1a634f9f9982a5b')]:check(p,h)
sys.path.insert(0,str(a.work));from reopen_classical_model_chains import read_classical,latin,traverse,LS_PIN;from bind_direct_archive_formations import normal
heads=read_classical(a.latin);print('Latin heads',len(heads), 'simple edges',sum(bool(x[0]['stated_parent_keys']) for x in heads.values() if len(x)==1),flush=True)
q={r['id']:r for r in map(json.loads,gzip.open(a.queue,'rt'))};c=dbread(a.index);z=zipfile.ZipFile(a.archive);raw={r['membership_id']:r['raw'] for r in map(json.loads,z.open('projections/development/source_rows.jsonl'))};arts=collections.defaultdict(list)
for a in map(json.loads,gzip.open(a.cache,'rt')):arts[a['language'],a['word']].append(a)
seeds=collections.defaultdict(list)
def walk(x):
 if isinstance(x,dict):
  yield x
  for v in x.values():yield from walk(v)
 elif isinstance(x,list):
  for v in x:yield from walk(v)
for i,f,l,mid,p in c.execute('select m.id,m.family,m.language,b.model_id,m.payload from membership m join binding b on m.id=b.membership_id where b.model_id like "%:latin-pivot:%"'):
 r=json.loads(p);key=mid.split(':latin-pivot:')[1]; h=heads.get(latin(key),[])
 if len(h)!=1:continue
 h=h[0]
 for v in walk(r):
  if v.get('node',v.get('entry'))==h['entry'] and (v.get('hash') or v.get('sha256') or v.get('entry_sha256') or v.get('byte_sha256'))==h['byte_sha256']:
   seeds[f,latin(key)].append((i,mid,r['documented_first_component']));break
print('seeds',len(seeds),'source scopes',sum(map(len,seeds.values())),flush=True)
LAT={'la','la-lat','la-med','la-eme','la-vul','la-new','la-cla'};T={'bor','bor+','der','der+','inh','inh+','lbor','lbor+','uder','ubor','slbor'}
P={'es':r'^Del latín(?: (?:tardío|medieval|vulgar|clásico))? ([\w]+)', 'fr':r'^Du latin(?: (?:tardif|médiéval|vulgaire|classique))? ([\w]+)', 'it':r'^dal latino(?: (?:tardo|medievale|volgare|classico))? ([\w]+)'}
HOLD=re.compile(r'\b(possibly|probably|perhaps|forse|potrebbe|posiblemente|quizás|peut-être|probablement|возможно|предположительно|vermutlich|möglicherweise|or from|ou de|o del|oppure|equivalent to|surface analysis)\b',re.I)
def donor(a):
 l=a['language'];t=' '.join(a['text']);ds=[]
 if HOLD.search(t):return [],True
 for z in a['templates']:
  aa=z['args'];lang=aa.get('2');v=aa.get('3','')
  if z['name'] in T and aa.get('1')==l:
   if lang not in LAT and lang!=l:return [],True
   if lang in LAT and v.isalpha():ds.append(latin(v))
  if z['name'] in {'ety','etymon'} and aa.get('1')==l:
   if lang in (':bor',':inh',':lbor',':ubor',':der'):
    m=re.match(r'^(la(?:-[a-z]+)?):([^<>:]+)',v)
    if m and m[2].isalpha():ds.append(latin(m[2]))
    elif ':' in v and not v.startswith(l+':'):return [],True
   elif lang==':af' and not ds:return [],True
 if l in P:
  m=re.match(P[l],t,re.I)
  if m and any(x[0]==m[1] for x in a['links']):ds.append(latin(m[1]))
 return list(dict.fromkeys(ds)),False
count=collections.Counter();out=[]
for i,r in q.items():
 if r['authority']=='owner_model_pending' or r.get('protected') or i not in raw:continue
 rr=raw[i];f,l,w=(r[k] for k in ('family','language','word'))
 if rr['family']!=f.split(':')[-1] or (rr['word'],rr['language'])!=(w,l):continue
 g=normal(rr['sense']); v=[(a,s) for a in arts[l,w] if a['pos']==rr['pos'] for s in a['slots'] if not s['form_of'] and g and g in {normal(x) for x in s['glosses']} and a['text']];
 if len(v)!=1:continue
 routes=[];held=False
 for a,s in v:
  ds,err=donor(a)
  if err:held=True;break
  if not ds:continue
  # first typed head only; unlinked later donor is a competing route
  path,stop=traverse(heads,ds[0]);keys={latin(x['word']) for x in path};keys|={x for y in path for x in y['stated_parent_keys']};
  if not path or any(x not in keys for x in ds[1:]):held=True;break
  opts=[(k,seed) for k in sorted(keys) for seed in seeds.get((f,k),[])];mids={x[1][1].split(':latin-pivot:')[1] for x in opts}
  if len(mids)!=1:continue
  routes.append((f'stage643:model:{f.split(chr(58))[-1]}:{l}:latin-pivot:{next(iter(mids))}',opts,ds,path,a,s))
 if held or not routes or len({x[0] for x in routes})!=1:continue
 print(i,l,w,routes[0][0],routes[0][2], [x['word'] for x in routes[0][3]],flush=True);count[l]+=1;out.append((r,routes))
print(count,flush=True)
output_path=parser.parse_args().out
output_path.write_text(json.dumps(out,ensure_ascii=False,indent=2))
