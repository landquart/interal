"""Rebuild the accessible native project index from pinned published checkpoints.
Not a reconstruction of private corpora or absent private SQLite fields.
Input files are the publicly published project records; no source decisions re-evaluated.
"""
import argparse, collections, csv, hashlib, json, pathlib, shutil, sqlite3
from family_primary import sid
from step1_examples import E
from discovery import DATA
from complete_screen import SEM
from expand_nonids import S
from extend_from_native import K, CA
from italian_primary import D
from strict_extensions import Q

HERE=pathlib.Path(__file__).resolve().parent
PINS={'d423-reference.sqlite':'1df6d03c782303455a531fc36cc3baf27cb9a743efb2301fe78a51e832501925','restored/project-index.sqlite':'b3dda52e13ca7078bfc768c4e3ed95c4d182ac5ba4bd7e2c7a8890b3b50e356a','d427-r13.sqlite':'8cc87b06b68dbfc52e1a5490d13ed6e3b28bf1d25d5d9d42c4cd5f9d9134990b','r28.sqlite':'89b3ed1bbab9de14bf9e4dd0a36e76ead7322553e70f528e4a921052eb67d389','eng.derivational.v1.tsv':'5920edacc1888b14464fc5cd96beea0a721221d56d1dc0e49de22f4c7c537c50'}
def js(v): return json.dumps(v,ensure_ascii=False)
def load(p): return json.loads((HERE/p).read_text(encoding='utf-8'))
def digest(p):
 with p.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def q(n): return '"'+n.replace('"','""')+'"'
def main(out):
 for n,sha in PINS.items():
  if digest(HERE/n)!=sha: raise ValueError(f'pinned input mismatch: {n}')
 out=pathlib.Path(out)
 with out.open('xb') as f,(HERE/'d423-reference.sqlite').open('rb') as src: shutil.copyfileobj(src,f)
 c=sqlite3.connect(out.resolve().as_uri(),uri=True);c.row_factory=sqlite3.Row;c.execute('pragma foreign_keys=on');c.execute('begin immediate')
 for alias,file in [('ref','d423-reference.sqlite'),('pub','restored/project-index.sqlite'),('r13','d427-r13.sqlite'),('r28','r28.sqlite')]:
  c.execute('attach ? as '+alias,((HERE/file).resolve().as_uri()+'?mode=ro&immutable=1',))
 c.execute('create table recovery_binding_receipt(id text primary key, revision text not null, family text references family, language text not null, word text not null, sense text not null, model text not null, first_component text, native_entry_restored integer not null, note text not null)')
 c.execute('create table recovery_primary_receipt(member text primary key, family text references family, language text, lemma text, scope text, source text, lower_ipm real, source_ref text)')
 c.execute('create table primary_operand_scope(member text not null, family text references family,language text,scope text,part text, primary key(member,family,language,scope,part)) without rowid')
 c.execute('create table recovery_missing(revision text primary key,expected_count integer,reason text)')
 c.execute('create table recovery_source_pin(file text primary key,sha256 text)')
 for n in list(PINS)+['family-members-r2.json','step1-records.json','discovery-records.json','r6-records.json','r7-records.json','r8-records.json','step1_examples.py','discovery.py','complete_screen.py','expand_nonids.py','extend_from_native.py','italian_primary.py','strict_extensions.py']:
  c.execute('insert into recovery_source_pin values(?,?)',(n,digest(HERE/n)))
 def family(f,form,target,origin):
  c.execute('insert into family values(?,?,?,?)',(f,form,target,origin))
 def model(m,f,l):
  c.execute('insert or ignore into model values(?,?,?)',(m,f,l));assert tuple(c.execute('select family,language from model where id=?',(m,)).fetchone())==(f,l)
 def binding(rev,i,f,l,w,s,m,af,lex,chain,notes='restored_from_public_records'):
  model(m,f,l)
  if lex is not None:
   assert not c.execute('select 1 from entry where id=?',(i,)).fetchone()
   c.execute('insert into entry values(?,?,?,?,?,?,?,?,?,?)',(i,m,lex,s,w,None,'D425:scoped_derivative' if rev=='R2' else (notes if rev=='R3' else 'step1_reading_trace'),m,af,js(chain) if chain else None))
  c.execute('insert into recovery_binding_receipt values(?,?,?,?,?,?,?,?,?,?)',(i,rev,f,l,w,s,m,af,int(lex is not None),notes))
 def primary(i,f,l,w,pos,s,lex,source,floor=None,source_ref=None):
  assert not c.execute('select 1 from history where id=?',(i,)).fetchone()
  c.execute("insert into history(id,family,language,lexeme,word,pos,sense,role,disposition) values(?,?,?,?,?,?,?,'primary','verified_primary_scope')",(i,f,l,lex,w,pos,s))
  c.execute('insert into recovery_primary_receipt values(?,?,?,?,?,?,?,?)',(i,f,l,w,s,source,floor,source_ref))
 # Recover every supported baseline primary directly from the published project register.
 for r in c.execute("select * from pub.primary_record where evidence='supported' order by id").fetchall():
  s,=json.loads(r['proof_scope']);i='primary:'+r['id'];primary(i,r['family'],r['lang'],r['word'],r['pos'],s,'primary-lexeme:'+r['id'],'D426/current_primary_v2',source_ref=r['id'])
 for r in c.execute('select * from pub.national_chain order by family,language,scope').fetchall():
  for pos,(k,s,src) in json.loads(r['operands']).items():
   i='primary:'+str(k);assert tuple(c.execute("select family,language,pos,sense from history where id=? and role='primary'",(i,)).fetchone())==(r['family'],r['language'],pos,s)
   c.execute('insert into primary_operand_scope values(?,?,?,?,?)',(i,r['family'],r['language'],r['scope'],pos))
 for i,f,l,w,lex,s,role,m,sc in load('family-members-r2.json'):
  if role=='primary':
   assert tuple(c.execute('select family,language,word,lexeme,sense from history where id=?',(i,)).fetchone())==(f,l,w,lex,s);continue
  # R2 documented this exact protected parent and the suffix -ly; no substitution across the two family models.
  parent,=c.execute('select * from entry where model=? and word=?',(m,'jurisdictional')).fetchall();assert w==parent['word']+'ly'
  binding('R2',i,f,l,w,s,m,parent['first_component'],lex,json.loads(parent['chain'])+[w])
 # Replay the R3 algorithm against the pinned R28 reading rows and exact MorphyNet SHA.
 # D426 public derivative_decision retains all fields of rg_scope used by this operation.
 pending={};examined=0
 for role,sql in Q.items():
  sql=sql.replace(' from ',' from r28.',1)
  for f,l,w,s,k in c.execute(sql):
   examined+=1
   pa=c.execute('select e.*,m.family,m.language from entry e join model m on e.model=m.id where e.id=? and m.family=? and m.language=?',(k,f,l)).fetchone()
   if not pa or not pa['chain'] or not pa['chain'].lstrip().startswith('[') or not pa['first_component']:continue
   ch=json.loads(pa['chain']);parent=pa['word']
   if len(ch)<2 or ch[-1]!=parent or not w.startswith(parent) or parent==w:continue
   if c.execute('select 1 from entry e join model m on e.model=m.id where m.family=? and m.language=? and e.word=?',(f,l,w)).fetchone():continue
   rr,=c.execute('select * from pub.derivative_decision where family=? and language=? and word=? and sense_identifier=? and role=?',(f,l,w,s,role)).fetchall()
   if l=='en':pending.setdefault((parent,w),[]).append((rr,pa,ch))
 def normpos(x):return {'J':'A','ADJ':'A','ADV':'R','NOUN':'N','VERB':'V'}.get(x.upper(),x.upper())
 checked=set()
 with (HERE/'eng.derivational.v1.tsv').open(encoding='utf-8') as src:
  for line in src:
   v=line.rstrip('\n').split('\t')
   if len(v)!=6:continue
   p,w,pp,cp,aff,side=v
   if (p,w) not in pending or side!='suffix' or p+aff!=w:continue
   for rr,pa,ch in pending[p,w]:
    ref=rr['project_ref'];s=rr['sense_identifier'];f=rr['family'];l=rr['language']
    if ref in checked or normpos(cp)!=normpos(rr['part_of_speech']):continue
    pos=c.execute("select part_of_speech from pub.derivative_decision where role='D423' and project_ref=?",(pa['id'],)).fetchone()
    if not pos or not pos[0] or normpos(pos[0])!=normpos(pp):continue
    i='D427:binding:'+sid(f,l,ref);lex='source-lexeme:'+sid(l,w,s)
    binding('R3',i,f,l,w,s,pa['model'],pa['first_component'],lex,ch+[w],ref);checked.add(ref)
 assert examined==428 and len(checked)==14,(examined,len(checked))
 for f,root,target in [('method:p28:atom','atom','атом'),('method:p28:test','test','тест')]:family(f,root,target,'documented_methodology_candidate_not_normative_selection')
 e={(root,l,w):(parent,pl,pi,cl,ci,aff) for root,l,parent,pl,pi,w,cl,ci,aff in E}
 for f,l,i,w,lex,s,m,af in load('step1-records.json')['entries']:
  parent,*_=e[f.split(':')[-1],l,w];binding('R4',i,f,l,w,s,m,af,lex,[parent,w])
 for root,(parent,ci,target,wn,latin,ms) in DATA.items():family('candidate:la:'+parent+':concepticon:'+ci,root,target,'input_candidate_not_normatively_standardized')
 d5={('candidate:la:'+parent+':concepticon:'+ci,l,w):(parent,latin,line) for root,(parent,ci,target,wn,latin,ms) in DATA.items() for l,w,line,slot,af in ms}
 for f,l,s,i,m,af in load('discovery-records.json')['new_native_entries']:
  w=s.split(':')[-1];parent,latin,line=d5[f,l,w];chain=[parent,latin,w] if latin and (l,w)!=('it','murale') else [parent,w]
  binding('R5',i,f,l,w,s,m,af,'source-lexeme:'+sid(l,w,line),chain)
 mid='method:primary-candidate:'+sid('method:p28:atom','fr','en-atome-fr-noun-GZkTsnLd');primary(mid,'method:p28:atom','fr','atome','noun','en-atome-fr-noun-GZkTsnLd','source-lexeme:'+sid('fr','atome',6332),'FMC',load('discovery-records.json')['frequency'][0][5],load('discovery-records.json')['frequency'][0][6]);c.execute('insert into primary_operand_scope values(?,?,?,?,?)',(mid,'method:p28:atom','fr','en-atome-fr-noun-GZkTsnLd','n'))
 # R6: full family/model IDs and reading records published; private article line and lexeme ID absent.
 r6=load('r6-records.json')['r6'];r6_targets={donor:(root,target,latin) for (donor,_,latin),(root,target,_) in SEM.items()}
 for f in sorted({x[1] for x in r6}):
  donor=f.split(':')[2];root,target,_=r6_targets[donor];family(f,root,target,'input_candidate_not_normatively_standardized')
 for i,f,l,w,s,m,af in r6:binding('R6',i,f,l,w,s,m,af,None,None,'Published binding preserved, but exact private lexeme identifier and article locator unavailable; do not invent an entry.')
 c.execute('insert into recovery_missing values(?,?,?)',('R6',12,'All exact published membership/model IDs preserved; article line/lexeme ID needed to replay native entry without substitution.'))
 d7={}
 for root,(donor,base,target,w,p,cs,ps,af,src,words) in S.items():
  f='candidate:la:'+base+':PWN30:'+ps;family(f,root,target,'source_defined_candidate_unstandardized')
  for l,cw,line in words:d7[f,l,cw]=(base,donor,line)
 for i,f,l,w,s,m,af in load('r7-records.json')['new_entry']:
  base,donor,line=d7[f,l,w];binding('R7',i,f,l,w,s,m,af,'source-lexeme:'+sid(l,w,line),[base,donor,w])
 for w,(f,line,scope,pop,ph,yes) in D.items():
  rec,=[r for r in load('r7-records.json')['new_primary'] if r[1]==f and r[4]==scope];mid=rec[0];primary(mid,f,'it',w,'noun',scope,'source-lexeme:'+sid('it',w,line),rec[5],rec[10],rec[11]);c.execute('insert into primary_operand_scope values(?,?,?,?,?)',(mid,f,'it',scope,'n'))
 # R8 native families and source-line identifiers from the original builder. No unpublished chain guessed.
 for f,root in c.execute('select id,form from r13.family').fetchall():
  ps=f.split(':')[-1];root2,target,_=next(v for (p,s),v in K.items() if p==ps);assert root==root2;family(f,root,target,'common_named_source_native_morphology_candidate_not_final_form')
 for i,f,l,w,s,m,af in load('r8-records.json')['added']:
  line,form=CA[l,w];assert form==af;binding('R8',i,f,l,w,s,m,af,'source-lexeme:'+sid(l,w,line),None,'Native entry ID, lexical ID, reading and model restored; private chain sequence not in published delta.')
 # R13 supplements retain every published table/row; the family table maps to the native family table, not a second registry.
 for r in c.execute("select name,sql from r13.sqlite_master where type='table' and name!='family' order by name").fetchall():
  n,ddl=r; dest='d427_r13_provenance' if n=='provenance' else n
  if n=='provenance':ddl=ddl.replace('CREATE TABLE provenance','CREATE TABLE d427_r13_provenance',1)
  c.execute(ddl);c.execute('insert into '+q(dest)+' select * from r13.'+q(n))
  assert c.execute('select count(*) from '+q(dest)).fetchone()[0]==c.execute('select count(*) from r13.'+q(n)).fetchone()[0]
 for n,ddl in c.execute("select name,sql from r13.sqlite_master where type='view' order by name").fetchall(): c.execute(ddl)
 for f,l,w,s,src,lo,verdict in c.execute("select * from d427_r11_primary_verdict where verdict='primary_verb_confirmed_for_this_scope' order by family,language").fetchall():
  assert lo>=0.5 and c.execute("select 1 from d427_r11_formal_review where family=? and language=? and lemma=? and scope=? and formal_status='admissible'",(f,l,w,s)).fetchone()
  # The R13 public supplement registered scoped verdicts, not native primary-member IDs. Mint one stable ID for the new native role, not for a derivative model.
  i='r13-primary:'+sid(f,l,w,s,'v');lex='r13-primary-lexeme:'+sid(l,w,'v',s)
  primary(i,f,l,w,'v',s,lex,src,lo,'d427_r11_primary_verdict')
 # Keep publicly licensed evidence projection byte-for-byte in the same file with source-prefixed names.
 for (n,) in c.execute("select name from pub.sqlite_master where type='table' order by name").fetchall():
  new='d426_public_'+n;c.execute('create table '+q(new)+' as select * from pub.'+q(n));assert c.execute('select count(*) from '+q(new)).fetchone()[0]==c.execute('select count(*) from pub.'+q(n)).fetchone()[0]
 # Catalogue and language summary get the documented primary role, remaining native schema unchanged.
 cat=c.execute("select sql from sqlite_master where name='catalogue'").fetchone()[0];c.execute('drop view catalogue');c.execute(cat+" union all select family,language,null,word,lexeme,sense,id,gloss,'primary' from history where role='primary'")
 fl=c.execute("select sql from sqlite_master where name='family_language'").fetchone()[0];c.execute('drop view family_language');c.execute(fl.replace('coalesce(bases,0) bases','coalesce(bases,0) bases, (select count(*) from history h where h.role=\'primary\' and h.family=f.id and h.language=l) primaries'))
 # Proven native membership IDs and contents must never disappear or change.
 for n in ['family','model','entry','history']:
  assert not c.execute('select * from ref.'+q(n)+' except select * from main.'+q(n)+' limit 1').fetchone(),n
 assert c.execute("select count(*) from family").fetchone()[0]==137
 assert c.execute("select count(*) from membership_register where kind='primary' and active=1 and model is null").fetchone()[0]==171
 assert c.execute("select count(*) from d427_r13_language_progress").fetchone()[0]==30
 assert not c.execute('pragma foreign_key_check').fetchall();assert c.execute('pragma integrity_check').fetchall()[0][0]=='ok'
 c.commit();report={n:c.execute('select count(*) from '+n).fetchone()[0] for n in ['family','model','entry','recovery_binding_receipt','primary_operand_scope','recovery_primary_receipt','d427_r13_language_progress']};report['sha256']=digest(out);report['unrestored_native_bindings']=8271-report['entry'];print(js(report));c.close()
if __name__=='__main__':
 parser=argparse.ArgumentParser();parser.add_argument('destination');args=parser.parse_args();main(args.destination)
