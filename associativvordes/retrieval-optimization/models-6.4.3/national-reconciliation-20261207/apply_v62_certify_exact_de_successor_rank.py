#!/usr/bin/env python3
"""Replay three independently verified active German successors into old wrong comparisons only."""
import argparse,collections,hashlib,json,os,shutil,sqlite3,subprocess,tempfile
from pathlib import Path
from apply_reviewed_exact_compounds_and_source_rejoins import load,ARCH
from apply_v44_parent_reading_disambiguation import sha,plain
from reconcile_national_formation import canon,digest,require
T='stage643_v62_exact_german_successor_prior_rank_guards'
TABLES={'stage643_model_rank','stage643_working_rank'}
P='8e3d003b8839e9124244f6ec4926d8d2d4f60a8e70a473f694c0c50d31b23206'
CENSUS='6969d777a70eb045c96abb805cc34161a1ba2772608f91c5a012cf621908e635'
N={'Effektivstand':('fac',{'latin-pivot:factor','latin-pivot:factura','latin-pivot:manufactura'},'prefix:out:ex'),
   'Direktträger':('reg',{'latin-pivot:rector','prefix:out:ex'},'prefix:di'),
   'Höllenspektakel':('spec',{'prefix:direction:ad','prefix:under:sub'},'latin-pivot:specto')}
K='strict_representative_within_documented_and_recorded_residual_pool'
def apply(root,proof,prev,out,lane,base):
 require(not out.exists() and digest(prev)==base and digest(root/'et11.zip')==ARCH,'immutable checkpoint or archive drift')
 pin=proof/'v59-exact-old-prior-wrong-model-guards.jsonl'; census=proof/'whole-head-census-de.jsonl'
 require(digest(pin)==P and digest(census)==CENSUS,'documentary guard bytes drift')
 stream=root/'pos'/f'queue-{lane}'/'remaining-recorded-competitors.jsonl.gz'
 prior=collections.defaultdict(list)
 for q in load(stream):
  if q['kind']=='prior:newer_open':prior[q['model']].append(q)
 allc=collections.defaultdict(list)
 for q in load(census):allc[q['word']].append(q)
 mods={}; verified=set(); winners={}
 with sqlite3.connect(prev.resolve().as_uri()+'?mode=ro',uri=True) as db:
  for q in load(pin):
   if q['lane']!=lane:continue
   n=q['word']; fam,wrong,right=N[n]; pre=f'stage643:model:{fam}:de:'
   m=q['model'];require(m not in mods and m.startswith(pre) and m[len(pre):] in wrong,'unknown current comparison')
   c,=allc[n];d=c['raw']
   require(c['raw_sha256']==q['whole_head_raw_sha256'] and c['line']==q['whole_head_locator']
      and c['edition']==q['original_dictionary_sha256'] and q['full_de_census_sha256']==CENSUS
      and (d['lang_code'],d['word'],d['pos'],d['etymology_texts'])==('de',n,'noun',q['whole_head_etymologies'])
      and len(d['senses'])==1 and [d['senses'][0]['glosses']]==q['whole_head_glosses']
      and not d['senses'][0].get('form_of') and not d['senses'][0].get('alt_of'),'full head conflict')
   for p in q['authorities']:
    w=p['source_file']; g=proof/'source'/w
    require(g.name==w and digest(g)==p['source_original_sha256'],'independent authority changed')
    item=(w,tuple(p['verified_locators']));
    if item in verified:continue
    if i:=p.get('physical_page'):
     buf=subprocess.check_output(['pdftotext','-layout','-f',str(i),'-l',str(i),str(g),'-']).decode(errors='replace')
    else:buf=g.read_text(errors='replace')
    text=plain(buf)
    require(all(t.casefold() in text.casefold() for t in p['verified_locators']),'primary exact locator missing: '+w)
    verified.add(item)
   old,=prior[m]
   origins=old['possible_origins']
   require(old==q['exact_original_legacy_occurrence'] and digest(stream)==q['original_legacy_stream_sha256']
        and old['reference'] is None and old['language']=='de' and q['untitled_no_POS_or_sense_assigned_to_bare_old_origins']
        and origins==[dict(has_ledger=False,ordinal=i,origin_model=m,scope=None,word=n) for i in range(len(origins))],
        'old envelope identity ambiguous')
   a=q['exact_active_counterpart']
   row,=list(db.execute("""select m.id,m.sense_id,m.family,m.lexeme_id,m.payload,b.model_id
     from membership m join lexical_identity l on l.id=m.lexeme_id join binding b on b.membership_id=m.id
    where m.language='de' and l.word=?""",(n,)))
   mid,sid,family,lex,j,bound=row; v=json.loads(j)
   require((mid,sid,lex,sha(j.encode()),bound,family)==(a['membership'],a['sense'],a['lexeme'],a['membership_sha256'],pre+right,'et11:family:'+fam)
         and bound==a['model']==v['documented_model'] and bound!=m
         and any(u[0]=='de' and u[1]==c['edition'] and u[2]==c['line'] and u[-1]==a['live_source_slot']==0 for u in v['source']['initial_review']['source_loci'])
         and v['source']['initial_review']['frozen_exact_head_pos_locators']==[dict(edition='de',line=c['line'],record_sha256=c['raw_sha256'],source_sha256=c['edition'])],
         'active counterpart not exact/unprotected')
   for t in ('residual','owner_model_resolution','direct_model_review','stage643_owner_scope_reapplication','stage643_national_residual_reconciliation'):
    require(not db.execute('select 1 from '+t+' where instr(lower(payload),lower(?)) limit 1',(n,)).fetchone(),'owner or residual protection: '+t)
   edits={}
   require({x['table'] for x in q['rank_table_witnesses']}==TABLES,'projection discrepancy')
   for x in q['rank_table_witnesses']:
    t=x['table']
    rp=db.execute('select payload from '+t+' where model=?',(m,)).fetchone()[0]
    pp=db.execute('select payload from stage643_current_recorded_pool where model=? and rank_table=?',(m,t)).fetchone()[0]
    r,p=json.loads(rp),json.loads(pp)
    require(sha(rp.encode())==x['rank_sha256'] and sha(pp.encode())==x['pool_sha256']
       and p['status']==r['current_recorded_pool_status']==x['pool_status_before'] and not (p['global_certified'] or p['coverage_complete']),
       'live model envelope drift')
    allrows=p['recorded_competitors']; ords=x['exact_pool_ordinals']; oldrows=x['exact_pool_rows']
    require(0<len(ords)==len(set(ords))==len(origins) and ords==[i for i,y in enumerate(allrows) if y in oldrows]
       and [allrows[i] for i in ords]==oldrows and all(y[:2]==[old['kind'],None] and y[-1]==old['F_upper'] for y in oldrows),
       'a strict same-value pool row has another possible provenance')
    old_tuples=x['legacy_occurrence_tuples']; open_prior=r['open_prior_competitors']
    require(collections.Counter(tuple(y) for y in open_prior if y in old_tuples)==collections.Counter(map(tuple,old_tuples))
       and old_tuples==[[y[0].removeprefix('prior:'),y[1],y[-1]] for y in oldrows],
       'wrong envelope attached to old live rank lists')
    rest=[y for i,y in enumerate(allrows) if i not in ords]; f=p['representative_F_lower']
    overlap=[y for y in rest if f is None or y[-1]>=f]
    require(len(rest)==x['remaining_competitor_count'] and len(overlap)==x['remaining_overlaps_after_exact_only_retirement']
           and f==x['documented_F_lower'],'independent rerank incompatible')
    rep=p['documented_representative']; new_status='documented_intervals_overlap' if not rep else (
       'coverage_recheck_required' if r['new_or_changed_model_competitor_coverage_requires_recheck'] else (
       'recorded_competitor_not_strictly_bounded' if overlap else 'unique_in_documented_and_current_recorded_pool'))
    win=rep if new_status=='unique_in_documented_and_current_recorded_pool' else None
    require(win==x['strict_only_if_revalidation_instates'] and r[K]==p['strict_recorded_representative'] and not (r[K] and r[K]!=win),
             'would alter a previously certified rank')
    p.update(recorded_competitors=rest,unbounded_or_overlapping_recorded_competitors=overlap,strict_recorded_representative=win,status=new_status)
    r.update(open_prior_competitors=[y for y in open_prior if y not in old_tuples],current_recorded_pool_status=new_status,**{K:win})
    a0=dict(lane=lane,language='de',word=n,model=m,rank_table=t,exact_removed_comparison_rows=oldrows,exact_removed_ordinals=ords,
       original_scope_kind=old['kind'],unchanged_active_counterpart=a,source_proof_sha256=P,member_or_frequency_changed=False,
       old_rank_sha256=x['rank_sha256'],old_pool_sha256=x['pool_sha256'],still_open=len(overlap),
       strict_current_pool_member=win,coverage_complete=False,global_certified=False)
    edits[t]=(r,p,a0)
    if t=='stage643_model_rank' and win:winners[m]=win
   mods[m]=edits
 require(len(mods)==7 and len(winners)=={'less':5,'cond':6}[lane],'incomplete or broader candidate replay')
 out.parent.mkdir(parents=True,exist_ok=True)
 with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
  v=Path(tmp)/'index.sqlite';shutil.copyfile(prev,v)
  with sqlite3.connect(v) as db:
   db.execute('begin immediate')
   db.execute('create table '+T+'(rank_table text,model text,payload text not null,primary key (rank_table,model)) without rowid')
   for m,ts in mods.items():
    for t,(r,p,a) in ts.items():
     db.execute('update '+t+' set payload=? where model=?',(canon(r),m))
     db.execute('update stage643_current_recorded_pool set payload=? where model=? and rank_table=?',(canon(p),m,t))
     db.execute('insert into '+T+' values (?,?,?)',(t,m,canon(a)))
   db.commit();require(db.execute('pragma quick_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
  os.replace(v,out)
 return dict(lane=lane,input_sha256=base,output_sha256=digest(out),model_scopes_changed=len(mods),
             strict_recorded_representatives_added=winners,no_global_certification_or_frequency_or_membership_change=True)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('root','proof','prev','out'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--lane',choices=('less','cond'),required=True);p.add_argument('--base-hash',required=True)
 a=p.parse_args();print(canon(apply(a.root,a.proof,a.prev,a.out,a.lane,a.base_hash)))
