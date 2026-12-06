#!/usr/bin/env python3
"""Find explicit source-cited historical paths for already admitted archive scopes.
Produces review leads only; no automatic admission based on translations.
"""
import argparse,collections,json,re,sys,zipfile,unicodedata
from pathlib import Path
from propagate_confirmed_suffix_models import check,dbread,gzrows
p=argparse.ArgumentParser(description=__doc__)
for n in ('work','latin','index','queue','archive','cache','out'):p.add_argument('--'+n,type=Path,required=True)
a=p.parse_args()
for p,h in [(a.index,'aa3e56048259a679c525a14248d2a84f4aa907562e1f3b998147f8baf885adeb'),(a.queue,'6627f07ba333a6851881144c7f3e696f959421de637c836f00f1d034cef09f1f'),(a.archive,'8bac5bd17fe1ad3e8d7fd7fc6c0b63c99605c871ca771651a1280d2b2f00e5b1'),(a.cache,'903025ad6c4126663c007487b19ebbb0ee242d9d063d3c33c1a634f9f9982a5b')]:check(p,h)
sys.path.insert(0,str(a.work));from reopen_classical_model_chains import read_classical,latin,traverse
heads=read_classical(a.latin);c=dbread(a.index);arts=collections.defaultdict(list)
for x in gzrows(a.cache):arts[x['language'],x['word']].append(x)
seeds=collections.defaultdict(set)
for i,f,l,mid,p in c.execute('select m.id,m.family,m.language,b.model_id,m.payload from membership m join binding b on m.id=b.membership_id where b.model_id like "%:latin-pivot:%"'):
 key=mid.split(':latin-pivot:')[1];h=heads.get(latin(key),[])
 if len(h)!=1:continue
 h=h[0];r=json.loads(p)
 # Require exact source entry+hash, including recursively stored provenance.
 def walk(x):
  if isinstance(x,dict):
   yield x
   for v in x.values():yield from walk(v)
  elif isinstance(x,list):
   for v in x:yield from walk(v)
 if any(v.get('node',v.get('entry'))==h['entry'] and (v.get('hash') or v.get('sha256') or v.get('entry_sha256') or v.get('byte_sha256'))==h['byte_sha256'] for v in walk(r)):
  seeds[f,latin(key)].add((i,mid,r['documented_first_component']))
LAT={'la','la-lat','la-med','la-eme','la-vul','la-new','la-cla'};T={'bor','bor+','der','der+','inh','inh+','lbor','lbor+','uder','ubor','slbor'}
PAT={'es':r'^(?:Cultismo\. )?Del latín(?: (?:tardío|medieval|vulgar|clásico))? ([\w]+)', 'fr':r'^Du (?:bas )?latin(?: (?:tardif|médiéval|vulgaire|classique))? ([\w]+)', 'it':r'^dal latino(?: (?:tardo|medievale|volgare|classico))? ([\w]+)'}
HOLD=re.compile(r'\b(possibly|probably|perhaps|forse|potrebbe|posiblemente|quizás|peut-être|probablement|возможно|предположительно|vermutlich|möglicherweise|or from|ou de|o del|oppure)\b',re.I)
def donor(a):
 l=a['language'];t=' '.join(a['text']);ds=[]
 if HOLD.search(t):return [],True
 for z in a['templates']:
  aa=z['args'];lang=aa.get('2');v=aa.get('3','')
  if z['name'] in T and aa.get('1')==l:
   if lang not in LAT and lang!=l:return [],True
   if lang in LAT and v.isalpha():ds.append(latin(v))
  if z['name'] in {'ety','etymon'} and aa.get('1')==l and lang in (':bor',':inh',':lbor',':ubor',':der'):
   m=re.match(r'^(la(?:-[a-z]+)?):([^<>:]+)',v)
   if m and m[2].isalpha():ds.append(latin(m[2]))
   elif ':' in v and not v.startswith(l+':'):return [],True
 if l in PAT:
  m=re.match(PAT[l],t,re.I)
  if m and any(x[0]==m[1] for x in a['links']):ds.append(latin(m[1]))
 return list(dict.fromkeys(ds)),False
with zipfile.ZipFile(a.archive) as z:raw={r['membership_id']:r for r in map(json.loads,z.open('projections/development/source_rows.jsonl'))}
leads=[];counts=collections.Counter()
for r in gzrows(a.queue):
 i=r['id'];rr=raw.get(i,{}).get('raw',{});f,l,w=(r[k] for k in ('family','language','word'))
 if r['authority']!='previous_admitted_archive_scope' or r['protected'] or not rr or rr['family']!=f.split(':')[-1] or (rr['word'],rr['language'])!=(w,l):continue
 # Original explicit formal/semantic chain and same POS exact source edition/line.
 if not rr.get('formal_chain') or not rr.get('semantic_chain'):continue
 refs={(x,int(n)) for x,n in re.findall(r'@([0-9a-f]{64}):(\d+)',rr.get('same_pos_refs',''))}
 docs=[d for d in arts[l,w] if d['pos']==rr['pos'] and d['text'] and (d['source_sha256'],d['line']) in refs]
 if not docs:continue
 # All cited readable derivational donor chains must converge; no unresolved ambiguity.
 opts=[];bad=False
 for d in docs:
  ds,err=donor(d)
  if err:bad=True;break
  if not ds:continue
  path,stop=traverse(heads,ds[0]);keys={latin(x['word']) for x in path}|{x for y in path for x in y['stated_parent_keys']}
  if not path or any(x not in keys for x in ds[1:]):bad=True;break
  seeds_found=[(k,s) for k in sorted(keys) for s in sorted(seeds[f,k])];mids={s[1][1].split(':latin-pivot:')[1] for s in seeds_found}
  if len(mids)!=1:continue
  # Only keep if original recorded ancestry independently contains same donor/key.
  chain_tokens={latin(x) for x in re.findall(r'[A-Za-zÀ-ž]+',rr['formal_chain'])}
  if not any(k in chain_tokens for k in ds+list(mids)):continue
  mid=f'stage643:model:{f.split(chr(58))[-1]}:{l}:latin-pivot:{next(iter(mids))}'
  opts.append(dict(model=mid,seeds=seeds_found,donors=ds,path=path,article=d))
 if bad or not opts or len({o['model'] for o in opts})!=1:continue
 # Do not silently use two different etymological branches of one cited edition.
 ed=collections.defaultdict(set)
 for d in docs:ed[d['edition']].add(tuple(d['text']))
 if any(len(x)>1 for x in ed.values()):continue
 leads.append(dict(scope=r,archived_source_row=raw[i],routes=opts));counts[l]+=1
print(dict(counts),len(leads));a.out.write_text(json.dumps(leads,ensure_ascii=False,indent=2))
for x in leads:
 r=x['scope'];raw=x['archived_source_row']['raw'];print(r['id'].split(':')[-1],r['language'],r['word'],r['family'].split(':')[-1],x['routes'][0]['model'].split(':')[-1],raw['sense'][:65],raw['formal_chain'][:130])
