import json,gzip,collections,tarfile,sys
from pathlib import Path
from decimal import Decimal
from automatic_frequency import recalc,intersect,digest,dbread
from recover_public_wac_unigrams import read_totals,norm_ipm,SOURCES
from hashlib import sha256
O=Path(__file__).parent;R=Path(sys.argv[1]); c=dbread(R/'index.sqlite')
src={i:json.loads(p)['lock'] for i,p in c.execute("select id,payload from ipm_source where language='it'")}
S='it/sorted.it.lemma.unigrams.cleaned_recommended_min100_ipm6.json'
p={i:json.loads(x) for i,x in c.execute("select id,payload from ipm_lexeme where language='it'")}; n=collections.Counter(x['word'] for x in p.values())
lower={x['word']:i for i,x in p.items() if x['word'].islower() and n[x['word']]==1 and not x['conflicts'] and x['IPM'][S][0]==0}
assert digest(O/'raw.7z')==SOURCES['it'][1]; assert digest(O/'morph.tgz')=='b137343dc095e038ebfaef7c743185e85ec35f5322a1b8629b600e6e898c7024'
with tarfile.open(O/'morph.tgz') as f: mb=f.extractfile('current_version/morph-it_048.txt').read()
assert sha256(mb).hexdigest()=='705da3220c8b7dafa0731f057303da0c474efe248abe6d7ae331d1e470fd55fa'
mo=collections.defaultdict(list)
for l,s in enumerate(mb.decode('latin1').splitlines(),1):
 part=s.split('\t')
 if len(part)!=3:continue
 a,b,t=part
 if a in lower:mo[a].append((l,a,b,t,t.split(':')[0].split('-')[0]))
ok={w:z for w,z in mo.items() if all(a==b==w for _,a,b,_,_ in z) and len({t for *_,t in z})==1 and z[0][-1] in ('NOUN','ADJ','VER','ADV')}
nr,nt,h,counts,obs=read_totals(O/'raw.7z',set(ok),set(ok))
assert (nr,nt,h)==(SOURCES['it'][5],SOURCES['it'][6],SOURCES['it'][2])
ro={}
for w,zz in sorted(ok.items()):
 z=obs[w]
 if not z or any(s!=w for _,s,_ in z):continue
 i=lower[w]; val=norm_ipm(counts[w],SOURCES['it'][3]); a=c.execute("select observed_ipm from ipm_spelling where source_id=? and language='it' and word=?",(S,w)).fetchone()
 if not a or a[0] is None or val!=Decimal(str(a[0])) or val<=0:continue
 ipm=p[i]['IPM'].copy(); ipm[S]=intersect(ipm[S],[float(val)]*2)
 if ipm[S] is None:continue
 t,_=recalc(src,ipm)
 for _,z0 in p[i]['legacy_F_constraints']:t=intersect(t,z0)
 if t: ro[i]=dict(word=w,IPM=val.to_eng_string(),morph=zz,raw=z,F=t)
prot={i for i, in c.execute('select m.lexeme_id from residual r join membership m on m.id=r.id where r.protected=1')}
docs=collections.defaultdict(list)
with gzip.open(R/'rank/model-audit.jsonl.gz','rt') as f:
 for m in map(json.loads,f):
  if m['language']!='it' or m['finite_F'][0]>0:continue
  for i in m['documented_lexemes']:
   if i not in ro or i in prot:continue
   others=[p[j]['F'][1] for j in m['documented_lexemes'] if j!=i]
   if ro[i]['F'][0]<=0:continue
   upper=max([0]+[r[1] for r in m['residual']]);outside=max([0]+[r[1] for r in m['outside_open']]+[r[2] for r in m['prior_open']])
   docs[i].append(dict(model=m['model'],upper=upper,outside=outside,could_documented=ro[i]['F'][0]>max([0]+others),could_admitted=ro[i]['F'][0]>max([upper]+others),native_pos_needed=True))
out={i:dict(ro[i],models=z) for i,z in sorted(docs.items())}
(O/'shortlist.json').write_text(json.dumps(out,ensure_ascii=False,indent=2,sort_keys=True)+'\n')
print('raw-language possibilities',len(lower),len(ok),len(ro),len(out),flush=True)
for i,q in sorted(out.items(),key=lambda z:(not any(m['could_admitted'] for m in z[1]['models']),-z[1]['F'][0])):print(i,q['word'],q['morph'][0][-1],q['IPM'],q['F'],q['models'])
