#!/usr/bin/env python3
"""Compact English pipeline status from actual checked filesystem state; never reads source contexts."""
import argparse,collections,datetime,hashlib,json
from pathlib import Path
C=collections.Counter

def load(p):
    try:return json.loads(p.read_bytes())
    except (FileNotFoundError,json.JSONDecodeError):return {}
def totals(path,kind):
    c=C();by={}
    for p in path.glob('annotations-*.json' if kind=='annotation' else 'st5-*.json'):
        r=load(p)
        if not r:continue
        n=r['block'];c['blocks']+=1
        if kind=='annotation':
            for src,dst in [('preliminary_words','preliminary_words'),('have_docs','documents'),('annotated_tokens','tokens')]:c[dst]+=r[src]
            by[n]=r['preliminary_words']
        else:
            c['documents']+=r['post_totals']['documents'];c['denominator']+=r['post_totals']['denominator']
            c['tokens']+=r['post_totals']['tokens'];c['applied_fixes']+=r['total_applied_reversible_changes']
            c['confirmed_occurrences']+=r['post_totals'].get('observed_dictionary_head',0)
            by[n]=r['stage4_sha256']
    return c,by
def stage_status(p,b):
    f=b/'final-frequency'; s=p/'state'; e=p/'evidence'
    check=load(e/'stage2-independent-recovery-check.json'); proof=load(e/'stage2-recovery-verification.json')
    blind=load(e/'stage7-blind-recovery-receipt.json'); dev=load(e/'charlm-in-domain-dev.json')
    early,_=totals(p/'annotations/primary-cached','annotation')
    primary_sealed=load(p/'sealed/primary-annotation-only/LATEST.json') or load(p/'sealed/primary/LATEST.json')
    can_sealed=load(p/'sealed/canonical-audit/LATEST.json')
    gold=load(b/'stage4/fast/engine-lock.json')
    can,by=totals(b/'stage4/fast','annotation');st5,tag=totals(f/'stage5','evidence')
    st5['matching_preliminary_words']=sum(by.get(i,0) for i in tag)
    mem=next((x for x in Path('/proc/meminfo').read_text().splitlines() if x.startswith('MemAvailable:')),'').split()
    out={'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds'),'stage2':check or {'recovering':not proof.get('exact_stage2_manifest_bytes',False)},
         'primary_work':dict(early),'sealed_primary_blocks':primary_sealed.get('verified_blocks',primary_sealed.get('fully_verified_blocks',0)),'sealed_primary_totals':primary_sealed.get('totals',{}),'sealed_canonical_audit_blocks':can_sealed.get('verified_blocks',0),
         'stage4_canonical':dict(can),'stage4_canonical_target_blocks':check.get('blocks',544),'stage4_canonical_target_words':check.get('clean_words',50_000_000),
         'stage4_reuse_binding':{k:gold[k] for k in ('cacheable_primary_documents','new_inference_documents','source_stage2_words') if k in gold},
         'stage5_canonical':dict(st5),'stage6_ready':(f/'stage6/stage6-receipt.json').is_file(),
         'stage7_selected_and_replayed_contexts':blind.get('holdout_contexts',0),'stage7_development_charlm_paired':dev.get('paired',{}),
         'stage7_mechanical_ready':(f/'stage7/mechanical-and-blind.json').is_file(),'stage7_rebuild_ready':(f/'stage7/rebuild-provenance.json').is_file(),
         'stage8_archive_ready':(f/'experiment-package/release-zip-check.json').is_file(),
         'memory_available_kib':int(mem[1]) if len(mem)>1 else None}
    return out
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('durable',type=Path);a.add_argument('work',type=Path);z=a.parse_args()
    print(json.dumps(stage_status(z.durable,z.work),ensure_ascii=False,sort_keys=True))

