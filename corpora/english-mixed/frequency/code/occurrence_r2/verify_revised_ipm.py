#!/usr/bin/env python3
"""Independent Decimal and stream-merge verification of the released-to-R2 IPM delta.
No raw snippets, identity spans, or lexical adjudication keys are published from this check.
"""
import argparse,collections,csv,hashlib,json
from decimal import Decimal, ROUND_HALF_EVEN
from pathlib import Path
import zstandard as zstd
import stage1_build as base

ALLOW='observed_dictionary_head'
OUTPUT='english_mixed.lemma.cleaned_ipm6.json'
def value(n,d):return (Decimal(n)*Decimal(1000000)/Decimal(d)).quantize(Decimal('0.000001'),rounding=ROUND_HALF_EVEN)
def zero_filter(c):return {k:n for k,n in c.items() if n}

def pairs(folder,D):
 c={}
 for r in csv.DictReader((folder/'accepted-lemma-pos.tsv').open(),delimiter='\t'):
    q=r['lemma'],r['upos'];n=int(r['count']);
    if n<=0 or q in c or Decimal(r['ipm'])!=value(n,D) or len(r['ipm'].split('.')[-1])!=6:raise ValueError('bad or duplicate total POS row')
    c[q]=n
 return c

def comparison(a,b,D):
 z=collections.Counter();details=[]
 for k in sorted(a.keys()|b.keys()):
    old=a.get(k,0);new=b.get(k,0)
    if old!=new:z[k]=new-old;details.append([*k,old,new,format(value(old,D),'f'),format(value(new,D),'f')]);
 return z,details

def profile(folder,Ds):
 with zstd.open(folder/'profiles-by-genre-source.tsv.zst','rt',encoding='utf-8') as fp:
    prev=None
    for r in csv.DictReader(fp,delimiter='\t'):
        k=r['scope'],r['subcorpus'],r['lemma'],r['upos'];d=Ds[k[0]][k[1]];n=int(r['count'])
        if (prev is not None and k<=prev) or d!=int(r['D']) or n<=0 or Decimal(r['ipm'])!=value(n,d) or len(r['ipm'].split('.')[-1])!=6:raise ValueError('noncanonical IPM profile')
        prev=k;yield k,n

def merge_profiles(a,b,Ds):
 x,y=profile(a,Ds),profile(b,Ds);l,r=next(x,None),next(y,None);out=collections.Counter();details=[];sizes=collections.Counter()
 while l is not None or r is not None:
    if r is None or (l is not None and l[0]<r[0]):key,ln=l;rn=0;sizes['baseline']+=1;l=next(x,None)
    elif l is None or r[0]<l[0]:key,rn=r;ln=0;sizes['revised']+=1;r=next(y,None)
    else:
       key,ln=l;rn=r[1];l=next(x,None);r=next(y,None);sizes['baseline']+=1;sizes['revised']+=1
    if ln!=rn:out[key]=rn-ln;d=Ds[key[0]][key[1]];details.append([*key,ln,rn,format(value(ln,d),'f'),format(value(rn,d),'f'),d])
 return out,details,sizes

def global_head_proof(folder,pp,D):
 m=collections.defaultdict(dict)
 for (l,p),n in pp.items():m[l][p]=n
 ranking=sorted(m,key=lambda k:(-max(m[k].values()),k));payload=json.loads((folder/OUTPUT).read_text(),parse_float=Decimal)
 assert len(payload)==len(ranking) and list(payload)==[str(i+1) for i in range(len(ranking))]
 for i,l in enumerate(ranking,1):assert payload[str(i)]=={l:value(max(m[l].values()),D)}
 with (folder/'accepted-headwords.tsv').open() as fp:
    for i,(l,row) in enumerate(zip(ranking,csv.DictReader(fp,delimiter='\t'),strict=True),1):
       v=m[l];M=max(v.values());tot=sum(v.values());tags='|'.join(sorted(p for p,x in v.items() if x==M))
       assert row['lemma']==l and int(row['count'])==tot and int(row['dominant_count'])==M and row['dominant_upos']==tags and Decimal(row['ipm'])==value(tot,D) and Decimal(row['dominant_ipm'])==value(M,D)
 return {l:(i+1,max(m[l].values())) for i,l in enumerate(ranking)}

def main(work,old,revised,out):
 out.mkdir(exist_ok=True,parents=True); sr='stage6-receipt.json';ori=json.loads((old/sr).read_bytes());rev=json.loads((revised/sr).read_bytes());D=ori['denominator'];assert D==50_335_500
 for key in ('denominator','tokens','documents','blocks','sources','genres','clean_preliminary_words','fold_denominators','counts_by_source_genre_fold_denominators','policies'):assert ori[key]==rev[key],key
 for fp,v in ((old,ori),(revised,rev)):
    for n,h in v['artifact_sha256'].items():assert base.strong(fp/n)==h
 a=json.loads((old/'subcorpus-statistics.json').read_bytes())['denominators'];b=json.loads((revised/'subcorpus-statistics.json').read_bytes())['denominators'];assert a==b
 st=work/'application';evd=json.loads((st/'application-proof.json').read_bytes()); entries=json.loads((st/'addresses-to-count-deltas-private.json').read_bytes());assert len(entries)==26 and evd['old_and_new_full_denominator']==D and evd['previous_reduction_receipt_sha256']==base.strong(old/sr)
 g=collections.Counter();h=collections.Counter();c=collections.Counter();
 for row in entries:
    for v,z in ((row['previous'],-1),(row['revised'],1)):
       src,genre,fold,l,p,cls=v;c[cls]+=z
       if cls==ALLOW:g[(l,p)]+=z;h[('genre',genre,l,p)]+=z;h[('source',src,l,p)]+=z
 m=collections.Counter(rev['word_dispositions']);m.subtract(ori['word_dispositions']);assert zero_filter(m)==zero_filter(c)
 pp=pairs(old,D);qq=pairs(revised,D);assert sum(pp.values())==ori['confirmed_numerator'] and sum(qq.values())==rev['confirmed_numerator']
 diff,det=comparison(pp,qq,D);assert dict(diff)==zero_filter(g)
 prof,prof_detail,sizes=merge_profiles(old,revised,a);assert dict(prof)==zero_filter(h)
 j0=global_head_proof(old,pp,D);j1=global_head_proof(revised,qq,D);observed_IPM_changed=collections.Counter()
 for l in j0.keys()&j1.keys():
    observed_IPM_changed['rank_changed']+=int(j0[l][0]!=j1[l][0]);observed_IPM_changed['selected_max_count_changed']+=int(j0[l][1]!=j1[l][1])
 obs={'baseline':{'accepted_lemmas':len(j0),'lemma_pos_pairs':len(pp),'confirmed_occurrences':ori['confirmed_numerator'],'sha256_primary_rank_json':base.strong(old/OUTPUT)}, 'revised':{'accepted_lemmas':len(j1),'lemma_pos_pairs':len(qq),'confirmed_occurrences':rev['confirmed_numerator'],'sha256_primary_rank_json':base.strong(revised/OUTPUT)},
      'delta':{'confirmed_occurrences':rev['confirmed_numerator']-ori['confirmed_numerator'],'added_lemma_keys':len(j1.keys()-j0.keys()),'removed_lemma_keys':len(j0.keys()-j1.keys()),'global_lemma_pos_counts_changed':len(diff),
              'source_profile_rows_changed':sum(k[0]=='source' for k in prof),'genre_profile_rows_changed':sum(k[0]=='genre' for k in prof),**dict(observed_IPM_changed),'word_dispositions':zero_filter(c)},
      'independent_readback_exact':True,'mechanical_and_statistical_checks_distinct':True,'original_800_NOT_reused_to_claim_acceptance':True,'IPM_invariant_D':D,
      'independently_stream_checked_profile_rows':dict(sizes),'complete_input_reduction_receipt_sha256':base.strong(old/sr),'revised_reduction_receipt_sha256':base.strong(revised/sr),'global_rounding_method':'independent Decimal half-even 6 places',
      'complete_official_revised_JSON_and_lemma_POS_tsv_checked':True,'complete_all_profile_rows_independently_reconciled_against_expected_only_exact_deltas':True}
 for n,header,rows in [('release-delta-lemma-pos.tsv',('lemma','upos','baseline_count','revised_count','baseline_ipm','revised_ipm'),det),('release-delta-profiles.tsv',('scope','subcorpus','lemma','upos','baseline_count','revised_count','baseline_ipm','revised_ipm','denominator'),prof_detail)]:
   with (out/n).open('w',encoding='utf-8',newline='') as f:w=csv.writer(f,delimiter='\t',lineterminator='\n');w.writerow(header);w.writerows(rows)
 base.put_json(out/'independent-ipm-verification.json',obs);print(base.dump(obs),flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();
 for z in ('work','old','revised','out'):p.add_argument('--'+z,type=Path,required=True)
 a=p.parse_args();main(a.work,a.old,a.revised,a.out)
