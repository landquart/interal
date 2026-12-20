#!/usr/bin/env python3
"""Stage6: deterministic reduction and six-place IPM from the same unconditional denominator at three scopes."""
from __future__ import annotations
import argparse,collections,csv,hashlib,io,json,math,os,sqlite3
from pathlib import Path
import zstandard as zstd
import stage1_build as b
from audit_stage5_final import LEX, NONREAL

ACCEPT='observed_dictionary_head'
RANK_OUTPUT='english_mixed.lemma.cleaned_ipm6.json'
def ipm(n,d):
    if type(n)!=int or type(d)!=int or not 0<=n<=d or d==0:raise ValueError((n,d))
    q,r=divmod(n*1_000_000_000_000,d)
    q+=int(2*r>d or (2*r==d and (q&1)))
    return f'{q//1_000_000}.{q%1_000_000:06d}'
def normalize_status(st):
    if st==ACCEPT:return 'confirmed'
    if st.startswith('nonword_') or st.startswith('outside_') or st in ('foreign_flag','not_lexical_key'):return 'excluded'
    return 'unresolved'
def plus(c,a):
    for k,v in a.items():c[k]+=v
def ps(c):
    n=len(c);return dict(sorted(c.items()))
def sp_rank(a,b):
    v=set(a)&set(b);n=len(v)
    if n<2:return None
    d={k:i for i,k in enumerate(t for t in a if t in v)};e={k:i for i,k in enumerate(z for z in b if z in v)}
    ss=sum((d[k]-e[k])**2 for k in v);return 1-6*ss/(n*(n*n-1))
def stability(l,r,ks=(100,1000,5000)):
    z=[]
    for k in ks:
        a=[l for l,n in sorted(l.items(),key=lambda z:(-z[1],z[0]))[:k]]
        b=[l for l,n in sorted(r.items(),key=lambda z:(-z[1],z[0]))[:k]]
        h=set(a)&set(b);u=set(a)|set(b);z.append({'k':k,'left_size':len(a),'right_size':len(b),'common':len(h),'jaccard':round(len(h)/len(u),6) if u else None,'spearman_intersection':sp_rank(a,b)})
    return z
def receipt_file(db):
    h=hashlib.sha256()
    for x in db.execute('select genre,source,fold,lemma,upos,disposition,count from aggregate order by 1,2,3,4,5,6'):
        h.update(b.dump(x).encode()+b'\n')
    return h.hexdigest()
def sqlite_result(out,counts_dir,stage5,clean,dbpath,*,expected_words=50_000_000):
    manifest_path=Path(clean);m=json.loads(manifest_path.read_text());a=json.loads((stage5/'stage5-manifest.json').read_text())
    out.mkdir(exist_ok=True,parents=True)
    if dbpath.exists():raise ValueError('use a new reduction database')
    if a['blocks']!=len(m['blocks']) or sorted(map(int,a['blocks_sha256'].keys()))!=list(range(1,a['blocks']+1)):raise ValueError('missing stage5 blocks')
    db=sqlite3.connect(dbpath);db.execute('pragma temp_store=memory');db.execute('pragma synchronous=FULL')
    db.execute('create table aggregate(genre text,source text,fold integer,lemma text,upos text,disposition text,count integer,primary key(genre,source,fold,lemma,upos,disposition)) without rowid')
    db.execute('create table query_log(block int primary key,counts_sha text,word_count int,rows int)')
    denominators=collections.Counter();classes=collections.Counter();doc=0;words=0;seen=[]; start=0
    for manifest in sorted(m['blocks'],key=lambda x:x['block']):
        i=manifest['block'];mm=json.loads((stage5/f'st5-{i:04d}.json').read_text())
        if mm['inputs_signature']!=a['signature'] or mm['block']!=i or mm['post_totals']['documents']!=manifest['documents']:raise ValueError('block changed')
        patch=stage5/mm['patch']['filename']
        p=counts_dir/mm['counts']['filename']
        if b.strong(p)!=mm['counts']['sha256'] or b.strong(patch)!=mm['patch']['sha256']:raise ValueError('count or patch changed')
        if a['blocks_sha256'][str(i)]!={'counts':mm['counts']['sha256'],'patch':mm['patch']['sha256'],'annotation':mm['stage4_sha256']}:raise ValueError('manifest block mismatch')
        doc+=mm['post_totals']['documents'];words+=manifest['preliminary_words']; cnt=collections.Counter();n=0;prev=None; per=collections.Counter()
        def feed():
            nonlocal n,prev
            srcf=counts_dir/mm['counts']['filename']
            for src,ge,fold,l,p0,cl,count in b.zlines(srcf):
                rr=(src,ge,fold,l,p0,cl)
                if type(count)!=int or count<=0 or (prev is not None and rr<=prev) or ge not in b.TARGET or ((cl==ACCEPT) and p0 not in LEX):raise ValueError('bad or duplicate counter row')
                prev=rr;n+=1;cnt[cl]+=count
                if p0 not in NONREAL:per[(src,ge,fold)]+=count
                yield ge,src,fold,l,p0,cl,count
        with db:
            db.executemany('insert into aggregate values(?,?,?,?,?,?,?) on conflict(genre,source,fold,lemma,upos,disposition) do update set count=count+excluded.count',feed())
            den0={(s,g,k):n for s,g,k,n in mm['denominator_by_source_genre_fold']}
            if dict(per)!=den0 or sum(per.values())!=mm['post_totals']['denominator'] or sum(cnt.values())!=mm['post_totals']['tokens'] or n!=mm['num_counter_rows']:
                raise ValueError('block reconciliation')
            db.execute('insert into query_log values(?,?,?,?)',(i,mm['counts']['sha256'],sum(cnt.values()),n))
        denominators.update(per);classes.update(cnt);seen.append([i,mm['counts']['sha256'],mm['stage4_sha256']])
        if i%50==0:print(b.dump({'stage':6,'reduced_block':i,'total_blocks':len(m['blocks'])}),flush=True)
    if words!=expected_words or doc!=a['totals']['documents'] or sum(denominators.values())!=a['totals']['denominator']:raise ValueError('under/overcoverage')
    n0=sum(denominators.values());size={'corpus':{'all':n0},'genre':collections.Counter(),'source':collections.Counter(),'fold':collections.Counter()}
    for (s,g,f),n in denominators.items():size['source'][s]+=n;size['genre'][g]+=n;size['fold'][f]+=n
    summary=collections.Counter();pairs=collections.Counter();l0=collections.Counter();r0=collections.Counter()
    for fold,l,p,n in db.execute('select fold,lemma,upos,sum(count) as n from aggregate where disposition=? group by fold,lemma,upos order by fold,lemma,upos',(ACCEPT,)):
        pairs[(l,p)]+=n;summary[l]+=n;(l0 if fold==0 else r0)[l]+=n
    if sum(summary.values())!=classes[ACCEPT] or sum(pairs.values())!=sum(summary.values()):raise ValueError('numerator subset')
    # All POS counts retained and additionally indicate the observed highest-frequency POS(es).
    by_l=collections.defaultdict(dict)
    for (l,p),n in pairs.items():by_l[l][p]=n
    ranks=sorted(summary,key=lambda l:(-max(by_l[l].values()),l))
    head=out/'accepted-headwords.tsv';lp=out/'accepted-lemma-pos.tsv';rank=out/RANK_OUTPUT
    with head.open('w',encoding='utf-8',newline='') as h,lp.open('w',encoding='utf-8',newline='') as q,rank.open('w',encoding='utf-8',newline='') as j:
        h.write('lemma\tcount\tipm\tdominant_upos\tdominant_count\tdominant_ipm\n');q.write('lemma\tupos\tcount\tipm\n');j.write('{\n')
        for k,l in enumerate(ranks,1):
            counts=by_l[l];mx=max(counts.values());choices='|'.join(sorted(p for p,z in counts.items() if z==mx));n=summary[l];value=ipm(n,n0)
            h.write(f'{l}\t{n}\t{value}\t{choices}\t{mx}\t{ipm(mx,n0)}\n')
            for pp in sorted(counts):nn=counts[pp];q.write(f'{l}\t{pp}\t{nn}\t{ipm(nn,n0)}\n')
            j.write('  '+json.dumps(str(k))+': {'+json.dumps(l,ensure_ascii=False)+': '+ipm(mx,n0)+'}'+(',' if k<len(ranks) else '')+'\n')
        j.write('}\n')
    parts=out/'profiles-by-genre-source.tsv.zst'; z=zstd.ZstdCompressor(level=10,write_checksum=True)
    profile_by_scope=collections.Counter()
    dispositions_by_scope=collections.defaultdict(collections.Counter)
    with zstd.open(parts,'wt',encoding='utf-8',cctx=z) as w:
        w.write('scope\tsubcorpus\tlemma\tupos\tcount\tipm\tD\n')
        for col in ('genre','source'):
            for tag,l,p,n in db.execute(f'select {col},lemma,upos,sum(count) from aggregate where disposition=? group by {col},lemma,upos order by {col},lemma,upos',(ACCEPT,)):
                d=size[col][tag];w.write(f'{col}\t{tag}\t{l}\t{p}\t{n}\t{ipm(n,d)}\t{d}\n');profile_by_scope[col]+=1
        for g,src,cl,n in db.execute('select genre,source,disposition,sum(count) from aggregate group by 1,2,3 order by 1,2,3'):
            for kind,tag in [('genre',g),('source',src)]:dispositions_by_scope[(kind,tag)][cl]+=n
    b.put_json(out/'subcorpus-statistics.json',{'denominators':size,'dispositions':{a+'/'+b:dict(c) for (a,b),c in dispositions_by_scope.items()},
      'profile_rows':dict(profile_by_scope),'input_preliminary_words':words})
    # Private: for second lexicographic pass. Do not copy prompts or publish potential identifiers.
    candidates=out/'pending-evidence.tsv'
    with candidates.open('w',encoding='utf-8',newline='') as w:
        w.write('lemma\tupos\tcount\n')
        for l,p,n in db.execute("select lemma,upos,sum(count) as n from aggregate where disposition='unconfirmed_head_or_pos' group by lemma,upos order by n desc,lemma,upos"):
            w.write(f'{l}\t{p}\t{n}\n')
    low={'confirmed_singletons':sum(n==1 for n in summary.values())}
    meta={'stage':6,'input_stage5_manifest_sha256':b.strong(stage5/'stage5-manifest.json'),'stage2_manifest_sha256':b.strong(manifest_path),
          'sources':len(size['source']),'genres':len(size['genre']),'blocks':a['blocks'],'documents':doc,'clean_preliminary_words':words,'tokens':sum(classes.values()),'denominator':n0,
          'confirmed_numerator':sum(summary.values()),'accepted_headwords':len(ranks),'lemma_pos_pairs':len(pairs),'word_dispositions':dict(classes),'policies':a['inputs']['policies'],
          'fold_denominators':size['fold'],'fold_stability':stability(l0,r0),'absolute_vs_confirmed_non_normalized':True,'rank_uses_dominant_pos':True, 'all_pos_counts_preserved_in_tsv':True,'ipm_integer_rounding':'decimal half-even',
          'all_model_lemma_pos_fold_counts_sha256':receipt_file(db),'counts_by_source_genre_fold_denominators':[[*kk,v] for kk,v in sorted(denominators.items())],
          'inputs':seen,'artifact_sha256':{u.name:b.strong(u) for u in (head,lp,rank,parts,out/'subcorpus-statistics.json')},'first_pass_pending_terms_excluded_from_release':True,**low}
    b.put_json(out/'stage6-receipt.json',meta)
    print(b.dump({k:meta[k] for k in ('sources','genres','blocks','documents','tokens','denominator','confirmed_numerator','accepted_headwords','lemma_pos_pairs','confirmed_singletons')}),flush=True)

def main():
    a=argparse.ArgumentParser();a.add_argument('--counts',type=Path,required=True);a.add_argument('--stage5',type=Path,required=True);a.add_argument('--stage2-manifest',type=Path,required=True);a.add_argument('--out',type=Path,required=True);a.add_argument('--db',type=Path,required=True);x=a.parse_args()
    sqlite_result(x.out,x.counts,x.stage5,x.stage2_manifest,x.db)
if __name__=='__main__':main()

