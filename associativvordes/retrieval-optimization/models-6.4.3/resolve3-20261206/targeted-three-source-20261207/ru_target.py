#!/usr/bin/env python3
"""Targeted source-locked Russian subtitle contributors, conditional on known paradigms.
No sense allocation, no full morphological parsing of unrelated forms.
Only apply a lexical lower when historical per-form rounding of known
contributors alone reproduces the approved lemma mass exactly.
"""
import argparse,collections as C,importlib.metadata as M,json,sqlite3
from pathlib import Path
from full_scan import sha,canon,gzwrite,check
from raw_pos_update import records,scope_pos,unique_head
from complete_heads import key
from resolve_head_ipm import require
import pymorphy3,pymorphy3_dicts_ru
SID='ru/hermit_2018_ru_full_lemmatized_pymorphy3_ipm6.json'
RAW='32dfd94138aea2667ec455dcc8512029e39bd4b8ea70b09410d569b69d511a30'
APP='2a63796590a682ec3effa86f8e56b811253fa1a907a4e01fa3796337ebd67733'
PIN='7cc7dccf1bf7a20e9cf31308b8d40152024a4ce585d9be2a6f7b0ac6cc2c8464'
DICT='ae4381a9d6e4e636309ac1a242e480a9470a05723f6673d5fcc3fcf293aa8a9e'
DEN=152944432
POSMAP={'noun':{'NOUN'},'verb':{'VERB','INFN'},'adj':{'ADJF','ADJS'},'adv':{'ADVB'}}
def alpha(w):return bool(w) and len(w)<=45 and w.isalpha()
def micros(n):return (2*n*10**12+DEN)//(2*DEN)
def parse_readings(m,w):return {(p.normal_form,str(p.tag.POS)) for p in m.parse(w) if p.is_known}
def run(base,raw,approved,dict_folder,out):
 check(base,PIN);check(raw,RAW);check(approved,APP);require(M.version('pymorphy3')=='2.0.6' and M.version('pymorphy3-dicts-ru')=='2.4.417150.4580142','morph versions');check(Path(pymorphy3_dicts_ru.get_path())/'words.dawg',DICT)
 out.mkdir(exist_ok=False,parents=True);c=sqlite3.connect(base.resolve().as_uri()+'?mode=ro',uri=True);m=pymorphy3.MorphAnalyzer(lang='ru');rec=records(dict_folder);a={w:v for group in json.loads(approved.read_bytes()).values() for w,v in group.items()};require(len(a)==496976,'approved census');target=set()
 for p, in c.execute('select payload from stage643_model_rank union all select payload from stage643_working_rank'):
  r=json.loads(p)
  if r['language']=='ru' and r['current_recorded_pool_status']!='unique_in_documented_and_current_recorded_pool':target.update(r['possible_documented_representatives'])
 lex={i:(w,lo,hi,pt,json.loads(ev)) for i,w,lo,hi,pt,ev in c.execute('select lexeme_id,word,ipm_lower,ipm_upper,lexical_point_ipm,evidence from ipm_lexeme_source where source_id=?',(SID,))};groups=C.defaultdict(set);ms=C.defaultdict(list)
 for i,(w,*_) in lex.items():groups[key(w)].add(i)
 for i,s,p in c.execute("select lexeme_id,id,payload from membership where lexeme_id in (select id from ipm_lexeme where language='ru') order by id"):ms[i].append((s,json.loads(p)))
 stats=C.Counter();jobs={};forms=C.defaultdict(set)
 for i in sorted(target):
  w,lo,hi,pt,ev=lex[i];stats['target_lexemes']+=1
  if pt is not None or lo==hi or w not in a or not alpha(w) or w!=w.lower():stats['not_eligible']+=1;continue
  if len(groups[key(w)])!=1:stats['competing_index_id']+=1;continue
  rs=rec.get(('ru',key(w)),[]);proof=[(s,scope_pos(p,rs)) for s,p in ms[i]]
  if not proof or any(x is None for _,x in proof) or len({x['pos'] for _,x in proof})!=1:stats['unresolved_POS']+=1;continue
  pos=proof[0][1]['pos'];ids=set().union(*(set(x['matched_records']) for _,x in proof));head=unique_head(rs,w,'ru',pos,ids)
  if head is None or pos not in POSMAP:stats['unresolved_head']+=1;continue
  readings=[p for p in m.parse(w) if p.is_known and p.normal_form==w and str(p.tag.POS) in POSMAP[pos]]
  if not readings:stats['no_known_paradigm']+=1;continue
  ws={x.word for p in readings for x in p.lexeme if alpha(x.word)}|{w};matched=[]
  for s in sorted(ws):
   if not m.word_is_known(s,strict=True):continue
   rr=m.parse(s)
   if rr[0].normal_form!=w:continue
   pr=parse_readings(m,s)
   if not pr:continue
   good=all(x==w and y in POSMAP[pos] for x,y in pr)
   matched.append((s,good,sorted([list(x) for x in pr])));forms[s].add(i)
  jobs[i]=dict(lexeme=i,word=w,prior_IPM=[lo,hi],approved_IPM=a[w],pos=pos,head=head,scope_proofs=proof,forms=matched)
 stats['eligible_heads']=len(jobs);stats['forms_to_lookup']=len(forms);print('targets',dict(stats),flush=True)
 found={};n=mass=retain=nkeep=0
 for n,line in enumerate(raw.open(encoding='utf8'),1):
  w,n0=line.rstrip('\n').rsplit(maxsplit=1);cnt=int(n0);mass+=cnt;w=w.lower().strip()
  if not alpha(w):continue
  retain+=cnt;nkeep+=1
  if w in forms:
   require(w not in found,'duplicate normalized target source row');found[w]=[n,w,cnt,micros(cnt)]
 require((n,mass,nkeep,retain)==(1423050,154661944,1224469,DEN),'historical raw census');proposals=[];held=[]
 for i,q in sorted(jobs.items()):
  rows=[dict(row=found[s],unambiguous=good,readings=pr) for s,good,pr in q['forms'] if s in found]
  total=sum(x['row'][3] for x in rows)
  if total!=round(q['approved_IPM']*1e6):stats['mass_not_reconciled']+=1;continue
  stats['mass_reconciled']+=1;lo,hi=q['prior_IPM'];lower=sum(x['row'][3] for x in rows if x['unambiguous'])/1e6
  if lower<=lo:stats['no_new_lower']+=1;continue
  if hi is not None and lower>hi:held.append(dict(lexeme=i,prior_IPM=[lo,hi],proposed=lower));stats['prior_conflict']+=1;continue
  q.pop('forms');proposals.append({**q,'language':'ru','source':SID,'source_sha256':APP,'raw_sha256':RAW,'morph_dictionary_sha256':DICT,'all_locally_reconciled_contributors':rows,'IPM':[lower,hi],'scope':'conditional dictionary-known paradigm lower; local historical per-form mass reconciled, no contextual POS/sense','sense_IPM_certified':False});stats['new_lower']+=1
 gzwrite(out/'proposals.jsonl.gz',proposals);gzwrite(out/'held.jsonl.gz',held);r=dict(schema='stage643-ru-targeted-known-paradigm/1',input_index_sha256=sha(base),raw_sha256=RAW,approved_sha256=APP,raw_rows=n,raw_mass=mass,retained_rows=nkeep,retained_mass=retain,morph_dictionary_sha256=DICT,counts=dict(stats),outputs={p.name:sha(p) for p in sorted(out.iterdir())},conditional_only=True,production_changed=False);(out/'receipt.json').write_text(canon(r)+'\n');print(canon(r),flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();
 for k in ('index','raw','approved','dictionary-artifacts','out'):p.add_argument('--'+k,type=Path,required=True)
 a=p.parse_args();run(a.index,a.raw,a.approved,a.dictionary_artifacts,a.out)
