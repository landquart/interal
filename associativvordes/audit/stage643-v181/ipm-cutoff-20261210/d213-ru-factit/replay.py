"""Read-only conservative recorded RU фактить edge envelope."""
import gzip, hashlib, json, math, re, sqlite3, sys, unicodedata
from decimal import Decimal as D, ROUND_CEILING
from pathlib import Path
assert len(sys.argv)==6
db,raw,approved,sub,native=map(Path,sys.argv[1:])
H=('32dfd94138aea2667ec455dcc8512029e39bd4b8ea70b09410d569b69d511a30',
 '2a63796590a682ec3effa86f8e56b811253fa1a907a4e01fa3796337ebd67733',
 '86a781a5685d614efd439e326eed0bf0ad9cda9f67b854f8b6c93212c5345b3e',
 '98bebfb8013064d23bc6f0981b64cd097f64e098c9e434ebb97684c9606cc2da')
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
assert tuple(map(sha,(raw,approved,sub,native)))==H
def k(w):
 return unicodedata.normalize('NFC',w).casefold().replace('\u0301','')
pat=re.compile('факт(?:и|ю|я|ен)|фач[ую]|факч[уюе]')
adverb=('фактически','фактически.')
assert not any(k('факт'+x) in adverb for x in ('ить','ю','ишь','ит','им','ите','ят','ил','ящий','ивший','имый','енный','я','ив'))
def included(w):return k(w) not in adverb and pat.search(k(w))
def lexical(p):
 out=[];n=0
 with gzip.open(p,'rb') as f:
  for n,b in enumerate(f,1):
   j=json.loads(b)
   if j.get('lang_code')=='ru' and k(j.get('word',''))=='фактить':
    out.append(dict(line=n,POS=j['pos'],sha256=hashlib.sha256(b).hexdigest(),
     senses=[dict(slot=i,id=s.get('id'),glosses=s.get('glosses')) for i,s in enumerate(j['senses'])],
     forms=sorted({f['form'] for f in j.get('forms',[]) if not {'class','romanization','table-tags','inflection-template'} & set(f.get('tags',[]))},key=lambda w:(k(w),w))))
 return dict(total_lines=n,matches=out)
archives=[lexical(p) for p in (sub,native)]
assert [len(z['matches']) for z in archives]==[1,1]
assert all(a['matches'][0]['POS']=='verb' and len(a['matches'][0]['senses'])==1 for a in archives)
assert all(included(w) for a in archives for x in a['matches'] for w in x['forms'])
rr=[]; den=0;n=0; exc=[]
with raw.open(encoding='utf-8') as f:
 for n,l in enumerate(f,1):
  w,x=l.rsplit(maxsplit=1);x=int(x);assert x>0
  q=w.lower().strip()
  if q.isalpha() and len(q)<=45:den+=x
  if included(w):rr.append([n,w,x])
  if k(w) in adverb:exc.append([n,w,x])
a=[]
with approved.open(encoding='utf-8') as f:
 for r,row in json.load(f).items():
  for w,v in row.items():
   if included(w):a.append([r,w,v])
assert n==1423050 and den==152944432 and len(rr)==30 and len(a)==14 and sum(z[2] for z in rr)==297
ipm=(D(298)*D(1e6)/D(den)).quantize(D('.000001'),rounding=ROUND_CEILING)+sum(D(str(x[2])) for x in a)
assert ipm==D('3.890299')
top=math.ceil(1e6*math.fsum((100./3,100./3,100.*math.log10(1+float(ipm))/math.log10(301.)/3)))/1e6
c=sqlite3.connect(db.resolve().as_uri()+'?mode=ro&immutable=1',uri=True);c.execute('pragma query_only=ON')
assert c.execute("SELECT category,sha256 FROM ipm_source WHERE language='ru' AND available=1 ORDER BY category").fetchall()[1]==('subtitles',H[1])
assert [x[0] for x in c.execute("SELECT category FROM ipm_source WHERE language='ru' AND available=1 ORDER BY category")]==['normative','subtitles','web']
model='stage643:model:fac:ru:latin-pivot:factum-nominalization'
rows=[]
mp,=c.execute('SELECT payload FROM model WHERE id=?',(model,)).fetchone()
f=json.loads(mp)['prior_frontier']
assert f['outside_compared']==1 and f['outside_open']==[{'upper_F':100,'word':'фактить'}] and f['archive_open']==f['newer_open']==[] and not f['global_inventory_certified']
assert c.execute("SELECT id FROM lexical_identity WHERE language='ru' AND word='фактить'").fetchall()==[]
roster=[['external','фактить',100,100],['external','фактить\tverb',100,100],['prior:outside_open',None,100,100.0]]
for t in ('stage643_model_rank','stage643_working_rank'):
 p,=c.execute('SELECT payload FROM stage643_current_recorded_pool WHERE rank_table=? AND model=?',(t,model)).fetchone()
 z=json.loads(p)
 rp,=c.execute(f'SELECT payload FROM {t} WHERE model=?',(model,)).fetchone()
 r=json.loads(rp)
 assert r['open_external_competitors']==[['фактить',100],['фактить\tverb',100]] and r['open_prior_competitors']==[['outside_open',None,100]] and not r['open_internal_competitors']
 ap,=c.execute('SELECT payload FROM stage643_original_cap_model_disposition WHERE rank_table=? AND model=?',(t,model)).fetchone()
 assert json.loads(ap)['recorded_competitors']==roster
 edges=[e for e in z['recorded_competitors'] if e[3]>=z['representative_F_lower']]
 assert z['documented_representative']=='et11:lexeme:1390' and z['representative_F_lower']==85.08795205080557
 assert z['recorded_competitors']==edges==roster
 assert top<z['representative_F_lower'] and not z['global_certified'] and not z['coverage_complete']
 rows.append(dict(rank_table=t,model=model,rank_pool_sha256=hashlib.sha256(p.encode()).hexdigest(),all_nonpruned_rivals=edges,proposed_update_exact_bare_typed_and_proven_prior_alias=roster,rank_sha256=hashlib.sha256(rp.encode()).hexdigest(),archive_roster_sha256=hashlib.sha256(ap.encode()).hexdigest(),winner=z['documented_representative'],winner_floor=z['representative_F_lower']))
print(json.dumps(dict(schema='factit-ru-locked-subtitle-recorded-envelope/1',source_sha256=H,archives=archives,raw_matches=rr,raw_adverb_exceptions=exc,approved_matches=a,renormalized_methodology_categories=3,other_source_upper=[None,None],subtitle_IPM_upper=float(ipm),F_upper=top,rank_rows=rows,model_payload_sha256=hashlib.sha256(mp.encode()).hexdigest(),exact_prior_named_frontier=f,not_global=True,admission_untouched=True,adverb_POS_source='https://gramota.ru/biblioteka/spravochniki/spravochnik-po-punktuatsii/fakticheski'),ensure_ascii=False,sort_keys=True,indent=2))
