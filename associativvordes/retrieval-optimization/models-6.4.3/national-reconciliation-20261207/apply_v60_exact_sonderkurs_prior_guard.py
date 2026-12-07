#!/usr/bin/env python3
"""Retire only the two exact newer_open envelopes whose sole spelling is Sonderkurs."""
import argparse,hashlib,json,os,shutil,sqlite3,tempfile,zipfile
from pathlib import Path
from apply_reviewed_exact_compounds_and_source_rejoins import load,ARCH
from apply_v44_parent_reading_disambiguation import sha,plain
from reconcile_national_formation import canon,digest,require
M='stage643:model:curr:de:prefix:out:ex'
W='Sonderkurs'
T='stage643_v60_exact_sonderkurs_prior_rank_guards'
TABLES=('stage643_model_rank','stage643_working_rank')
CENSUS='6969d777a70eb045c96abb805cc34161a1ba2772608f91c5a012cf621908e635'
RAW='652a9f71f9c4c06392a59ebcacf7be1e7ec7f7524207e4b5a9f32f5e9a830401'
DE='3405adc801ae68406304f9317421d3df6bca74ffcaa041a88afc44c5a5debcbe'
DOCS={
 'duden-Kurs.html':('a5bece4ae4b6a6fd1a4a27493a2cfba127e120c6c6f206208c307cfd35de50a2','lateinisch cursus','https://www.duden.de/rechtschreibung/Kurs'),
 'duden-Exkursion.html':('c5f2504834cc724c5cfe7b287be377292f36e5ca6e12538d0705717a2f306e4d','lateinisch excursio','https://www.duden.de/rechtschreibung/Exkursion'),
 'goethe-kud-indexed.txt':('d4ba79af18055b3f32f91700584ae997eab41b3aa65a32c7c78a8ad6a7dde800','Sonderkurs Berlin','https://www.goethe.de/de/spr/sbp/eur/kud.html')
}
def guarded(root,proof,prev,out,lane,base):
 require(not out.exists() and digest(prev)==base and digest(root/'et11.zip')==ARCH,'immutable checkpoint or archive drift')
 census=proof/'whole-head-census-de.jsonl'
 require(digest(census)==CENSUS,'whole original dictionary census drift')
 a,=[q for q in load(census) if q['word'].casefold()==W.casefold()]
 r=a['raw'];s,=r['senses']
 require(a['edition']==DE and a['raw_sha256']==RAW and a['line']==474876
  and (r['lang_code'],r['word'],r['pos'])==('de',W,'noun')
  and not s.get('form_of') and not s.get('alt_of')
  and s['glosses']==['Kurs, der sich von den anderen unterscheidet, Besonderheiten aufweist']
  and r['etymology_texts']==['Ableitung von Kurs mit dem Präfix Sonder-'],'whole lexical route differs')
 for fn,(pin,s,_) in DOCS.items():
  f=proof/'source'/fn
  require(digest(f)==pin and s.casefold() in plain(f.read_text(errors='replace')).casefold(),'published source drift '+fn)
 with zipfile.ZipFile(root/'et11.zip') as ar:
  for row in ar.open('database/lexemes.jsonl'):
   z=json.loads(row)
   require(z['language']!='de' or not any(y.casefold()==W.casefold() for y in (z.get('lookup_forms')or[])+[z['original_spelling']]),'archival membership scope exists')
 q,=[x for x in load(root/'pos'/f'queue-{lane}'/'remaining-recorded-competitors.jsonl.gz') if x['kind']=='prior:newer_open' and x['model']==M]
 require(q['reference'] is None and q['language']=='de' and q['family']=='et11:family:curr'
  and q['possible_origins']==[dict(has_ledger=False,ordinal=i,origin_model=M,scope=None,word=W) for i in range(2)],'unexpected exact archived candidate origins')
 f=q['F_upper'];rr=['prior:newer_open',None,f,f]
 updates={}
 with sqlite3.connect(prev.resolve().as_uri()+'?mode=ro',uri=True) as db:
  mem,=[r for r in db.execute("""select m.id,m.sense_id,m.family,m.payload,b.model_id
     from membership m join lexical_identity l on l.id=m.lexeme_id join binding b on b.membership_id=m.id
    where m.language='de' and lower(l.word)=lower(?)""",(W,))]
  mid,sid,fam,payload,assigned=mem; mp=json.loads(payload)
  require(mid=='s642:membership:f2dd2e3fd4eea0473c4939a3d460cefb97b2f7e1df42ab18ad4656988dfd47b5'
    and sid=='s642:sense:55cccf6e4ca135d24cfe915d4bed50ebb9fae485d4d8a75b2b4acf820b930030'
    and fam=='et11:family:curr' and assigned=='stage643:model:curr:de:latin-pivot:cursus'
    and mp['development_only'] and mp['documented_model']==assigned and mp['documented_first_component']=='cursus_deverbal_action_noun'
    and mp['source']['published_binding']['source_sense_slot']==0
    and mp['source']['initial_review']['frozen_exact_head_pos_locators']==[dict(edition='de',line=474876,record_sha256=RAW,source_sha256=DE)],
    'live positive counterpart no longer matches the documentary scope')
  for t in ('residual','owner_model_resolution','direct_model_review','stage643_owner_scope_reapplication','stage643_national_residual_reconciliation'):
   require(not db.execute('select 1 from '+t+' where instr(lower(payload),lower(?)) limit 1',(W,)).fetchone(),'owner or residual protection: '+t)
  for t in TABLES:
   rp=db.execute('select payload from '+t+' where model=?',(M,)).fetchone()[0]
   pp=db.execute('select payload from stage643_current_recorded_pool where model=? and rank_table=?',(M,t)).fetchone()[0]
   r,p=json.loads(rp),json.loads(pp)
   aa=list(db.execute('select ordinal,payload from stage643_prior_frontier_bound where rank_table=? and model=? order by ordinal',(t,M)))
   require([i for i,_ in aa]==[0,1],'there is another compatible unknown prior row')
   for k,v in aa:
    e=json.loads(v);orig=e['origin_candidates']
    require(e['model']==M and e['rank_table']==t and e['ordinal']==k and e['prior']==['newer_open',None,100] and e['reconciled']==['newer_open',None,f]
      and [(x['ordinal'],x['word'],x['original']['word'],x['origin_model'],x['upper'],x['original']['reason'])for x in orig]==
          [(0,W,W,M,f,'newer_spelling'),(1,W,W,M,f,'newer_documentary_support')],'anonymous comparison still contains another origin')
   require(p['recorded_competitors']==p['unbounded_or_overlapping_recorded_competitors']==[rr,rr] and
        r['open_prior_competitors']==[['newer_open',None,f]]*2 and not r['open_internal_competitors'] and not r['open_external_competitors']
        and not r['new_or_changed_model_competitor_coverage_requires_recheck']
        and p['status']==r['current_recorded_pool_status']=='recorded_competitor_not_strictly_bounded'
        and not any(p[k] or r[k] for k in ('coverage_complete','global_certified'))
        and not p['strict_recorded_representative'] and not r['strict_representative_within_documented_and_recorded_residual_pool'],
        'prior table or scope no longer exactly as independently checked')
   winner,=p['possible_documented_representatives']
   require(winner==p['documented_representative']==r['documented_representative']=='et11:lexeme:3275' and
        r['documented_candidates']==[dict(F=[p['representative_F_lower']]*2,lexeme=winner,typed_frequency=True,word='Exkursion')],
        'new ranking must be separately assessed')
   p.update(recorded_competitors=[],unbounded_or_overlapping_recorded_competitors=[],strict_recorded_representative=winner,
            status='unique_in_documented_and_current_recorded_pool')
   r.update(open_prior_competitors=[],strict_representative_within_documented_and_recorded_residual_pool=winner,
            current_recorded_pool_status=p['status'])
   audit=dict(lane=lane,rank_table=t,language='de',word=W,model=M,exact_removed_comparison_rows=[rr,rr],
      exact_prior_ordinals=[o for o,_ in aa],exact_prior_receipts=[sha(v.encode()) for _,v in aa],
      word_only_origin_no_new_POS_identity=True,member_or_frequency_changed=False,
      previous_rank_sha256=sha(rp.encode()),previous_pool_sha256=sha(pp.encode()),
      sources={u:s for s,_,u in DOCS.values()},whole_head_census_sha256=CENSUS,
      unchanged_active_binding=dict(membership=mid,sense=sid,model=assigned,immutable_payload_sha256=sha(payload.encode())),
      retained_lexical_route=['Sonderkurs','Kurs','cursus'],excluded_model_pivot='excursio',
      new_strict_recorded_representative=winner,no_global_certification=True)
   updates[t]=(r,p,audit)
 out.parent.mkdir(parents=True,exist_ok=True)
 with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
  v=Path(tmp)/'index.sqlite';shutil.copyfile(prev,v)
  with sqlite3.connect(v) as db:
   db.execute('begin immediate')
   db.execute('create table '+T+'(rank_table text,model text,payload text not null,primary key (rank_table,model)) without rowid')
   for t,(r,p,a) in updates.items():
    db.execute('update '+t+' set payload=? where model=?',(canon(r),M))
    db.execute('update stage643_current_recorded_pool set payload=? where model=? and rank_table=?',(canon(p),M,t))
    db.execute('insert into '+T+' values (?,?,?)',(t,M,canon(a)))
   db.commit();require(db.execute('pragma quick_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
  os.replace(v,out)
 return dict(lane=lane,input_sha256=base,output_sha256=digest(out),duplicate_legacy_envelopes_retired=2,
             strict_recorded_representative='et11:lexeme:3275',global_certification_added=False,member_or_frequency_changed=False)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('root','proof','prev','out'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--lane',choices=('less','cond'),required=True);p.add_argument('--base-hash',required=True)
 a=p.parse_args();print(canon(guarded(a.root,a.proof,a.prev,a.out,a.lane,a.base_hash)))
