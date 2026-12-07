#!/usr/bin/env python3
"""Prioritize comparisons using an admitted witness floor without certifying a winner."""
import argparse,collections, gzip,hashlib,json,math,sqlite3
from pathlib import Path
C=collections.Counter
sha=lambda b:hashlib.sha256(b).hexdigest()
def canon(o):return json.dumps(o,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def load(p):return map(json.loads,gzip.open(p,'rb'))
def run(export,dbs,out):
 counts={};pins={};witnesses={};outrows=[]
 for l,dbf in dbs.items():
  ft=export/l/f'{l}-exact-recorded-competition.jsonl.gz'
  mt=export/l/f'{l}-model-census.jsonl.gz'
  it=export/l/f'{l}-approved-lexeme-frequency-intervals.jsonl.gz'
  wt=export/'prioritized-national-worklist.jsonl.gz'
  with dbf.open('rb') as f:dp=hashlib.file_digest(f,'sha256').hexdigest()
  rp=json.loads((export/l/f'{l}-receipt.json').read_bytes())
  assert rp['database_sha256']==dp
  pins[l]={'sqlite':dp,**{p.name:sha(p.read_bytes()) for p in (ft,mt,it,wt)}}
  models={r['model']:r for r in load(mt)}
  interval={r['lexeme']:r for r in load(it)}
  stats=collections.defaultdict(C); rows=[]; names=collections.defaultdict(set); all_ordinals=collections.defaultdict(set)
  with sqlite3.connect(dbf.resolve().as_uri()+'?mode=ro',uri=True) as db:
   for row in load(ft):
    m=row['model'];lang=row['language']; all_ordinals[m,row['kind'],row['ref']].add(row['rank_ordinal'])
    # Retain exact original representative floor if available; using an
    # alternate admitted candidate must not manufacture a representative.
    if row['confirmed_F_floor'] is not None:continue
    stats[lang]['rows_from_models_without_single_incumbent']+=1
    best, src = max(((x['F'][0],x['lexeme']) for x in models[m]['documented_candidates'] if x['typed_frequency']),default=(0,''))
    current=row['current_F_upper']
    if not (math.isfinite(current) and 0<=current<best<=100):continue
    assert row['comparator_can_affect_representative']
    if (l,m) not in witnesses:
     fp,=db.execute('select F_lower from ipm_lexeme where id=? and language=?',(src,lang)).fetchone()
     assert fp==best==interval[src]['F'][0] and any(x['model']==m for x in interval[src]['live_scopes'])
     # Every proof uses an actual active binding and materialized lexical IPM;
     # it never shares a frequency with the compared word or sense.
     assert db.execute('select 1 from binding b join membership m on b.membership_id=m.id where m.lexeme_id=? and b.model_id=?',(src,m)).fetchone()
     witnesses[l,m]=(src,best)
    assert witnesses[l,m]==(src,best)
    p0,=db.execute("select payload from stage643_current_recorded_pool where model=? and rank_table='stage643_model_rank'",(m,)).fetchone()
    p=json.loads(p0);a=p['recorded_competitors'][row['rank_ordinal']]
    assert sha(p0.encode())==row['pool_sha256'] and a==[row['kind'],row['ref'],row['old_F_upper'],current]
    original_overlap=a in p['unbounded_or_overlapping_recorded_competitors']
    if original_overlap:
     # Some full conservative null-incumbent envelopes explicitly retain
     # every row. Audit the stored lower bound itself, not just stored flags.
     # Do not mutate those envelopes or apply this to archive / bare rows.
     rp0,=db.execute('select payload from stage643_model_rank where model=?',(m,)).fetchone()
     r0=json.loads(rp0); bound=r0.get('frequency_bounds')
     if not (p['status']=='documented_intervals_overlap' and p['representative_F_lower'] is None
         and p['unbounded_or_overlapping_recorded_competitors']==p['recorded_competitors']
         and p.get('documented_representative') is None and r0.get('documented_representative') is None
         and isinstance(bound,list) and bound and bound[0]==best and row['kind']=='external' and
         isinstance(row['ref'],str) and '\t' in row['ref'] and '\n' not in row['ref']):
      stats[lang]['already_stored_overlap_even_with_strict_witness_needs_review']+=1
      continue
     stats[lang]['conservative_all_held_typed_comparison_validated_against_stored_lower']+=1
    else:
     stats[lang]['existing_recorded_pool_already_knows_strict_domination']+=1
    stats[lang]['safe_to_deprioritize_for_representative_search_only']+=1
    x=dict(lane=l,model=m,language=lang,kind=row['kind'],reference=row['ref'],rank_ordinal=row['rank_ordinal'],exact_pool_sha256=row['pool_sha256'],
       exact_export_row_sha256=sha(canon(row).encode()),documented_witness=src,witness_F_lower=best,comparison_F_upper=current,
       strict_gap=best-current,stored_null_incumbent_holds_preserved=original_overlap,no_sole_representative_certified=True,no_membership_omitted=True,comparison_record_kept=True,
       original_names=sorted({v['word'] for q in row['prior_occurrences'] for v in q.get('possible_origins',[]) if v.get('word')}))
    rows.append(x)
    names[m,row['kind'],row['ref']].add(row['rank_ordinal'])
  for a in load(wt):
   if not a['needs_first_locus']:continue
   links=[x for x in a['links'] if x['lane']==l and x['status']=='needs_exact_documentary_work']
   if not links:continue
   elig={(u['model'],u['kind'],u['reference']) for u in links}
   if all(ident in names for ident in elig):
    # This is intentionally a scoped match; it does not apply to a union
    # where an undisambiguated second compared position could still matter.
    usable=True
    for m,k,r in elig:
     if all_ordinals[m,k,r]!=names[m,k,r]:usable=False;break
    if usable:stats[a['language']]['first_locus_all_unreviewed_links_in_this_projection_can_wait_for_rank_only']+=1
  counts[l]={k:dict(sorted(v.items())) for k,v in sorted(stats.items())}
  outrows.extend(rows)
 out.mkdir(parents=True,exist_ok=True)
 d=gzip.compress(''.join(canon(x)+'\n'for x in outrows).encode(),mtime=0)
 (out/'witness-prioritized-rank-only-comparisons.jsonl.gz').write_bytes(d)
 r=dict(version=1,lanes_counted_separately=True,counts=counts,inputs=pins,output_sha256=sha(d),
         never_omit_from_full_morphology_inventory=True,no_sqlite_or_formula_mutation=True,no_global_certification=True)
 (out/'witness-prioritized-rank-only-receipt.json').write_text(canon(r)+'\n')
 print(canon(r))
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('export','less','cond','out'):p.add_argument('--'+k,type=Path,required=True)
 a=p.parse_args();run(a.export,{'less':a.less,'cond':a.cond},a.out)
