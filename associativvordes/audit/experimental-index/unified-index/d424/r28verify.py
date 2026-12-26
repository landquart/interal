from r28geometry import *
import unicodedata
F=json.load(open('/tmp/r28-freeling-inputs.json'))
T={}
for l in ('de','fr','it','es'):
 rules={}
 for r in open('/tmp/r28-'+l+'-tagset.dat'):
  v=r.split()
  if len(v)>3 and v[0] in ('N','V','A'):
   rules[v[0]]=[(k.split('/')[0],dict(t.split(':',1) for t in k.split('/')[1].split(';'))) for k in v[3:]]
 T[l]=rules
def parse(l,t):
 p=t[:1];v={'N':'N','V':'V','A':'ADJ'}.get(p)
 if not v:return None
 o={'pos':v}
 for j,(f,ds) in enumerate(T[l][p],1):
  if j<len(t):o[f]=ds.get(t[j],'')
 return o
NUM={'SG':'singular','PL':'plural'};GEN={'MASC':'masculine','FEM':'feminine','NEUT':'neuter'};CASE={'NOM':'nominative','GEN':'genitive','DAT':'dative','ACC':'accusative'}
def fl_compatible(l,p,tag,fl):
 y=parse(l,fl)
 if not y or y['pos']!=p:return False
 ts=set(re.split(r'[|;]',tag))
 def agree(m,k):
  return all(y.get(k)==value for a,value in m.items() if a in ts)
 if not agree(NUM,'num') or not agree(GEN,'gen') or not agree(CASE,'case'):return False
 if p in ('N','ADJ'):
  if not ts&set(NUM):return False
  if ('CMPR' in ts or 'SPRL' in ts) or y.get('degree') in ('comparative','superlative','diminutive','augmentative'):return False
  return True
 # Preserve finite, mood, tense, person and number. Do not guess participle/gerund/infinitive tags.
 if not ts&set(NUM) or not ts&{'1','2','3'} or not agree({'1':'1','2':'2','3':'3'},'person'):return False
 if 'COND' in ts:return y.get('mood')=='indicative' and y.get('tense')=='conditional'
 md={'IND':'indicative','SBJV':'subjunctive','IMP':'imperative'}
 if not ts&set(md) or not agree(md,'mood'):return False
 if 'IMP' in ts:return True
 tense='present' if 'PRS'in ts else 'future' if 'FUT'in ts else ('imperfect' if 'IPFV'in ts and l!='de' else 'past') if 'PST'in ts else None
 return bool(tense and y.get('tense')==tense)
def ruz(p,tag,m):
 a=set(re.split('[;|]',tag));v=m.tag
 if p=='N' and v.POS!='NOUN' or p=='ADJ' and v.POS!='ADJF' or p=='V' and v.POS!='VERB':return False
 def agree(k,mp):return all(getattr(v,k)==b for x,b in mp.items() if x in a)
 if not a&{'SG','PL'} or not agree('number',{'SG':'sing','PL':'plur'}):return False
 if not agree('gender',{'MASC':'masc','FEM':'femn','NEUT':'neut'}):return False
 cases={'NOM':'nomn','ACC':'accs','GEN':'gent','DAT':'datv','INS':'ablt','ESS':'loct','LOC':'loct'}
 if p=='N' and not agree('animacy',{'ANIM':'anim','INAN':'inan'}):return False
 if p!='V':return bool(a&set(cases) and agree('case',cases) and not a&{'CMPR','SPRL'})
 if not a&{'IND','IMP'} or not agree('mood',{'IND':'indc','IMP':'impr'}) or not agree('aspect',{'PFV':'perf','IPFV':'impf'}):return False
 if not agree('tense',{'PRS':'pres','FUT':'futr','PST':'past'}) or not agree('person',{'1':'1per','2':'2per','3':'3per'}):return False
 return bool(a&{'IMP','PRS','FUT','PST'})
def run(l):
 rows=json.load(open('/tmp/r28-candidates-'+l+'.json'));words={x[6] for x in rows};subs={x[6][x[8]:x[9]] for x in rows};target=words|subs
 if l=='ru':
  sys.path.insert(0,'/workspace/scratch/61b362d85208/interal643-recovery-input/ru-late-originals/analyzer');import pymorphy3
  analyzer=pymorphy3.MorphAnalyzer();assert analyzer.dictionary.meta.get('source_revision')=='417150'
  def parses(w):return [m for m in analyzer.parse(w) if len(m.methods_stack)==1 and type(m.methods_stack[0][0]).__name__=='DictionaryAnalyzer' and m.word==w]
  tagged={w:parses(w) for w in target}
 else:
  lookup=lambda w:w.lower() if l=='de' else w
  keys=set(map(lookup,target));tagged=collections.defaultdict(list)
  for file,(ref,url,size,h) in F.items():
   if '/tmp/r28-free-'+l+'-' not in file:continue
   pth=Path(file);assert pth.stat().st_size==size and hashlib.file_digest(pth.open('rb'),'sha256').hexdigest()==h
   for ln,line in enumerate(pth.open(),1):
    v=line.split()
    if len(v)==3 and v[0] in keys:tagged[v[0]].append((v[1],v[2],ln,pth.name))
 out=[];C=collections.Counter()
 for x in rows:
  path,j,ci,ei,fid,lid,w,sf,a,e,opts,old=x;native=w[a:e];accepted=[]
  for le,stem,suf,p,t,ln,f in opts:
   if l=='ru':ev=[str(m.tag) for m in tagged[w] if m.normal_form==le and ruz(p,t,m)]
   else:ev=[(et,n,ff) for b,et,n,ff in tagged[lookup(w)] if b==lookup(le) and fl_compatible(l,p,t,et)]
   if ev:accepted.append([le,stem,suf,p,t,ln,f,ev[0]])
  if not accepted:C['not_independently_verified']+=1;continue
  boundaries={len(y[1]) for y in accepted}
  if len(boundaries)!=1:C['conflicting_boundary']+=1;continue
  le,stem,suf,p,t,*junk=accepted[0]
  # Parallel inflected component: the native candidate itself also admits the same suffix added to a base,
  # including the same language-specific citation-ending operation; geometry alone is not lexical invalidity.
  alt=False;stand=False
  if l=='ru':read=[(m.normal_form,str(m.tag.POS)) for m in tagged[native]]
  else:read=[(b,parse(l,et)['pos']) for b,et,n,ff in tagged[lookup(native)] if parse(l,et)]
  for b,pk in read:
   pk={'NOUN':'N','ADJF':'ADJ','VERB':'V'}.get(pk,pk);can=native.lower() if l=='de' else native
   if b==can:stand=True
   if e==len(w) and pk in ('N','ADJ','V') and can.endswith(suf) and len(can)>len(suf) and can!=b and can[:-len(suf)] in stemset(l,pk,b):alt=True
  C['old' if old else 'new']+=1
  if not old:C['parallel']+=alt;C['standalone']+=stand
  if l=='ru':whole_other=any(m.normal_form!=le or str(m.tag.POS)!={'N':'NOUN','V':'VERB','ADJ':'ADJF'}[p] for m in tagged[w])
  else:whole_other=any(b!=lookup(le) or (parse(l,et) or {}).get('pos')!=p for b,et,n,ff in tagged[lookup(w)])
  if not old:C['other_full_word_analysis']+=whole_other
  out.append([path,j,ci,ei,fid,lid,w,sf,a,e,old,alt,stand,accepted,whole_other])
 Path('/tmp/r28-ok-'+l+'.json').write_text(json.dumps(out,ensure_ascii=False));Path('/tmp/r28-verified-'+l+'.json').write_text(json.dumps(C));print(l,C,flush=True)
if __name__=='__main__':
 for l in sys.argv[1:]:run(l)
