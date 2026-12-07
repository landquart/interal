#!/usr/bin/env python3
"""Recognize previously unconsumed exact dictionary locators; reuse the locked POS reconciler."""
import argparse,collections,copy,json,sqlite3
from pathlib import Path
import raw_pos_update as raw
from full_scan import canon,gzwrite,sha
from resolve_head_ipm import POS
OLD=raw.scope_pos

def exact_scope_pos(p,rs):
    p=copy.deepcopy(p); w=p.get('word'); g=raw.gloss(p.get('gloss') or '')
    pr=p.get('proof') or {}; source=p.get('source') or {}; selected=collections.defaultdict(set)
    loc=pr.get('exact_authorized_scope_locus')
    if p.get('authority')=='reviewed_exact_recipient_reuse_v1' and isinstance(loc,dict) and loc.get('source_record_id') and p.get('scope') and pr.get('archive_gloss') and (not g or g==raw.gloss(pr['archive_gloss'])) and pr.get('lemma',w)==w:
        slots=pr.get('sense_slots') or {}
        for r in rs:
            if r['word']!=w or r['raw_sha256']!=pr.get('raw_sha256') or r['source_sha256']!=pr.get('source_edition_sha256') or r['pos']!=pr.get('source_pos') or r['line']!=pr.get('original_line'):continue
            for s in r['senses']:
                k=s['slot']; claimed=slots.get(str(k),[])
                if not s['alt'] and ((claimed and set(map(raw.gloss,claimed))&set(s['glosses'])) or (pr.get('slot')==k and set(map(raw.gloss,pr.get('source_gloss',[])))&set(s['glosses']))):selected[r['raw_sha256']].add(k)
        if selected and not g:p['gloss']=pr['archive_gloss']
    intake=source.get('intake_identity') or {} if isinstance(source,dict) else {}
    if p.get('authority')=='stage642_admitted_experimental' and intake.get('id')==p.get('scope') and intake.get('sense_id')==p.get('sense') and intake.get('lexeme_id')==p.get('lexeme') and intake.get('word')==w and intake.get('pos') in POS:
        for x in intake.get('source_loci',[]):
            if not isinstance(x,list) or len(x)!=5:continue
            ed,pin,line,h,slot=x
            for r in rs:
                if (r['edition'],r['source_sha256'],r['line'],r['raw_sha256'],r['word'],r['pos'])!=(ed,pin,line,h,w,intake['pos']):continue
                for s in r['senses']:
                    if s['slot']==slot and not s['alt'] and s['glosses']:
                        selected[h].add(slot)
                        if not p.get('gloss'):p['gloss']=s['glosses'][0]
    if selected:
        p['source']=dict(source) if isinstance(source,dict) else {}
        a=p['source'].get('reading_alignment') or {};a=dict(a) if isinstance(a,dict) else {}
        a['source_slots']=list(a.get('source_slots',[]))+[dict(raw_sha256=h,slots=sorted(z)) for h,z in sorted(selected.items())]
        p['source']['reading_alignment']=a
    ans=OLD(p,rs)
    if ans and selected:ans['new_verified_locators']={h:sorted(z) for h,z in sorted(selected.items())}
    return ans

def run(base,folder,rawdir,out):
    raw.scope_pos=exact_scope_pos
    c=sqlite3.connect(base.resolve().as_uri()+'?mode=ro',uri=True)
    data,stats,receipts=raw.collect(c,folder,rawdir);c.close()
    proofs=[p for k,v in sorted(data.items()) for p in v if any(q.get('new_verified_locators') for _,q in p['scope_proofs'])]
    out.mkdir(exist_ok=False,parents=True);gzwrite(out/'proofs.jsonl.gz',proofs)
    r=dict(input_sha256=sha(base),proofs=len(proofs),points=sum(x['lexical_point'] for x in proofs),caps=sum(not x['lexical_point'] for x in proofs),source_receipts=receipts,stats=dict(stats),proof_sha256=sha(out/'proofs.jsonl.gz'))
    (out/'receipt.json').write_text(canon(r)+'\n');print(canon(r))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--index',type=Path,required=True);p.add_argument('--dictionary-artifacts',type=Path,required=True);p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();run(a.index,a.dictionary_artifacts,a.raw,a.out)
