"""Check every source constraint and rank in both completed replay lanes."""
import collections as C, itertools, json, sqlite3, sys
from pathlib import Path
from full_scan import sha, check, canon, gzread, gzwrite, meet, recalc
from resolve_head_ipm import require
from audit_extended import vector, fscore, same
from expanded import COR,LIF,lif_strata,D,qround,ceiling,COR_SHA,LIF_SHA
from raw_pos_update import SOURCES,strata
from apply_archive import PINS
STAGES={'less':['expanded-result-less','head-result-less'],'cond':['expanded-result-cond','head-result-cond','surface-result-cond']}
MUTABLE={'ipm_lexeme','ipm_lexeme_source','binding','stage643_frequency_replay','stage643_membership_ipm','direct_preferred_model','stage643_current_recorded_pool','stage643_model_rank','stage643_working_rank'}
def run(lane,base,external,root,out):
 check(base,PINS[lane][0]);check(external,PINS[lane][1]);last=sha(base);proofs=C.defaultdict(list);counts=0;chain=[]
 for name in STAGES[lane]:
  d=root/name;r=json.loads((d/'receipt.json').read_text());require(r['input_index_sha256']==last,'chain hash');require(r['external_input_sha256']==sha(external),'external lock');last=r['output_hashes']['index.sqlite'];chain.append(r);check(d/'applied-IPM-bounds.jsonl.gz',r['output_hashes']['applied-IPM-bounds.jsonl.gz']);rows=list(gzread(d/'applied-IPM-bounds.jsonl.gz'));require(len(rows)==r['changed_source_pairs'],'proof count');counts+=len(rows)
  for x in rows:proofs[x['lexeme'],x['source']].append(x)
 result=root/STAGES[lane][-1]/'index.sqlite';check(result,last)
 a=sqlite3.connect(base.resolve().as_uri()+'?mode=ro',uri=True);c=sqlite3.connect(result.resolve().as_uri()+'?mode=ro',uri=True);require(c.execute('pragma integrity_check').fetchall()==[('ok',)] and not c.execute('pragma foreign_key_check').fetchall(),'sqlite integrity');src={s:json.loads(p)['lock'] for s,p in c.execute('select id,payload from ipm_source')};require(len(src)==23,'source count');oldlex={i:json.loads(p) for i,p in a.execute('select id,payload from ipm_lexeme')};lex={i:json.loads(p) for i,p in c.execute('select id,payload from ipm_lexeme')};require(oldlex.keys()==lex.keys() and len(lex)==14440,'lexeme roster')
 old={(i,s):(lo,hi,pt,sp) for i,s,lo,hi,pt,sp in a.execute('select lexeme_id,source_id,ipm_lower,ipm_upper,lexical_point_ipm,observed_spelling_ipm from ipm_lexeme_source')};group={i:json.loads(p) for i,p in c.execute('select lexeme_id,payload from stage643_shared_head_identity')};n=points=used=0;export=[]
 for i,s,lo,hi,pt,sp,state in c.execute('select lexeme_id,source_id,ipm_lower,ipm_upper,lexical_point_ipm,observed_spelling_ipm,state from ipm_lexeme_source order by 1,2'):
  ol,oh,op,os=old[i,s];require(sp==os and lo>=ol and (oh is None or hi is not None and hi<=oh),'source bound widened or observation changed');require(op is None or op==pt,'prior point changed');require(lex[i]['IPM'][s]==[lo,hi],'payload mismatch');n+=1;points+=pt is not None and op is None;prev=[ol,oh];last_point=op
  for p in proofs.get((i,s),[]):
   used+=1;require(p['source_sha256']==src[s]['sha256'] and p['prior_IPM']==prev and not p['sense_IPM_certified'],'proof chain');require(meet(prev,p['IPM'])==p['IPM'],'monotone proof');prev=p['IPM'];require(p['word']==lex[i]['word'] and p['language']==lex[i]['language'],'identity');require(all(c.execute('select lexeme_id from membership where id=?',(scope,)).fetchone()==(i,) for scope,_ in p['scope_proofs']),'scope identity');require(last_point is None,'prior point');last_point=prev[0] if p['lexical_point'] else None
   if 'raw_exact_row' in p:
    o=json.loads(c.execute('select payload from stage643_ipm_rescan where lexeme_id=? and source_id=?',(i,s)).fetchone()[0]);require(o['source_sha256']==p['source_sha256'] and o['exact_rows']+o['variant_rows']==[p['raw_exact_row']] and prev==[p['raw_exact_row'][2]]*2,'exact approved row');h=p['unique_POS_dictionary_head'];require(h and len({x['pos'] for x in h})==1 and all(not x['alias'] for x in h),'head gate')
   elif 'unambiguous_contributors' in p:
    require(lane=='cond' and not p['lexical_point'],'surface scope');rows=[x['row'] for x in p['unambiguous_contributors']];require(all(x in p['all_contributors'] for x in rows) and len({tuple(x) for x in rows})==len(rows),'surface rows');n0=sum(x[3] for x in rows);require(n0==p['original_count'] and n0*10**12//p['den']/10**6==p['IPM_lower'] and prev[0]==max(p['prior_IPM'][0],p['IPM_lower']),'surface amount')
   else:
    if s==COR:
     require(p['prior_source_ledger_sha256']==COR_SHA,'CORPES lock');amts={D(x['positive_lemma_POS_ipm']) for x in p['raw_rows']};require(len(amts)==1 and all(sum(D(z[3]) for z in x['exact_POS_loci'])==next(iter(amts)) for x in p['raw_rows']),'CORPES amount');amount=next(iter(amts))
    elif s==LIF:
     require(lane=='cond' and p['original_envelope_sha256']==LIF_SHA,'LIFCACH scope');st=lif_strata(p['word'],p['raw_rows'],sp);require(st is not None and {k:str(v) for k,v in sorted(st.items())}==p['raw_strata'],'LIFCACH reconciliation');amount=st[p['raw_tag']]
    else:
     conf=SOURCES[s];require(p['original_sha256']==conf['raw_sha'],'original lock');st=strata(conf,p['raw_rows'],sp);require(st is not None and {k:str(v) for k,v in sorted(st.items())}==p['raw_strata'],'raw reconciliation');amount=st[p['raw_tag']]
    require(prev==meet(p['prior_IPM'],[qround(amount)]*2 if p['lexical_point'] else [p['prior_IPM'][0],ceiling(amount)]),'POS amount');require(not p['lexical_point'] or bool(p['unique_POS_dictionary_head']),'POS head proof')
  require(prev==[lo,hi] and last_point==pt,'final proof chain');export.append(dict(lexeme=i,source=s,IPM=[lo,hi],lexical_point=pt,observed_spelling_ipm=sp,state=state))
 require(n==len(old)==56650 and used==counts,'source roster')
 for i,v in lex.items():
  require(v['word']==oldlex[i]['word'] and v['language']==oldlex[i]['language'] and v['F'][0]>=oldlex[i]['F'][0] and v['F'][1]<=oldlex[i]['F'][1],'lexeme F drift');f0=fscore(src,{s:z[0] for s,z in v['IPM'].items()});f1=fscore(src,{s:z[1] if z[1] is not None else 1e6 for s,z in v['IPM'].items()});require(f0<=v['F'][0]+1e-8 and f1+1e-8>=v['F'][1],'F outside bounds');require(all(z[0]<=v['F'][0]+1e-8 and z[1]+1e-8>=v['F'][1] for _,z in v.get('legacy_F_constraints',[])),'legacy F drift')
  if i in group:require(all(lex[j]['IPM']==v['IPM'] and lex[j]['F']==v['F'] for j in group[i]['ids']),'head equality drift')
 frozen=0
 for t, in a.execute("select name from sqlite_master where type='table' and name not like 'sqlite_%'"):
  if t in MUTABLE:continue
  q='select * from '+t+' order by '+','.join(map(str,range(1,len(a.execute('pragma table_info('+t+')').fetchall())+1)));require(all(x==y for x,y in itertools.zip_longest(a.execute(q),c.execute(q),fillvalue=object())),'frozen table drift '+t);frozen+=1
 require(a.execute('select membership_id,model_id from binding order by 1').fetchall()==c.execute('select membership_id,model_id from binding order by 1').fetchall(),'binding identities')
 ex={(x['language'],x['word']):x for x in gzread(external)};internal={m:u for m,u in c.execute('select m.id,l.F_upper from membership m join ipm_lexeme l on m.lexeme_id=l.id')};stats={};rank_total=0;remaining=[]
 for tab in ('stage643_model_rank','stage643_working_rank'):
  cnt=C.Counter();prev={mid:json.loads(p) for mid,p in a.execute('select model,payload from '+tab)}
  for mid,p in c.execute('select model,payload from '+tab+' order by model'):
   r=json.loads(p);pool={x['lexeme']:lex[x['lexeme']] for x in r['documented_candidates']};require({x['lexeme'] for x in prev[mid]['documented_candidates']}==pool.keys(),'candidate roster');require(all(x['F']==pool[x['lexeme']]['F'] for x in r['documented_candidates']),'rank frequency');floor=max((v['F'][0] for v in pool.values()),default=0);poss=sorted(i for i,v in pool.items() if v['F'][1]>=floor);win=poss[0] if len(poss)==1 else None;require(poss==r['possible_documented_representatives'] and win==r['documented_representative'],'rank mismatch');require(not prev[mid]['documented_representative'] or win==prev[mid]['documented_representative'],'winner regression');caps=[min(u,ex[r['language'],name.split('\t',1)[0]]['F_upper']) for name,u in r['open_external_competitors']]+[min(u,internal.get(scope,u)) for scope,u in r['open_internal_competitors']]+[u for _,_,u in r['open_prior_competitors']];strict=win if win and not r['new_or_changed_model_competitor_coverage_requires_recheck'] and all(u<floor for u in caps) else None;require(strict==r['strict_representative_within_documented_and_recorded_residual_pool'] and not r['global_certified'],'recorded pool mismatch');require(not prev[mid]['strict_representative_within_documented_and_recorded_residual_pool'] or strict==prev[mid]['strict_representative_within_documented_and_recorded_residual_pool'],'strict regression');cnt['unique']+=bool(win);cnt['overlap']+=len(poss)>1;cnt['empty']+=not poss;cnt['strict_recorded']+=bool(strict);rank_total+=1
   if tab=='stage643_model_rank' and not strict:remaining.append(dict(model=mid,status=r['current_recorded_pool_status'],language=r['language'],candidates=[dict(lexeme=i,word=pool[i]['word'],F=pool[i]['F'],IPM=pool[i]['IPM']) for i in poss],external=r['open_external_competitors'],internal=r['open_internal_competitors'],prior=r['open_prior_competitors']))
  stats[tab]=dict(cnt)
 require(rank_total==7431,'rank roster');out.mkdir(exist_ok=False,parents=True);gzwrite(out/'all-lexeme-source-IPM.jsonl.gz',export);gzwrite(out/'all-lexeme-F.jsonl.gz',(dict(lexeme=i,word=v['word'],language=v['language'],F=v['F'],IPM=v['IPM']) for i,v in sorted(lex.items())));gzwrite(out/'remaining-models.jsonl.gz',remaining)
 r=dict(projection=lane,input_sha256=sha(base),result_sha256=last,pairs=n,lexemes=len(lex),rank_records=rank_total,changed_pairs=len(proofs),applied_proofs=used,additional_lexical_points=points,frozen_tables=frozen,stats=stats,remaining=len(remaining),production_changed=False,global_certified=0,stage_completed=False,outputs={p.name:sha(p) for p in sorted(out.iterdir())});(out/'audit.json').write_text(canon(r)+'\n');print(canon(r));a.close();c.close()
if __name__=='__main__':
 lane,base,external,root,out=sys.argv[1:];run(lane,Path(base),Path(external),Path(root),Path(out))
