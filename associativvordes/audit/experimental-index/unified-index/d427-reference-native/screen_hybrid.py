"""Broad search: source etymon + independently recorded concept; never equate a spelling group with a root.
A discovery screen, not approval or evidence of absence. Does not require all descendants to have the donor sense.
"""
import collections,json,zlib,sqlite3,csv,hashlib,sys,time,unicodedata,pathlib
L={'en','de','es','fr','it','ru'}
def norm(w):return unicodedata.normalize('NFC',''.join(c for c in unicodedata.normalize('NFD',w.casefold()) if c!='\u0304')).strip()
def run(db,folder):
 t=time.perf_counter();c=sqlite3.connect(pathlib.Path(db).resolve().as_uri()+'?mode=ro&immutable=1',uri=True);c.execute('pragma temp_store=memory')
 p=pathlib.Path(folder);params={r['ID']:r for r in csv.DictReader(open(p/'IDS-parameters.csv'))};langs={r['ID']:r['ISO639P3code'] for r in csv.DictReader(open(p/'IDS-languages.csv'))}
 iso={'lat':'la','grc':'grc','eng':'en','deu':'de','fra':'fr','spa':'es','ita':'it','rus':'ru'}
 concepts=collections.defaultdict(set)
 for r in csv.DictReader(open(p/'IDS-forms.csv')):
  l=iso.get(langs.get(r['Language_ID']));w=norm(r['Form']);par=params[r['Parameter_ID']]
  if l and w and par['Concepticon_ID']:concepts[(l,w)].add((par['Concepticon_ID'],par['Concepticon_Gloss']))
 morph_counts={(l,p):n for l,p,n in c.execute("select l,p,count(distinct w) from rg_rel where p!=w group by l,p")};cnt=collections.Counter();leads=[];examples=[];hy=[]
 for f,canonical,packed in c.execute("select id,canonical,refs from rg_family where source='wiktionary_non_proto_etymology' order by id"):
  cnt['named_family']=cnt['named_family']+1
  if not packed:continue
  grp=collections.defaultdict(lambda:collections.defaultdict(set))
  for i,l,w,dl,dw,kind,typ,*rest in json.loads(zlib.decompress(packed)):
   if l in L and dl and dw and typ in ('inh','inh+','bor','bor+','der','der+','lbor','slbor','uder') and w and not dw.startswith('*'):grp[(dl,norm(dw))][l].add(w)
  for (dl,donor),lg in grp.items():
   cnt['named_donor_group']+=1
   if len(lg)>=3:cnt['at_least_three_named_languages']+=1
   for ci,target in concepts[(dl,donor)]:
    cnt['donor_concept']+=1
    if len(lg)<3:continue
    cnt['three_plus_and_independent_donor_concept']+=1
    # Which descendants also have a documented native derivational continuation? No form/identity automatically inferred.
    dx={};eq={}
    for l,ws in lg.items():
     for w in sorted(ws):
      if (ci,target) in concepts[(l,norm(w))]:eq.setdefault(l,[]).append(w)
      n=morph_counts.get((l,w),0)
      if n:dx.setdefault(l,[]).append((w,n))
    if len(dx)>=3:cnt['derived_continuations_in_three_languages']+=1
    if len(eq)>=1:cnt['also_matches_modern_IDS_sense']+=1
    if any(len(set(eq)-{l})>=4 for l in dx):
     cnt['hybrid_named_4_plus_separate_derivative_lead']+=1;hy.append((f,dl,donor,ci,target,sorted(lg),eq,dx))
    if len(dx)>=3 and len(eq)>=1:
     cnt['intersection_priority']+=1;leads.append((f,dl,donor,ci,target,sorted(lg),eq,dx))
 print(json.dumps(dict(counts=cnt,elapsed_seconds=round(time.perf_counter()-t,3),examples=[(f,dl,w,i,tar,langs) for f,dl,w,i,tar,langs,_,_ in leads[:8]]),ensure_ascii=False))
 return hy
if __name__=='__main__':
 a=run(*sys.argv[1:3])
 if len(sys.argv)>3:
  with open(sys.argv[3],'x') as f:json.dump(a,f,ensure_ascii=False)
