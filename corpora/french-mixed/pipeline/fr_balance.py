#!/usr/bin/env python3
"""Provisional or final French tranche allocation, never substitutes a surplus genre for a deficit.
Work/author/site caps, source plus period/region/subgenre/topic interleaving and deterministic fallback.
A completed selection is not automatic acceptance: human- and rights-audit gates are separate."""
import os,sys,sqlite3,io,json,hashlib,heapq,re,struct,unicodedata as U,collections as C,datetime,argparse
from pathlib import Path
import zstandard as z
from fr_screen import WORD,G,Q
QUOTAS=dict(zip(G,Q))
def family(s):
 if s.startswith('scp_'):return 'Fondation-SCP'
 if s.startswith('grand_'):return 'Grand-Debat'
 if s.startswith('comere_getalp/'):return 'CoMeRe-GETALP'
 if s.startswith('claire/'):return s
 if s.startswith('cefc/'):return s
 if s.lower() in ('eslo2','eslo2_supplement','eslo2_txm','claire/eslo','cefc/eslo'):return 'ESLO'
 if s.startswith('openedition'):return s
 return s
def epoch(y):
 try:y=int(y)
 except:return 'undated'
 return str(y//5*5)
def key(s):return hashlib.sha256(('INTERAL-FR-50M/20261220.1\0'+s).encode()).hexdigest()[:16]
def fixed_license(d):
 if d['source']!='wikinews':return
 y=d.get('year');date=str(d.get('date') or '').strip().lower();iso=None
 if isinstance(y,int):
  if y<2005:reg='PD (French Wikinews contributions before 2005-09-24)'
  elif y in (2005,2025):
   mo='janvier février mars avril mai juin juillet août septembre octobre novembre décembre'.split()
   m=re.search(r'(\d{1,2})\s+([a-zéû]+)\s+(20\d\d)',date)
   if m and m[2] in mo:iso=f'{int(m[3]):04}-{mo.index(m[2])+1:02}-{int(m[1]):02}'
   elif re.match(r'^20\d\d-\d\d-\d\d',date):iso=date[:10]
   if iso is None:return
   reg=('PD (before 2005-09-24)' if iso<'2005-09-24' else ('CC BY 2.5' if iso<'2025-01-02' else 'CC BY-SA 4.0'))
  elif y<2025:reg='CC BY 2.5'
  else:reg='CC BY-SA 4.0'
  d['license']=reg+' (French Wikinews publication-date regime; later contributions retain applicable rights)';d['license_evidence']='https://fr.wikinews.org/wiki/Wikinews:Droit_d%27auteur'
def cap(genre,f):
 total=QUOTAS[genre]
 if f=='Fondation-SCP':return int(total*.45)
 if 'parlamint' in f.lower():return int(total*.25)
 if f=='insee':return int(total*.50)
 if f in ['Grand-Debat','CoMeRe-GETALP']:return int(total*.48)
 if f=='vikidia':return int(total*.60)
 return int(total*(.55 if genre in ('news','discussion') else .50))
def lex_public_date(y,g,s):
 if s=='wikinews' and not y:return False
 return True
def waterfill(need,capacity):
 remaining={k:min(v,need) for k,v in capacity.items() if v}
 res={k:0 for k in remaining};left=need
 while left>0 and remaining:
  share=max(1,left//len(remaining))
  for k in sorted(list(remaining)):
   if not left:break
   give=min(left,share,remaining[k]);res[k]+=give;remaining[k]-=give;left-=give
   if remaining[k]<=0:del remaining[k]
 return res
def flags(loc):
 f=set()
 for x in loc:
  if not Path(x).exists():continue
  for l in open(x):
   if l.strip():
    d=json.loads(l);f.add((d['source'],str(d['original_id'])))
 return f
def candidate_identity(d):
 return d.get('original_id') or d.get('source_id') or d['id']
def allocate(out, near, streams, flagpaths,reserve,fred_dates=None,science_paths=()):
 from fr_evidence_overlay import date_ok,load_dates,load_science,omega_flags,digest_file,attach_date
 dated=load_dates(fred_dates); scientifically_current=load_science(science_paths)
 if not scientifically_current:raise ValueError('require a source-version-locked scientific snapshot')
 out=Path(out);out.mkdir(parents=True,exist_ok=True)
 wb=sqlite3.connect(out/'plan.sqlite');wb.executescript('PRAGMA journal_mode=OFF; PRAGMA synchronous=OFF;PRAGMA temp_store=FILE;PRAGMA cache_size=-16000;DROP TABLE IF EXISTS c;DROP TABLE IF EXISTS pick;CREATE TABLE c(n INTEGER PRIMARY KEY, ds TEXT, seq INT, id TEXT, src TEXT, grp TEXT, g TEXT, w INT, orig TEXT, au TEXT, ys TEXT, reg TEXT, sg TEXT, topic TEXT, st TEXT,r TEXT,pr INT);CREATE TABLE pick(n INT PRIMARY KEY);')
 excluded=omega_flags(flagpaths); wiki={'wikibooks','wikiversity','wikivoyage','vikidia'}
 ids={j['id'] for row in open(reserve) if row.strip() for j in [json.loads(row)]} if reserve else None
 skip=C.Counter(); src_stat=C.Counter()
 for i,(tag,folder) in enumerate(streams):
  folder=Path(folder); db=sqlite3.connect('file:'+str(folder/'catalog.sqlite')+'?mode=ro',uri=True);db.execute('ATTACH DATABASE ? AS ledger',(str(Path(near)/'near.sqlite'),))
  qq='SELECT u.n,d.seq,d.id,d.source,d.genre,d.words,d.orig,d.author,d.year,d.reg,d.subg,d.topic,d.rand,d.priority,d.hash FROM ledger.us u JOIN d ON u.seq=d.seq WHERE u.dataset=?'
  denyfile=folder/'candidate-holds.jsonl'
  if not denyfile.exists():raise RuntimeError('missing source/era/privacy gate: '+str(denyfile))
  dhold={j['id']:set(j['reasons']) for line in open(denyfile) if line.strip() for j in [json.loads(line)]}
  lidfile=folder/'lid-review-holds.jsonl';lc=folder/'language-audit.json'
  if not lidfile.is_file() or not lc.is_file():raise RuntimeError(('missing-language-audit',tag))
  for line in open(lidfile):
   if line.strip():
    j=json.loads(line);dhold.setdefault(j['id'],set()).update(j['reasons'])
  for n,seq,id_,s,g,w,orig,auth,y,reg,sg,topic,order,priority,hash_ in db.execute(qq,(tag,)):
   v=date_ok(dated,id_,s,orig,w)
   rs=dhold.get(id_,set())
   if v:
    y=v['date_metadata']['date'][:4];rs=rs-{'undated_1974_plus_interview_set'}
   if rs:skip[sorted(rs)[0]]+=w;continue
   if tag!='base' and g=='science_official' and (s,str(orig),hash_) not in scientifically_current:skip['science_article_version_or_rights_superseded']+=w;continue
   if (s,str(orig)) in excluded:skip['WP_external']+=w;continue
   if s in wiki and ids is not None and id_ not in ids:skip['not_frozen_wiki_reserve']+=w;continue
   if not lex_public_date(y,g,s):skip['wiki_news_date_unknown']+=w;continue
   if s=='cefc/comere' and 'tweet' in orig.casefold():skip['third_party_social_text_rights_held']+=w;continue
   sg=sg or 'unlabelled';topic=topic or 'unlabelled';fs=family(s);stat=key('|'.join((epoch(y),reg or 'unknown',sg,topic)))[:8];src_stat[(g,fs)]+=w
   wb.execute('INSERT INTO c VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',(n,tag,seq,id_,s,fs,g,w,orig,auth,epoch(y),reg,sg,topic,stat,order,priority))
  db.close()
 wb.executescript('CREATE INDEX cgroups ON c(g,grp,pr,st,r);CREATE INDEX corder ON c(ds,seq);');wb.commit()
 picked=set();gc=C.Counter();groups=C.Counter();author=C.Counter();works=C.Counter(); drop=C.Counter(); rows=C.Counter()
 def take(rec,goal):
  n,g,gr,w,orig,au,src=rec
  if n in picked or gc[g]+w>goal:return False
  if not src.startswith('cefc/'):
   if groups[g,gr]+w>cap(g,gr):return False
   if g=='fiction' and au and author[g,au]+w>450000:return False
   if g=='fiction' and works[g,src,orig]+w>160000:return False
  picked.add(n);gc[g]+=w;groups[g,gr]+=w;rows[g]+=1
  if g=='fiction':author[g,au]+=w;works[g,src,orig]+=w
  return True
 # Work genre-by-genre. Always keep admissible CEFC before comparable additions.
 for g,goal in QUOTAS.items():
  for rec in wb.execute('SELECT n,g,grp,w,orig,au,src FROM c WHERE g=? AND pr=0 ORDER BY r,n',(g,)):take(rec,goal)
  vals={gr:mx for gr,mx in wb.execute('SELECT grp,sum(w) FROM c WHERE g=? AND pr>0 GROUP BY grp',(g,))}
  budgets=waterfill(goal-gc[g],{gr:min(mx,cap(g,gr)-groups[g,gr]) for gr,mx in vals.items() if cap(g,gr)>groups[g,gr]})
  for gr,budget in sorted(budgets.items()):
   start=groups[g,gr];qu='SELECT n,g,grp,w,orig,au,src FROM (SELECT *,ROW_NUMBER() OVER(PARTITION BY st ORDER BY r,n) AS rnk FROM c WHERE g=? AND grp=? AND pr>0) ORDER BY rnk,r,n'
   for rec in wb.execute(qu,(g,gr)):
    if groups[g,gr]-start+rec[3]>budget:continue
    take(rec,goal)
  # Release unused stratum allocations within the same genre only; author/site caps remain enforced.
  if gc[g]<goal:
   # larger fragments first while preserving seeded order through buckets; tiny intact texts repair exact remainders.
   for rec in wb.execute('SELECT n,g,grp,w,orig,au,src FROM c WHERE g=? AND pr>0 ORDER BY r,n',(g,)):take(rec,goal)
  # Exact repair: swap a prior whole non-CEFC fragment for up to two remaining complete documents.
  delta=goal-gc[g]
  if 0<delta<100:
   grps=[x[0] for x in wb.execute('SELECT DISTINCT grp FROM c WHERE g=? AND pr>0',(g,))]
   for gr in grps:
    if gc[g]==goal:break
    avail={}; keep={}
    for rec in wb.execute('SELECT n,g,grp,w,orig,au,src FROM c WHERE g=? AND grp=? AND pr>0 AND w BETWEEN 3 AND 1500 ORDER BY r,n',(g,gr)):
     if rec[0] in picked and rec[3] not in keep:keep[rec[3]]=rec
     elif rec[0] not in picked and rec[3] not in avail:avail[rec[3]]=rec
    for w,old in keep.items():
     other=avail.get(w+delta)
     if not other or groups[g,gr]+delta>cap(g,gr):continue
     n,_,_,nw,ori,au,src=old;picked.remove(n);gc[g]-=nw;groups[g,gr]-=nw;rows[g]-=1
     if g=='fiction':author[g,au]-=nw;works[g,src,ori]-=nw
     if take(other,goal):break
     assert take(old,goal)
 wb.executemany('INSERT INTO pick VALUES(?)',[(n,) for n in picked]);wb.commit()
 dst=out/'fr_mixed_working_checkpoint.jsonl.zst';tmp=out/'partial.tmp.zst'
 sel_digest=hashlib.sha256();write_total=0;by_source=C.Counter();distrib=C.Counter();year_share=C.Counter();region=C.Counter()
 with open(tmp,'wb') as fo,z.ZstdCompressor(level=7,write_checksum=True).stream_writer(fo) as wr:
  for tag,folder in streams:
   target={r[0] for r in wb.execute('SELECT c.seq FROM c JOIN pick ON c.n=pick.n WHERE ds=?',(tag,))}
   with open(Path(folder)/'clean.zst','rb') as fi,z.ZstdDecompressor().stream_reader(fi) as rr:
    for seq,line in enumerate(io.TextIOWrapper(rr,encoding='utf8')):
     if seq not in target:continue
     d=json.loads(line);fixed_license(d);attach_date(d,date_ok(dated,d['id'],d['source'],d.get('original_id'),d['words']))
     # Preserve source URLs with documented publication/citation metadata, not URLs implying new access or consent.
     d['source_id']=d['original_id'];d['country_basis']='original_source_record' if d.get('country') else None
     outb=(json.dumps(d,ensure_ascii=False,separators=(',',':'))+'\n').encode();wr.write(outb);sel_digest.update((d['id']+'\n').encode());write_total+=d['words'];by_source[d['source']]+=d['words'];distrib[d['genre']]+=d['words'];year_share[epoch(d.get('year'))]+=d['words'];region[d.get('country') or 'not_documented']+=d['words']
 if dict(distrib)!=dict(gc):raise RuntimeError('output accounting disagreement')
 tmp.replace(dst); sha=hashlib.file_digest(open(dst,'rb'),'sha256').hexdigest()
 locks={str(f):digest_file(f) for f in [*(flagpaths or []),*(science_paths or []),*([fred_dates] if fred_dates else []),*([reserve] if reserve else [])]}
 stats=dict(evidence_sha256=locks,current_science_fragment_hashes=len(scientifically_current),dated_FREDSum_rows_in_lock=len(dated),status='working_checkpoint_not_accepted',sum_words=write_total,documents_or_fragments=len(picked),target=50000000,selected_words=dict(gc),remaining_by_genre={g:QUOTAS[g]-gc[g] for g in QUOTAS},records_by_genre=dict(rows),sha256=sha,compressed_bytes=dst.stat().st_size,selected_id_chain=sel_digest.hexdigest(),eligible_words_by_source_family={g+'|'+s:v for (g,s),v in sorted(src_stat.items())},source_words=dict(by_source),region_field_words=dict(region),five_year_band_words=dict(year_share),screened_out_after_dedup=dict(skip),notes=['No intergenre transfer; insufficient genre content remains open.','Internal selected fragments are not necessarily standalone works; compare original_id.','Counts alone do not certify legal or linguistic acceptance.'])
 (out/'selection-statistics.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2));print({k:stats[k] for k in ['status','sum_words','documents_or_fragments','selected_words','remaining_by_genre','sha256','compressed_bytes']},flush=True);wb.close()
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('out');p.add_argument('near');p.add_argument('--input',nargs=2,action='append',required=True);p.add_argument('--flags',action='append',default=[]);p.add_argument('--wiki-reserve');p.add_argument('--fred-dates');p.add_argument('--science-snapshot',action='append',default=[],required=True);a=p.parse_args();allocate(a.out,a.near,a.input,a.flags,a.wiki_reserve,a.fred_dates,a.science_snapshot)

