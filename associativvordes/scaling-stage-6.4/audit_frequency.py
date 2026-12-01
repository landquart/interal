import sqlite3,json,decimal,math,time,collections,resource,hashlib
from pathlib import Path
R=Path(__file__).parent.resolve();out=R/'result';p=out/'freq100/frequency.sqlite';q=out/'freq100-clean/frequency.sqlite';t=time.monotonic();D=decimal.Decimal;W={'subtitles':D('.30'),'normative':D('.30'),'web':D('.30'),'mixed':D('.10')}
with sqlite3.connect(p) as d,decimal.localcontext() as ctx:
 ctx.prec=45;d.execute('attach database ? as clean',(str(q),));d.execute('attach database ? as prior',('/mnt/data/stage63_work/freq25/frequency.sqlite',));d.execute('attach database ? as c',(str(out/'support100/candidates.sqlite'),));
 tables=('source','raw','observation','hit','profile','candidate_profile')
 for tab in tables:
  for a,b in [('main','clean'),('clean','main'),('prior','main')]:assert not d.execute(f'select * from {a}.{tab} except select * from {b}.{tab} limit 1').fetchone(),(a,b,tab)
 assert not d.execute('select id from c.candidate except select candidate from candidate_profile').fetchone()
 assert not d.execute('select candidate from candidate_profile except select id from c.candidate').fetchone()
 sources=collections.defaultdict(list);ln=D(301).ln()
 for sid,payload in d.execute('select * from source'):
  s=json.loads(payload);sources[s['language']].append(s)
  path=R/'frequency'/sid
  with path.open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==s['sha256']
  raw=json.loads(path.read_bytes());assert len(raw)==s['records']
  for rank,spelling,ipm in d.execute('select rank,spelling,ipm from raw where source=?',(sid,)):assert raw[rank]=={spelling:ipm}
  del raw
 worst=0;n=0;unknown=0;bylang=collections.Counter();positive_spelling=collections.Counter();zeros=collections.Counter()
 for l,w,mode,fl,fh,il,ih,detail in d.execute('select * from profile'):
  obs=dict(d.execute('select source,upper from observation where (language,word,mode)=(?,?,?)',(l,w,mode)));cats=collections.defaultdict(list)
  assert set(obs)=={s['id'] for s in sources[l]}
  for s in sources[l]:cats[s['category']].append(obs[s['id']])
  den=sum(W[k] for k in cats);F=D(0);I=D(0);unbounded=False
  for k,vals in cats.items():
   weight=W[k]/den
   if None in vals:F+=100*weight;unbounded=True
   else:
    v=sum(D(str(x)) for x in vals)/len(vals);F+=weight*min(D(100),(D(1)+v).ln()/ln*100);I+=weight*v
  err=abs(float(F)-fh);worst=max(worst,err);assert fl==il==0 and err<1e-10 and (ih is None if unbounded else ih is not None and math.isclose(ih,float(I),rel_tol=1e-12,abs_tol=1e-12))
  n+=1;unknown+=unbounded;bylang[l]+=1;zeros[l]+=fh==0
 # Exact hits indicate spelling attestation only, not a particular lexical sense.
 positives=d.execute("select h.language,count(*) from hit h join raw r using(source,rank) where h.match='exact' and r.ipm>0 group by h.language").fetchall()
 r={'schema':'stage64-frequency-audit/1','profiles':n,'unknown_upper_IPM':unknown,'maximum_F_error':worst,'by_language':dict(bylang),'zero_upper_F_by_language':dict(zeros),'positive_exact_spelling_hit_rows':dict(positives),'raw_rows_reopened':d.execute('select count(*) from raw').fetchone()[0],'frequency_sources':23,'all_tables_clean_equals_incremental':True,'exact_prior_rows_preserved':True,'sense_ipm_certified':False,'seconds':time.monotonic()-t,'peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
(out/'frequency-audit.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print(json.dumps(r),flush=True)
