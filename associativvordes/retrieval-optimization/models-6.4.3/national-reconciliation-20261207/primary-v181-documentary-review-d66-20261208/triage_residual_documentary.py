"""Read-only, exact-key grouping of still-open V181 documentary work."""
import collections, hashlib, json, pathlib, sys
import validator as v

def enc(x):
    return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))

def main(queue,d1,d2,cumulative,held,out):
    inputs=(queue,d1,d2,cumulative,held)
    prior={v.indexkey(x) for f in (d1,d2,cumulative) for x in v.load(f)
           if f!=d2 or x.get('research_status')=='documented_model_reference'}
    original=v.load(queue)
    original_keys={v.indexkey(x) for x in original}
    blocked={v.indexkey(x): x['status'] for x in v.load(held)}
    assert len(original_keys)==len(original)==551 and prior<=original_keys
    assert blocked.keys()<=original_keys-prior
    groups=collections.defaultdict(list)
    category=collections.Counter()
    residual = [x for x in original if v.indexkey(x) not in prior]
    for x in residual:
        cond=x['slot'].get('conditional_formation') or {}
        model=cond.get('model')
        anchors=cond.get('anchors',[])
        same=[a for a in anchors if a.get('family')==x['family'] and a.get('language')==x['language'] and a.get('model')==model and a.get('scope')]
        hold=blocked.get(v.indexkey(x))
        state='documented_hold_this_pass' if hold else 'conditional_anchor_check' if model and same else 'documentary_route_or_anchor_needed'
        category[state]+=1
        word=x['reference'].split('\t')[0]
        key=(state,x['language'],x['family'],model if same else word)
        groups[key].append({
            'reference':x['reference'],
            'census_key':x['census_key'],'source':x['slot']['source'],
            'glosses':x['slot']['glosses'],
            'conditional_model':model,'conditional_scopes':sorted(a['scope'] for a in same),
            'hold':hold})
    order={'conditional_anchor_check':0,'documentary_route_or_anchor_needed':1,'documented_hold_this_pass':2}
    result=[{'classification':k[0],'language':k[1],'family':k[2],'group_key':k[3],
             'scopes':sorted(vs,key=enc)} for k,vs in sorted(groups.items(),key=lambda z:(order[z[0][0]],-len(z[1]),z[0]))]
    assert sum(map(lambda g:len(g['scopes']),result))==len(residual)
    assert len({(g['family'],r['census_key'],tuple(r['source'])) for g in result for r in g['scopes']})==len(residual)
    output=pathlib.Path(out); output.mkdir(exist_ok=False)
    data=''.join(enc(x)+'\n' for x in result).encode()
    (output/'triage.jsonl').write_bytes(data)
    cert={'input_sha256':[hashlib.sha256(pathlib.Path(f).read_bytes()).hexdigest() for f in inputs],
          'triage_sha256':hashlib.sha256(data).hexdigest(),
          'residual':len(residual),'exact_groups':len(result),'states':dict(category),
          'canonical_changes':False,'admissions':0,'frequency_writes':0,'rank_proof':False}
    (output/'triage-receipt.json').write_text(enc(cert)+'\n',encoding='utf-8')
    print(enc(cert))
if __name__=='__main__':main(*sys.argv[1:])
