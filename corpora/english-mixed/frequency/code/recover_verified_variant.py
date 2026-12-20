#!/usr/bin/env python3
"""Permit an observed archive-provenance variant only behind prior-text and pool-identity checks.

Never report byte identity for the variant archive, or update the immutable Stage 1 manifest.
Bind the complete recurrence to the exact Stage 1 Library corpus and the old compact ledger.
"""
from __future__ import annotations
import argparse,hashlib,importlib.util,json,sqlite3
from pathlib import Path
import zstandard as zstd
import clean_stage2 as clean
import stage1_build as s

GUTENBERG='fiction_forum/fiction-verified.jsonl.zst'
FALLBACK_SHA='8a8a466ad63d565dd0c237a8e407d2ae65dbc8bd363f6bc1f6e31fe1b40c079d'
EXPECTED_OLD_MANIFEST_SHA='e5a21a0c561dfda450068c3ab7ab371979c1b27779c861dc08f602db5e1b57a4'
OLD_RESERVE=clean.SURPLUS

def old_ledger(inp,expected_main,old):
    rc=json.loads((inp/'compact-receipt.json').read_text())
    if rc['published_sha256']!=s.strong(expected_main) or s.strong(inp/rc['ledger_filename'])!=rc['ledger_sha256'] or s.strong(old)!=EXPECTED_OLD_MANIFEST_SHA:
        raise ValueError('unchanged published input ledger no longer verifies')
    meta={}
    for i,src,genre,n,raw,norm,site,authors,ct,rankprefix,thread in s.zlines(inp/rc['ledger_filename']):
        r=rankprefix+':'+s.HASH(s.SEEDBYTES+b'\0'+i.encode())
        if i in meta:raise ValueError('duplicate reserve ledger ID')
        meta[i]=(src,genre,n,raw,norm,site,authors,ct,r,thread)
    if len(meta)!=rc['surplus_metadata_documents']:raise ValueError('original ledger count')
    return rc,meta

def loadrun(path,name):
    x=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(x);x.loader.exec_module(m);return m

def overlay_sources(x,orig):
    """Apply one historical URL only when verified from the old full selected shard."""
    base=x.work/'verified-inputs';base.mkdir(exist_ok=True,parents=True)
    for pack in orig['files']:
        q=x.recovery/pack['path'];out=base/pack['path'];out.parent.mkdir(exist_ok=True,parents=True)
        if pack['path']!=GUTENBERG or s.strong(q)!=FALLBACK_SHA:
            if not out.exists():out.symlink_to(q.resolve())
            continue
        proof=q.with_name('proof-historical-stage2-clean-0252.jsonl.zst')
        report=json.loads(x.old_manifest.read_text())
        frozen=next(z['sha256'] for z in report['blocks'] if z['block']==252)
        if s.strong(proof)!=frozen:raise ValueError('Historical selected mirror proof mismatch')
        ref=next(z for z in s.zlines(proof) if z['id']=='pg:66628')
        qout=out.with_suffix('.tmp')
        changed=0
        with zstd.open(qout,'wb',cctx=zstd.ZstdCompressor(level=7,write_checksum=True)) as w:
            for d in s.zlines(q):
                if d['id']==ref['id']:
                    if ref['original_text_sha256']!=d['sha256'] or d['original_payload_sha256']!=ref['original_payload_sha256']:
                        raise ValueError('Mirror text/payload identity not proved')
                    url=ref['source_download_url']
                    if url!='https://gutenberg.pglaf.org/cache/epub/66628/pg66628.txt':
                        raise ValueError('Mirror URL binding drift')
                    # Preserve observed canonical source and original author; reinsert only the historically verified source field.
                    d['source_download_url']=url
                    changed+=1
                w.write(s.dump(d).encode()+b'\n')
        if changed!=1:raise ValueError('Historical mirror proof not uniquely consumed')
        qout.replace(out)
    eula=base/'oanc_hansard/OANC-license.txt'
    if not eula.exists():eula.symlink_to((x.recovery/'oanc_hansard/OANC-license.txt').resolve())
    return base

def main():
    a=argparse.ArgumentParser()
    for flag in ('recovery','package','stage1','old-manifest','work','out','report'):a.add_argument('--'+flag,type=Path,required=True)
    x=a.parse_args();x.work.mkdir(parents=True,exist_ok=True)
    rc,meta=old_ledger(x.package/'support',x.stage1,x.old_manifest)
    orig=json.loads((x.package/'source-manifest.json').read_text());prep=[]
    for pack in orig['files']:
        q=x.recovery/pack['path'];v=s.strong(q)
        if v==pack['sha256']:continue
        if pack['path']!=GUTENBERG or v!=FALLBACK_SHA:raise ValueError('Unknown change in input bytes: '+pack['path'])
        prep.append(dict(path=pack['path'],observed_sha256=v,frozen_sha256=pack['sha256'],reason='Mirror provenance differs for some Gutenberg books; verify frozen per-document hashes and ranks before using.'))
        keys=set()
        primary={d['id']:d for d in s.zlines(x.stage1) if d['source']=='Project Gutenberg'}
        for d in s.zlines(q):
            i,src,g,n,h=d['id'],d['source'],d['genre'],d['words'],d['sha256']
            if i in keys or src!='Project Gutenberg' or g!='fiction' or h!=s.HASH(d['text'].encode()) or not d.get('license') or n!=s.wordcount(d['text']):raise ValueError('Gutenberg observed row integrity')
            if i in primary:
                q0=primary[i]
                if (src,g,n,h,d['license'],d.get('country'))!=(q0['source'],q0['genre'],q0['words'],q0['sha256'],q0['license'],q0.get('country')):raise ValueError('primary Gutenberg content drift')
            elif i not in meta or (src,g,n,h,s.HASH(s.normalized(d['text']).encode()),s.site(d),s.author_keys(d),d['country'],s.rank(d),None)!=meta[i]:
                raise ValueError('Gutenberg surplus content / license-admission identity drift')
            keys.add(i)
        if len(keys)!=100 or not set(primary)<=keys:raise ValueError('Gutenberg volume or coverage')
        pack['sha256']=v
    actual_base=overlay_sources(x,orig)
    for spec in orig['files']:
        h=s.strong(actual_base/spec['path'])
        if h!=spec['sha256']:
            if spec['path']!=GUTENBERG or not prep:raise ValueError('Unexpected effective source change')
            spec['sha256']=h
            prep[0]['historical_selected_block_252_mirror_verified_sha256']=h
    s.put_json(x.work/'observed-sources.json',orig)
    loader=loadrun(x.package/'pipeline/build.py','build')
    import sys
    sys.modules['build']=loader
    freeze=loadrun(x.package/'pipeline/freeze.py','original_stage1_freeze')
    intake=x.work/'stage1-pool.sqlite'
    if not (x.work/'support-full'/'replay-receipt.json').exists():
        with sqlite3.connect(intake) as d:loader.ingest(actual_base,orig,d)
        freeze.freeze(actual_base,intake,x.recovery/'release',x.work/'support-full')
    fr=json.loads((x.work/'support-full'/'replay-receipt.json').read_bytes())
    sb=x.work/'support-full'/fr['filename']
    if fr['pool_identity']!=clean.POOL or fr['eligible_documents']!=rc['surplus_metadata_documents']+rc['published_documents'] or fr['surplus_documents']!=len(meta) or fr['release_sha256']!=s.strong(x.stage1) or fr['sha256']!=s.strong(sb):
        raise ValueError('Original complete admitted pool identity did not verify')
    identities=set()
    for d in s.zlines(sb):
        i=d['id']
        tup=(d['source'],d['genre'],d['words'],d['sha256'],s.HASH(s.normalized(d['text']).encode()),s.site(d),s.author_keys(d),d.get('country'),s.rank(d),d.get('thread_id') if d['genre']=='forum' else None)
        if i in identities or i not in meta or tup!=meta[i] or s.HASH(d['text'].encode())!=d['sha256']:raise ValueError('recovered surplus row outside prior ledger')
        if d['words']!=s.wordcount(d['text']):raise ValueError('recovered surplus word count drift')
        identities.add(i)
    if identities!=set(meta):raise ValueError('recovered corpus lost original reserve IDs')
    if not prep and fr['sha256']!=OLD_RESERVE:raise ValueError('unexpected surplus serialization mismatch')
    clean.SURPLUS=fr['sha256']
    db,info=clean.staging(x.stage1,sb,x.work/'stage2.sqlite',x.work/'support-full'/'replay-receipt.json',x.out)
    clean.finish(db,info,x.out,95000)
    new=x.out/'clean-manifest.json'
    c=zstd.ZstdDecompressor()
    old,m=(json.loads(p.read_bytes()) for p in (x.old_manifest,new))
    delta=[a for a in sorted(set(old)|set(m)) if old.get(a)!=m.get(a)]
    if not set(delta)<={'blocks'}:raise ValueError('Published cleaned stats or selection measures changed:'+str(delta))
    changed_blocks=[]
    for aa,bb in zip(old['blocks'],m['blocks'],strict=True):
        if aa==bb:continue
        if any(aa[k]!=bb[k] for k in aa if k not in ('sha256','jsonl_sha256')):raise ValueError('Changed block boundaries or word/genre counts')
        if 'fiction' not in bb['genres']:raise ValueError('Non-fiction shard no longer matches earlier hash')
        changed_blocks.append(bb['block'])
    verification={
        'exact_stage1_release_sha256':s.strong(x.stage1),'exact_admitted_pool_identity_sha256':fr['pool_identity'],
        'recovered_text_and_selection_identity_rows':fr['eligible_documents'],'verified_reserve_rows_against_each_prior_text_hash':len(identities),
        'old_reserve_compressed_sha256':OLD_RESERVE,'observed_reserve_compressed_sha256':fr['sha256'],
        'source_package_variants':prep,'historical_stage2_manifest_sha256':s.strong(x.old_manifest),'observed_stage2_manifest_sha256':s.strong(new),
        'stage2_manifest_metadata_only_variant':bool(delta),'changes_confined_to_fiction_blocks':changed_blocks,
        'stage2_cleaned_selection_counts_order_and_quotas_identical':True,'exact_stage2_manifest_bytes':s.strong(x.old_manifest)==s.strong(new),
        'corpus_word_count':sum(k['preliminary_words'] for k in m['blocks']),'cleaned_documents':sum(k['documents'] for k in m['blocks']),
        'independent_blind_packets_comparison_pending':True}
    s.put_json(x.report,verification);print(s.dump(verification),flush=True)

if __name__=='__main__':main()
