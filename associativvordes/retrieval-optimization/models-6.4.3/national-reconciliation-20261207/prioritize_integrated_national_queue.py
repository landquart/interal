#!/usr/bin/env python3
"""Prioritize remaining literal documentary retrieval; retain all exact relations."""
import argparse, collections, gzip, hashlib, json, sqlite3, unicodedata
from pathlib import Path
from integrate_national_competitor_evidence import load
from reconcile_national_formation import canon, digest, require
from national_model_frequency_handoff import TABLES,RU29

def priority(args):
    packets=[(f,load(f)) for f in args.reviewed]
    done=set(); done_exact_live_model=set()
    for path,rows in packets:
        for x in rows:
            for link in x['exact_competitor_links']:
                if link.get('reference'):
                    done.add((link['projection'],x['language'],x['family'],link['model'],
                              link['reference'],x['word']))
    targets=collections.defaultdict(list)
    no_literal=[]; retired=[]
    for l in ['less','cond']:
        chosen=getattr(args,'live_'+l) or args.root/'current'/l/'index.sqlite'
        with sqlite3.connect(chosen.resolve().as_uri()+'?mode=ro',uri=True) as db:
            # Use only actually integrated documentary proofs. Existing
            # rank entries may still have alternate or untyped origins.
            tables={n for n, in db.execute("select name from sqlite_schema")}
            exact_exclusions=collections.defaultdict(list)
            for g in ('stage643_v34_exact_deformation_rank_guard','stage643_v36_verified_typed_deformation_rank_guards',
                      'stage643_v39_verified_exact_typed_root_guards','stage643_v58_exact_wrong_latin_donor_rank_guards','stage643_v60_exact_sonderkurs_prior_rank_guards','stage643_v62_exact_german_successor_prior_rank_guards','stage643_v64_interim_exact_prior_origin_rank_guards','stage643_v66_exact_typed_formative_rank_guards','stage643_v76_exact_bakwit_rank_guards','stage643_v78_exact_time_branch_rank_guards','stage643_v81_exact_extrapolate_rank_guards'):
                if g not in tables:continue
                for m, z in db.execute('select model,payload from '+g+" where rank_table='stage643_model_rank'"):
                    exact_exclusions[m].extend(json.loads(z)['exact_removed_comparison_rows'])
            for t in TABLES:
                if t not in tables: continue
                for m,ref,_,p0 in db.execute('select * from '+t):
                    x=json.loads(p0)
                    if not ref or (not ref.startswith('et11:membership:') and '\t' not in ref):continue
                    fam=x.get('family') or 'et11:family:'+m.split(':')[2]
                    done.add((l,x['language'],fam,m,ref,x['word']))
                    # The immutable model ID already encodes the exact family
                    # scope. An old display ID (et11 versus owner-family alias)
                    # is not a reason to fetch a documented typed row again.
                    done_exact_live_model.add((l,x['language'],m,ref,x['word']))
            if RU29 in tables:
                for m,pp in db.execute('select model,payload from '+RU29):
                    q=json.loads(pp); cat, ref, *_=q['rank_context']
                    if cat in ('external','prior:outside_open'):
                        done.add((l,'ru',q['family'],m,ref,q['word']))
            ranks={m:json.loads(p) for m,p in db.execute("select model,payload from stage643_current_recorded_pool where rank_table='stage643_model_rank'")}
            for q in load(args.root/'pos'/f'queue-{l}'/'remaining-recorded-competitors.jsonl.gz'):
                lang=q['language']
                if lang not in ('en','de','ru') or q['kind']=='internal': continue
                rank=ranks[q['model']]
                floor=rank.get('representative_F_lower')
                ref=q['reference']
                effective=[r[3] for r in rank['recorded_competitors'] if r[:2]==[q['kind'],ref]]
                ceiling=max(effective,default=q['F_upper'])
                if q['kind'].startswith('prior:') and ref is not None and not any(
                   x[:2]==[q['kind'],ref] for x in rank['recorded_competitors']):
                    retired.append(dict(lane=l,model=q['model'],reference=ref,kind=q['kind'],
                                        historical_row=q,no_new_membership_decision=True))
                    continue
                deleted=exact_exclusions[q['model']]
                if not effective and any(r[:2]==[q['kind'],ref] and (ref is not None or r[3]==q['F_upper'])
                                         for r in deleted):
                    retired.append(dict(lane=l,model=q['model'],reference=ref,kind=q['kind'],
                                        historical_row=q,no_new_membership_decision=True))
                    continue
                for i,o in enumerate(q.get('possible_origins',[])):
                    w=o.get('word'); ref=q['reference']
                    k=(l,lang,q['family'],q['model'],ref,w)
                    # Preserve the raw history even when an unmatched legacy
                    # envelope is not a current comparator. Do not send it back
                    # through the live first-locus queue, or assume its reason
                    # for absence is a proved lexical/membership exclusion.
                    if not effective:
                        status='legacy_origin_no_exact_current_rank_slot_review_separately'
                    else:
                        known=k in done or (l,lang,q['model'],ref,w) in done_exact_live_model
                        status='exact_word_POS_reading_already_has_documentary_work' if known else 'needs_exact_documentary_work'
                    row=dict(lane=l,model=q['model'],family=q['family'],reference=ref,kind=q['kind'],
                             origin_index=i,origin=o,ceiling=ceiling,representative_floor=floor,
                             status=status,record_sha256=hashlib.sha256(canon(q).encode()).hexdigest())
                    if not w:
                        no_literal.append(row)
                        continue
                    target=unicodedata.normalize('NFC',w)
                    pos=(ref.partition('\t')[2] or None) if ref and q['kind']=='external' else None
                    targets[lang,target,pos].append(row)
    result=[]
    for (lang,word,pos),rows in targets.items():
        unfinished=[r for r in rows if r['status']=='needs_exact_documentary_work']
        def impact(r):
            f=r['representative_floor'];u=r['ceiling']
            return 0 if f is None else 1+(u-f)/100 if u>=f else 0
        # Max impact per model; do not inflate work priority for overlaps
        # between projections or origination aliases.
        model_priorities={}
        for r in unfinished:
            k=r['family'],r['model']
            model_priorities[k]=max(model_priorities.get(k,0),impact(r))
        score=(sum(model_priorities.values()) + .15*len(model_priorities) + (.10 if pos else 0)) if unfinished else 0
        result.append(dict(language=lang,word=word,lookup_pos=pos,score=round(score,9),links=rows,
                           needs_first_locus=bool(unfinished),other_source_readings_not_cleared=True,grouping_is_retrieval_only=True,rank_before_identity_or_admission_not_changed=True))
    result.sort(key=lambda t:(-t['score'],t['language'],t['word'],t['lookup_pos'] or ''))
    paths=set(args.reviewed)
    fn=args.output
    fn.write_bytes(gzip.compress(''.join(canon(v)+'\n' for v in result).encode(),mtime=0))
    summary=dict(all_literal_lookup_targets=dict(collections.Counter(v['language'] for v in result)),
                 remaining_without_current_locus=dict(collections.Counter(v['language'] for v in result if v['needs_first_locus'])),
                 historical_lookup_targets_without_current_rank_slot=dict(collections.Counter(v['language'] for v in result
                     if any(r['status']=='legacy_origin_no_exact_current_rank_slot_review_separately' for r in v['links']))),
                 historical_no_exact_current_slot_not_lexical_exclusion=True,
                 any_wordless_source_ordinals=len(no_literal),target_file_sha256=digest(fn),
                 retired_comparison_source_rows=retired,
                 rank_snapshots={l:digest(getattr(args,'live_'+l) or args.root/'current'/l/'index.sqlite') for l in ['less','cond']},
                 proof_packet_sha256={f.name:digest(f) for f in sorted(paths)},source_queues={l:digest(
                    args.root/'pos'/f'queue-{l}'/'remaining-recorded-competitors.jsonl.gz') for l in ['less','cond']},
                 no_scope_elided_from_index=True)
    args.receipt.write_text(canon(summary)+'\n')

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--root',type=Path,required=True);p.add_argument('--reviewed',nargs='+',type=Path,required=True)
    p.add_argument('--live-less',type=Path);p.add_argument('--live-cond',type=Path)
    p.add_argument('--output',type=Path,required=True);p.add_argument('--receipt',type=Path,required=True)
    priority(p.parse_args())
