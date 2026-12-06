#!/usr/bin/env python3
"""Verify two independent locked replay results without changing either result."""
import argparse
import gzip
import json
from pathlib import Path

from restore_stage643_locked_projection import require, ro, sha

FILES = ('index.sqlite','receipt.json','remaining.jsonl.gz','rank/receipt.json',
         'rank/model-audit.jsonl.gz','rank/pending-ranking-impact.jsonl.gz',
         'rank/heritage-rank-scenarios.json','plan/plan.json','plan/work.jsonl.gz')
FROZEN = ('meta','residual','owner_model_resolution','intake_identity','archive_group',
          'ipm_source','ipm_spelling','ipm_lexeme','ipm_lexeme_source','ipm_replay_meta')


def verify(baseline, left, right, packet):
    digests = {name: sha(left/name) for name in FILES}
    require(all(sha(right/name) == digest for name,digest in digests.items()), 'independent replay drift')
    applied = json.loads((left/'receipt.json').read_text())
    require(applied['input_sha256']==sha(baseline/'index.sqlite'), 'audit baseline identity drift')
    require(sha(packet) in applied['applied_packets'], 'exact source packet not applied')
    with gzip.open(packet, 'rt') as f:
        evidence={r['scope']:r for r in map(json.loads,f)}
    require(set(evidence)==set(applied['new_scope_ids']), 'applied scope drift')
    with ro(left/'index.sqlite') as db:
        db.execute('attach ? as old', ((baseline/'index.sqlite').resolve().as_uri()+'?mode=ro&immutable=1',))
        for t in FROZEN:
            for a,b in (('main','old'),('old','main')):
                require(not db.execute(f'select 1 from (select * from {a}.{t} except select * from {b}.{t}) limit 1').fetchone(),
                        'frozen data drift '+t)
        for t,n in (('binding',len(evidence)),('model',applied['new_models']),('membership',len(evidence))):
            require(db.execute(f'select count(*) from (select * from main.{t} except select * from old.{t})').fetchone()==(n,),
                    'unexpected new rows '+t)
            require(not db.execute(f'select 1 from (select * from old.{t} except select * from main.{t}) limit 1').fetchone(),
                    'existing record was changed '+t)
        for i,row in evidence.items():
            kept = db.execute('''select m.lexeme_id,m.sense_id,m.family,m.language,b.model_id,b.F_lower,b.F_upper
                from membership m join binding b on m.id=b.membership_id where m.id=?''',(i,)).fetchone()
            expected=tuple(row[k] for k in ('lexeme','sense','family','language','documented_model'))+tuple(row['frequency_F'])
            require(kept==expected,'scope or F changed '+i)
            require(not db.execute('select 1 from old.binding where membership_id=?',(i,)).fetchone(),'scope existed in baseline')
        require(db.execute('pragma integrity_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),
                'SQLite integrity error')
    old_rank=json.loads((baseline/'rank/receipt.json').read_text())['counts']
    new_rank=json.loads((left/'rank/receipt.json').read_text())['counts']
    before=json.loads((baseline/'plan/plan.json').read_text())['queue_rows']
    after=json.loads((left/'plan/plan.json').read_text())['queue_rows']
    require(before-after==len(evidence), 'archive queue identity count drift')
    keys=('admitted_finite_winners','captured_finite_winners','open_comparisons','globally_certified')
    return {'schema':'stage643-post-frequency-survey/1','stage_completed':False,
            'packet_sha256':sha(packet),'input_index_sha256':applied['input_sha256'],
            'replay_sha256':digests,'outputs_match_independently':True,
            'bindings':applied['bindings'],'new_bindings':applied['new_bindings'],
            'new_models':applied['new_models'],'exact_scopes':sorted(evidence),
            'residual_archive_before':before,'residual_archive_after':after,
            'rank_before':{k:old_rank[k] for k in keys},
            'rank_after':{k:new_rank[k] for k in keys},
            'heritage_scenarios_unchanged':sha(baseline/'rank/heritage-rank-scenarios.json')==digests['rank/heritage-rank-scenarios.json'],
            'immutable_tables_verified':list(FROZEN)}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('baseline','left','right','packet','out'):
        p.add_argument('--'+k,type=Path,required=True)
    a=p.parse_args()
    receipt=verify(a.baseline,a.left,a.right,a.packet)
    with a.out.open('x') as out:
        out.write(json.dumps(receipt,sort_keys=True,ensure_ascii=False,indent=2)+'\n')
