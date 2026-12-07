#!/usr/bin/env python3
"""Verify narrowly scoped supplemental source discoveries (not admissibility grants)."""
import argparse, json, sqlite3
from pathlib import Path
from integrate_national_competitor_evidence import load
from reconcile_national_formation import canon, digest, require

def audit(root, sources, packet):
    evidence=json.loads(packet.read_text())
    hashes={digest(f) for f in sources.iterdir() if f.name.startswith('duden-') or f.name in
             {'cedural-history.json','murray-existent.html','pountain-garcia-ortiz.pdf'}}
    queues={l:list(load(root/'pos'/f'queue-{l}'/'remaining-recorded-competitors.jsonl.gz')) for l in ['less','cond']}
    out={'queue_clues':[],'protected_notes':[]}
    for r in evidence['German_candidate_proofs']:
        require(r.get('candidate_morphology_only') and all(q['sha256'] in hashes for q in r['sources']),
                'source pin or authority mismatch')
        for l in r['lanes']:
            eligible=[q for q in queues[l] if (q['language'],q['family'],q['model'],q['kind'],q['reference'])==
                       ('de',r['family'],r['model'],'external',r['reference'])]
            require(len(eligible)==1,'DE queue was absent or ambiguous')
            out['queue_clues'].append(r|{'lane':l,'bound':eligible[0],'admitted':False})
    for r in evidence['protected']:
        require(all('sha256' not in s or s['sha256'] in hashes for s in r['sources']),
                'historical source checksum')
        receipts={}
        for l in queues:
            path=root/'current'/l/'index.sqlite'
            with sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True) as db:
                a=db.execute('select status,payload from direct_model_review where scope=?',(r['id'],)).fetchone()
                require(a and json.loads(a[1])['word']==r['word'] and json.loads(a[1])['language']=='en',
                        'protected source note exact scope mismatch')
                require(a[0] in ('protected_model_documented','documented_historical_alternatives'),
                        'unexpected previous active decision')
                receipts[l]={'database_sha256':digest(path),'previous_status':a[0]}
        out['protected_notes'].append(r|{'receipts':receipts,'membership_changed':False,
                                        'model_changed':False,'frequency_changed':False})
    return out|{'source_packet_sha256':digest(packet),'uncertainty_preserved':True}

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--root',type=Path,required=True);p.add_argument('--sources',type=Path,required=True)
    p.add_argument('--packet',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    a.out.write_text(canon(audit(a.root,a.sources,a.packet))+'\n')
