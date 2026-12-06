#!/usr/bin/env python3
"""Conditional caps from the exact published SLR21 wordform table and concordant
Spanish dictionary paradigms. No assertion of contextual POS or zero for an
absent truncated-list word. All raw case/accent forms and published lemma/form
buckets are conservatively summed; use only explicit bounded inflection sets.
"""
import argparse,base64,collections as C,gzip,hashlib,io,json,sqlite3,tarfile,zipfile,math
from pathlib import Path
from full_scan import sha,canon,gzwrite,check,broad,gzread
from surface_floors import head_for,key,forms,lexical,read_artifacts
from resolve_head_ipm import require,PINS
from complete_heads import TARGET
from ru_target import PIN,alpha
SID='es/es_wordlist.lemmatized_stanza_ipm6.json';RAW='505c8211bdbe81d05604af7e9729b71a5e320111bafaaa5b9cd113b48713446d';APP='dadd74f3d1f788a594ba92d304445f1ee0ddec1b04f0cdd882f4cdda7afa95e2';DEN=972972054

def inflections(d):
 if not lexical(d) or d['pos'] not in {'noun','adj','adv'} or not alpha(d['word']):return None
 # Only modern alphabetical inflections, with explicit grammatical tags.
 # Any other listed form (including alternative spellings, irregular or
 # unclear forms) prevents this bounded-inventory inference.
 inf=set();tags=set();allowed={'plural','feminine','masculine','singular','neuter','common-gender'}
 for x in d.get('forms',[]):
  t=set(x.get('tags',[]));w=x.get('form')
  if t=={'canonical'} and w==d['word']:continue
  if not isinstance(w,str) or not alpha(w) or not t or not t<=allowed:return None
  inf.add(w);tags.update(t)
 if d['pos']=='adv':
  if inf:return None
 else:
  if 'plural' not in tags:return None
  if d['pos']=='adj' and d['word'].endswith('o') and 'feminine' not in tags:return None
 return inf|{d['word']}

def run(base,artifact,approved,dict_folder,targets,older,out):
 check(base,PIN);check(approved,APP);out.mkdir(exist_ok=False,parents=True)
 c=sqlite3.connect(base.resolve().as_uri()+'?mode=ro',uri=True);h,locks=read_artifacts(dict_folder,targets)
 # Supplement exact direct heads from the earlier complete six-edition target.
 oldh=C.defaultdict(lambda:C.defaultdict(dict));oldlocks={}
 for p in sorted(older.glob('*.zip')):
  with zipfile.ZipFile(p) as z:
   r=json.loads(z.read('receipt.json'));ed=r['edition']
   if ed not in ('es','en'):continue
   require(r['source_sha256']==PINS[ed] and r['prior_pin_match'] and r['status']=='complete_edition_scan' and r['target_sha256']==TARGET,'older lock')
   data=gzip.decompress(z.read('records.jsonl.gz'));require(hashlib.sha256(data).hexdigest()==r['record_output_sha256'],'older data hash');n=0
   for row in data.splitlines():
    n+=1;x=json.loads(row)
    if x['language']!='es':continue
    b=base64.b64decode(x['raw_base64'],validate=True);dig=hashlib.sha256(b).hexdigest();require(dig==x['raw_sha256'],'record hash');d=json.loads(b);require(d['word']==x['word'] and d['lang_code']=='es','record identity');q=dict(d=d,edition=ed,sha=dig,line=x['line'],source_sha256=PINS[ed],forms=forms(d),direct=x['normalized_direct'])
    for k in set(x['reverse_form_hits'])|({key(d['word'])} if x['normalized_direct'] else set()):oldh['es',k][ed][dig]=q
   require(n==r['counts']['records'],'old census');oldlocks[ed]=sha(p)
 require(set(oldlocks)=={'es','en'},'older inventories')
 for k,by in oldh.items():
  for ed,rs in by.items():h[k][ed].update(rs)
 a={w:v for group in json.loads(approved.read_bytes()).values() for w,v in group.items()};require(len(a)==64322,'approved census');target=set()
 for p, in c.execute('select payload from stage643_model_rank union all select payload from stage643_working_rank'):
  r=json.loads(p)
  if r['language']=='es' and r['current_recorded_pool_status']!='unique_in_documented_and_current_recorded_pool':target.update(r['possible_documented_representatives'])
 lex={i:(w,lo,hi,pt) for i,w,lo,hi,pt in c.execute('select lexeme_id,word,ipm_lower,ipm_upper,lexical_point_ipm from ipm_lexeme_source where source_id=?',(SID,))};groups=C.defaultdict(set);ms=C.defaultdict(list)
 for i,(w,*_) in lex.items():groups[key(w)].add(i)
 for i,p in c.execute('select distinct m.lexeme_id,m.payload from membership m join binding b on m.id=b.membership_id'):
  if i in lex:ms[i].append(json.loads(p))
 stats=C.Counter();jobs={};wanted=set();ap=C.defaultdict(list)
 for i in sorted(target):
  w,lo,hi,pt=lex[i];stats['target_lexemes']+=1
  if hi is not None or pt is not None or not alpha(w) or len(groups[key(w)])!=1:stats['not_eligible']+=1;continue
  head=head_for('es',w,ms[i],h)
  if head is None:stats['unresolved_head']+=1;continue
  pos,hs=head;par=[inflections(x['d']) for x in hs.values()]
  if any(x is None for x in par) or any(x!=par[0] for x in par):stats['nonconcordant_paradigm']+=1;continue
  keys={broad(q) for q in par[0]};wanted.update(keys);jobs[i]=dict(lexeme=i,word=w,prior_IPM=[lo,hi],pos=pos,forms=sorted(par[0]),keys=sorted(keys),head={ed:{'raw_sha256':x['sha'],'line':x['line'],'source_sha256':x['source_sha256'],'word':w,'pos':pos,'forms':x['d'].get('forms',[])} for ed,x in hs.items()})
 print('targets',dict(stats),'eligible',len(jobs),flush=True)
 with zipfile.ZipFile(artifact) as az:buf=az.read('es_wordlist.json.tgz');require(hashlib.sha256(buf).hexdigest()==RAW,'exact original archive')
 with tarfile.open(fileobj=io.BytesIO(buf),mode='r:gz') as t:raw=json.load(t.extractfile('es_wordlist.json'))
 require(len(raw)==2976458 and sum(raw.values())==1030901626,'raw census');buckets=C.defaultdict(list)
 for w,n in raw.items():
  k=broad(w)
  if k in wanted:buckets[k].append([w,n])
 for w,v in a.items():
  k=broad(w)
  if k in wanted:ap[k].append([w,v])
 proposals=[];held=[]
 for i,q in sorted(jobs.items()):
  rr=[x for k in q['keys'] for x in buckets[k]];aa=[x for k in q['keys'] for x in ap[k]]
  # Retain strictly positive truncation cap even with no observed inventory.
  # Summing both raw and approved spelling lanes avoids assuming their overlap.
  # Also include one conservative 100-count cutoff for every canonical form.
  cap=(sum((n*10**12+DEN-1)//DEN for w,n in rr)+sum(math.ceil(v*1e6) for w,v in aa)+len(q['forms'])*((100*10**12+DEN-1)//DEN))/1e6
  if cap<q['prior_IPM'][0]:held.append(dict(lexeme=i,proposed=cap,prior=q['prior_IPM']));continue
  proposals.append({**q,'language':'es','source':SID,'source_sha256':APP,'raw_sha256':RAW,'normalizer':DEN,'raw_buckets':sorted(rr),'approved_form_buckets':sorted(aa),'IPM':[q['prior_IPM'][0],cap],'scope':'conditional concordant modern inflectional inventory and complete original SLR21 wordform mass; raw+approved+cutoff envelope; no contextual POS/sense','sense_IPM_certified':False});stats['new_upper']+=1
 gzwrite(out/'proposals.jsonl.gz',proposals);gzwrite(out/'held.jsonl.gz',held);r=dict(schema='stage643-slr21-concordant-inflectional-envelope/1',input_index_sha256=sha(base),raw_sha256=RAW,approved_sha256=APP,raw_rows=len(raw),raw_mass=sum(raw.values()),normalizer=DEN,original_pre_wordform_min_count=100,older_artifacts=oldlocks,counts=dict(stats),outputs={p.name:sha(p) for p in sorted(out.iterdir())},conditional_only=True,production_changed=False);(out/'receipt.json').write_text(canon(r)+'\n');print(canon(r),flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();
 for k in ('index','artifact','approved','dictionary-artifacts','targets','older','out'):p.add_argument('--'+k,type=Path,required=True)
 a=p.parse_args();run(a.index,a.artifact,a.approved,a.dictionary_artifacts,a.targets,a.older,a.out)
