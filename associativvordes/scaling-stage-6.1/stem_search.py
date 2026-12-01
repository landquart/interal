#!/usr/bin/env python3
"""Compare source-stem and definition-supported retrieval with unrestricted closure.
All rows remain in the pinned source store. No scope or membership promotion.
"""
import argparse,hashlib,json,sqlite3,time,resource,unicodedata,re
from collections import defaultdict
from pathlib import Path
LANGS=('en','de','fr','es','it','ru')
PIN_G='608e2113ddff022916ebe06aa07b153a836b96b47f931bdfd28b37405cc698ff'
PIN_C='b4a0aa8a831ffbde1d07c4b62c2b0a18703a9b6d89692e4ceb4ee758a3af162e'
def digest(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def norm(w):return unicodedata.normalize('NFC',w).lower()
def run(glemm,components,out,lang=None):
 start=time.monotonic();out.mkdir(parents=True,exist_ok=True)
 if digest(glemm)!=PIN_G or digest(components)!=PIN_C:raise ValueError('input lock mismatch')
 g=sqlite3.connect(f'file:{glemm}?mode=ro',uri=True);c=sqlite3.connect(f'file:{components}?mode=ro',uri=True);d=sqlite3.connect(out/'stem.sqlite')
 d.executescript('''PRAGMA cache_size=-32768;PRAGMA synchronous=FULL;CREATE TABLE IF NOT EXISTS meta(k TEXT PRIMARY KEY,v TEXT NOT NULL);CREATE TABLE IF NOT EXISTS stem(language TEXT,stem TEXT,mask TEXT,PRIMARY KEY(language,stem)) WITHOUT ROWID;CREATE TABLE IF NOT EXISTS carrier(language TEXT,word TEXT,pos TEXT,stem_mask TEXT,definition_pair_mask TEXT,PRIMARY KEY(language,word,pos)) WITHOUT ROWID;CREATE TABLE IF NOT EXISTS seed_observation(language TEXT,source_id TEXT,line INTEGER,stem TEXT,mask TEXT,definition_mask TEXT,PRIMARY KEY(language,source_id,line)) WITHOUT ROWID;CREATE TABLE IF NOT EXISTS diagnostic(language TEXT,query TEXT,word TEXT,reference_ids TEXT,stem_hit INTEGER,definition_pair_hit INTEGER,baseline INTEGER,etymdb INTEGER,full_component INTEGER,PRIMARY KEY(language,query,word)) WITHOUT ROWID;CREATE TABLE IF NOT EXISTS done(language TEXT PRIMARY KEY,receipt TEXT NOT NULL);''')
 ident=json.dumps({'glemm':PIN_G,'components':PIN_C,'code':digest(Path(__file__))},sort_keys=True);prev=d.execute("SELECT v FROM meta WHERE k='input'").fetchone()
 if prev and prev[0]!=ident:raise ValueError('checkpoint incompatible')
 d.execute('INSERT OR IGNORE INTO meta VALUES (?,?)',('input',ident));d.commit()
 bits={q:1<<i for q,i in c.execute('SELECT id,bit FROM query')}
 for l in ((lang,) if lang else LANGS):
  if d.execute('SELECT 1 FROM done WHERE language=?',(l,)).fetchone():continue
  t=time.monotonic();seed=defaultdict(int)
  for w,p,q in c.execute('SELECT lemma,pos,query FROM seed WHERE language=?',(l,)):seed[w,p]|=bits[q]
  masks=defaultdict(int);defs=defaultdict(int);groups=0;rows=0;no_stem=0;def_rows=0;observations=0
  with d:
   for sid,line,w1,p1,w2,p2,raw in g.execute('SELECT source_id,line,lemma1,cat1,lemma2,cat2,raw FROM observation WHERE language=?',(l,)):
    rows+=1;parts=raw.rstrip(b'\r\n').decode('utf-8').split('\t');stem=parts[4] if len(parts)>=7 else ''
    if not stem:no_stem+=1
    a=(w1,p1 or '');b=(w2,p2 or '');m=seed.get(a,0)|seed.get(b,0);dm=0
    if stem and m:masks[stem]|=m
    # Definition2 is a source field, not a proof of derivation. An exact
    # lemmatized lemma1 phrase only marks stronger retrieval evidence.
    if len(parts)>=9 and w1 and w2 and parts[8]:
     def_rows+=1
     if m and re.search(r'(?<!\w)'+re.escape(norm(w1))+r'(?!\w)',norm(parts[8])):
      dm=m;defs[a]|=m;defs[b]|=m
    if m:
     d.execute('INSERT INTO seed_observation VALUES (?,?,?,?,?,?)',(l,sid,line,stem,hex(m),hex(dm)));observations+=1
   d.executemany('INSERT INTO stem VALUES (?,?,?)',((l,k,hex(v)) for k,v in sorted(masks.items())))
   carrier=defaultdict(int);count2=0
   for w1,p1,w2,p2,raw in g.execute('SELECT lemma1,cat1,lemma2,cat2,raw FROM observation WHERE language=?',(l,)):
    count2+=1;parts=raw.rstrip(b'\r\n').decode('utf-8').split('\t');stem=parts[4] if len(parts)>=7 else ''
    m=masks.get(stem,0)
    if m:
     if w1:carrier[w1,p1 or '']|=m
     if w2:carrier[w2,p2 or '']|=m
   assert count2==rows
   d.executemany('INSERT INTO carrier VALUES (?,?,?,?,?)',((l,w,p,hex(carrier.get((w,p),0)),hex(defs.get((w,p),0))) for w,p in sorted(set(carrier)|set(defs))))
   spelling=defaultdict(int);definition=defaultdict(int)
   for (w,p),m in carrier.items():spelling[norm(w)]|=m
   for (w,p),m in defs.items():
    if w:definition[norm(w)]|=m
   data=[]
   for q,w,ids,f,e,full,old in c.execute('SELECT query,word,reference_ids,frequency,etymdb,glemm_component,previous_glemm_pair FROM reference_diagnostic WHERE language=?',(l,)):
    b=bits[q];data.append((l,q,w,ids,int(bool(spelling[w]&b)),int(bool(definition[w]&b)),int(bool(f or old)),e,full))
   d.executemany('INSERT INTO diagnostic VALUES (?,?,?,?,?,?,?,?,?)',data)
   r={'language':l,'source_rows':rows,'no_stem':no_stem,'definition_rows':def_rows,'seed_observations':observations,'seeded_stems':len(masks),'stem_candidate_pairs':sum(x.bit_count() for x in spelling.values()),'definition_pair_candidates':sum(x.bit_count() for x in definition.values()),'reference':len(data),'baseline_hits':sum(x[6] for x in data),'stem_hits':sum(x[4] for x in data),'definition_hits':sum(x[5] for x in data),'baseline_etymdb_hits':sum(bool(x[6] or x[7]) for x in data),'stem_union_hits':sum(bool(x[4] or x[6] or x[7]) for x in data),'definition_union_hits':sum(bool(x[5] or x[6] or x[7]) for x in data),'full_union_hits':sum(bool(x[6] or x[7] or x[8]) for x in data),'seconds':time.monotonic()-t,'peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
   d.execute('INSERT INTO done VALUES (?,?)',(l,json.dumps(r,sort_keys=True)))
  print(json.dumps(r),flush=True)
 g.close();c.close();rs=[json.loads(r[0]) for r in d.execute('SELECT receipt FROM done ORDER BY language')];assert d.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
 if len(rs)==6:
  assert sum(r['source_rows'] for r in rs)==2802615
  totals={k:sum(r[k] for r in rs) for k in ('source_rows','no_stem','definition_rows','seed_observations','seeded_stems','stem_candidate_pairs','definition_pair_candidates','reference','baseline_hits','stem_hits','definition_hits','baseline_etymdb_hits','stem_union_hits','definition_union_hits','full_union_hits')}
  d.close();report={'schema':'stage61-stem-diagnostic/1','scope':'retrieval-only source-stem grouping and exact lemmatized-definition pair proposal; not derivation, membership, or independent gold','totals':totals,'by_language':rs,'pins':json.loads(ident),'database_sha256':digest(out/'stem.sqlite'),'database_bytes':(out/'stem.sqlite').stat().st_size,'total_language_seconds':sum(r['seconds'] for r in rs),'peak_rss_kib':max(r['peak_rss_kib'] for r in rs),'independent_quality_metrics':None}
  tmp=out/'report.partial';tmp.write_text(json.dumps(report,indent=2)+'\n');tmp.replace(out/'report.json');print(json.dumps(report),flush=True)
 else:d.close()
if __name__=='__main__':
 p=argparse.ArgumentParser();[p.add_argument(x,type=Path) for x in ('glemm','components','out')];p.add_argument('--language',choices=LANGS);a=p.parse_args();run(a.glemm,a.components,a.out,a.language)
