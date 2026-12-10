"""Conservative read-only screen for newly documented exact formation scopes."""
import argparse, hashlib, json, sqlite3, subprocess, sys, unicodedata
from collections import Counter
from pathlib import Path

p = argparse.ArgumentParser()
p.add_argument('checkpoint', type=Path)
a = p.parse_args()
db = sqlite3.connect(a.checkpoint.resolve().as_uri()+'?mode=ro&immutable=1', uri=True)
RANKS = ('stage643_model_rank', 'stage643_working_rank')
OVERLAYS = tuple(f'stage643_v{n}_national_formation_scope_overlay' for n in (295,296))
def sha(text): return hashlib.sha256(text.encode()).hexdigest()
def get(query, *args):
    rows = db.execute(query,args).fetchall()
    assert len(rows)==len(rows[0])==1
    s=rows[0][0]
    return json.loads(s), sha(s)
def nfc(s): return unicodedata.normalize('NFC',s).casefold()
positive_replay=json.loads(subprocess.check_output([sys.executable,str(Path(__file__).with_name("frequency")/"replay.py"),str(a.checkpoint)]))
results=[]
for overlay in OVERLAYS:
    for cid, slot, o in db.execute(f'SELECT census_id,source_slot,payload FROM {overlay} ORDER BY census_id,source_slot'):
        x=json.loads(o)
        if x.get('disposition')!='exact_formation_documented_admission_separate': continue
        ref, model = x['reference'], x['proposed_model']
        assert model and not x['frequency_changed'] and not x['rank_changed'] and not x['membership_admitted']
        for t in RANKS:
            q,qh=get('SELECT payload FROM stage643_current_recorded_pool WHERE rank_table=? AND model=?',t,model)
            r,rh=get(f'SELECT payload FROM {t} WHERE model=?',model)
            known=q['strict_recorded_representative']
            assert q['language']==x['language']==r['language'] and known==r['strict_representative_within_documented_and_recorded_residual_pool']
            assert not r['global_certified'] and not q['global_certified']
            head, pos = ref.split('\t',1)
            exact=[z for z in q['recorded_competitors'] if z[1]==ref]
            aliases=[z for z in q['recorded_competitors'] if isinstance(z[1],str) and nfc(z[1].split('\t',1)[0])==nfc(head) and z[1]!=ref]
            # Require the exact typed edge; a folded alias alone cannot establish source identity.
            # Use the larger of historical and effective ceilings; no dependency on deferred source refinements.
            conservative=max((max(z[2:]) for z in exact+aliases),default=None) if exact else None
            floor=q['representative_F_lower']
            archived_bound=None
            archived_proof=None
            kq='rank_table=? AND model=?'
            if known and ref=='conventional\tnoun':
                tab='stage643_exact_national_recorded_rosters_d273'
                hist,hh=get(f'SELECT payload FROM {tab} WHERE {kq}',t,model)
                assert hist['winner']==known and hist['F'][0]==floor and hist['recorded_only'] and not hist['global_certified']
                for table, cond, args, expected in hist['archive_locks']:
                    _, actual=get(f'SELECT payload FROM {table} WHERE {cond}',*args)
                    assert actual==expected
                e,=[z for z in hist['proof']['full_original_roster'] if z[1]==ref]
                archived_bound=max(e[2:])
                archived_proof=dict(table=tab,sha256=hh,typed_edge=e,archive_locks_checked=len(hist['archive_locks']))
            if known and ref in ('resuspend\tverb',):
                tab='stage643_original_cap_model_disposition'
                hist,hh=get(f'SELECT payload FROM {tab} WHERE {kq}',t,model)
                bounds=[i for i in hist['external_blocker_source_intervals'] if i['candidate']==ref]
                w,=bounds
                assert hist['language']==x['language']=='en' and len(w['nonpoint_sources'])==4 and not aliases
                assert len(exact)==1 and exact[0] in hist['recorded_competitors'] and w['F_upper']==exact[0][-1]
                archived_bound=w['F_upper']
                archived_proof=dict(table=tab,sha256=hh,exact_old_whole_typed_head_envelope=w)
            independent=positive_replay['cases'].get(head)
            if independent:
                assert independent['model']==model and exact and independent['cap_F']<floor
                assert sorted(independent['old_recorded_reference_rows'][t])==sorted(exact+aliases)
                assert x['source'] in independent['registered_native_readings']
                archived_bound=independent['cap_F']
                archived_proof=dict(source_SHA=positive_replay['source_SHA'],compiler_SHA=positive_replay['compiler_SHA'],proof=independent)
            if not known:
                state='recorded_leader_already_open'
            elif independent:
                state='strict_under_broader_pinned_de_source_replay'
            elif archived_bound is not None and archived_bound<floor:
                state='strict_under_existing_locked_typed_head_envelope'
            elif conservative is None:
                state='exact_recorded_typed_cap_missing'
            elif floor is not None and conservative<floor:
                state='strict_even_under_recorded_historical_cap'
            else:
                state='tighter_documentary_cap_needed'
            results.append(dict(census_id=cid,source_slot=slot,reference=ref,pos=pos,model=model,rank_table=t,overlay=overlay,overlay_sha256=sha(o),recorded_pool_sha256=qh,rank_sha256=rh,incumbent=known,incumbent_floor=floor,exact_typed_edges=exact,spelling_alias_edges=aliases,conservative_recorded_head_upper=conservative,archived_bound=archived_bound,archived_proof=archived_proof,disposition=state,global_certified=False,top_five_certified=False))
assert len(results)==64
assert Counter(x['disposition'] for x in results[::2])=={'strict_even_under_recorded_historical_cap':5,'strict_under_existing_locked_typed_head_envelope':2,'strict_under_broader_pinned_de_source_replay':3,'recorded_leader_already_open':19,'tighter_documentary_cap_needed':3}
print(json.dumps(dict(records=results,scope_counts=Counter(x['disposition'] for x in results[::2]),proof_is_recorded_pool_only=True,complete=False),ensure_ascii=False,indent=2,sort_keys=True))
