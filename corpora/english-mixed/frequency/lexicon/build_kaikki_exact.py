#!/usr/bin/env python3
"""Wiktextract exact dictionary attestation; NO corpus annotation/filter application."""
from __future__ import annotations
import argparse,collections,gzip,hashlib,json,os,re,sqlite3,time,unicodedata
from pathlib import Path
from urllib.parse import quote

RELEASE={
 'resource':'Kaikki.org machine-readable English dictionary, postprocessed Wiktextract JSONL gzip',
 'page':'https://kaikki.org/dictionary/English/index.html',
 'source':'https://kaikki.org/dictionary/English/kaikki.org-dictionary-English.jsonl.gz',
 'dump_date':'2026-10-01','extract_date':'2026-10-30',
 'expected_gzip_size':534186395,'etag':'6ae523a6-1fd7099b','last_modified_utc':'2026-10-30T23:09:26Z',
 'upstream_commits':['19f9a30','6f96ddf'],
 'attribution':'English Wiktionary contributors via Kaikki.org; cite Tatu Ylonen, Wiktextract: Wiktionary as Machine-Readable Structured Data, LREC 2022.',
 'license':'CC-BY-SA-4.0','license_url':'https://creativecommons.org/licenses/by-sa/4.0/',
 'publisher_license_statement':'https://kaikki.org/dictionary/#copyright-and-license',
 'wikimedia_terms':'https://foundation.wikimedia.org/wiki/Policy:Terms_of_Use',
 'additional_source_license':'GFDL offered upstream where applicable; not asserted across mixed postprocessed fields.',
 'changes':'Whole headword/part-of-speech/attestation-flags projection; omit all glosses, prose, definitions, examples, citations, derivatives and translations.',
}
W=re.compile(r"[^\W\d_]+(?:[-'’][^\W\d_]+)*\Z",re.UNICODE)
MAP={'adj':'ADJ','adv':'ADV','article':'DET','noun':'NOUN','verb':'VERB','prep':'ADP','postp':'ADP','det':'DET','pron':'PRON','part':'PART','particle':'PART','intj':'INTJ','num':'NUM','aux':'AUX'}
PROPER={'name','proper-noun','proper_name'}
SHORT={'abbreviation','abbrev','initialism','acronym','letter','symbol','character','clipping','contraction','name'}
FORM={'form-of','inflection-of','inflected','alternative-form','alt-of'}
ERR={'misspelling','common-misspelling','misspelling-of','typo','error','nonstandard-spelling'}
REG={'dialectal','UK','US','British','American','Australia','Canada','Asia','India','Ireland','Scottish','archaic','obsolete','dated','regional','colloquial','slang','proscribed','nonstandard','uncommon','rare'}
ALT={'standard-alternative-form','alternative-form','alt-of','alternative-spelling'}
BORING={'no-gloss','empty-gloss','no-sense'}

def valid(w): return isinstance(w,str) and len(w)<=120 and bool(W.fullmatch(w)) and all((c in "-'’" or 'LATIN' in unicodedata.name(c,'')) for c in w)
def norm(w): return unicodedata.normalize('NFC',w)
def tagset(d): return {x for x in d.get('tags',[]) if isinstance(x,str)} if isinstance(d.get('tags',[]),list) else set()
def cleanlinks(s,k):
 a=s.get(k,[])
 if not isinstance(a,list):return []
 return sorted({norm(x['word']) for x in a if isinstance(x,dict) and valid(x.get('word'))})

def generate(entry,line_number,stats):
 if entry.get('lang_code')!='en':
  stats['not_english']+=1;return
 word=entry.get('word');p=entry.get('pos') or ''; et=tagset(entry)
 if not valid(word):
  stats['not_simple_latin_headword']+=1;return
 w=norm(word); up=MAP.get(p,'')
 kind=set();regs=et&REG;rel=[]
 if p in PROPER: kind.add('proper')
 if p in SHORT or et&SHORT or (len(w)>1 and w.isupper()): kind.add('short')
 if entry.get('redirects') or entry.get('redirect') or p=='redirect' or 'redirect' in et: kind.add('redirect')
 contexts=entry.get('senses',[])
 if not isinstance(contexts,list): contexts=[]
 if not up and not kind:
  kind.add('unmapped_pos')
 if not contexts and not kind:
  kind.add('no_sense')
 for s in contexts:
  if not isinstance(s,dict):continue
  t=tagset(s)|et;regs|=t&REG
  if kind & {'proper','short','redirect'}: continue
  if t&SHORT:kind.add('short_sense'); continue
  f=cleanlinks(s,'form_of');a=cleanlinks(s,'alt_of')
  if t&ERR:
   kind.add('misspelling');continue
  if a or s.get('alt_of') or t&ALT:
   kind.add('alternate')
   rel += [(w,up,'alt_of',x,line_number) for x in a if up and x!=w]
   continue
  if f or s.get('form_of') or t&FORM:
   kind.add('form')
   rel += [(w,up,'form_of',x,line_number) for x in f if up and x!=w]
   continue
  if t&BORING or not s.get('glosses'):kind.add('no_sense');continue
  if up:
   kind.add('lexical')
   if up=='VERB' and 'auxiliary' in t:
    kind.add('auxiliary_usage')
  else:kind.add('unmapped_pos')
 if not kind:kind.add('no_sense')
 stats['simple_english_entry']+=1
 for k in kind:stats['entries_'+k]+=1
 yield (w,up,p,','.join(sorted(kind)),','.join(sorted(regs)),line_number),rel

def make(inp,out,receipt,expect_sha=None):
 tic=time.monotonic(); stats=collections.Counter()
 if inp.stat().st_size!=RELEASE['expected_gzip_size']:raise ValueError('not full frozen English gzip length')
 with inp.open('rb') as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
 if expect_sha and digest!=expect_sha:raise ValueError('unexpected gzip SHA')
 tmp=out.with_suffix('.partial.sqlite'); db=sqlite3.connect(tmp)
 db.executescript('''PRAGMA journal_mode=OFF; PRAGMA synchronous=OFF; PRAGMA temp_store=FILE;
 PRAGMA cache_size=-30000;
 DROP TABLE IF EXISTS entries;DROP TABLE IF EXISTS relations;DROP TABLE IF EXISTS meta;
 CREATE TABLE entries(word TEXT NOT NULL,upos TEXT NOT NULL,dict_pos TEXT NOT NULL,class TEXT NOT NULL,register TEXT NOT NULL,source_line INTEGER NOT NULL);
 CREATE TABLE relations(word TEXT NOT NULL,upos TEXT NOT NULL,kind TEXT NOT NULL,target TEXT NOT NULL,source_line INTEGER NOT NULL);
 CREATE TABLE meta(key TEXT PRIMARY KEY,value TEXT NOT NULL);''')
 pending=[];links=[]
 def flush():
  db.executemany('INSERT INTO entries VALUES (?,?,?,?,?,?)',pending);pending.clear()
  db.executemany('INSERT INTO relations VALUES (?,?,?,?,?)',links);links.clear();db.commit()
 opener=gzip.open
 with opener(inp,'rb') as stream:
  for i,line in enumerate(stream,1):
   stats['jsonl_records']+=1
   try:o=json.loads(line)
   except (ValueError,TypeError):raise ValueError(f'bad JSONL at line {i}')
   if not isinstance(o,dict):raise ValueError(f'not an object at line {i}')
   for row,rel in generate(o,i,stats):pending.append(row);links.extend(rel)
   if len(pending)>=16000:flush()
 flush()
 db.executescript('''CREATE INDEX by_exact_word ON entries(word);
 CREATE INDEX relations_by_word ON relations(word);
 CREATE VIEW exact_headwords AS SELECT word,upos,count(*) AS observed_records,min(source_line) AS source_line FROM entries
 WHERE instr(','||class||',',',lexical,')>0 AND instr(','||class||',',',proper,')=0
 AND instr(','||class||',',',short,')=0 AND instr(','||class||',',',redirect,')=0
 GROUP BY word,upos;
 CREATE VIEW ambiguity AS SELECT word,count(*) AS upos_count FROM exact_headwords GROUP BY word;''')
 for field in ('entries','relations','exact_headwords'):
  stats['stored_'+field]=db.execute('SELECT count(*) FROM '+field).fetchone()[0]
 for label,sql in [
  ('simple_exact_surfaces','SELECT count(DISTINCT word) FROM entries'),
  ('lexical_exact_surfaces','SELECT count(*) FROM ambiguity'),
  ('one_upos_surface','SELECT count(*) FROM ambiguity WHERE upos_count=1'),
  ('many_upos_surface','SELECT count(*) FROM ambiguity WHERE upos_count>1'),
  ('form_attested_only_surface','SELECT count(DISTINCT e.word) FROM entries e WHERE instr(\',\'||e.class||\',\',\',form,\')>0 AND NOT EXISTS(SELECT 1 FROM entries h WHERE h.word=e.word AND instr(\',\'||h.class||\',\',\',lexical,\')>0)')]:
  stats[label]=db.execute(sql).fetchone()[0]
 meta=RELEASE|{'source_sha256':digest,'source_bytes':inp.stat().st_size}
 db.executemany('INSERT INTO meta VALUES (?,?)',[(k,json.dumps(v,ensure_ascii=False,sort_keys=True)) for k,v in sorted(meta.items())]);db.commit()
 if db.execute('pragma quick_check').fetchone()[0]!='ok':raise ValueError('SQLite quick_check failed')
 db.close(); os.replace(tmp,out)
 with out.open('rb') as f: outsha=hashlib.file_digest(f,'sha256').hexdigest()
 dt=time.monotonic()-tic
 info={'source':meta,'schema':'kaikki-exact-en-upos-1','counts':dict(stats),'sqlite_sha256':outsha,'sqlite_bytes':out.stat().st_size,'python_wall_seconds':round(dt,2),'pipeline_MiB_per_sec_compressed':round(inp.stat().st_size/1048576/dt,3)}
 receipt.write_text(json.dumps(info,ensure_ascii=False,indent=2,sort_keys=True)+'\n');print(json.dumps(info,ensure_ascii=False))

def lookup(db,w):
 q=norm(w)
 e=db.execute('SELECT upos,dict_pos,class,register,source_line FROM entries WHERE word=? ORDER BY source_line',(q,)).fetchall()
 r=db.execute('SELECT DISTINCT upos,kind,target FROM relations WHERE word=? ORDER BY upos,kind,target',(q,)).fetchall()
 parts=sorted({x[0] for x in e if 'lexical' in x[2].split(',')})
 seen=sorted({c for x in e for c in x[2].split(',')})
 flags=sorted({c for x in e for c in x[3].split(',') if c})
 if len(parts)>1 or (parts and ('proper' in seen or 'short' in seen or 'unmapped_pos' in seen or 'auxiliary_usage' in seen)):
  status='ambiguous_context_required'
 elif len(parts)==1:
  status='attested_distinct_lexical_headword'
 elif 'form' in seen or 'alternate' in seen:
  status='variant_or_inflection_not_headword'
 elif e:status='not_sufficiently_attested_as_lexical'
 else:status='unknown_keep_unconfirmed'
 return dict(word=w,status=status,upos=parts,classes=seen,register=flags,relations=r[:50],source_rows=[x[-1] for x in e[:50]],source_url='https://en.wiktionary.org/wiki/'+quote(q,safe='')+'#English')
def profile(inp,out):
 q=sqlite3.connect(f'file:{inp}?mode=ro',uri=True)
 tests='means mean be have done write written wrote think thought saw seen rose rise falls leaves leaf left fine like well read found founds cost learnt learned spelt spelled axes ran running data datum analyse analyze colour color defence defense cafe café ain’t gonna humour favor NCO NCOs API APIs Professor Picasso Picassoist Portz-Bihan clickwrap Virgin captain Capt Dr US us ORCID proper_noun blå'.split()
 report=[lookup(q,w) for w in tests]
 out.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
 print(json.dumps({'diagnostics':len(report),'statuses':dict(collections.Counter(x['status'] for x in report)),'fixture_words':['means','saw','rose','like','well','data','analyse','analyze','learnt','learned']}))

if __name__=='__main__':
 p=argparse.ArgumentParser();sub=p.add_subparsers(dest='mode',required=True)
 b=sub.add_parser('build');b.add_argument('input',type=Path);b.add_argument('output',type=Path);b.add_argument('receipt',type=Path);b.add_argument('--expect-sha256')
 c=sub.add_parser('profile');c.add_argument('input',type=Path);c.add_argument('output',type=Path)
 a=p.parse_args()
 if a.mode=='build':make(a.input,a.output,a.receipt,a.expect_sha256)
 else:profile(a.input,a.output)
