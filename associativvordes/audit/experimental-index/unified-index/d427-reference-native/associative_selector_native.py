"""Native SQLite adapter. Never equate presence in an approved reference with an automatically proved subclass."""
import json,re,hashlib
from associative_candidate_selector import LANGS,TH,matches_scope,option,select,valid_derivative
def oldcase(c,fid,root,meaning):
 native=c.execute('select 1 from reference140_family where native_family=?',(fid,)).fetchone();bg=c.execute('select verdict,source,analysis from root_boundary_gate where family_id=?',(fid,)).fetchone()
 tg=(re.search(r'PWN30:([0-9]{8}-[nv])$',fid)or re.search(r'(concepticon:[0-9]+)$',fid));t=tg.group(1) if tg else 'owner-defined:'+root
 proof='reference140_family:'+fid if native else (('root_boundary_gate:'+fid+'; '+bg[1]) if bg and bg[0] in ('pass','example') else None)
 case=dict(id=fid,target=t,boundary={'state':'pass' if proof else 'unknown','proof':proof},countries={l:{} for l in LANGS})
 if root=='inter' and native:case.update(non_root_kind='preposition',non_root_ref='Методология, p.25: inter explicitly a preposition; excluded from root-subtype test only, not from reference catalogue.')
 # Only exact-sense owner types. The existence of a lexical family is not a class label.
 for typ,u in c.execute('select method_type,source from documented_lexical_route where family_id=?',(fid,)):
  if typ in ('type1','type3'):case['earlier_type']={'type':int(typ[-1]),'exact_scope_ref':u}
 for l,state,why in c.execute('select lang,state,reason from national_derivative_gate where family_id=?',(fid,)):
  if state in ('full_primary_skip','not_full_proved'):
   case['countries'][l]['validated_national_certificate']={'state':'full' if state=='full_primary_skip' else 'nonfull','target':t,'ref':'national_derivative_gate:'+fid+':'+l+' '+why}
  if state!='not_full_proved':continue
  # Only independently reviewed positive national derivative sources. Do not blanket-approve a historical family member.
  obs=[]
  for mid,w,ref,comp,chain in c.execute('select e.id,e.word,e.gloss_source,e.first_component,e.chain from current_boundary_entry e join model m on e.model=m.id where m.family=? and m.language=?',(fid,l)):
   if mid.startswith(('r20:','r23:','r25:','r35:','r39:','r41:','r46:','r50:','r54:','r61:','r62:','r69:','r75:','selector:')) and all((ref,comp,chain)):
    obs.append(dict(id=mid,national_lexeme_ref=ref,etymology_ref=ref,preserved_base_ref=chain,relation_of_meanings_ref='entry:'+mid+':gloss plus attested relationship'))
  case['countries'][l]['derivatives']=obs
 return case
def result_fields(res):
 return (res['status'],res.get('full'),res.get('nonfull_with_derivative'),res.get('unknown_primary'),res.get('nonfull_requiring_derivative'))

def store_result(c,case,res,*,refresh=False):
 cid=case['id'];fields=result_fields(res)
 if refresh:
  c.execute('update candidate_selector_result set result=?,full=?,nonfull_with_derivative=?,primary_unknown=?,nonfull_derivative_check=? where candidate=?',(*fields,cid))
  c.execute('delete from candidate_selector_country where candidate=?',(cid,))
  c.execute('delete from candidate_selector_next_action where candidate=?',(cid,))
 else:
  c.execute('insert into candidate_selector_result values(?,?,?,?,?,?,?)',(cid,case['target'],*fields))
 for l,cn in res['countries'].items():
  c.execute('insert into candidate_selector_country values(?,?,?,?)',(cid,l,cn['state'],json.dumps(cn['operands'],sort_keys=True)))
 for act in res['actions']:
  l,job=act if isinstance(act,(list,tuple)) else ('',act);c.execute('insert into candidate_selector_next_action values(?,?,?)',(cid,l,job))
def admit(c,case,info):
 r=select(case)
 if r['status'] not in ('ordinary','hybrid'):return r,False
 fid=case['id'];t=case['target'];root=info['form'];sense=info['meaning']
 if c.execute('select 1 from family where id=?',(fid,)).fetchone():return r,False
 if c.execute('select 1 from current_boundary_eligible_family where form=?',(root,)).fetchone():raise ValueError('existing spelling: establish exact identity/homonym first, never add duplicate')
 if c.execute("select 1 from original180_family_audit where owner_disposition='author_excluded_archive_only' and (label=? or visible_spelling=?)",(root,root)).fetchone():raise ValueError('owner exclusion: explicit scope adjudication required')
 assert info.get('scope_proof') and info.get('discovery_proof') and case['boundary']['proof']
 c.execute('insert into candidate_method_preflight values(?,?,?,?)',(fid,info['scope_proof'],info['discovery_proof'],'proceed'))
 c.execute('insert into root_boundary_gate values(?,?,?,?,?,?)',(fid,root,sense,info['root_source'],'pass',case['boundary']['proof']))
 c.execute('insert into family values(?,?,?,?)',(fid,root,sense,'Evidence-selected potential '+r['status']+' candidate. Spelling is a working handle, no A/Pe or normative ratification.'))
 for l,d in r['countries'].items():
  rec=case['countries'][l];st={'full':'full_primary_skip','nonfull_with_derivative':'not_full_proved','nonfull_needs_derivative':'not_full_proved','nonfull_no_support':'not_full_proved','primary_unknown':'verify_primary_first'}[d['state']]
  if not matches_scope(rec,t,l):rec={}
  c.execute('insert into national_derivative_gate values(?,?,?,?)',(fid,l,st,json.dumps(dict(operands=rec.get('operands',{}),applicability=rec.get('pos_applicability_ref')),ensure_ascii=False,sort_keys=True)))
  # Positive primary words are members of the SAME family with an explicit role, even in a nonfull N+V country.
  for pn,operand in rec.get('operands',{}).items():
   if pn not in d['operands'] or not matches_scope(operand,t,l,pn):continue
   for op in operand.get('options',[]):
    if option(pn,op,target=t,lang=l)!='pass':continue
    pc=op.get('primary_member')
    if not pc or pc.get('scope')!=t or not matches_scope(pc,t,l,pn):raise ValueError('verified primary needs exact word/scope/source in native output')
    wid=pc['id'];c.execute("insert into history(id,family,language,lexeme,word,pos,sense,gloss,role,disposition) values(?,?,?,?,?,?,?,?,'primary','verified_primary_scope')",(wid,fid,l,pc['lexeme'],pc['word'],{'n':'noun','v':'verb'}[pn],pc['scope'],pc['meaning']))
    c.execute('insert into primary_operand_scope values(?,?,?,?,?)',(wid,fid,l,pc['scope'],pn));c.execute('insert into recovery_primary_receipt values(?,?,?,?,?,?,?,?)',(wid,fid,l,pc['word'],pc['scope'],pc['source'],pc['verified_lower_ipm'],pc['source_ref']));c.execute('insert or ignore into candidate_frequency_work_order values(?,?,?)',(fid,l,pc['word']))
  if st!='not_full_proved':continue
  for derv in rec.get('derivatives',[]):
   if not valid_derivative(derv,target=t,lang=l):continue
   j=info['entries'][derv['id']];md='selector:model:'+hashlib.sha256(json.dumps([fid,l,j['model']],ensure_ascii=False).encode()).hexdigest()[:24];c.execute('insert or ignore into model values(?,?,?)',(md,fid,l));c.execute('insert into entry values(?,?,?,?,?,?,?,?,?,?)',(derv['id'],md,j['lexeme'],j['sense'],j['word'],j['gloss'],derv['national_lexeme_ref'],md,j['model'],json.dumps(j['chain'],ensure_ascii=False)))
   c.execute('insert or ignore into candidate_frequency_work_order values(?,?,?)',(fid,l,j['word']))
 return r,True
