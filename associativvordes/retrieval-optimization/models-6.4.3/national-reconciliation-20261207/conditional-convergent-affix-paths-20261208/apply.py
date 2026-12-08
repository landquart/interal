"""Admit exact conditional formation evidence, without adding membership or changing rank."""
import argparse,collections,gzip,hashlib,itertools,json,re,shutil,sqlite3
from pathlib import Path
BASE='245d76bc625154509358ba20c81855fbf8eec7bef4bae423400fd1b65527e9b3'
QUEUE='e7d0122b8aa327d0102a73e3c3c5d4d781c61e6c896c0cf066e2db3b6a58c188'
METH='2870f54af9ace3200707fa967fe99b040da825e9eb5dbbeeb6db15b5022a3d4c'
T='stage643_conditional_exact_convergent_affix_paths_20261208'
def J(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def H(x):return hashlib.sha256(J(x).encode()).hexdigest()
def sha(p):
 with open(p,'rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
def req(ok,s):
 if not ok:raise ValueError(s)
def ro(p):return Path(p).resolve().as_uri()+'?immutable=1'
def exact_attachment(word,head,pre,etym):
 if pre=='-ness':return (word,head,etym)==('motiveness','motive','From motive + -ness.')
 if word=='seropositivity':return (head,pre,etym)==('positivity','sero-','From seropositive + -ity, or sero- + positivity.')
 if pre=='un-' and head=='valuable':return (word,etym)==('unvaluable','From un- + valuable. Piecewise doublet of invaluable.')
 if (word,head,pre,etym)==('microadventure','adventure','micro-','From micro- + adventure, popularized by Alastair Humphreys.'):return True
 return word==pre.rstrip('-')+head and re.fullmatch('From '+re.escape(pre)+r'(?: \([^\n]*?\))? \+ '+re.escape(head)+r'\.',etym) is not None
def build(base,queue,inputs):
 req((sha(base),sha(queue))==(BASE,QUEUE),'not the exact preceding conditional baseline')
 with gzip.open(queue,'rt')as f:rows=list(map(json.loads,f))
 req(len(rows)==76,'queue extent drift')
 D=json.loads(inputs.read_text()); hit=[]; remaining=[]; held=[]
 with sqlite3.connect(ro(base),uri=True)as c:
  rank=collections.defaultdict(list); archive=collections.defaultdict(list)
  for t,m,s in c.execute('select rank_table,model,payload from stage643_current_recorded_pool'):
   r=json.loads(s)
   for v in r['recorded_competitors']:
    if v[0]=='external':rank[t,r['language'],r['family'],v[1]].append((m,v))
  for t in ('stage643_owner_postroot_batch_model_split','stage643_owner_postroot_batch_model_split_history'):
   for m,s in c.execute('select legacy_model,payload from '+t):
    r=json.loads(s)
    if r['lane']!='cond' or r['legacy_model_survives']:continue
    for p in r['original_rank'].values():
     if not p:continue
     rp=json.loads(p[1]); k=rp['language'],rp['family']
     for v in rp['recorded_competitors']:
      if v[0]=='external':archive[*k,v[1]].append(m)
  supp={json.loads(s)['census_key'] for s, in c.execute('select payload from stage643_v163_supplementary_review')}
  previous=set()
  for t, in c.execute("select name from sqlite_schema where type='table' and name like 'stage643_conditional_exact_%'"):
   previous.update(i for i, in c.execute('select id from "'+t+'"'))
  for x in rows:
   fam=x['family'];ref=x['reference'];src=x['source'];k=x['census_key']+':'+str(src[2])
   key='en',fam,ref
   if k not in D:remaining.append(x);continue
   p=D[k]; d=p['child'];a=p['parent']
   pk=H([*key,src]);slot=x['slot']
   req((d['edition'],d['line'],d['slot'],d['raw_sha256'],d['source_sense_id'],d['word']+'\t'+d['pos'],d['glosses'])==(*src,ref,slot['glosses']),'changed exact source identity')
   req((a['edition'],p['family'],p['reference'])==(src[0],fam,ref) and exact_attachment(d['word'],a['word'],p['prefix'],d['equation']),'bad documented late attachment')
   s=c.execute('select m.payload,m.lexeme_id,m.sense_id,b.model_id from membership m join binding b on m.id=b.membership_id where m.id=?',(a['membership'],)).fetchone()
   req(s is not None,'missing membership early-formative witness')
   raw,lexeme,sense,model=s;m=json.loads(raw)
   req((H(m),m['family'],m['language'],m['word'],model,m['documented_first_component'])==(a['membership_sha256'],fam,'en',a['membership_head'],p['model'],a['first_component']),'historical anchor drift')
   req(a['historical_quote'] and a['attested_gloss'],'missing documentary anchor')
   evidence=a['bridge']
   signatures={
     'positivity': ('9147', 257424, 'noun', (0, 1), '-ivus', 'From positive + -ity.'), 'motive': ('737', 35357, 'adj', (0,), '-ivus', 'neuter of motivus')}
   mid,line,pos,slots,first,quote=signatures[a['word']]
   req((a['membership'],a['pos'],a['line'],a['first_component'],a['historical_quote'])==('et11:membership:'+mid,pos,line,first,quote) and a['source_pos_slot'] in slots and bool(evidence['archival_head']),'unsupported exact domain bridge')
   req(d['pos']=='noun','wrong child POS on nominalization')
   if d['word']=='seropositivity':
    z=evidence['convergence']
    req(z['paths']==[['positive','seropositive','seropositivity'],['positive','positivity','seropositivity']] and z['positive']['line']==24972 and z['seropositive']['line']==274599 and z['positive']['first_component']==a['first_component'] and z['sero_equation']=='From sero- + positive.' and z['positive_parent_equation']=='From positive + -ity.','alternative path metadata drift')
   elif d['word']=='motiveness':
    z=evidence['motion_neuter'];req(z['line']==35355 and z['head']=='motive' and z['relation']=='neuter of motivus','missing same-formative historic noun witness')
   req(bool(d['citation']['url']) and bool(d['citation']['semantic_witness']),'independent sense evidence absent')
   z=json.loads(c.execute('select payload from stage643_v163_reconciled_census where id=?',(x['census_key'],)).fetchone()[0])
   req((z['language'],z['family'],z['reference'])==key and z['slots'].count(slot)==1,'census drift')
   rs=[rank[t,*key] for t in ('stage643_model_rank','stage643_working_rank')]
   if (x['source_kind']!='primary' or x['prior_roles'] or z['all_prior_source_roles'] or z['supplementary_slots'] or x['census_key'] in supp
       or slot['status']!='undecided' or slot.get('holds') or slot.get('proofs') or pk in previous or archive[key]
       or any(v not in (None, model) for v in (slot.get('model'),slot.get('v156_structural_model'),(slot.get('conditional_formation') or {}).get('model')))
       or rs[0]!=rs[1] or bool(rs[0]) and (len(rs[0])!=1 or rs[0][0][0]!=model)):
    remaining.append(x);held.append((ref,src,'protected or incompatible recorded model'));continue
   hit.append((pk,dict(census_key=x['census_key'],source_kind='primary',source=src,language='en',family=fam,reference=ref,model=model,first_component=m['documented_first_component'],kind='exact_late_prefix_inherits_existing_first_formative',
    status='documented_formation_admission_separate',parent=dict(a,lexeme=lexeme,sense=sense),formation=d['equation'],
    interpretation=p['interpretation'],original_slot_sha256=H(slot),methodology_sha256=METH,rank_changed=False,membership_admitted=False,frequency_changed=False)))
 req(len(hit)+len(held)==len(D) and len(hit)==len(dict(hit)),'unmatched source claims')
 return sorted(hit),remaining,held
def audit(base,out,proofs):
 with sqlite3.connect(ro(out),uri=True)as c:
  c.execute('attach ? as anchor',(ro(base),))
  def sc(db):return dict(c.execute(f"select name,sql from {db}.sqlite_schema where name not like 'sqlite_%'"))
  old,new=sc('anchor'),sc('main');req(set(new)-set(old)=={T} and all(new[k]==v for k,v in old.items()),'schema drift')
  n=0
  for t, in c.execute("select name from anchor.sqlite_schema where type='table' and name not like 'sqlite_%'"):
   cols=c.execute('pragma anchor.table_info("'+t+'")').fetchall()
   order=','.join(str(i+1) for i in range(len(cols)))
   sql='select * from {}."'+t+'" order by '+order
   req(all(a==b for a,b in itertools.zip_longest(c.execute(sql.format('anchor')),c.execute(sql.format('main')))),'original table changed: '+t)
   n+=1
  req(dict(c.execute('select * from '+T))=={k:J(v)for k,v in proofs},'wrong scope output')
  req(c.execute('pragma quick_check').fetchall()==[('ok',)] and not c.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
 return n
def main():
 p=argparse.ArgumentParser()
 for a in ('base','queue','input'):p.add_argument('--'+a,type=Path,required=True)
 for a in ('out','audit','remainder'):p.add_argument('--'+a,type=Path)
 a=p.parse_args();h,q,held=build(a.base,a.queue,a.input)
 if a.out:
  tmp=a.out.with_suffix('.tmp');req(h and not a.out.exists() and not tmp.exists(),'nothing proved or output exists')
  shutil.copyfile(a.base,tmp)
  try:
   with sqlite3.connect(tmp)as c:
    c.execute('create table '+T+'(id text primary key,payload text not null) without rowid')
    c.executemany('insert into '+T+' values(?,?)',[(k,J(v))for k,v in h])
   tmp.replace(a.out)
  finally:tmp.unlink(missing_ok=True)
 if a.remainder:a.remainder.write_bytes(gzip.compress(''.join(J(x)+'\n'for x in q).encode(),9,mtime=0))
 print(J(dict(scope_count=len(h),proofs=dict(h),remaining=len(q),held=held,original_tables_validated=audit(a.base,a.audit,h) if a.audit else None,target_sha256=sha(a.out or a.audit) if a.out or a.audit else None)))
if __name__=='__main__':main()
