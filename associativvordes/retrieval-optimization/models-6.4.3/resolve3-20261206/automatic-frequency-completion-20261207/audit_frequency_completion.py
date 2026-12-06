#!/usr/bin/env python3
import argparse,collections,contextlib,gzip,hashlib,itertools,json,math,sqlite3
from pathlib import Path

def require(ok,msg):
 if not ok: raise ValueError(msg)
def read(p):
 with gzip.open(p,'rt') as f: return [json.loads(x) for x in f]
def digest(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def close(a,b):return abs(a-b)<1e-10

def audit(base,out):
 r=json.loads((out/'receipt.json').read_text());require(digest(base)==r['input_index_sha256'],'input sha')
 for name,sha in r['output_hashes'].items():require(digest(out/name)==sha,'output sha '+name)
 a=sqlite3.connect(base.resolve().as_uri()+'?mode=ro',uri=True);b=sqlite3.connect((out/'index.sqlite').resolve().as_uri()+'?mode=ro',uri=True)
 require(b.execute('pragma integrity_check').fetchall()==[('ok',)] and not b.execute('pragma foreign_key_check').fetchall(),'sqlite integrity')
 locks={s:json.loads(p)['lock'] for s,p in a.execute('select id,payload from ipm_source')};raw_pos_mode=r.get('schema')=='stage643-original-POS-update/1';point_mode='new_dictionary_supported_IPM_points' in r;proof={(x['lexeme'],x['source']):x for x in read(out/('new-IPM-evidence.jsonl.gz' if point_mode or raw_pos_mode else 'new-IPM-upper-evidence.jsonl.gz'))};require(len(proof)==(r['new_points']+r['new_upper_caps'] if raw_pos_mode else r.get('new_dictionary_supported_IPM_points',r.get('new_upper_bounds'))),'proof count');obs={(i,s):json.loads(p) for i,s,p in a.execute('select lexeme_id,source_id,payload from stage643_ipm_rescan')};counts=collections.Counter();ipm=collections.defaultdict(dict);seen=set()
 q='select lexeme_id,source_id,ipm_lower,ipm_upper,lexical_point_ipm,state from ipm_lexeme_source order by 1,2'
 for x,y in itertools.zip_longest(a.execute(q),b.execute(q)):
  require(x is not None and y is not None and x[:2]==y[:2],'source key drift');i,s=x[:2];lo,hi=y[2:4];ipm[i][s]=[lo,hi];counts['pairs']+=1;counts['unknown_upper']+=hi is None
  require(lo>=x[2] and (x[3] is None or hi is not None and hi<=x[3]),'nonmonotone IPM')
  if x==y:require((i,s) not in proof,'unused proof');continue
  p=proof[i,s];o=obs[i,s];require(p['prior_IPM']==list(x[2:4]) and p['IPM']==[lo,hi] and p['source_sha256']==locks[s]['sha256'],'proof interval');require(not p['sense_IPM_certified'] and not p['original_token_level_POS_certified'],'scope proof')
  if raw_pos_mode:
   from decimal import Decimal as D, ROUND_CEILING, ROUND_HALF_UP
   from raw_pos_update import SOURCES
   conf=SOURCES[s];require(p['raw_sha256']==conf['raw_sha'] and len(o['exact_rows'])==1 and not o['variant_rows'],'source observation');vals={t:D(v) for t,v in p['raw_strata'].items()};require(sum(vals.values()).quantize(D('.000001'),rounding=ROUND_HALF_UP)==D(str(o['observed_exact_spelling_IPM'])),'aggregate reconciliation');amount=vals[p['raw_tag']];require(amount>0 and p['scope_proofs'],'POS proof');pos={q['pos'] for _,q in p['scope_proofs']};require(len(pos)==1 and conf['tags'][next(iter(pos))]==p['raw_tag'],'POS agreement');require(set(s0 for s0,_ in p['scope_proofs'])=={m for m, in a.execute('select id from membership where lexeme_id=?',(i,))},'all scopes covered');
   if p['lexical_point']:
    require(lo==hi==y[4]==float(amount.quantize(D('.000001'),rounding=ROUND_HALF_UP)) and p['unique_POS_dictionary_head'] and list(conf['tags'].values()).count(p['raw_tag'])==1,'POS point proof');require(len({h['edition'] for h in p['unique_POS_dictionary_head']})==len(p['unique_POS_dictionary_head']) and {p['language'],'en'}<={h['edition'] for h in p['unique_POS_dictionary_head']},'head uniqueness')
   else:require(lo==x[2] and y[4] is None and hi==float(amount.quantize(D('.000001'),rounding=ROUND_CEILING)),'POS ceiling proof')
  elif point_mode:
   rows=o['exact_rows']+o['variant_rows'];require(len(rows)==1 and rows[0]==p['raw_exact_row'] and lo==hi==y[4]==rows[0][2] and p['matched_memberships'] and p['dictionary_head_inventory'],'normalized point proof')
  elif 'raw_POS_record' in p:
   require(x[2]==lo and x[4]==y[4] and y[4] is None and hi<=x[3] and p['prior_ceiling_record']['sense']==p['raw_POS_record']['sense_id'],'POS proof')
  else:
   from normalize_ipm_bounds import cap
   require(x[2]==lo and x[3] is None and y[4] is None and hi==cap(p['word'],o) and p['raw_rows']==o['exact_rows']+o['variant_rows'],'normalized upper proof')
  seen.add((i,s));counts['new_points' if point_mode or raw_pos_mode and p['lexical_point'] else 'new_upper_bounds']+=1
 require(seen==set(proof),'proof completeness')
 touched={i for i,s in seen}
 oldfreq={i:(lo,hi,json.loads(p)) for i,lo,hi,p in a.execute('select id,F_lower,F_upper,payload from ipm_lexeme')};freq={};weights={'web':.30,'normative':.30,'subtitles':.30,'mixed':.10}
 for i,lo,hi,p in b.execute('select id,F_lower,F_upper,payload from ipm_lexeme'):
  v=json.loads(p);oldlo,oldhi,old=oldfreq[i];require(lo>=oldlo-1e-10 and hi<=oldhi+1e-10 and v['IPM']==ipm[i],'F nonmonotone or payload drift');freq[i]=[lo,hi];counts['lexemes']+=1
  if i not in touched:require(v==old and close(lo,oldlo) and close(hi,oldhi),'untouched lexeme drift');continue
  cats=collections.defaultdict(list)
  for s,iv in ipm[i].items():cats[locks[s]['category']].append(iv)
  w=sum(weights[k] for k in cats);fs=[0.,0.]
  for k,ivs in cats.items():
   for j in (0,1):
    z=[x[j] for x in ivs];f=100 if None in z else min(100,100*math.log10(1+sum(z)/len(z))/math.log10(301));fs[j]+=weights[k]/w*f
  require(all(close(x,y) for x,y in zip(fs,v['source_F'])),'independent F');fl=max(fs[0],oldlo,*[v0[0] for _,v0 in old.get('legacy_F_constraints',[])]);fh=min(fs[1],oldhi,*[v0[1] for _,v0 in old.get('legacy_F_constraints',[])]);require(close(fl,lo) and close(fh,hi),'intersection F')
 for t in ['membership','model','lexical_identity','residual','owner_model_resolution','ipm_source','ipm_spelling','stage643_ipm_rescan','stage643_working_formation','direct_model_review']:
  n=len(a.execute('pragma table_info('+t+')').fetchall());q='select * from '+t+' order by '+','.join(map(str,range(1,n+1)));require(all(x==y for x,y in itertools.zip_longest(a.execute(q),b.execute(q),fillvalue=object())),'frozen '+t)
 require(a.execute('select membership_id,model_id from binding order by 1').fetchall()==b.execute('select membership_id,model_id from binding order by 1').fetchall(),'bindings changed')
 ranks={};reasons=collections.Counter();languages=collections.Counter()
 for tab,file in [('stage643_model_rank','F-only-representatives.jsonl.gz'),('stage643_working_rank','working-F-only-representatives.jsonl.gz')]:
  prev={m:json.loads(p) for m,p in a.execute('select model,payload from '+tab)};rows=read(out/file);db=[json.loads(p) for p, in b.execute('select payload from '+tab+' order by model')];require(rows==db,'rank export drift');cnt=collections.Counter()
  for row in rows:
   m=row['model'];old=prev[m];pool={c['lexeme']:freq[c['lexeme']] for c in row['documented_candidates']};require(all(c['F']==pool[c['lexeme']] for c in row['documented_candidates']),'rank frequency');low=max((v[0] for v in pool.values()),default=0);poss=sorted(i for i,v in pool.items() if v[1]>=low);win=poss[0] if len(poss)==1 else None;require(poss==row['possible_documented_representatives'] and win==row['documented_representative'],'independent rank');require(not old['documented_representative'] or old['documented_representative']==win,'regression');require(set(poss)<=set(old['possible_documented_representatives']),'candidate regression');cnt['unique' if win else 'multiple' if poss else 'empty']+=1;cnt['new_winners']+=bool(win and not old['documented_representative']);
   if tab=='stage643_model_rank' and not win:
    languages[row['language']]+=1
    if not poss:reasons['no_confirmed_candidate']+=1
    elif any(any(v[1] is None for v in ipm[i].values()) for i in poss):reasons['at_least_one_unknown_IPM_upper']+=1
    elif any(pool[i][0]!=pool[i][1] for i in poss):reasons['finite_F_interval_overlap']+=1
    else:reasons['exact_F_tie']+=1
  ranks[tab]=dict(cnt)
 a.close();b.close();return {'status':'passed','counts':dict(counts),'ranks':ranks,'remaining_reasons':dict(reasons),'remaining_by_language':dict(languages),'frequency_scope':'locked normalized upper, exact POS ceiling or dictionary-supported lexical head aggregate; no sense or token POS certification','global_certified':0}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--index',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--report',type=Path,required=True);a=p.parse_args();r=audit(a.index,a.out);a.report.write_text(json.dumps(r,ensure_ascii=False,sort_keys=True,indent=2)+'\n');print(json.dumps(r,ensure_ascii=False))
