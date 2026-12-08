"""Apply source-scoped noun-compound proof records only to the exact conditional snapshot."""
import argparse,collections,gzip,json,re,shutil,sqlite3
from pathlib import Path
import apply_exact_suffix as common
from apply_exact_suffix import H,J,ro,req,sha,derived
T='stage643_conditional_exact_late_sensory_prefix_20261208'
B='d4aca0001c119a4b7af16dae792f3427f0690118d46068a79b0250e882dd0f1a'
Q='2124da710bedcc8bf10f508e9b5d12c9c804fcfdca13f864a3c18d798cb2972e'
def equation(ety,mod,base):
 s=[l.strip() for l in (ety or '').splitlines() if l.strip().startswith('From ')]
 return s[0] if len(s)==1 and re.fullmatch(r'From '+re.escape(mod)+r'(?: \([^\n]*?\))? \+ '+re.escape(base)+r'\.',s[0]) else None
def rank_safe(r1,r2,archived,model):
 return r1==r2 and not archived and (not r1 or (len(r1)==1 and r1[0][0]==model))
def scope_ok(q,x,supplement):
 s=q['slots']; a=s[0] if len(s)==1 else {}
 return not(q['supplementary_slots'] or q['all_prior_source_roles'] or supplement or x['prior_roles']) and a==x['slot'] and a.get('status')=='undecided' and not a.get('holds')
def build(base,queue,defer_rank_conflicts=False):
 req(sha(base)==B and sha(queue)==Q,'wrong experimental base or queue')
 P=Path(__file__).parent
 D=json.loads((P/'decisions.json').read_text())
 A=json.loads((P/'source-articles.json').read_text())
 with gzip.open(queue,'rt')as f:R=[x for x in map(json.loads,f) if x['reference'] in D]
 req(len(R)==len(D),'nonunique reviewed scope')
 out={}; held={}
 with sqlite3.connect(ro(base),uri=True)as c:
  arc=collections.defaultdict(list);live=collections.defaultdict(list);supp=set();previous=set()
  for t in ('stage643_owner_postroot_batch_model_split','stage643_owner_postroot_batch_model_split_history'):
   for old,raw in c.execute('select legacy_model,payload from '+t):
    x=json.loads(raw)
    if x.get('lane')!='cond' or x['legacy_model_survives']:continue
    q=json.loads(x['original_rank']['stage643_model_rank'][1])
    for rec in q['recorded_competitors']:
     if rec[0]=='external':arc[q['language'],q['family'],rec[1]].append((old,rec))
  for rt in ('stage643_model_rank','stage643_working_rank'):
   for m, raw in c.execute('select model,payload from stage643_current_recorded_pool where rank_table=?',(rt,)):
    q=json.loads(raw)
    for rec in q['recorded_competitors']:
     if rec[0]=='external':live[rt,q['language'],q['family'],rec[1]].append((m,rec))
  for raw, in c.execute('select payload from stage643_v163_supplementary_review'):
   supp.add(json.loads(raw)['census_key'])
  for t, in c.execute("select name from sqlite_schema where type='table' and name like 'stage643_conditional_exact_%'"):
   previous.update(i for i, in c.execute('select id from "'+t+'"'))
  for x in R:
   ref=x['reference'];src=x['source']; d=D[ref]
   mid=d['membership']; word=d['parent'];model=d['model'];pos=ref.split('\t')[1];n=d['parent_line']
   matches=[v for v in A['parents'][word] if v['line']==n]
   req(len(matches)==1,'ambiguous parent article')
   p=matches[0]
   mrow=c.execute('select m.payload,m.lexeme_id,m.sense_id,b.model_id from membership m join binding b on m.id=b.membership_id where m.id=?',(mid,)).fetchone()
   req(mrow is not None, 'missing parent membership')
   raw,lx,sid,m_id=mrow;m=json.loads(raw);first=m.get('documented_first_component')
   req((H(m),m_id,m['language'],m['family'],m['word'])==(d['parent_payload_sha256'],model,'en',x['family'],word) and derived(first,model),'parent binding drift')
   req(p['word']==word and p['pos']==pos and p['edition']==src[0] and d['historical_quote'] in (p['etymology'] or '') and len(d['historical_quote'])>8,'pinned parent historical formation missing')
   ss=p['senses'][str(d['parent_slot'])]
   req(ss.get('id')==d['parent_source_sense'] and not(ss.get('form_of') or ss.get('alt_of')) and d['parent_gloss'] in ss['glosses'],'parent reading drift')
   s=A['children'][x['census_key']+':'+str(src[2])]
   req((s['edition'],s['line'],s['slot'],s['raw_sha256'],s['source_sense_id'],s['word']+'\t'+s['pos'],s['glosses'])==(*src,ref,x['slot']['glosses']),'wrong exact child physical slot')
   eq=equation(s['etymology'],d['modifier'],word)
   req(eq is not None and s['pos']==pos,'not one explicit same-POS late modifier')
   data=json.loads(c.execute('select payload from stage643_v163_reconciled_census where id=?',(x['census_key'],)).fetchone()[0])
   req((data['language'],data['family'],data['reference'])==('en',x['family'],ref) and x['source_kind']=='primary','typed census mismatch')
   if not scope_ok(data,x,x['census_key'] in supp):
    held[ref]='not a single new exact source scope';continue
   b=x['slot']
   if any(v not in (None, model) for v in (b.get('model'),b.get('v156_structural_model'),(b.get('conditional_formation') or {}).get('model'))):
    held[ref]='conflicting historical model';continue
   key='en',x['family'],ref
   r1,r2=[live[(rt,*key)] for rt in ('stage643_model_rank','stage643_working_rank')]
   if not rank_safe(r1,r2,arc[key],model):
    held[ref]=dict(reason='current or archived rank comparison does not match exact parent',live=[m for m,_ in r1],secondary=[m for m,_ in r2],archived=[m for m,_ in arc[key]])
    if not defer_rank_conflicts:continue
   k=H(['en',x['family'],ref,src]);req(k not in previous and k not in out,'previously decided exact slot')
   out[k]=dict(census_key=x['census_key'],source=src,source_kind=x['source_kind'],family=x['family'],language='en',reference=ref,model=model,first_component=first,
     original_slot_sha256=H(b),parent=dict(membership=mid,sense=sid,lexeme=lx,source=[p['edition'],n,p['raw_sha256'],d['parent_slot'],d['parent_source_sense']],binding_payload_sha256=H(m)),
     attaching_element=d['modifier'],formation=eq,interpretation=d['interpretation'],methodology_sha256=common.METHODOLOGY,
     kind='explicit_later_modifier_outside_entire_established_verb_or_adjective',status='documented_formation_admission_separate',recorded_rank_coverage='matched_both_mirrors' if r1 else 'no_preexisting_rank_row',membership_admitted=False,frequency_changed=False,rank_changed=False)
 return out,held
def _evidence_only_cli_disabled():
 p=argparse.ArgumentParser()
 for n in ('base','queue','output','audit'):p.add_argument('--'+n,type=Path,required=n in ('base','queue'))
 a=p.parse_args(); e,h=build(a.base,a.queue)
 if a.output:
  req(e and not a.output.exists(),'no supported proof or output exists');temp=a.output.with_suffix('.tmp');req(not temp.exists(),'stale temp')
  shutil.copyfile(a.base,temp)
  try:
   with sqlite3.connect(temp) as c:
    c.execute('create table '+T+'(id text primary key,payload text not null) without rowid')
    c.executemany('insert into '+T+' values(?,?)',[(k,J(v)) for k,v in sorted(e.items())])
   temp.replace(a.output)
  finally:temp.unlink(missing_ok=True)
 n=None
 if a.audit:
  common.T=T;n=common.audit(a.base,a.audit,e)
 print(J(dict(baseline_sha256=B,proofs=e,held=h,tables_audited=n,output_sha256=sha(a.output or a.audit) if a.output or a.audit else None)))

