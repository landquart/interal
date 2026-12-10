"""One source sweep for thirteen German models; only rank existing exact recorded pools."""
from pathlib import Path
from collections import Counter,defaultdict
from hashlib import sha256
from zipfile import ZipFile
from decimal import ROUND_CEILING
import gzip,json,re,sqlite3,sys,unicodedata
here=Path(__file__).resolve().parent
sys.path[:0]=[str(here.parent),str(here.parent/'d190-ven-native-envelope')]
from apply_bounds import RANKS,documented,need,J,sha,recalc,quant,count_ipm
from read_public_7z import member_bytes
P='stage643:model:'
POOL='stage643_current_recorded_pool'
FLAG='new_or_changed_model_competitor_coverage_requires_recheck'
STRICT='strict_representative_within_documented_and_recorded_residual_pool'
GOOD='unique_in_documented_and_current_recorded_pool'
WEB='de/sorted.de.lemma.unigrams.cleaned_recommended_min100_ipm6.json'
SUB='de/hermit_2018_de_full_lemmatized_ipm6_spacy_lookup_cleaned_v8.json'
WEB_ORIG='1618a9b61e78e191000fa4fdca96416ff9df5dbd8086a28a34ce035eb018f60c'
WEB_BODY='0c18eca29f31c1999fbfb84995ae32c925bc26b064862c79242b779791780a3d'
SUB_ORIG='a5fc13f4efaaf70fd9226d11295fd3cd4c2264852ee1fad22c0abaf64acec8dc'
LOOKUP='0c0f5dac443205e90e0a38538b012b04333d88f8982cb82785caa8d1d0637884'
APP={WEB:'3f2ff24991667137c9b7b656d1572c435e236b15e900b9bd3aefbf36265bd289',
     SUB:'9a316d6dbba603f5765ff05f088a553aad4a15bd68a9fb70191290ff6e3278d2'}
WEB_DEN,SUB_DEN=1146309487,155349177
# Broad stable substrings include case/diacritic/punctuation variants and whole
# wordform inflections, as well as additional compounds and unrelated longer
# tokens. The uncertain noun Fundi/Fundus is deliberately not narrowed here.
SPECS={
'ag:de:latin-pivot:agens':{'hausagentur':r'hausagentu'},
'alter:de:latin-pivot:alternus':{'alternativhypothese':r'alternativhypothes'},
'civ:de:latin-pivot:civilis':{'zivilputsch':r'[cz]ivilput(?:s)?ch'},
'exist:de:latin-pivot:exsistentia':{'existenzquantor':r'existen[cz]quantor'},
'frag:de:latin-pivot:fractio':{'erdölfraktion':r'erd(?:o|oe)lfra[kc]tion'},
'labor:de:latin-pivot:laboratorium':{'laborkittel':r'laborkittel'},
'manu:de:latin-pivot:manipulus':{'marktmanipulation':r'mar[ck]tmanipulat'},
'mov:de:latin-pivot:motivus':{'elektrolokomotive':r'ele[ck]trolo[ck]omotiv','lokomotivführerin':r'lo[ck]omotivf(?:u|ue)hrer'},
'mov:de:latin-pivot:motor':{'mikromotor':r'mi[ck]romotor','motorfuchsschwanz':r'motorfuchsschw'},
'sign:de:latin-pivot:signalis':{'signallicht':r'signallich','signalprotein':r'signalprote'},
'spec:de:prefix:through:per':{'eigenperspektive':r'eigenperspe[ck]tiv','luftperspektive':r'luftperspe[ck]tiv'},
'st:de:latin-pivot:statio':{'geostationär':r'geostation','quasistationär':r'[qk]uasistation'},
'tex:de:prefix:together:con':{'kontextsensitiv':r'[kc]onte(?:x|ks)tsensitiv'},
}
FLAT={k:v for m in SPECS.values() for k,v in m.items()}
PAT=re.compile('|'.join(f'(?P<w{i}>{expr})' for i,expr in enumerate(FLAT.values())))
def normal(s):
 a=s.casefold()
 if a.isascii() and a.isalpha():return a
 return ''.join(ch for ch in unicodedata.normalize('NFKD',a) if ch.isascii() and ch.isalpha())
def keys(s):
 # Check all patterns in the rare case of a word containing two compounds.
 return [k for k,p in FLAT.items() if re.search(p,s)] if PAT.search(s) else []
def ro(p):
 return sqlite3.connect(p.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
def scan(web,sub,wheel,approved):
 need(sha(web)==WEB_ORIG and sha(sub)==SUB_ORIG,'raw source locks')
 for s,k in APP.items():need(sha(approved/s)==k,'approved source lock')
 with ZipFile(wheel) as f:raw=f.read('spacy_lookups_data/data/de_lemma_lookup.json.gz')
 need(sha256(raw).hexdigest()==LOOKUP,'the original lookup table was not reproduced')
 table=json.loads(gzip.decompress(raw))
 ww,ss,aa={k:[] for k in FLAT},{k:[] for k in FLAT},{k:{WEB:[],SUB:[]} for k in FLAT}
 dh=sha256(); rest=b''; n=mass=0
 for chunk in member_bytes(web):
  dh.update(chunk); lines=(rest+chunk).split(b'\n');rest=lines.pop()
  for line in lines:
   a,b=line.rstrip(b'\r').split(b'\t',1); n+=1; count=int(a); mass+=count
   w=b.decode('latin1')
   for k in keys(normal(w)):ww[k].append([n,w,count])
 need(not rest.strip() and (n,mass,dh.hexdigest())==(14793403,1627169557,WEB_BODY),'full web body')
 den=0; lexical=Counter()
 def valid(s):return bool(s) and len(s)<=45 and s.isalpha()
 with sub.open(encoding='utf-8',errors='ignore') as f:
  for i,line in enumerate(f,1):
   w,q=line.rstrip().rsplit(maxsplit=1);q=int(q);w=w.lower().strip()
   if not valid(w):continue
   v=table.get(w) or w
   if isinstance(v,(list,tuple)):v=v[0] if v else w
   v=str(v).lower().strip()
   if not valid(v):v=w
   den+=q; lexical[v]+=q
   for k in set(keys(normal(w)))|set(keys(normal(v))):ss[k].append([i,w,v,q])
 need((i,den,len(lexical))==(1157685,SUB_DEN,829144),'full subtitle preimage census')
 from decimal import ROUND_HALF_UP
 fresh=sha256();fresh.update(b'{')
 for j,(w,q) in enumerate(sorted(lexical.items(),key=lambda x:(-x[1],x[0])),1):
  fresh.update(((',' if j>1 else '')+J(str(j))+':'+J({w:quant(count_ipm(q,den),ROUND_HALF_UP)})).encode())
 fresh.update(b'}')
 need(fresh.hexdigest()=='55abda4905e1f1de43ca5e7abf02265684044c0a4e6045c0adc14f90a22bd6d2','byte-identical original subtitle output')
 for s in APP:
  for rank,row in json.loads((approved/s).read_text()).items():
   for w,ipm in row.items():
    for k in keys(normal(w)):aa[k][s].append([int(rank),w,ipm])
 env={}
 for k in FLAT:
  cap=derive_upper(ww[k],ss[k],aa[k])
  env[k]=dict(web=ww[k],subtitle=ss[k],cleaned=aa[k],upper=cap,stable_pattern=FLAT[k])
 return dict(web_sha256=WEB_ORIG,web_body_sha256=WEB_BODY,subtitle_sha256=SUB_ORIG,lookup_sha256=LOOKUP,
             subtitle_output_sha256=fresh.hexdigest(),approved=APP,total_raw_web_rows=n,total_raw_subtitle_rows=i,targets=env)
def derive_upper(web,sub,cleaned):
 W=sum(x[-1] for x in web);S=sum(x[-1] for x in sub)
 cv=Counter()
 for _,_,x,q in sub:cv[x]+=q
 w=quant(count_ipm(max(99,W),WEB_DEN),ROUND_CEILING)
 # Pad by at least one original token rather than claiming exact zero.
 s=max(quant(count_ipm(max(1,S),SUB_DEN),ROUND_CEILING),
       round(sum(quant(count_ipm(q,SUB_DEN),ROUND_CEILING) for q in cv.values()),6))
 return {WEB:max(w,round(sum(x[-1] for x in cleaned[WEB]),6)),
         SUB:max(s,round(sum(x[-1] for x in cleaned[SUB]),6))}
def get(c,q,args):
 rows=c.execute(q,args).fetchall();need(len(rows)==1,'missing or duplicate db row')
 return json.loads(rows[0][0])
def compile(c,source):
 need(source['web_sha256']==WEB_ORIG and source['web_body_sha256']==WEB_BODY and source['subtitle_sha256']==SUB_ORIG
      and source['lookup_sha256']==LOOKUP and source['approved']==APP and source['total_raw_web_rows']==14793403
      and source['total_raw_subtitle_rows']==1157685 and source['subtitle_output_sha256']=='55abda4905e1f1de43ca5e7abf02265684044c0a4e6045c0adc14f90a22bd6d2'
      and set(source['targets'])==set(FLAT),'source evidence roster')
 cfg={s:{'category':cat} for s,cat,dig in c.execute("SELECT id,category,sha256 FROM ipm_source WHERE language='de' AND available=1") if s not in APP or dig==APP[s]}
 need(len(cfg)==4 and cfg[WEB]['category']=='web' and cfg[SUB]['category']=='subtitles','source configuration')
 caps={}
 for k,q in source['targets'].items():
  need(q['stable_pattern']==FLAT[k] and set(q['upper'])==set(APP) and all(0<u for u in q['upper'].values()),'candidate upper')
  for vals in (q['web'],q['subtitle'],*q['cleaned'].values()):
   need(len(vals)==len({r[0] for r in vals}) and all(r[0]>0 and r[-1]>0 for r in vals),'duplicate or invalid source observation')
  need(all(k in keys(normal(w)) for _,w,_ in q['web'])
       and all(k in set(keys(normal(w)))|set(keys(normal(v))) for _,w,v,_ in q['subtitle'])
       and all(k in keys(normal(w)) for vals in q['cleaned'].values() for _,w,_ in vals),'source observation outside envelope')
  need(q['upper']==derive_upper(q['web'],q['subtitle'],q['cleaned']),'source upper not evidenced')
  f,cats=recalc(cfg,{s:[0,q['upper'].get(s)] for s in cfg})
  need(f[0]==0 and cats['normative']['mean_IPM']==[0,None],'normative upper must remain unknown')
  caps[k]=f[1]
 out=[]; waiting=[]
 for model,pats in SPECS.items():
  m=P+model
  md=get(c,'SELECT payload FROM model WHERE id=?',(m,))
  block=[]
  for t in RANKS:
   r=get(c,f'SELECT payload FROM {t} WHERE model=?',(m,))
   u=get(c,f'SELECT payload FROM {POOL} WHERE rank_table=? AND model=?',(t,m))
   if r.get(FLAG) or md.get('historical_superseded_model') or r['open_internal_competitors'] or r['open_prior_competitors']:
    block.append('inherited, internal, or prior unsettled coverage');continue
   if r[STRICT] is not None or u['strict_recorded_representative'] is not None:
    block.append('already strictly selected');continue
   live=u['recorded_competitors']
   need(len(live)==len({e[1] for e in live}) and all(e[0]=='external' and type(e[1]) is str for e in live)
        and sorted((e[1],e[2]) for e in live)==sorted(map(tuple,r['open_external_competitors'])),'unexpected rival type')
   d={a['lexeme']:a['F'] for a in r['documented_candidates']}
   F,poss,w=documented(d)
   need(w and F==r['frequency_bounds'] and F[0]==u['representative_F_lower']
        and w==r['documented_representative']==u['documented_representative'] and poss==u['possible_documented_representatives'],'recorded winner state changed')
   used={};effective=[]
   for e in live:
    k=e[1].split(chr(9),1)[0].casefold()
    if F[0]<=e[-1] and k in pats:
     used[e[1]]=caps[k]
    effective.append(min(e[-1],used.get(e[1],e[-1])))
   if not used or max(effective)>=F[0]:
    block.append('external upper still not strictly lower');continue
   out.append(dict(model=m,rank_table=t,winner=w,F=F,original_competitors=live,effective_max=max(effective),
                   candidate_native_uppers=used))
  if block:
   out=[x for x in out if x['model']!=m]
   waiting.append(dict(model=m,reasons=sorted(set(block))))
 return dict(models=out,waiting=waiting,native=source,global_certified=False,membership_or_lemma_updates=0)
if __name__=='__main__':
 db,web,sub,wheel,approved,out=map(Path,sys.argv[1:])
 with ro(db) as c:y=compile(c,scan(web,sub,wheel,approved))
 out.write_text(J(y)+'\n')
 print([(x['model'],x['F'][0],x['effective_max']) for x in y['models'] if x['rank_table']==RANKS[0]])
 print(y['waiting'])

