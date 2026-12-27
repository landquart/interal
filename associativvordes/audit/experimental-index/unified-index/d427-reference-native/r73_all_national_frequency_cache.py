"""One keyed pass for ALL current national headwords. No raw dictionaries or textual sources are republished.
Arguments: existing SQLite, private national inventory from R60, official JSON source pins, old and new list directories, output prefix.
"""
import collections,json,hashlib,unicodedata,gzip,pathlib,sqlite3,sys,time
B,inventory,pins,base,extra,out=sys.argv[1:];B=sqlite3.connect(B);M=json.load(open(inventory));P=json.load(open(pins));T={r[0] for r in B.execute('select target from r59_remaining_national_word_lookups')}
assert len(T)==2860;langs='en de fr es it ru'.split();wanted={l:collections.defaultdict(set) for l in langs}
def nrm(s):return unicodedata.normalize('NFC',s).lower()
def key(l,w):return hashlib.sha256((l+'\0'+nrm(w)).encode()).hexdigest()[:20]
for t in T:
 for l,forms in M[t]['lemmas'].items():
  for w in forms:
   if w and not any(s.isspace() for s in w):wanted[l][nrm(w)].add(t[-1])
# Additional independent alternatives for the predetermined 15 cases. Never treated as an approved item solely by being listed here.
probe={'en':'sex sexus sexuality biological gender torture torment torturer anguish philosopher mind fire fireplace focus comb discombobulation listener auditor attentive sexual sexist sexless sexualize','de':'Geschlecht Sex Sexus Sexualität sexuell Sexismus sexistisch Tortur torturieren quälen foltern Folter Pein Qual Philosoph Philosophin Kamm kämmen Feuer Fokus hören Zuhörer','fr':'sexe sexus sexualité sexuel sexisme sexiste sexuer torture torturer tourment souffrance philosophe foc feu peigne peigner auditeur ouïr','es':'sexo sexus sexualidad sexual sexismo sexista sexuar tortura torturar tormento padecimiento filósofo fuego foco peine peinar oidor oyente','it':'sesso sexus sessualità sessuale sessismo sessista sessuare tortura torturare tormento sofferenza filosofo fuoco foco pettine pettinare ascoltatore','ru':'пол секс сексус секус сексуальность сексуальный сексизм сексистка сексист половой пытка тортура мучение мука философ огонь фокус гребень гребёнка слушатель'}
for l,words in probe.items():
 for w in words.split():wanted[l][nrm(w)]
# Only the pre-existing scoped queries for the original queue, not full source dictionaries.
for f in ('r62-terms.json','r69-terms.json'):
 for l,words in json.load(open(f)).items():
  for w in words.split():wanted[l][nrm(w)]
allkeys={key(l,w) for l in langs for w in wanted[l]};assert len(allkeys)==sum(len(g) for g in wanted.values())
stats={};det={};meta=[];start=time.monotonic();matches=0
for ix,row in enumerate(P['files']):
 l,f,h=row['language'],row['file'],row['git_blob'];path=next((x for x in [pathlib.Path(base)/l/f,pathlib.Path(base)/f,pathlib.Path(extra)/f] if x.is_file()),None);assert path
 b=path.read_bytes();assert hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==h
 data=json.loads(b);n=len(data);del b;meta.append([ix,l,f,h,n])
 for rank,obj in data.items():
  for wr,v in obj.items():
   w=nrm(wr)
   if w not in wanted[l] or float(v)<=0:continue
   k=key(l,w);det.setdefault(k,[]).append([ix,int(rank),float(v)]);matches+=1
 del data
 print(ix+1,l,f,n,flush=True)
rows=[]
for l in langs:
 for w,parts in sorted(wanted[l].items()):
  k=key(l,w);hits=det.get(k,[]);mask=sum(1<<j for j in {x[0] for x in hits});highest=max((v[2] for v in hits),default=None);rows.append([k,l,''.join(sorted(parts)),mask,highest])
tally={}
for l in langs:
 rr=[r for r in rows if r[1]==l]
 tally[l]={'distinct':len(rr),'with_positive':sum(r[4] is not None for r in rr),'no_observation':sum(r[4] is None for r in rr),'noun_below_3':sum('n' in r[2] and r[4] is not None and r[4]<3 for r in rr),'verb_below_half':sum('v' in r[2] and r[4] is not None and r[4]<.5 for r in rr)}
q=dict(schema='R73_v1',source_commit=P['commit'],meta=meta,targets=len(T),distinct=len(rows),observations=matches,tally=tally,elapsed_seconds=round(time.monotonic()-start,3))
p=pathlib.Path(out);pathlib.Path(out+'-audit.json').write_text(json.dumps(q,sort_keys=True,indent=2)+'\n')
def pack(s):return gzip.compress(json.dumps(s,ensure_ascii=True,separators=(',',':'),sort_keys=True).encode(),mtime=0)
for l in langs:
 part=sorted(r for r in rows if r[1]==l);pathlib.Path(out+'-'+l+'.json.gz').write_bytes(pack(part))
pathlib.Path(out+'-all-rank-locators.PRIVATE.gz').write_bytes(pack(det));print(q['distinct'],q['observations'],q['elapsed_seconds'],q['tally'])
