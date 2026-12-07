#!/usr/bin/env python3
"""Replay genuine legacy outside-role provenance without typing the bare comparison key."""
import argparse,base64,gzip,hashlib,json,re
from collections import Counter,defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from reconcile_national_formation import canon,digest,require
LEGACY={
 'cross-source-model-frontier-ranking.jsonl.gz':('350ffdfc3790b5db9e58b0621b93468089ca5202b6a6b0dd3005f20eb7a6d196','e40aedb0bf5a93065ce16ac7902d84f0312c0a2be08245be6a3192d5f947425e'),
 'expanded-documentary-model-search.jsonl.gz':('6aa6cc433d8586283f6cbee9c47bd0f2671053ffecf71c8f75851f72b3eb7124','e7a0a3e17352233f1d18164e28bcc2e4bde513541229411fe1358b66ea98bdef'),
 'expanded-outside-model-neighbor-spelling-bounds.jsonl.gz':('ad3b3c30105f8f73fa2a80730b3074fbb9ce65245256ce7278fc8fb90b51cbe3','c9c9980a3a1a888f65d19665d02a90d7287d3232b59342f0ad036b5a0b01d279')}
DUMP={'en':'4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99',
      'de':'e16ea346863a1d0bc9e0533f83015b3847ec8b0a065ad2620b76a19bb005b520',
      'ru':'86a781a5685d614efd439e326eed0bf0ad9cda9f67b854f8b6c93212c5345b3e'}
# This exact legacy German publisher mirror is not substituted for the separate current German native edition.
def sh(b):return hashlib.sha256(b).hexdigest()
def rows(p):
    for line in gzip.open(p,'rb'):
        yield json.loads(line),sh(line.rstrip(b'\n'))
def out(name,ds):
    b=gzip.compress(''.join(canon(x)+'\n' for x in ds).encode(),mtime=0)
    name.write_bytes(b[:9]+bytes([255])+b[10:])
    return {'records':len(ds),'sha256':digest(name)}
def run(home,legacy,dumps,l44,new):
  g={};graph={};caps={};wanted=defaultdict(set);snap={};old={};pending={}
  for k,(c,u) in LEGACY.items():
    p=legacy/k;require(digest(p)==c and sh(gzip.decompress(p.read_bytes()))==u,'archived graph source drift '+k)
  for q,h in rows(legacy/'cross-source-model-frontier-ranking.jsonl.gz'):
    for x in q['observed_outside_candidates']:
      k=q['model'],x['key']
      require(k not in g,'duplicate exact grouped model/reference provenance')
      g[k]=(x,h,sh(canon(x).encode()))
  for fil,target in [('expanded-documentary-model-search.jsonl.gz',graph),('expanded-outside-model-neighbor-spelling-bounds.jsonl.gz',caps)]:
    for q,h in rows(legacy/fil):
      k=q['model'],q['word'],q['pos']
      require(k not in target,'duplicate historical graph role '+str(k))
      target[k]=(q,h)
  for lane in ('less','cond'):
    f=l44/lane/f'{lane}-exact-recorded-competition.jsonl.gz'
    snap[lane]=digest(f)
    old[lane]=defaultdict(list)
    for q,h in rows(home/'pos'/f'queue-{lane}'/'remaining-recorded-competitors.jsonl.gz'):
      if q['kind']=='external' and q['language'] in DUMP and q['reference'] and '\t' not in q['reference']:
        old[lane][q['model'],q['reference']].append((q,h))
    for q,h in rows(f):
      m,w,k=q['model'],q['ref'],q['language']
      if q['kind']!='external' or k not in DUMP or not w or '\t' in w:continue
      source=g.get((m,w))
      pending[lane,m,w]=(q,h,source)
      if not source:continue
      for x in source[0]['observations']:
        if x['lane']!='checked_reverse_search':continue
        obs,ref=graph.get((m,x['word'],x['POS']),({},None))
        if obs.get('source_pin')!=DUMP[k]:continue
        for y in obs['exact_dictionary_loci']:
          wanted[k].add(y[0])
  found={}
  def loc(k,line_numbers):
    fn=dumps/(k+'.gz')
    require(digest(fn)==DUMP[k],'wrong original frozen provider archive '+k)
    out={}
    for i,b in enumerate(gzip.open(fn,'rb'),1):
      if i in line_numbers:
        raw=json.loads(b)
        require(raw.get('lang_code')==k,'physical edition cannot be substituted '+k)
        out[i]=(b,raw)
        if len(out)==len(line_numbers):break
    require(len(out)==len(line_numbers),'historical physical coordinates out of range '+k)
    return out
  with ThreadPoolExecutor(max_workers=3) as e:
    futures={k:e.submit(loc,k,v) for k,v in sorted(wanted.items()) if v}
    for k,j in futures.items():found[k]=j.result()
  totals=Counter();ret=[];witness={}
  for (lane,m,w),(q,h,group) in sorted(pending.items()):
    k=q['language']; ln=old[lane][m,w]; opts=[]
    require(all(gx['reference']==w and gx['model']==m for gx,_ in ln),'unexpected old queue spelling')
    if group:
      p,rh,gh=group
      for x in p['observations']:
        d,dh=graph.get((m,x['word'],x['POS']),({},None))
        c,ch=caps.get((m,x['word'],x['POS']),({},None))
        locs=[]
        if x['lane']=='checked_reverse_search' and d.get('source_pin')==DUMP[k]:
          require(c.get('exact_dictionary_loci')==d['exact_dictionary_loci'],'unmerged older searches offer different coordinates')
          for endian in d['exact_dictionary_loci']:
            idx,raw_hash,slots,links=endian
            raw,z=found[k][idx]
            require(sh(raw)==raw_hash and z['word']==x['word'] and z['pos']==x['POS'],'saved physical witness does not replay')
            ls=[dict(slot=i,sense=z['senses'][i].get('id'),numbered_template_positions=links) for i in slots]
            witness[k,idx]=dict(language=k,line=idx,archive_sha256=DUMP[k],raw_sha256=raw_hash,raw_base64=base64.b64encode(raw).decode())
            locs.append(dict(line=idx,raw_sha256=raw_hash,dictionary_slots=ls,source_sha256=DUMP[k]))
        opts.append(dict(documented_source_word=x['word'],separate_documented_source_POS=x['POS'],
                         source_lane=x['lane'],source_proof_scope=x['proof_scope'],source_raw_scoped_loci=locs,
                         exact_old_search_graph_row_sha256=dh,old_spelling_observation_sha256=ch,
                         exact_spelling_equals_comparator=x['word']==w))
      c=('retained_one_documentary_role' if len(opts)==1 else 'retained_multiple_distinct_documentary_observations')
      totals[lane,k,c]+=1
      totals[lane,k,'with_replayed_physical_article']+=bool(any(x['source_raw_scoped_loci'] for x in opts))
    else: rh=gh=None;totals[lane,k,'no_pinned_older_group_found']+=1
    ret.append(dict(lane=lane,language=k,model=m,rank_ordinal=q['rank_ordinal'],exact_rank_pool_sha256=q['pool_sha256'],exact_rank_record_sha256=h,
                   reference=w,original_reference_POS=None,old_raw_queue_hashes=[s for _,s in ln],old_group_row_sha256=rh,old_group_unit_sha256=gh,
                   retained_old_observations=opts,no_POS_or_lexical_identity_assigned=True,no_model_membership_frequency_or_rank_mutation=True,
                   next_resolution='join_exact_current_authority_or_retain_ambiguity; older separate source role not necessarily the bare comparator meaning'))
  new.mkdir(parents=True,exist_ok=True)
  d={'current_export_sha256':snap,'legacy_dataset_sha256':LEGACY,'no_objective_impossibility_or_global_completion_from_missing_loci':True,
     'lane_tally':sorted(totals.items()),'rank_ledger':out(new/'legacy-grouped-external-provenance.jsonl.gz',ret),
     'physical_original_lexicography':out(new/'legacy-grouped-external-source-records.jsonl.gz',[v for _,v in sorted(witness.items())])}
  (new/'receipt.json').write_text(canon(d)+'\n');print(canon(d))
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('home','legacy','dumps','handoff','out'):p.add_argument('--'+k,type=Path,required=True)
 a=p.parse_args();run(a.home,a.legacy,a.dumps,a.handoff,a.out)
