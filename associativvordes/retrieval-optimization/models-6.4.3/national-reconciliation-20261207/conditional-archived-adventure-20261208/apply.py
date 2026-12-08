"""Admit exact conditional formation evidence, without adding membership or changing rank."""
import argparse,collections,gzip,hashlib,itertools,json,re,shutil,sqlite3
from pathlib import Path
BASE='52c3ab6c48051da8a5cc70064200a3d03a56d065a0eb1a0c4024fc66681c6075'
QUEUE='46f55f70a70bba505166c5f74ee3103ad4ed27171c203422ac5d0c1f89347304'
METH='2870f54af9ace3200707fa967fe99b040da825e9eb5dbbeeb6db15b5022a3d4c'
T='stage643_conditional_exact_archived_adventure_20261208'
def J(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def H(x):return hashlib.sha256(J(x).encode()).hexdigest()
def sha(p):
 with open(p,'rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
def req(ok,s):
 if not ok:raise ValueError(s)
def ro(p):return Path(p).resolve().as_uri()+'?immutable=1'
def exact_attachment(word,head,pre,etym):
 if pre=='-ness':return (word,head,etym)==('valueness','value','From value + -ness.')
 if pre=='un-' and head=='valuable':return (word,etym)==('unvaluable','From un- + valuable. Piecewise doublet of invaluable.')
 if (word,head,pre,etym)==('microadventure','adventure','micro-','From micro- + adventure, popularized by Alastair Humphreys.'):return True
 return word==pre.rstrip('-')+head and re.fullmatch('From '+re.escape(pre)+r'(?: \([^\n]*?\))? \+ '+re.escape(head)+r'\.',etym) is not None
def build(base,queue,inputs,rank_review=False):
 req((sha(base),sha(queue))==(BASE,QUEUE),'not the exact preceding conditional baseline')
 with gzip.open(queue,'rt')as f:rows=list(map(json.loads,f))
 req(len(rows)==88,'queue extent drift')
 D=json.loads(inputs.read_text()); hit=[]; remaining=[]; held={}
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
     'adventure': ('990', 19214, 'noun', (2,), 'ad-', 'from Old French aventure'), 'artificial': ('1171', 10420, 'adj', (0,), 'arti-:lexical_compound', 'borrowed from Latin artificiālis'), 'modest': ('7621', 12085, 'adj', (0,), 'modestus:measure_adjective', 'from Latin modestus'), 'expose': ('9137', 12662, 'verb', (0,), 'ex-', 'from Latin expōnō')}
   mid,line,pos,slots,first,quote=signatures[a['word']]
   req((a['membership'],a['pos'],d['pos'],a['line'],a['first_component'],a['historical_quote'])==('et11:membership:'+mid,pos,pos,line,first,quote) and a['source_pos_slot'] in slots and bool(evidence['archival_head']),'unsupported exact domain bridge')
   req(bool(d['citation']['url']) and bool(d['citation']['semantic_witness']),'independent sense evidence absent')
   z=json.loads(c.execute('select payload from stage643_v163_reconciled_census where id=?',(x['census_key'],)).fetchone()[0])
   req((z['language'],z['family'],z['reference'])==key and z['slots'].count(slot)==1,'census drift')
   rs=[rank[t,*key] for t in ('stage643_model_rank','stage643_working_rank')]
   if (x['source_kind']!='primary' or x['prior_roles'] or z['all_prior_source_roles'] or z['supplementary_slots'] or x['census_key'] in supp
       or slot['status']!='undecided' or slot.get('holds') or slot.get('proofs') or pk in previous
       or any(v not in (None, model) for v in (slot.get('model'),slot.get('v156_structural_model'),(slot.get('conditional_formation') or {}).get('model')))
       or rs[0]!=rs[1]):
    raise ValueError('prior scope proof or protection conflict: '+ref)
   req(rank_review and not rs[0] and set(archive[key])=={'stage643:model:ven:en:prefix:direction:ad'},'incorrect historical-only rank scope')
   held[k]=dict(model=model,live=[],secondary=[],archived=sorted(set(archive[key])),every_primary_source=[w['source'] for w in z['slots']])
   hit.append((pk,dict(census_key=x['census_key'],source_kind='primary',source=src,language='en',family=fam,reference=ref,model=model,first_component=m['documented_first_component'],kind='exact_late_prefix_inherits_existing_first_formative',
    status='documented_formation_admission_separate',parent=dict(a,lexeme=lexeme,sense=sense),formation=d['equation'],
    interpretation=p['interpretation'],original_slot_sha256=H(slot),methodology_sha256=METH,rank_changed=False,membership_admitted=False,frequency_changed=False)))
 req(len(hit)==len(held)==len(D)==1 and len(hit)==len(dict(hit)),'unmatched source claims')
 return sorted(hit),remaining,held
