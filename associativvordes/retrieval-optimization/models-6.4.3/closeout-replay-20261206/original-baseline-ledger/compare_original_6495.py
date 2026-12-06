#!/usr/bin/env python3
"""Read-only comparison of the authoritative 6,495-row baseline with a closeout replay."""
import argparse, base64, collections, gzip, hashlib, json, sqlite3
from pathlib import Path

BASE = 'd1ed30d8945b064d2f6ce25c4de66bb0a7ab4f3c9294877fdfb6d64fd994bbaf'
PROJECTION = 'c3d1f9a9c5c79b49244cfc37db2dbe66a0d73368'
EVENT_TYPES = ('exact_fixed642_later_suffix_reuse', 'exact_same_family_serial_graph')
GATES = ('residual', 'owner_model_resolution')
def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()
def connect(path):
    return sqlite3.connect(path.resolve().as_uri()+'?mode=ro&immutable=1', uri=True)
def dumps(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(',', ':'))
def compare(base, current, projection, ledger_out=None):
    if sha(base) != BASE:
        raise ValueError('Wrong original index SHA256')
    raw = gzip.decompress(base64.b64decode(b''.join(projection.read_bytes().split()), validate=True))
    if hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest() != PROJECTION:
        raise ValueError('Wrong serial projection Git blob')
    projected = {r['scope']: r for r in json.loads(raw)}
    errors = collections.defaultdict(list)
    with connect(base) as db, connect(current) as newer:
        for label, conn in [('original', db), ('current', newer)]:
            if conn.execute('PRAGMA quick_check').fetchall() != [('ok',)]:
                errors['sqlite_integrity_errors'].append(label)
        records, ranks = {}, {}
        # Check all identity values, ignoring only derived representative/rank metadata.
        for table, fields in [
                ('binding','membership_id,model_id'),
                ('membership','id,lexeme_id,sense_id,family,language'),
                ('lexical_identity','id,language,word'),
                ('model','id,family,language'),
                ('residual','id,payload,protected'),
                ('owner_model_resolution','scope,status,canonical_binding,payload')]:
            original, after = ({*c.execute(f'SELECT {fields} FROM {table}')} for c in (db,newer))
            after_ids = {row[0] for row in after}
            if absent := sorted(r[0] for r in original-after if r[0] not in after_ids):
                errors[table+'_missing'].extend(absent)
            if changed := sorted(r[0] for r in original-after if r[0] in after_ids):
                errors[table+'_changed'].extend(changed)
            if table in GATES and after-original:
                errors[table+'_extra'].extend(sorted(r[0] for r in after-original))
            records[table] = {'original': len(original), 'current': len(after), 'exact_retained': len(original & after)}
        before_events = list(db.execute('SELECT seq,payload FROM evidence_event ORDER BY seq'))
        after_events = list(newer.execute('SELECT seq,payload FROM evidence_event ORDER BY seq'))
        before = collections.Counter(p for _,p in before_events)
        after = collections.Counter(p for _,p in after_events)
        events = {label: dict(sorted(collections.Counter(json.loads(p)['type'] for p in counts.elements()).items())) for label,counts in
                [('original',before),('exact_retained', before & after),('historical_sidecar_required', before-after),('added',after-before)]}
        complete = {r['record']['scope']:r['record'] for _,p in before_events if (r:=json.loads(p))['type'] in EVENT_TYPES and r['record']['scope'] in projected}
        pre = dict(db.execute('SELECT id,payload FROM membership'))
        post = dict(newer.execute('SELECT id,payload FROM membership'))
        sidecar_scopes = []
        for i in sorted(pre.keys() & post.keys()):
            if pre[i] == post[i]:
                continue
            if i in projected and json.loads(pre[i]) == complete.get(i) and json.loads(post[i]) == projected[i]:
                sidecar_scopes.append(i)
            elif json.loads(pre[i]) != json.loads(post[i]):
                errors['membership_payload_unexplained'].append(i)
        if absent_scopes := sorted(projected.keys()-set(sidecar_scopes)):
            errors['membership_projection_not_exact'].extend(absent_scopes)
        pre = dict(db.execute('SELECT id,payload FROM model'))
        post = dict(newer.execute('SELECT id,payload FROM model'))
        rank_changes=collections.Counter()
        for i in pre.keys() & post.keys():
            a,b=json.loads(pre[i]),json.loads(post[i])
            changed={k for k in a.keys()|b.keys() if a.get(k)!=b.get(k)}
            rank_changes.update(changed)
            if changed-{'candidates','conditional_representative','frequency_replay_rank','frontier_replay_required',
                    'proof','status','unassigned_intake_competitors','working_representative'}:
                errors['model_payload_nonrank_changes'].append(i)
        ranks = dict(sorted(rank_changes.items()))
        query='SELECT b.membership_id,m.lexeme_id,m.language,b.F_lower,b.F_upper,b.typed_frequency FROM binding b JOIN membership m ON m.id=b.membership_id'
        pre={r[0]:r[1:] for r in db.execute(query)}
        post={r[0]:r[1:] for r in newer.execute(query)}
        changed_sources = collections.defaultdict(list)
        srcq='SELECT lexeme_id,source_id,ipm_lower,ipm_upper,lexical_point_ipm,state,evidence FROM ipm_lexeme_source'
        before_src={(r[0],r[1]):r[2:] for r in db.execute(srcq)}
        after_src={(r[0],r[1]):r[2:] for r in newer.execute(srcq)}
        for (l,s), r in sorted(after_src.items()):
            prior=before_src.get((l,s))
            if r==prior:
                continue
            proofs=json.loads(r[-1]).get('proofs',[])
            if r[2] is not None and proofs:
                changed_sources[l].append(s)
                continue
            if (r[3]=='verified_exact_contextual_lexical_floor' and proofs and
                0<r[0] and r[1] is not None and r[0]<r[1] and (prior is None or r[0]>prior[0])):
                for proof in proofs:
                    interval=proof.get('proposed_IPM_interval',proof.get('IPM'))
                    if (proof.get('lexeme')==l and proof.get('source')==s and proof.get('sense_IPM_certified') is False
                        and isinstance(interval,list) and len(interval)==2 and interval[0]==r[0] and r[1]<=interval[1]):
                        changed_sources[l].append(s)
                        break
        freq = []
        for i in sorted(pre.keys() & post.keys()):
            old,new=pre[i],post[i]
            if new==old:
                continue
            l,lang,L,U,T=old
            _,_,lo,hi,typed=new
            if not (L <= lo <= hi <= U and T <= typed):
                errors['nonmonotone_frequency'].append(i)
            if not changed_sources.get(l):
                errors['frequency_change_without_new_typed_source'].append(i)
            freq.append({'scope': i,'lexeme': l,'language':lang,'original_F':[L,U],'current_F':[lo,hi],
                'original_typed':bool(T),'current_typed':bool(typed),'new_source_proofs':changed_sources.get(l,[])})
        ledger_info=None
        if ledger_out:
            # Payload string retained byte-for-byte, with SQLite's original event sequence.
            events_raw=''.join(dumps({'seq':seq,'payload':p})+'\n' for seq,p in before_events).encode()
            with gzip.GzipFile(filename='',fileobj=ledger_out.open('wb'),mode='wb',mtime=0) as f:
                f.write(events_raw)
            ledger_info={'sha256':sha(ledger_out),'uncompressed_sha256':hashlib.sha256(events_raw).hexdigest(),
                'events':len(before_events),'bytes':ledger_out.stat().st_size}
    return {'original_sqlite_sha256':BASE, 'current_sqlite_sha256':sha(current),
        'checks':records,'membership_payloads_exact':len(pre)-len(sidecar_scopes)-len(errors.get('membership_payload_unexplained',[])),
        'membership_payloads_exact_via_pinned_serial_sidecar':len(sidecar_scopes),
        'ranks_only_changed_fields':ranks,
        'original_evidence_events':events,'original_ledger':ledger_info,
        'supplementary_frequency_changes':{'count':len(freq),'rows':freq},
        'mismatches':dict(sorted((k,sorted(v)) for k,v in errors.items())), 'passed':not errors}
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('base','current','projection'):p.add_argument('--'+k,type=Path,required=True)
    p.add_argument('--ledger-out',type=Path)
    r=compare(**vars(p.parse_args()))
    print(json.dumps(r,ensure_ascii=False,sort_keys=True,indent=2))
    raise SystemExit(not r['passed'])
