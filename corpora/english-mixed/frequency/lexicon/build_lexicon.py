
import argparse, csv, hashlib, io, json, os, re, sqlite3, unicodedata, zipfile
from pathlib import Path
from collections import Counter
import zstandard as z
BASE=Path(__file__).parent
MAP={'n':'NOUN','v':'VERB','a':'ADJ','s':'ADJ','r':'ADV'}
UM={'N':'NOUN','V':'VERB','ADJ':'ADJ','ADV':'ADV'}
FUNC={'AUX','DET','PRON','PART','ADP','CCONJ','SCONJ','INTJ'}
INGROUP={'NOUN','VERB','ADJ','ADV'}
OTHER={'PROPN','NUM','X','PUNCT','SYM'}
NAMES={'oewn2025':'CC BY 4.0','unimorph':'CC BY-SA 3.0','ewt218':'CC BY-SA 4.0'}
def nfc(s):return unicodedata.normalize('NFC',s)
def sha(f):
 with f.open('rb') as r:return hashlib.file_digest(r,'sha256').hexdigest()
def valid(s):
 return bool(s and s.strip()==s and len(s)<=300 and all(ord(c)>=32 and ord(c)!=127 and unicodedata.category(c) not in ('Cs','Cf') for c in s))
def lane(lemma,upos):
 if upos in OTHER:return upos.lower()
 if any(x.isspace() for x in lemma):return 'multiword'
 if upos in FUNC:return 'function'
 if any(c.isupper() for c in lemma):return 'cased'
 if any(c.isdigit() for c in lemma):return 'numeric_mixed'
 return 'lexical'
def establish(path,um,ewt,output):
 output.mkdir(exist_ok=True,parents=True)
 dbfile=output/'english-evidence.sqlite';tmp=dbfile.with_suffix('.tmp')
 if tmp.exists():tmp.unlink()
 db=sqlite3.connect(tmp);db.executescript("""
 PRAGMA journal_mode=OFF;
 PRAGMA synchronous=OFF;
 CREATE TABLE headwords(lemma TEXT,upos TEXT,source TEXT,source_id TEXT,layer TEXT,evidence_class TEXT,PRIMARY KEY(lemma,upos,source,source_id)) WITHOUT ROWID;
 CREATE TABLE inflections(surface TEXT,lemma TEXT,upos TEXT,features TEXT,source TEXT,source_id TEXT,layer TEXT,evidence_class TEXT,PRIMARY KEY(surface,lemma,upos,features,source)) WITHOUT ROWID;
 CREATE TABLE excluded(rawpos TEXT,source TEXT,reason TEXT,n INTEGER);
 CREATE TABLE licenses(source TEXT PRIMARY KEY,license TEXT,version TEXT,url TEXT,inputs_json TEXT);
 """)
 drops=Counter(); sources={}
 good=set()
 def head(l,p,s,key,ev):
  if not valid(l):drops[(p,s,'invalid_lemma')]+=1;return
  layer=lane(l,p)
  db.execute('INSERT OR IGNORE INTO headwords VALUES(?,?,?,?,?,?)',(l,p,s,key,layer,ev))
  if s=='oewn2025' and layer=='lexical':good.add((l,p))
 def form(f,l,p,feat,s,key,ev):
  if not valid(f) or not valid(l):drops[(p,s,'invalid_form_or_lemma')]+=1;return
  c=lane(l,p)
  if c=='lexical' and any(x.isspace() for x in f):c='multiword_form'
  db.execute('INSERT OR IGNORE INTO inflections VALUES(?,?,?,?,?,?,?,?)',(f,l,p,feat,s,key,c,ev))
 with zipfile.ZipFile(path) as zi:
  for name in sorted(i for i in zi.namelist() if re.search(r'(?:^|/)entries-[^/]+\.json$',i)):
   for lemma,pp in sorted(json.load(zi.open(name)).items()):
    for pos,row in sorted(pp.items()):
     if pos not in MAP:drops[(pos,'oewn2025','unsupported_pos')]+=1;continue
     lex=nfc(lemma);up=MAP[pos]
     senses=sorted(set(x.get('id','') for x in row.get('sense',[]) if x.get('id')))
     if not senses:drops[(pos,'oewn2025','no_sense_ids')]+=1;continue
     head(lex,up,'oewn2025','|'.join(senses),'dictionary_headword')
     for ff in row.get('form',[]):
      f=ff if isinstance(ff,str) else ff.get('value') or ff.get('writtenForm')
      if f:form(nfc(f),lex,up,'source_form_unspecified','oewn2025','|'.join(senses),'source_form_not_inflection')
 sources['oewn2025']=('2025','https://en-word.net/downloads',{path.name:sha(path)})
 ewtpairs=set()
 if ewt:
  efiles=sorted(ewt.glob('en_ewt-ud-*.conllu')) if ewt.is_dir() else []
  if not efiles:raise ValueError('missing EWT splits')
  seen={}
  for fi in efiles:
   sid=None
   for ln,row in enumerate(fi.open(encoding='utf-8'),1):
    if row.startswith('# sent_id = '):sid=row.strip()[12:]
    if row.startswith('#'):continue
    a=row.rstrip('\n').split('\t')
    if len(a)!=10 or not a[0].isdigit():continue
    tok,lemma,pos,feat=a[1:4]+[a[5]]
    if pos not in FUNC|INGROUP|OTHER or lemma=='_':continue
    feats=set(feat.split('|')); misc=set(a[9].split('|'))
    if 'Typo=Yes' in feats or any(k.startswith('CorrectForm=') for k in misc):drops[(pos,'ewt218','annotated_typo_not_inflection')]+=1;continue
    if 'Foreign=Yes' in feats or any(k.startswith('Lang=') and k!='Lang=en' for k in misc):drops[(pos,'ewt218','foreign_material')]+=1;continue
    if 'Abbr=Yes' in feats and tok!=lemma:drops[(pos,'ewt218','abbreviation_not_inflection')]+=1;continue
    lemma=nfc(lemma);tok=nfc(tok);key=(tok,lemma,pos,feat)
    if not valid(tok) or not valid(lemma):continue
    value=seen.setdefault(key,[0,f'{fi.name}:{sid or ln}:{a[0]}'])
    value[0]+=1
  for (f,l,p,b),(cnt,key) in sorted(seen.items()):
   ep='attested_function' if p in FUNC else ('attested_nonlexical' if p in OTHER else 'attested_lexical')
   form(f,l,p,b,'ewt218',f'{key};count={cnt}',ep)
   if p not in OTHER:head(l,p,'ewt218',f'{key};surface={f};count={cnt}',ep)
   if p in INGROUP:ewtpairs.add((f,l,p))
  sources['ewt218']=('r2.18','https://universaldependencies.org/treebanks/en_ewt/index.html',{fi.name:sha(fi) for fi in efiles})
 if um:
  with um.open(encoding='utf-8') as rd:
   for ln,row in enumerate(rd,1):
    a=row.rstrip('\n').split('\t')
    if len(a)!=3:drops[('', 'unimorph','malformed_line')]+=1;continue
    l,f,b=nfc(a[0]),nfc(a[1]),a[2].strip();pos=b.split(';')[0]
    if pos not in UM:drops[(pos,'unimorph','unsupported_pos')]+=1;continue
    if not valid(l) or not valid(f) or not valid(b):drops[(pos,'unimorph','invalid_record')]+=1;continue
    p=UM[pos]
    ev='attested_and_paradigm' if (f,l,p) in ewtpairs else 'paradigm_confirmed_headword' if (l,p) in good else 'paradigm_only'
    form(f,l,p,b,'unimorph',str(ln),ev)
    if (l,p) not in good and f==l:head(l,p,'unimorph',str(ln),'paradigm_candidate')
  sources['unimorph']=('66e0e9e8e2dcd196da081a25a48e5c1fe3d8b49b','https://github.com/unimorph/eng/tree/66e0e9e8e2dcd196da081a25a48e5c1fe3d8b49b',{um.name:sha(um)})
 db.executemany('INSERT INTO excluded VALUES(?,?,?,?)',[(a,b,c,n) for (a,b,c),n in sorted(drops.items())])
 db.executemany('INSERT INTO licenses VALUES(?,?,?,?,?)',[(s,NAMES[s],v,u,json.dumps(f,sort_keys=True)) for s,(v,u,f) in sorted(sources.items())])
 db.execute('CREATE INDEX inflect_lemma ON inflections(lemma,upos)')
 db.execute('CREATE INDEX head_layer ON headwords(layer,lemma,upos)')
 db.commit()
 assert db.execute('PRAGMA integrity_check').fetchone()==('ok',)
 stats={'inputs':sources,'headwords':db.execute('SELECT source,layer,evidence_class,count(*),count(DISTINCT lemma) FROM headwords GROUP BY 1,2,3 ORDER BY 1,2,3').fetchall(),'inflections':db.execute('SELECT source,layer,evidence_class,count(*),count(DISTINCT surface) FROM inflections GROUP BY 1,2,3 ORDER BY 1,2,3').fetchall(),'excluded':db.execute('SELECT * FROM excluded').fetchall(),'files':{}}
 for s in sorted(sources):
  for table in ('headwords','inflections'):
   out=output/f'{table}.{s}.tsv.zst'
   cur=db.execute(f'SELECT * FROM {table} WHERE source=? ORDER BY '+('lemma,upos,source_id' if table=='headwords' else 'surface,lemma,upos,features'),(s,))
   with z.open(out,'wt',encoding='utf-8',cctx=z.ZstdCompressor(level=7)) as o:
    w=csv.writer(o,delimiter='\t',lineterminator='\n');w.writerow([i[0] for i in cur.description]);w.writerows(cur)
   stats['files'][out.name]={'bytes':out.stat().st_size,'sha256':sha(out)}
 db.close();os.replace(tmp,dbfile)
 stats['files'][dbfile.name]={'bytes':dbfile.stat().st_size,'sha256':sha(dbfile)}
 (output/'stats.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2,sort_keys=True)+'\n')
 print(json.dumps({k:v for k,v in stats.items() if k!='inputs'},ensure_ascii=False))
def query(dbfile,lemma=None,surface=None,upos=None):
 uri=dbfile.resolve().as_uri()+'?mode=ro'
 db=sqlite3.connect(uri,uri=True);db.row_factory=sqlite3.Row
 ans={}
 for table,field,val in (('headwords','lemma',lemma),('inflections','surface',surface)):
  if val is None:continue
  sql=f'SELECT * FROM {table} WHERE {field}=?';ab=[nfc(val)]
  if lemma is not None and field!='lemma':sql+=' AND lemma=?';ab.append(nfc(lemma))
  if upos:sql+=' AND upos=?';ab.append(upos)
  ans[table]=[dict(r) for r in db.execute(sql+' ORDER BY 1,2,3,4',ab)]
 db.close();return ans
def main():
 p=argparse.ArgumentParser()
 p.add_argument('mode',choices=('build','contains'));p.add_argument('--path',type=Path,default=BASE/'oewn2025.zip')
 p.add_argument('--unimorph',type=Path);p.add_argument('--ewt',type=Path);p.add_argument('--output',type=Path,default=BASE/'output');p.add_argument('--lemma');p.add_argument('--surface');p.add_argument('--upos')
 a=p.parse_args()
 if a.mode=='build':establish(a.path,a.unimorph,a.ewt,a.output)
 else: print(json.dumps(query(a.output/'english-evidence.sqlite',a.lemma,a.surface,a.upos),ensure_ascii=False,indent=2))
if __name__=='__main__':main()

