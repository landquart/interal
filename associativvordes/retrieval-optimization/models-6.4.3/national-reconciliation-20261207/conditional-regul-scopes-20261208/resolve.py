"""Apply source-scoped later-modifier proof records only to the exact conditional snapshot."""
import argparse,collections,gzip,json,re,shutil,sqlite3
from pathlib import Path
import apply_exact_suffix as common
from apply_exact_suffix import H,J,ro,req,sha,derived
T='stage643_conditional_exact_regul_scopes_20261208'
B='1a8967b7a6a76ea389211d18f1b78a04fe27f0d975d66b6effb8f0cdc3104b80'
Q='6489d813011737376996ff49decf069cf1c724b34335c113d0ce022b59b5fdbd'
def equation(ety,mod,base,attachment):
 s=[l.strip() for l in (ety or '').splitlines() if l.strip().startswith('From ')]
 if len(s)!=1:return None
 line=s[0]
 if attachment=='compound':return line if (base,mod,line)==('access','way','From access + way.') else None
 if attachment=='suffix':return line if (base,mod,line)==('corruptor','-ess','From corruptor + -ess.') else None
 return line if attachment=='prefix' and re.fullmatch(r'From '+re.escape(mod)+r'(?: \([^\n]*?\))? \+ '+re.escape(base)+r'\.',line) else None
ADJECTIVE_READINGS={('multi-','sensor'),('post-','donation'),('non-','prescription'),('pre-','bankruptcy'),('inter-','project'),('multi-','process'),('intra-','company'),('anti-','rejection')}
def valid_pos(parent,child,mod,base):
 return parent==child or ((parent,child)==('noun','adj') and (mod,base) in ADJECTIVE_READINGS)
def rank_safe(r1,r2,archived,model):
 return r1==r2 and not archived and (not r1 or (len(r1)==1 and r1[0][0]==model))
def scope_ok(q,x,supplement):
 s=q['slots']; want=x['slot']; a=[v for v in s if v.get('source')==want.get('source')]
 return (len(s)>=1 and len({tuple(v.get('source',())) for v in s})==len(s) and a==[want] and want.get('status')=='undecided' and not want.get('holds')
         and not(q['supplementary_slots'] or q['all_prior_source_roles'] or supplement or x['prior_roles']) and not any(v.get('holds') or v.get('status')=='prior_exact_scope_hold' for v in s))
def has_crossref(ss,i):
 return any(r.get('alt_of') or r.get('form_of') or not r.get('glosses') for r in (ss if i is None else [ss[i]]))
def build(base,queue,rank_review=False):
 req(sha(base)==B and sha(queue)==Q,'wrong experimental base or queue')
 P=Path(__file__).parent
 D=json.loads((P/'decisions.json').read_text())
 A=json.loads(gzip.decompress((P/'source-articles.json.gz').read_bytes()))
 with gzip.open(queue,'rt')as f:R=[x for x in map(json.loads,f) if x['family']+'|'+x['reference']+'|'+str(x['source'][2]) in D]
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
   ref=x['reference'];src=x['source']; keyref=x['family']+'|'+ref+'|'+str(src[2]); d=D[keyref]
   mid=d['membership']; word=d['parent'];model=d['model'];pos=ref.split('\t')[1];n=d['parent_line']
   matches=[v for v in A['parents'][word] if v['line']==n]
   req(len(matches)==1,'ambiguous parent article')
   p=matches[0]
   mrow=c.execute('select m.payload,m.lexeme_id,m.sense_id,b.model_id from membership m join binding b on m.id=b.membership_id where m.id=?',(mid,)).fetchone()
   req(mrow is not None, 'missing parent membership')
   raw,lx,sid,m_id=mrow;m=json.loads(raw);first=m.get('documented_first_component')
   req((H(m),m_id,m['language'],m['family'],m['word'])==(d['parent_payload_sha256'],model,'en',x['family'],word) and derived(first,model),'parent binding drift')
   req(p['word']==word and p['pos']==d['parent_pos'] and valid_pos(p['pos'],pos,d['modifier'],word) and p['edition']==src[0],'pinned parent historical formation missing')
   ss=p['senses'][str(d['parent_slot'])]
   req(ss.get('id')==d['parent_source_sense'] and not ss.get('form_of') and d['parent_gloss'] in ss['glosses'],'parent reading drift')
   witness=d['witness']
   if word=='regulatory':
    z=m['source']['dictionary']
    req((z['artifact'],z['edition'],z['language'],z['word'],z['pos'],z['line'],z['raw_sha256'],z['etymology'])==(15890127675,'fr','en','regulatory','adj',1681599,'7fb9ceb2a256f9428e22c620da84b2e5fa2f84b023068584e766d5b094bdcea0',['Du verbe to regulate avec le suffixe -ory.']),'verified multilingual formation witness mismatch')
    req(z['senses']==[{'glosses':['Réglementaire.']},{'glosses':['Régulateur.']}],'missing alternate functional parent definition')
   else:
    req(d['historical_quote'] in (p['etymology'] or '') and len(d['historical_quote'])>8,'missing exact parent etymology')
   if witness['kind']=='literal_parent_borrowing_with_exact_spelling_crossref':
    xref=A['crossrefs']['corrupter']; [xs]=xref['senses']
    req((word,ref,ss.get('alt_of'),d['historical_quote'])==('corruptor','corruptress\tnoun',[{'word':'corrupter'}],'Borrowed from Latin corruptor.'),'not the exact loanword path')
    req((xref['word'],xref['pos'],xref['edition'],xref['raw_sha256'],xs['id'])==('corrupter','noun',src[0],witness['alternate_raw_sha256'],witness['alternate_sense']) and not(xs.get('alt_of') or xs.get('form_of')) and xs['glosses']==['One who or that which corrupts.'],'unresolved linked agent reading')
   else:
    req(witness['kind']=='literal_parent_etymology' and not ss.get('alt_of'),'wrong parent route')

   if word=='regulatory':
    witness=witness | {'recorded_multilingual_head':[z['source_sha256'],z['line'],z['raw_sha256']]}
   cword=ref.split('\t')[0]
   if cword not in {'autoregulate','dysregulate'}:
    bw,idx={'autoregulatory':('autoregulation',None),
    'crossregulatory':('crossregulation',0),'crossregulate':('crossregulation',0),
    'upregulate':('upregulation',0),'downregulate':('downregulation',1),
    'osmoregulatory':('osmoregulation',0),'osmoregulate':('osmoregulation',0),
    'immunoregulatory':('immunoregulation',0),'hemoregulatory':('hemoregulation',0)}[cword]
    z=A['crossrefs'][bw]
    req((z['word'],z['pos'],z['edition'],z['line'],z['raw_sha256'])==(bw,'noun',src[0],*d['linked_context']) and not has_crossref(z['senses'],idx),'exact gloss-linked context mismatch')
    witness=witness | {'linked_noun_context':[z['edition'],z['line'],z['raw_sha256'],idx]}
   s=A['children'][x['census_key']+':'+str(src[2])]
   req((s['edition'],s['line'],s['slot'],s['raw_sha256'],s['source_sense_id'],s['word']+'\t'+s['pos'],s['glosses'])==(*src,ref,x['slot']['glosses']),'wrong exact child physical slot')
   eq=equation(s['etymology'],d['modifier'],word,d['attachment'])
   if eq is None or s['pos']!=pos:
    held[keyref]='not one explicit same-POS late modifier';continue
   data=json.loads(c.execute('select payload from stage643_v163_reconciled_census where id=?',(x['census_key'],)).fetchone()[0])
   req((data['language'],data['family'],data['reference'])==('en',x['family'],ref) and x['source_kind']=='primary','typed census mismatch')
   if not scope_ok(data,x,x['census_key'] in supp):
    held[keyref]='not a single new exact source scope';continue
   b=x['slot']
   if any(v not in (None, model) for v in (b.get('model'),b.get('v156_structural_model'),(b.get('conditional_formation') or {}).get('model'))):
    held[keyref]='conflicting historical model';continue
   key='en',x['family'],ref
   r1,r2=[live[(rt,*key)] for rt in ('stage643_model_rank','stage643_working_rank')]
   if not rank_safe(r1,r2,arc[key],model):
    held[keyref]=dict(reason='current or archived rank comparison does not match exact parent',live=[m for m,_ in r1],secondary=[m for m,_ in r2],archived=[m for m,_ in arc[key]],every_primary_source=[w['source'] for w in data['slots']])
    if not rank_review:continue
   k=H(['en',x['family'],ref,src]);req(k not in previous and k not in out,'previously decided exact slot')
   out[k]=dict(census_key=x['census_key'],source=src,source_kind=x['source_kind'],family=x['family'],language='en',reference=ref,model=model,first_component=first,
     original_slot_sha256=H(b),parent=dict(membership=mid,sense=sid,lexeme=lx,part_of_speech=p['pos'],source=[p['edition'],n,p['raw_sha256'],d['parent_slot'],d['parent_source_sense']],binding_payload_sha256=H(m),source_witness=witness),
     attaching_element=d['modifier'],formation=eq,interpretation=d['interpretation'],methodology_sha256=common.METHODOLOGY,
     kind='documented_attachment_outside_entire_established_head',attachment=d['attachment'],status='documented_formation_admission_separate',recorded_rank_coverage='matched_both_mirrors_reference_unchanged' if r1 else 'no_preexisting_rank_row',membership_admitted=False,frequency_changed=False,rank_changed=False)
 return out,held
def main():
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
if __name__=='__main__':main()
