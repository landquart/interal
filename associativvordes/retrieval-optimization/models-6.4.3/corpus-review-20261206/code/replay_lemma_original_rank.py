"""Recompute full frozen rank with prior exact overlays and new original lemma upper intervals."""
import collections,gzip,json,sys
from pathlib import Path
from automatic_frequency import canon,digest,dbread
from rank_closeout_frequency import compute,rows,dump
BASE='66f7befd45ad1d22f3879a4a3b6d2a5a150a08d3ebc6ad6d18f767611556f037'
def run(current,base,freq,pack,fr,reuse,ru,prior_rank,updated,out):
    previous=current/'index.sqlite';index=updated/'index.sqlite';queue=current/'remaining.jsonl.gz';before=json.loads((current/'rank/receipt.json').read_text()); caps=json.loads(gzip.decompress((current/'caps.json.gz').read_bytes()));frproof=json.loads(gzip.decompress((fr/'proof.json.gz').read_bytes()));rproof=json.loads(gzip.decompress((reuse/'proof.json.gz').read_bytes()));rec=json.loads((updated/'index.json').read_text());old_receipt=json.loads((reuse/'receipt.json').read_text())
    assert digest(previous)==BASE==before['inputs']['index']==caps['input_index_sha256']==frproof['source_index_sha256']==rproof['source_index_sha256']
    assert digest(ru/'index.sqlite')==rec['input_index_sha256'] and digest(index)==rec['output_sha256'] and digest(updated/'index.jsonl.gz')==rec['accepted_packet_sha256']
    prior=json.loads((prior_rank/'receipt.json').read_text()); assert prior['input_index_sha256']==rec['input_index_sha256'] and digest(prior_rank/'model-audit.jsonl.gz')==prior['rank_sha256']
    assert digest(queue)==before['inputs']['queue'] and digest(freq)==before['inputs']['frequency'] and digest(reuse/'proof.json.gz')==old_receipt['proof_sha256'] and digest(reuse/'model-audit.jsonl.gz')==old_receipt['rank_sha256']
    assert digest(fr/'model-audit.jsonl.gz')==rproof['prior_rank_sha256'] and digest(fr/'proof.json.gz')==rproof['prior_fr_proof_sha256']
    extra={(e['model'],e['key']):e['new_upper_F'] for e in frproof['edges']}
    for e in rproof['edges']:
        k=(e['model'],e['key']);extra[k]=min(extra.get(k,100),e['new_upper_F'])
    literal={(x['language'],x['word']):x['exact_approved_spelling_upper_F'] for x in caps['acted_on_source_spellings']}
    counts,result,pending=compute(index,queue,freq,pack.parent/'cross-source-model-frontier-ranking.jsonl.gz',protected_aliases=json.loads((pack/'protected-aliases-1.json').read_text())['matched_protected_aliases'],ordinary_aliases=list(rows(pack/'exact-owner-archive-aliases.jsonl.gz')),model_aliases=json.loads((pack/'reviewed-latin-model-aliases-1.json').read_text())['canonical_model_aliases'],documentary_outside=base/'documentary-outside.jsonl.gz',documentary_ceilings=pack/'documentary-exact-spelling-ceilings.jsonl.gz',extended_outside=base/'extended-outside.jsonl.gz',extended_ceilings=base/'extended-ceilings.jsonl.gz',inherited_gate=pack/'exact-inherited-role-methodology-review-v6.json.gz',prior_literal_bounds=literal,outside_grammatical_alias=pack/'fr-two-outside-noun-canonical-aliases.jsonl.gz',late_outside_source_ceiling=pack/'fr-puritaine-exact-approved-book-upper.jsonl.gz',additional_outside_bounds=extra)
    old={x['model']:x for x in rows(prior_rank/'model-audit.jsonl.gz')};assert len(old)==len(result)
    changes=[]
    for r in result:
        b=old[r['model']];assert r['finite_F'][0]==b['finite_F'][0] and r['finite_F'][1]<=b['finite_F'][1]+1e-10
        for key in ('admitted_finite_winner','captured_finite_winner','documented_winner'):
            if b[key]:assert b[key]==r[key]
            if b[key]!=r[key]:changes.append({'model':r['model'],'winner_kind':key,'before':b[key],'after':r[key]})
        if r['language'] not in ('de','fr','it'):assert r==b
        assert not r['global_certified']
    out.mkdir(exist_ok=False);dump(out/'model-audit.jsonl.gz',result);dump(out/'pending-ranking-impact.jsonl.gz',pending)
    receipt={'schema':'stage643-lemma-original-ranking-replay/1','input_index_sha256':digest(index),'queue_sha256':digest(queue),'previous_rank_sha256':prior['rank_sha256'],'prior_overlay_proof_sha256':digest(reuse/'proof.json.gz'),'lemma_source_proof_sha256':rec['accepted_packet_sha256'],'rank_sha256':digest(out/'model-audit.jsonl.gz'),'pending_sha256':digest(out/'pending-ranking-impact.jsonl.gz'),'counts':counts,'winner_changes':changes,'global_certified':0,'stage_completed':False};(out/'receipt.json').write_text(canon(receipt)+'\n');print(canon(receipt))
if __name__=='__main__':run(*map(Path,sys.argv[1:]))
