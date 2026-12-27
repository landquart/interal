#!/usr/bin/env python3
"""Independent modern-entry explicit etymology/gloss retrieval, not EtymDB named-etymon traversal.
Generation begins at each contemporary national dictionary entry; only linked forms with a nearby origin-language cue and explicit quoted meaning are candidates. Ambiguous gloss mapping is kept separate.
"""
import collections,sqlite3,gzip,json,sys,re,pathlib,glob,time,unicodedata,hashlib,random
from probe import parse_wn
from morphological import read_words,norm,pos
L6={'en','de','fr','es','it','ru'}
LANG_NAMES={'de':{'Latein':'la','Altgriechisch':'grc','Englisch':'en','Deutsch':'de','Französisch':'fr','Spanisch':'es','Italienisch':'it','Russisch':'ru'},'ru':{'Латинский':'la','Древнегреческий':'grc','Английский':'en','Немецкий':'de','Французский':'fr','Испанский':'es','Итальянский':'it','Русский':'ru'}}
LOCAL_POS={'noun':'n','verb':'v','adj':'a','adv':'r'}
CUE={'de':re.compile(r'\b(?:aus|von|vom|zu|zum|zur|dem|der|lateinisch(?:en)?|griechisch(?:en)?|altgriechisch(?:en)?|entlehnt(?:en)?|abgeleitet(?:en)?)\b',re.I),'ru':re.compile(r'\b(?:от|из|к|лат\.|греч\.|др\.-греч\.|происходит|восходит|заимствован\w*|образован\w*|производн\w*)',re.I)}
UNCERTAIN=re.compile(r'\b(?:vielleicht|vermutlich|wahrscheinlich|möglicherweise|angeblich|возможно|вероятно|предположительно|неясно)\b',re.I)
QUOTES=[('„','“'),('«','»'),('"','"')]

def target_terms(q,l,W):
 parts=re.split(r'[,;]|\b(?:oder|или)\b',q.lower());out=[]
 for w in parts:
  w=norm(w);w=re.sub(r'^(?:ein(?:e[rsnm]?)?|der|die|das|den|dem|des|zu|sich)\s+','',w) if l=='de' else w
  w=w.strip(' .!?();:–—');
  if re.fullmatch(r'[^\W\d_]+(?:[- ][^\W\d_]+){0,3}',w,re.UNICODE):
   s=W[l].get((w,'n'),set())|W[l].get((w,'v'),set())
   if s:out.append((w,s))
 if not out:return [],None
 ss=set.intersection(*(s for _,s in out)) if len(out)>1 else out[0][1]
 if not ss:ss=set.union(*(s for _,s in out))
 return sorted(ss),'unique' if len(ss)==1 else 'ambiguous'

def generate(D,files):
 now=time.monotonic();S,M,exc=parse_wn(D/'wordnet.zip');W=read_words(D,S,M);P=collections.defaultdict(set)
 for s,(ws,_,ps) in S.items():
  for rel,t,pair in ps:
   if rel not in ('+','\\') or t not in S or pair=='0000':continue
   i,j=int(pair[:2],16)-1,int(pair[2:],16)-1
   if 0<=i<len(ws) and 0<=j<len(S[t][0]):P[s,t].add(ws[i]);P[t,s].add(S[t][0][j])
 out=collections.defaultdict(set);stats={}
 for ed,fn in files.items():
  count=collections.Counter();names=LANG_NAMES[ed]
  with gzip.open(fn,'rb') as f:
   for i,raw in enumerate(f,1):
    count['rows']+=1
    if b'"etymology_links"' not in raw or b'"etymology_texts"' not in raw:continue
    x=json.loads(raw);l=x.get('lang_code');p=LOCAL_POS.get(x.get('pos',''));w=norm(x.get('word',''))
    if l not in L6 or not p or not w or ' ' in w:continue
    count['modern_entries_with_etymology']+=1;ss=W[l].get((w,p),())
    for link in x.get('etymology_links',[]):
     if len(link)!=2 or not isinstance(link[0],str) or not isinstance(link[1],str):continue
     form,href=link;form=form.strip()
     if len(form)<2 or not form[0].isalpha() or not form[-1].isalpha() or ' ' in form or '#' not in href:continue
     lang=None
     for name,lc in names.items():
      if re.search(r'(?:\(|#)'+re.escape(name)+r'(?:\)|$)',href,re.I):lang=lc;break
     if not lang:continue
     for j,txt in enumerate(x.get('etymology_texts',[])):
      if not isinstance(txt,str):continue
      for m in re.finditer(r'(?<!\w)'+re.escape(form)+r'(?!\w)',txt,re.I):
       if not CUE[ed].search(txt[max(0,m.start()-80):m.start()]):continue
       if UNCERTAIN.search(txt[max(0,m.start()-100):m.start()]):continue
       tail=txt[m.end():m.end()+260]
       for a,b in QUOTES:
        regex=r'^\s*(?:\([^)]{0,70}\)\s*)?(?:\^\(→\s*[a-zA-Z-]+\)\s*)?(?:\(?(?:deutsch|dt\.|букв\.|буквально|означает)[: ]*\s*)?(?:[=:–—]\s*)?'+re.escape(a)+r'([^'+re.escape(b)+r']{1,100})'+re.escape(b)
        q=re.match(regex,tail,re.I)
        if not q:continue
        ts,kind=target_terms(q.group(1),ed,W)
        if not ts:continue
        count['explicit_quote']+=1
        for t in ts:
         match=[s for s in ss if P.get((s,t)) and (l!='en' or w in P[s,t])]
         rr='quoted_gloss_confirmed_pointer' if match else 'quoted_gloss_unique' if kind=='unique' else 'quoted_gloss_ambiguous'
         out[rr].add((t,l,w,ed,i,j,lang,form,match[0] if match else None))
        break
  stats[ed]=dict(count);print(ed,dict(count),round(time.monotonic()-now,3),flush=True)
 return {k:sorted(v) for k,v in sorted(out.items())},stats,round(time.monotonic()-now,3)
def evaluate(D,O,R):
 c=sqlite3.connect('file:'+str(D/'recovered-r78-final.sqlite')+'?mode=ro',uri=True);G={f:set(json.loads(g)) for f,g in c.execute('select family,gold_targets from candidate_selector_reference_holdout')};old={f for f,v in G.items() if v};roots=dict(c.execute('select native_family,root from reference140_family'));W=collections.defaultdict(set)
 for f,l,w in c.execute("select native_family,lang,word from reference140_member where source_role in ('representative','member')"):W[l,norm(w)].add(f)
 for f,root,m,t,refs,ds in json.load(open(D/'r79-frozen-holdout-extension.json')):G[f].add(t)
 prev=set(json.load(open(D/'r79-extended-benchmark.json'))['witnesses']);prev.update(json.load(open(O/'benchmark.json'))['stats']['lexical_derivation']['witnesses']);prev.update(json.load(open(O/'national-benchmark.json'))['stats']['pointer_and_national_morph']['witnesses'])
 allm={};stats={}
 for kind,rows in R.items():
  m={}
  for row in rows:
   t,l,w=row[:3]
   for f in W[l,w]:
    if t in G.get(f,set()):m.setdefault(f,row)
  stats[kind]={'match':len(m),'novel':len(set(m)-prev),'novel_old':len(old&set(m)-prev),'new_witnesses':{roots[f]:m[f] for f in sorted(set(m)-prev)},'witnesses':m};allm.update(m)
 return {'prior':len(prev),'prior_old':len(old&prev),'union':len(prev|allm.keys()),'union_old':len(old&(prev|allm.keys())),'delta':len(set(allm)-prev),'stats':stats}
def main():
 import argparse;p=argparse.ArgumentParser();p.add_argument('--sources',required=True);p.add_argument('--out',required=True);p.add_argument('--de-wiktextract',required=True);p.add_argument('--ru-wiktextract',required=True);a=p.parse_args();D=pathlib.Path(a.sources);O=pathlib.Path(a.out);R,stats,secs=generate(D,{'de':a.de_wiktextract,'ru':a.ru_wiktextract});r=evaluate(D,O,R);r['generation_counts']={k:len(v) for k,v in R.items()};r['source_counts']=stats;r['seconds']=secs;packed=gzip.compress(json.dumps(R,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode(),mtime=0);(O/'quotes-pool.local.json.gz').write_bytes(packed);r['pool_sha256']=hashlib.sha256(packed).hexdigest();(O/'quotes-benchmark.json').write_text(json.dumps(r,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n');print({k:v for k,v in r.items() if k!='stats'});print({k:{a:b for a,b in v.items() if a!='witnesses'} for k,v in r['stats'].items()})
if __name__=='__main__':main()
