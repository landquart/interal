#!/usr/bin/env python3
"""Seal canonical Stage 5 positions/counts on the private persistent volume, without a second corpus copy."""
import argparse,collections,hashlib,json,time
from pathlib import Path
import stage1_build as base
from persistent_checkpoint import link_or_copy,certify_counts

def run(stage4,stage5,counts,dst):
    c=dst/'counts';p=dst/'patches';d=dst/'annotations-proofs';out=dst/'LATEST.json'; dst.mkdir(exist_ok=True,parents=True)
    s4=link_or_copy(stage4/'engine-lock.json',d/'engine-lock.json')
    s5=link_or_copy(stage5/'stage5-lock.json',p/'stage5-lock.json')
    e4=json.loads((d/'engine-lock.json').read_bytes());e5=json.loads((p/'stage5-lock.json').read_bytes())
    if e4['content_signature']!=e5['annotation_signature']:raise ValueError('canonical lock cross-binding')
    have=json.loads(out.read_bytes())['blocks'] if out.exists() else {}
    while True:
        updates=0
        for rp in sorted(stage5.glob('st5-*.json')):
            m=json.loads(rp.read_bytes());n=m['block']; key=str(n)
            if key in have:continue
            pp=stage4/f'annotations-{n:04d}.json'
            p4=json.loads(pp.read_bytes())
            if p4['annotation_sha256']!=m['stage4_sha256'] or p4['all_ids_sha256']!=m['id_sequence_sha256'] or m['inputs_signature']!=e5['signature']:
                raise ValueError('canonical count and annotation checkpoint not bound')
            pa=m['patch'];co=m['counts']
            ah=link_or_copy(pp,d/pp.name);rh=link_or_copy(rp,p/rp.name);ph=link_or_copy(stage5/pa['filename'],p/pa['filename'],pa['sha256']);ch=link_or_copy(counts/co['filename'],c/co['filename'],co['sha256'])
            certify_counts(c/co['filename'],m)
            if sum(1 for _ in base.zlines(p/pa['filename']))!=m['total_applied_reversible_changes']:raise ValueError('patch count verification')
            have[key]={'source_annotation_receipt_sha256':ah,'linguistic_audit_receipt_sha256':rh,'counts_sha256':ch,'patch_sha256':ph,
                       'preliminary_words':p4['preliminary_words'],'documents':p4['have_docs'],'tokens':m['post_totals']['tokens'],'den':m['post_totals']['denominator'],'applied_fixes':m['total_applied_reversible_changes']}
            updates+=1
        if updates:
            total={k:sum(v[k] for v in have.values()) for k in ('preliminary_words','documents','tokens','den','applied_fixes')}
            state={'scope':'Private canonical Stage5 checkpoint; only sealed receipts, patches and compressed counts. Full corpus and raw annotations are not copied.',
                   'annotation_lock_sha256':s4,'linguistic_audit_lock_sha256':s5,'verified_blocks':len(have),'totals':total,'blocks':have}
            base.put_json(out,state);print(base.dump({'new_canonical_sealed':updates,'canonical_sealed':len(have),'status_sha256':base.strong(out),**total}),flush=True)
        if (stage5/'stage5-manifest.json').is_file():
            r=json.loads((stage5/'stage5-manifest.json').read_bytes())
            if len(have)!=r['blocks']:raise ValueError('unsealed canonical blocks in otherwise complete manifest')
            link_or_copy(stage5/'stage5-manifest.json',p/'stage5-manifest.json')
            return
        time.sleep(20)
if __name__=='__main__':
    a=argparse.ArgumentParser()
    for k in ('stage4','stage5','counts','out'):a.add_argument('--'+k,type=Path,required=True)
    x=a.parse_args();run(x.stage4,x.stage5,x.counts,x.out)

