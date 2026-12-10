#!/usr/bin/env python3
"""Replay omitted English subtitle surfaces against pinned published proofs.
Also stress-test explicit compounds as split-token alternatives; no database edits.
"""
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from collections import Counter
import gzip, hashlib, json, math, re, sys, unicodedata, zipfile

BASE=Path(sys.argv[1]) if len(sys.argv)>1 else Path('/tmp/d191')
sys.path.insert(0,str(BASE/'d190-ven-native-envelope'))
from read_public_7z import member_bytes
PIN={
'd196-en-native-bulk/proof.json':'79591a555a3f91a18f1703998e8a0bd0b3d7f810aaacb6ff32f40be913368378',
'd197-en-exact-subsets/proof.json':'d3e41a35e314371e40f18dcb97f8c50f710c0edef9b3be134877f7d31a8e9a28',
'd198-en-token-inequalities/proof.json':'f469007f63403e8dc1ba9eeb1856158fc4192085b078835699227ca65443048a',
'd196-en-native-bulk/specs.json':'ca1293c677e73f3b70fb5f62105e1a882ab8c6d0e7d28d8344ce7963affeb2f9',
'd198-en-token-inequalities/targets.json':'d4b7af7aa2646e6021f0edf4f4fd32fd69326958afa2b98f0a35bffb147595af',
'en2016.raw':'188448ca157531e54dab4858473eebdd47651eced6da9732444ea3d008e09800',
'en2018.raw':'7fea67ab954e2c01df6c608c9826e594cf36f8823b3243554f88245fb75dc506',
'uk.7z':'d12817a97bda218a49fa20bb19e3129cd29539c0c6dc6c4bfb2ee2408f4ed3c4',
'lookup.whl':'466f21f087e4144bc93800679437ec5a17be7d0888734b1ba880b3ecb0978bc6',
}
D={2016:534751689,2018:690871569,0:1774340186}
LINES={2016:955213,2018:1656996,0:10938989}
MASS={2016:534751778,2018:734777659,0:2128165157}
BODY='fa45cebf40b75b060d33e64f88cbbc397ae494bb72b621b9b3fe3b3895ce90eb'
WEB='en/sorted.uk.lemma.unigrams.cleaned_recommended_min100_ipm6.json'
LOOK='8b5c845960584fdf72291e4f70f0a5e4401568492f4e090c013eec00d67bda05'
PUBLISHED_IDS=[196,197,198]
SPLIT={
 'e-currency':('e','currency'),
 'self-congratulate':('self','congratulate'),'self-congratulation':('self','congratulation'),
 'cross-promote':('cross','promote'),'self-promote':('self','promote'),
 'cross-validate':('cross','validate'),'cross-validation':('cross','validation'),
 'crossvalidate':('cross','validate'),
 'self-activity':('self','activity'),'anti-civil':('anti','civil'),'self-survival':('self','survival'),
}
EXTRA={
 'self':r'^self(?:s|es)?$','cross':r'^cros(?:s|ses|sed|sing)$','congratulate':r'congratul(?:at|a[st])',
 'congratulation':r'congratul(?:at|a[st])','promote':r'promot','validate':r'validat','validation':r'validat',
 'anti':r'^anti$','civil':r'^civil(?:s)?$','activity':r'^activit(?:y|ies)$','survival':r'^survivals?$',
 'e':r'^e$','currency':r'currenc',
}
def need(x,msg):
 if not x: raise ValueError(msg)
def H(path):
 with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def load(k):return json.loads((BASE/k).read_text())
def norm(w):
 a=w.casefold()
 return a if a.isascii() and a.isalpha() else ''.join(c for c in unicodedata.normalize('NFKD',a) if c.isascii() and c.isalpha())
def head(w):return w.replace(chr(92)+'t',chr(9)).split(chr(9),1)[0].casefold()
def matcher(patterns):
 full=re.compile('|'.join(f'(?:{v})' for v in sorted(set(patterns.values()))))
 regs={k:re.compile(v) for k,v in sorted(patterns.items())}
 def match(xs):
  hits=set()
  for a in xs:
   if full.search(a): hits.update(k for k,r in regs.items() if r.search(a))
  return hits
 return match
def views(w):
 a=w.casefold()
 if a.isascii() and a.isalpha():return {a}
 d=unicodedata.normalize('NFKD',a)
 return set(re.findall('[a-z]+',d))|{norm(w)}
def patterns(v):
 out={}
 for values in v.values():
  for k,p in values.items():
   if isinstance(p,list):
    for x,z in zip(k.split()+[k],p,strict=True):out[x]=z
   else:out[k]=p
 return out
def scan(y,batches):
 # Full published raw file pins are checked by caller. For excluded words we
 # retain exact line, token and count. We record compound components even
 # when the historical alphabetic parser rejected their original raw token.
 omitted={b:{k:[] for k in p} for b,p in batches.items()}
 match={k:matcher(p) for k,p in batches.items()}
 e=matcher(EXTRA); compounds=Counter(); n=mass=accepted=0
 if y:
  with zipfile.ZipFile(BASE/'lookup.whl') as f:l=f.read('spacy_lookups_data/data/en_lemma_lookup.json.gz')
  need(hashlib.sha256(l).hexdigest()==LOOK,'exact historical English lookup')
  dic=json.loads(gzip.decompress(l))
  with (BASE/f'en{y}.raw').open(encoding='utf8',errors='ignore') as f:
   for n,line in enumerate(f,1):
    w,c=line.strip().rsplit(maxsplit=1);w=w.lower().strip();c=int(c);mass+=c
    vs=views(w)
    if w.isalpha() and len(w)<=45:
     accepted+=c
     a=dic.get(w) or w; a=(a[0] if a else w) if isinstance(a,(list,tuple)) else a
     a=str(a).lower().strip()
     if a.isalpha() and len(a)<=45:vs.add(norm(a))
    else:
     for b,choose in match.items():
      for k in choose(vs):omitted[b][k].append([n,w,c])
    for k in e(vs):compounds[k]+=c
  need(accepted==D[y],'historical admitted denominator must stay unchanged')
 else:
  h=hashlib.sha256();rest=b''
  for chunk in member_bytes(BASE/'uk.7z'):
   h.update(chunk);lines=(rest+chunk).split(b'\n');rest=lines.pop()
   for line in lines:
    a,w=line.rstrip(b'\r').split(b'\t',1);c=int(a);n+=1;mass+=c
    for k in e(views(w.decode('latin1'))):compounds[k]+=c
  need(not rest.strip() and h.hexdigest()==BODY,'exact original web body')
 need((n,mass)==(LINES[y],MASS[y]),'whole original source row and token census')
 return y,dict(omitted=omitted,split_component_counts=dict(sorted(compounds.items())),source_rows=n,raw_source_token_mass=mass,locked_denominator=D[y])
def upward(n,y):return math.ceil(n*10**12/D[y])/10**6
def score(x):return min(100.,100*math.log10(1+x)/math.log10(301))
def F(ipm):return (100+score(ipm[0])+score((ipm[2016]+ipm[2018])/2))/3
def s(y):return WEB if not y else f'en/hermit_{y}_en_full_lemmatized_ipm6_spacy_lookup_cleaned_v8.json'
def compile(db,inputs):
 result=[]
 for b,p in db.items():
  parts=p.get('component_caps',p.get('source_envelopes',db[196]['source_envelopes']))
  scoped={**parts,**p.get('effective_source_caps',{})}
  profiles=p.get('word_and_phrase_caps',scoped)
  def base(k,y):return scoped[k]['upper_IPM'][s(y)]+(upward(sum(v[2] for v in inputs[y]['omitted'][b][k]),y) if y else 0)
  for row in p['models']:
   old=[];surface=[];split=[];proof={}
   for edge in row['original_competitors']:
    ref=edge[1]
    if ref not in row['candidate_native_uppers']:
     old.append(edge[-1]);surface.append(edge[-1]);split.append(edge[-1]);continue
    k=head(ref);z=profiles[k]
    q={y:base(k,y)+(min(base(u,y) for u in z['component_caps']) if 'component_caps' in z else 0) for y in (0,2016,2018)}
    t=q.copy()
    if k in SPLIT:
     for y in t:
      t[y]+=min(upward(max(99 if y==0 else 0,inputs[y]['split_component_counts'].get(u,0)),y) for u in SPLIT[k])
    f,g=F(q),F(t)
    old.append(min(row['candidate_native_uppers'][ref],edge[-1]))
    surface.append(f)
    # For broader split-form stress test, historical spelling ceilings do
    # not necessarily cap a separately tokenized variant.
    split.append(g if k in SPLIT else min(g,edge[-1]))
    proof[ref]={'old_native_F':row['candidate_native_uppers'][ref],'omitted_raw_refresh_F':f,
      'split_stress_F':g,'surface_source_upper_IPM':q,'split_source_upper_IPM':t,'tested_split':SPLIT.get(k)}
   if b==198 and max(old)<row['effective_max']: # guard a nonedge documented rival, if present
    surface.append(row['effective_max']);split.append(row['effective_max'])
   need(max(old)<=row['effective_max']+1e-10,'pinned old rival roster')
   floor=row['F'][0]
   result.append(dict(published_revision=b,rank_table=row['rank_table'],model=row['model'],F_lower=floor,
     previous_max=row['effective_max'],raw_prefilter_max=max(surface),split_stress_max=max(split),
     raw_prefilter_strict=max(surface)<floor,split_stress_strict=max(split)<floor,opponents=proof))
 return result
def main():
 for file,d in PIN.items(): need(H(BASE/file)==d,'input SHA: '+file)
 db=dict(zip(PUBLISHED_IDS,(load('d196-en-native-bulk/proof.json'),load('d197-en-exact-subsets/proof.json'),load('d198-en-token-inequalities/proof.json')),strict=True))
 need(db[197]['parent_native_sha256']==PIN['d196-en-native-bulk/proof.json'],'D197 parent SHA')
 p16=patterns(load('d196-en-native-bulk/specs.json')); p18=patterns(load('d198-en-token-inequalities/targets.json'))
 p17={**p16,**{k:v['anchored'] for k,v in db[197]['targets'].items()}}
 with ProcessPoolExecutor(3) as ex:inputs=dict(f.result() for f in [ex.submit(scan,y,{196:p16,197:p17,198:p18}) for y in (0,2016,2018)])
 result=compile(db,inputs)
 summary={i:{'rank_rows':sum(z['published_revision']==i for z in result),
             'raw_prefilter_non_strict':sorted({z['model'] for z in result if z['published_revision']==i and not z['raw_prefilter_strict']}),
             'split_stress_non_strict':sorted({z['model'] for z in result if z['published_revision']==i and not z['split_stress_strict']})}
          for i in PUBLISHED_IDS}
 out={'sha256_inputs':PIN,'ukwac_raw_body_sha256':BODY,'lookup_payload_sha256':LOOK,'source_census_and_loci':inputs,
  'summary':summary,'rank_comparisons':result,'global_certified':False,
  'scope':'published exact spelling rivals plus audited rejected raw token views; wider separated compound aliases tested independently and never auto-admitted'}
 print(json.dumps(out,ensure_ascii=False,allow_nan=False,sort_keys=True,indent=2))
if __name__=='__main__':main()
