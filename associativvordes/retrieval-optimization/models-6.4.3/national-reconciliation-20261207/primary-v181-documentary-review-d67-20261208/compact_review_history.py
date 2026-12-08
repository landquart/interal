"""Index reviewed/held V181 scopes without promoting them or deduplicating by spelling."""
import collections,csv,hashlib,json,pathlib,re,sys
import validator as v

def enc(x):
    return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def digest(s):
    return hashlib.sha256(s).hexdigest()
def main(queue,d1,d2,cumulative,out,*ledgers):
    q=v.load(queue)
    original={v.indexkey(x):x for x in q}
    assert len(original)==len(q)==551
    applied={v.indexkey(x) for path in (d1,d2,cumulative) for x in v.load(path) if path!=d2 or x['research_status']=='documented_model_reference'}
    assert applied<=original.keys()
    slot_to_exact=collections.defaultdict(list)
    for k,x in original.items():
        slot_to_exact[(x['language'],*x['slot']['source'][1:3])].append(k)
    historical=collections.defaultdict(list)
    rejects=collections.Counter()
    manifest=[]
    for path in map(pathlib.Path,ledgers):
        data=path.read_bytes()
        manifest.append({'ledger':path.name,'sha256':digest(data)})
        if path.suffix=='.tsv':
            for n,x in enumerate(csv.DictReader(data.decode().splitlines(),delimiter='\t'),2):
                m=re.fullmatch(r'(\d+):([0-9/]+)',x['exact_source'])
                if not m:
                    rejects['tsv_unparsed']+=1
                    continue
                for index in m[2].split('/'):
                    keys=slot_to_exact[x['language'],int(m[1]),int(index)]
                    if len(keys)!=1:
                        rejects['tsv_unknown_or_ambiguous']+=1
                        continue
                    historical[keys[0]].append({'ledger':path.name,'line':n,'matched_on':'unique_source_line','status':x.get('status') or x['scope_status']})
        else:
            for n,line in enumerate(data.splitlines(),1):
                x=json.loads(line)
                k=v.indexkey(x)
                if k not in original or x['reference']!=original[k]['reference'] or x['language']!=original[k]['language']:
                    rejects['json_not_in_original']+=1
                    continue
                assert not x['canonical_changes']
                historical[k].append({'ledger':path.name,'line':n,'matched_on':'full_exact_key','status':x.get('status') or x.get('disposition')})
    residual=[(k,x) for k,x in original.items() if k not in applied]
    result=[dict(census_key=x['census_key'],family=x['family'],language=x['language'],reference=x['reference'],
                 source=x['slot']['source'],previous_reviews=historical.get(k,[])) for k,x in residual]
    count=collections.Counter('previous_review_located' if x['previous_reviews'] else 'not_in_imported_ledgers' for x in result)
    assert sum(count.values())==len(residual)
    assert len({v.indexkey(x) for x in result})==len(residual)
    data=''.join(enc(x)+'\n' for x in result).encode()
    report={'inputs':manifest,'records':len(result),'states':dict(count),'rejected_legacy_locators':dict(rejects),
            'ledger_scopes_already_disposed':len(historical.keys()&applied),'output_sha256':digest(data),'canonical_changes':False}
    dst=pathlib.Path(out); dst.mkdir(exist_ok=False)
    (dst/'review-pointers.jsonl').write_bytes(data)
    (dst/'history-receipt.json').write_text(enc(report)+'\n',encoding='utf-8')
    print(enc(report))
if __name__=='__main__':main(*sys.argv[1:])
