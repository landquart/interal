"""Private review registry. No change to source indexes. Python standard library only."""
import argparse,csv,hashlib,json,math,os,sqlite3
from pathlib import Path
D423='1df6d03c782303455a531fc36cc3baf27cb9a743efb2301fe78a51e832501925'
GUARD='de4eee4aa2159e9519e6ca0d54aee8f4c24a009fc5a6cc7a3bccde6b32f5ade5'
def sha(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def ro(p):return sqlite3.connect(Path(p).resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
def build(source,guard,out,overlay=None):
 if sha(source)!=D423 or sha(guard)!=GUARD:raise ValueError('Source revision mismatch')
 out=Path(out);tmp=out.with_suffix('.building')
 if out.exists() or tmp.exists():raise FileExistsError('Use a fresh destination')
 s=ro(source);c=sqlite3.connect(tmp)
 try:
  c.executescript(Path(__file__).with_name('schema.sql').read_text());c.executemany('insert into target values (?,?,?)',s.execute('select id,form,target from family order by id'))
  # Written methodological counterexample, not a verdict of absence in the entire POS.
  loc=c.execute("select id from target where form='loc' AND meaning='место'").fetchone()
  if loc:
   c.execute("insert into evidence values ('method:p27:loc','Методология корпуса, PDF 2026-12-25, с. 27','локализовать denotes an action derived from place, not place itself')")
   c.execute("insert into element_review values (?,'root','method:p27:loc')",loc)
   c.execute("insert into reading values ('method:ru:loc:localize',?,'ru','V','локализовать','локализовать','место')",loc)
   c.execute("insert into check_fact values ('method:ru:loc:localize','equivalent_forward',0,'method:p27:loc')")
  c.execute('create table original_national(census_id text,slot integer,family text,lang text,record_status text,model text,pos text,disposition text,reading_id text,primary key(census_id,slot))')
  c.executemany('insert into original_national values (?,?,?,?,?,?,?,?,?)',s.execute('select n.census_id,n.slot,n.family,n.language,n.status,n.model,r.pos,o.disposition,r.dictionary_id from national n left join national_reading r using(census_id,slot) left join scope_overlay o using(census_id,slot)'))
  rows=s.execute("select id,family,language,word,sense,lexeme,model,gloss from catalogue where kind='binding' order by id");c.executemany('insert into binding values (?,?,?,?,?,?,?,?)',rows)
  c.executemany('insert into historical_lead values (?,?,?,?,?,?,?,?,?)',s.execute("select l.id,l.family,l.spelling,l.label_language,l.pos,l.old_role,b.family,b.correction,d.working_status from legacy180_row l left join et11_bridge b on b.original_id=l.id left join et11_family_directory d on d.family=b.family where l.old_role='базовая форма (кандидат)' order by l.id"))
  with open(guard) as f:
   for x in csv.DictReader(f,delimiter='\t'):
    if (x['documented_paradigm'],x['only_generated_crossing_path'],x['already_in_authorized_reference'])==('True','True','False'):c.execute('insert into weak_path values (?,?,?,?,?)',(x['language'],x['family'],x['lemma_id'],x['word'],x['dictionary_base']))
  if overlay:
   # Only reviewed statements, no arbitrary SQL or executable input.
   permitted={'evidence':3,'element_review':3,'reading':7,'check_fact':4,'pos_target':4,'applicability':5,'absence':4,'support':4}
   package=json.loads(Path(overlay).read_text())
   for table in package:
    if table not in permitted and table not in ('sense_frequency','samples'):raise ValueError(table)
   for table in permitted:
    records=package.get(table,[])
    if table not in permitted:raise ValueError(table)
    c.executemany('insert into '+table+' values ('+','.join(['?']*permitted[table])+')',records)
   for row in package.get('sense_frequency',[]):
    if len(row)!=7 or row[2]=='wilson_sample':raise ValueError('Supply dated population, direct sense bounds and evidence; use samples for Wilson')
    # Six SQL fields + separate nonempty comparable-population explanation, persisted in evidence.
    rid,pop,method,lo,hi,ev,scope=row
    if not scope or not pop or not all(math.isfinite(x) for x in (lo,hi)):raise ValueError('Unspecified frequency scope')
    c.execute('insert into sense_frequency values (?,?,?,?,?,?)',(rid,pop,method,lo,hi,ev))
    c.execute('insert into population_scope values (?,?)',(rid,scope))
   for rid,pop,pos_ipm,k,n,ev,scope in package.get('samples',[]):
    if not scope or not pop:raise ValueError('Document same population, POS and period')
    sampled(c,rid,pop,pos_ipm,k,n,ev)
    c.execute('insert into population_scope values (?,?)',(rid,scope))
  counts=[c.execute('select count(*) from '+t).fetchone()[0] for t in ('binding','historical_lead','weak_path')]
  if counts!=[8188,697,4329] or c.execute('pragma foreign_key_check').fetchall():raise ValueError(counts)
  if set(c.execute('select id,sense,model from binding'))!=set(s.execute("select id,sense,model from catalogue where kind='binding'")):raise ValueError('Membership mismatch')
  c.commit()
  if c.execute('pragma integrity_check').fetchone()!=('ok',):raise ValueError('integrity')
 finally:c.close();s.close()
 os.rename(tmp,out);return counts
def sampled(c,id,population,pos_ipm,k,n,evidence):
 if not isinstance(n,int) or not isinstance(k,int) or not 0<=k<=n or n==0 or not math.isfinite(pos_ipm) or not 0<=pos_ipm<=1e6:raise ValueError('Invalid sample')
 z=1.96;p=k/n;a=1+z*z/n;center=(p+z*z/(2*n))/a;half=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/a
 with c:
  c.execute("insert into sense_frequency values (?,?,'wilson_sample',?,?,?)",(id,population,max(0,center-half)*pos_ipm,min(1,center+half)*pos_ipm,evidence))
  c.execute('insert into sample values (?,?,?,?)',(id,pos_ipm,k,n))
def route(c,f,l):
 if not c.execute('select 1 from target where id=?',(f,)).fetchone() or not c.execute('select 1 from language where id=?',(l,)).fetchone():raise ValueError('Unknown family or language')
 t=c.execute('select element from element_review where family=?',(f,)).fetchone()
 status=(c.execute('select status from chains where family=? and lang=?',(f,l)).fetchone() or ('unresolved',))[0] if t==('root',) else ('not_applicable' if t==('preposition',) else 'element_unreviewed')
 rows=[dict(zip(('id','word','sense','lexeme','model','gloss'),r)) for r in c.execute('select id,word,sense,lexeme,model,gloss from binding where family=? and lang=? order by id',(f,l))]
 return {'family':f,'language':l,'status':status,'registry':rows,'primary_readings':list(c.execute('select id,word,pos,decision,sense,target_sense from primary_result where family=? and lang=?',(f,l))),'eligible_for_search':[] if status in ('primary_complete','no_associative_support','conflict') else rows,'confirmed_chain_members':rows if status=='associative' else [],'scope':'registered structural evidence; not a decision of representativeness'}
def hybrid(c,f):
 if c.execute('select element from element_review where family=?',(f,)).fetchone()!=('root',):return 'not_evaluated'
 states=[x[0] for x in c.execute('select status from chains where family=?',(f,))]
 if 'conflict' in states:return 'conflict'
 if states.count('primary_complete')>=4 and 'associative' in states:return 'structural_gate_met_check_derivative_at_calculation'
 if states.count('primary_complete')+states.count('unresolved')<4 or not any(x in ('associative','search_support','unresolved') for x in states):return 'structural_gate_not_met'
 return 'unresolved'
def annotate(c,lang,fid,lemma_id,word,path_type,path_source):
 if (path_type,path_source)!=('compound_morphology','candidate_index'):return None
 r=c.execute('select base from weak_path where lang=? and family=? and lemma_id=? and word=?',(lang,fid,lemma_id,word)).fetchone()
 return {'strength':'hypothesis','only_for_documented_inflected_reading':True,'dictionary_base':r[0],'preserve_other_readings':True} if r else None
if __name__=='__main__':
 p=argparse.ArgumentParser();sp=p.add_subparsers(dest='cmd',required=True)
 for name,args in [('build',['source','guard','out']),('route',['db','family','lang']),('hybrid',['db','family']),('annotate',['db','lang','family','lemma_id','word','path_type','path_source'])]:
  q=sp.add_parser(name)
  for a in args:q.add_argument(a)
 sp.choices['build'].add_argument('--overlay');a=p.parse_args()
 if a.cmd=='build':print(build(a.source,a.guard,a.out,a.overlay))
 else:
  c=ro(a.db);print(json.dumps({'route':lambda:route(c,a.family,a.lang),'hybrid':lambda:hybrid(c,a.family),'annotate':lambda:annotate(c,a.lang,a.family,a.lemma_id,a.word,a.path_type,a.path_source)}[a.cmd](),ensure_ascii=False))
