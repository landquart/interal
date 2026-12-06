"""Bound the fixed-inventory top-five sensitivity; does not score association or admit candidates."""
from collections import Counter, defaultdict
from pathlib import Path
import gzip, json, sys
from automatic_frequency import canon, digest

def report(checkpoint):
    base=checkpoint/'rank'
    receipt=json.loads((base/'receipt.json').read_text())
    path=base/'model-audit.jsonl.gz'
    if (digest(checkpoint/'index.sqlite')!=receipt['inputs']['index'] or
        digest(path)!=receipt['output_sha256']['model-audit.jsonl.gz']):
        raise ValueError('mixed rank and index inputs')
    rows=defaultdict(list)
    for r in map(json.loads,gzip.open(path,'rt')):
        rows[r['family'],r['language']].append(r)
    types=defaultdict(Counter)
    witnesses=[]
    for (f,l),rs in sorted(rows.items()):
        completeA=[r for r in rs if r['A']!=[0,100]]
        if completeA:types[l]['some_association_interval_narrower_than_unknown']+=1
        if len(rs)<=5:types[l]['at_most_five_models_in_fixed_inventory_inclusion_not_order_is_trivial']+=1;continue
        pos=sorted(r['model'] for r in rs if r['finite_F'][1]>0 and r['A']==[0,100])
        zero=all(r['finite_P'][0]==0 for r in rs)
        if zero and len(pos)>=6:
            # At the interval level, choose each listed positive F endpoint and
            # allow A at its respective endpoint. This proves these bounds alone
            # cannot establish one unique set; it is not a joint corpus feasibility claim.
            samples={'interval_witness_first_five':pos[:5],'interval_witness_last_five':pos[1:6]}
            witnesses.append({'family':f,'language':l,'documented_model_count':len(rs),'open_nonzero_possible_P':len(pos),**samples})
            types[l]['at_least_six_positive_possible_models_with_insufficient_A_bounds']+=1
        else:types[l]['other_more_than_five_cases_need_scope_specific_analysis']+=1
    return {'schema':'stage643-fixed-inventory-top5-sensitivity-to-unavailable-A/1','index_sha256':receipt['inputs']['index'],
           'rank_receipt_sha256':digest(base/'receipt.json'),'family_language_pairs':len(rows),'counts_by_language':dict(types),
           'witness_count':len(witnesses),'witnesses':witnesses,
           'actual_A_points_supplied':0,'actual_models_changed':0,'globally_certified':0,
           'claim':'This is an interval insufficiency witness in the current observed inventory only. Witness values are not probability, estimated A, jointly measured frequency feasibility, approved final selection, or proof that outside candidates are exhausted.'}

if __name__=='__main__':
    checkpoint,out=map(Path,sys.argv[1:])
    doc=report(checkpoint)
    out.write_bytes(gzip.compress((canon(doc)+"\n").encode(),mtime=0))
    print({k:v for k,v in doc.items() if k!='witnesses'})
