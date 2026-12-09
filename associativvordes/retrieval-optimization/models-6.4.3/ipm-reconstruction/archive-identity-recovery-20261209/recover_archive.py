#!/usr/bin/env python3
"""Recover the exact archival identities and all approved-list frequency observations.
Archive memberships and development receipts are immutable. Never infer a V181
canonical ID, lexical frequency from a spelling, or a sense from a POS bucket.
"""
import base64,collections,concurrent.futures,gzip,hashlib,json,math,multiprocessing,sys,unicodedata
from decimal import Decimal
from pathlib import Path
from fractions import Fraction

def require(test,reason):
    if not test: raise ValueError(reason)
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def norm(w): return unicodedata.normalize('NFC',w)
def read_jsonl(p): 
    op=gzip.open if p.suffix=='.gz' else open
    with op(p,'rt',encoding='utf8') as f:
        yield from map(json.loads,f)
def dump_json(p,o):p.write_text(json.dumps(o,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n',encoding='utf8')
def dump_rows(p,rows):
    with p.open('wb') as g,gzip.GzipFile(fileobj=g,filename='',mtime=0) as f:
        for x in rows:f.write((json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode())
def round_count(n,d):return (2*n*10**12+d)//(2*d)
def reconstruct_leipzig(rows):
    # All rows, not just the previously selected targets. Validate primitive count mass.
    require(len(rows)==356443,'Leipzig row count')
    a=[]
    for rank,w,v in rows:
        m=Decimal(v)*1000000;require(m>0 and m==int(m),'Leipzig precision')
        a.append((rank,w,int(m)))
    least=min(x[2] for x in a); S=10**12
    low=(2*S+2*least)//(2*least+1);high=(2*S)//(2*least-1)
    def undo(m,d):
        n=(m*d+S//2)//S
        return n if round_count(n,d)==m else None
    tests=[]
    for d in range(low,high+1):
        if any(undo(m,d) is None for _,_,m in a[:200]):continue
        ns=[undo(m,d) for _,_,m in a]
        if all(n is not None for n in ns):tests.append((d,ns))
    require(len(tests)==1,'ambiguous denominator')
    d,ns=tests[0];require(d==6434732 and sum(ns)==d and math.gcd(*ns)==1,'primitive denominator')
    return d,[(rank,w,m,n) for (rank,w,m),n in zip(a,ns)]
def single(xs):
    return len(xs)==1 and xs[0]['exact_target'] and xs[0]['lexical']>0 and xs[0]['senses']==xs[0]['lexical'] and xs[0]['pos'] in ('noun','verb','adj','adv') and xs[0]['etymology_number'] in (None,1) and not xs[0]['entry_is_form_or_alias']
def head_route(l,w,ids,heads,forms,dev):
    if len(ids)!=1:return None
    i=next(iter(ids)); ms=dev.get(i,[])
    if not ms:return None
    by=heads.get((l,w),{}); native=by.get(l,[]);eng=by.get('en',[])
    if not single(native) or (l!='en' and (not single(eng) or native[0]['pos']!=eng[0]['pos'])):return None
    pos=native[0]['pos']
    if not any(x['etymology_present'] for x in native+eng):return None
    if any(x['pos']!=pos or x['form_or_alias_senses'] or x['entry_is_form_or_alias'] or x['etymology_number'] not in (None,1) for xs in by.values() for x in xs):return None
    if forms.get((l,w)) or any(x['pos']!=pos or x['language']!=l or norm(x['word'])!=w for x in ms):return None
    matches=[]
    for m in ms:
        for x in [x for xs in by.values() for x in xs]:
            if any(len(z)>=4 and z[1]==x['source_sha256'] and z[2]==x['line'] and z[3]==x['raw_sha256'] for z in m['source_loci']):
                matches.append(m['id']);break
    if not matches:return None
    return {'pos':pos,'scopes':sorted(set(matches)),'dictionary_loci':[x for k,xs in sorted(by.items()) for x in xs]}
def main():
    root,db,artifacts,prior,out=map(Path,sys.argv[1:]); repo=root/'associativvordes/retrieval-optimization/models-6.4.3'; sys.path.insert(0,str(repo/'ipm-reconstruction'))
    from prepare_inputs import read_heads
    from scan_sources import scan
    from integrate_corrected_ipm import scores,annotated_native_route
    out.mkdir(parents=True,exist_ok=False)
    locks={"lexemes.jsonl":"907101149a49b3c885461a1aac9db9cf79eb04bcc01453084771007e14e3019e","memberships.jsonl":"2d23e5bf2aadc83240248dc689456af4aaa3b89ddb562d07a3f4c2af89c780a9","senses.jsonl":"7a2dcf3e231757dae14f7881e2728d28240a8d3176634de7737dfd86125561b5","frequency_records.jsonl":"e50b9eb6626cdf46bb756f276e9c7ae39be6bdee5dba14506a759892edae7561","sources.jsonl":"a1cffd5742bb29322d0e98076d4b6db1e45d903d9afd2aff8d8285c9a6a992af"}
    for f,h in locks.items():require(sha(db/f)==h,'archive lock '+f)
    lex={x['id']:x for x in read_jsonl(db/'lexemes.jsonl')}
    mem={x['id']:x for x in read_jsonl(db/'memberships.jsonl')}
    senses={x['id']:x for x in read_jsonl(db/'senses.jsonl')}
    require(len(lex)==len(mem)==len(senses)==13240,'archive dimensions')
    langset={'en','de','fr','es','it','ru'}
    sources={x['id']:x for x in read_jsonl(db/'sources.jsonl') if x['kind']=='frequency_list'}
    require(len(sources)==23,'approved source count')
    manifest_path=repo/'ipm-reconstruction/source-manifest.json'
    require(sha(manifest_path)=='b4991db74c122eace8a6eecf1c565da32a78b61f63a0b5ad5e6ab37cc501b074','manifest lock')
    manifest=json.loads(manifest_path.read_text())
    old=json.loads((prior/'receipt.json').read_text());require(len(old['sources'])==22,'previous receipt sources')
    old_targets=json.loads((prior/'targets.json').read_text());require(sha(prior/'targets.json')==old['targets_sha256'],'prior target pin')
    targets={l:set(map(norm,old_targets[l])) for l in langset}
    ids=collections.defaultdict(set)
    for i,r in lex.items():
        l=r['language'];w=norm(r['lemma_candidate']);targets[l].add(w);ids[l,w].add(i)
        targets[l].update(norm(a) for a in r['lookup_forms'] if a)
    dev_file=repo/'stage642-final-development-identities.json'
    require(sha(dev_file)=='dee24a64efce104eb7b54b5b389f5f1b5c5b5e2d0ec049177ba8a5b0f4f9097c','development envelope lock')
    d=json.loads(dev_file.read_text());compressed=base64.b64decode(d['data'],validate=True)
    require(hashlib.sha256(compressed).hexdigest()==d['sha256']=='4558e6aa6dd0ef38a0a0fe793eb49eb460861eed3a705ede3b659de20a5a3a2a','development compressed lock')
    raw=gzip.decompress(compressed)
    require(hashlib.sha256(raw).hexdigest()=='cbf0fd19773413e3e1ee8c44d5a84d29a2a842b372dc8cc80b345bfb3e5b2bde','development uncompressed lock')
    development=list(map(json.loads,raw.splitlines()));require(len(development)==2133,'development dimensions')
    dev=collections.defaultdict(list)
    for r in development:
        i,l,w=r['lexeme_id'],r['language'],norm(r['word']);ids[l,w].add(i);targets[l].add(w);dev[i].append(r)
    freq_rows=list(read_jsonl(db/'frequency_records.jsonl'));require(len(freq_rows)==51298,'archival source-record census')
    for r in freq_rows:
        if r['lookup_form']:targets[lex[r['lexeme_id']]['language']].add(norm(r['lookup_form']))
    targets={l:sorted(ws) for l,ws in targets.items()}
    dump_json(out/'targets.json',targets)
    # Exact current source-list lookup. Verify SHA-1 Git blob AND SHA-256,
    # retaining the source's native rank and spelling; no folding into an ID.
    configs={};observations={};approved_receipts={}
    for source_id,s in sorted(sources.items()):
        p=root/s['repository_path'];b=p.read_bytes()
        g=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
        require(g==s['git_blob_sha'],'Git blob pin '+str(p))
        sid='/'.join(p.parts[-2:]);h=hashlib.sha256(b).hexdigest()
        expected=manifest[sid]['adapted_sha256'] if sid in manifest else 'ff4cc4c96a64f4b66496b028c723527b6d54f749be30c46b8370af3425f7632a'
        require(h==expected,'approved SHA '+sid)
        data=json.loads(b,parse_float=Decimal);del b
        require(isinstance(data,dict) and len(data)==s['record_count'],'approved count '+sid)
        l=sid.split('/')[0];wanted={w.casefold() for w in targets[l]}
        hit=collections.defaultdict(list); all_leipzig=[]
        for rank,rec in data.items():
            require(rank.isdigit() and isinstance(rec,dict) and len(rec)==1,'rank row '+sid)
            (w,v),=rec.items();require(isinstance(v,(Decimal,int)) and not isinstance(v,bool) and Decimal(v).is_finite() and v>=0,'numeric IPM')
            if norm(w).casefold() in wanted:hit[norm(w).casefold()].append([rank,w,str(v)])
            if sid not in manifest:all_leipzig.append((rank,w,str(v)))
        approved_receipts[sid]={'sha256':h,'git_blob_sha':g,'rows':len(data),'matched_buckets':len(hit)}
        if sid not in manifest:
            require(sid=='de/deu_lemma_rank_word_ipm_corrected.json','unapproved extra source')
            den,counts=reconstruct_leipzig(all_leipzig);dump_rows(out/'leipzig-normalized-counts.jsonl.gz',({'rank':r,'word':w,'micro_ipm':m,'normalized_count':n} for r,w,m,n in counts))
            approved_receipts[sid].update({'normalized_denominator':den,'original_edition':None,'count_rows':len(counts)})
        del data
        configs[sid]={'language':l,'category':s['category'],'archive_source_id':source_id,'sha256':h}
        observations[sid]=hit
        print('approved source',sid,approved_receipts[sid],flush=True)
    require(set(configs)==set(manifest)|{'de/deu_lemma_rank_word_ipm_corrected.json'},'source identity coverage')
    # Extend source-native observations only for previously unscanned spelling classes.
    old_fold={l:{w.casefold() for w in old_targets[l]} for l in langset}
    delta={l:[w for w in targets[l] if w.casefold() not in old_fold[l]] for l in langset}
    extension=out/'native-extension';extension.mkdir()
    with concurrent.futures.ProcessPoolExecutor(max_workers=4,mp_context=multiprocessing.get_context('fork')) as pool:
        fs={pool.submit(scan,s,v,delta,artifacts,extension):s for s,v in sorted(manifest.items())}
        for f in concurrent.futures.as_completed(fs):f.result()
    reports={};original_receipts={}
    for s,spec in sorted(manifest.items()):
        fname=s.replace('/','__')+'.json'
        p=prior/fname;require(sha(p)==old['sources'][s]['sha256'],'old report pin '+s)
        a=json.loads(p.read_text());b=json.loads((extension/fname).read_text())
        require(a['source']==b['source']==spec and a['totals']==b['totals'] and a['pos_tags']==b['pos_tags'],'original source census '+s)
        require(not set(a['heads'])&set(b['heads']),'duplicate new rows')
        a['heads'].update(b['heads']);a['exact_target_words']=len(targets[spec['language']]);a['exact_matched_words']=len(set(targets[spec['language']])&a['heads'].keys());a['casefold_only_words']=sum(w not in set(targets[spec['language']]) for w in a['heads'])
        reports[s]=a
        original_receipts[s]={'raw_sha256':spec['sha256'],'parsed_rows':a['totals']['parsed_rows'],'matched_raw_rows':sum(map(len,a['heads'].values())),'exact_target_words':a['exact_target_words'],'exact_matched_words':a['exact_matched_words'],'prior_report_sha256':sha(p),'extension_sha256':sha(extension/fname)}
    # Reuse the locked dictionary evidence; only a uniquely documented head with an
    # exact source-locus bridge gets a source-annotated lexical interval.
    heads,forms,dictionary_locks=read_heads(artifacts,targets)
    routes={};counts=collections.Counter()
    id_spelling=collections.defaultdict(set)
    for (l,w),ls in ids.items():
        for i in ls:id_spelling[i].add((l,w))
    for (l,w),ls in sorted(ids.items()):
        route=head_route(l,w,ls,heads,forms,dev)
        if route and len(id_spelling[next(iter(ls))])==1:routes[next(iter(ls))]=route
    def profile(i,l,w):
        w=norm(w);pairs={};values={}
        for s,c in sorted(configs.items()):
            if c['language']!=l:continue
            r=reports.get(s);raw=r['heads'].get(w,[]) if r else []
            hits=observations[s].get(w.casefold(),[])
            v={'state':'unresolved_lexical_IPM','IPM':[0.,None],'approved_rows_exact':[a for a in hits if norm(a[1])==w],'approved_casefold_alternatives':[a for a in hits if norm(a[1])!=w],'source_native_exact_rows':raw,'source_native_report_present':bool(r),'source_native_original_sha256':manifest[s]['sha256'] if r else None}
            route=annotated_native_route(s,raw,r,routes.get(i)) if r else None
            if route:v.update(route);counts['new_scoped_native_intervals']+=1
            if not r:v['state']='approved_adaptation_recovered_original_edition_unresolved'
            pairs[s]=v;values[s]=v['IPM'];counts['source_pairs']+=1;counts['exact_approved_hit']+=bool(v['approved_rows_exact']);counts['native_observation_hit']+=bool(raw)
        F,cats,weighted=scores(configs,values)
        return {'lexeme':i,'language':l,'word':w,'sources':pairs,'source_annotated_F_interval':F,'categories':cats,'weighted_IPM_interval':weighted,'sense_IPM_certified':False,'canonical_v181_identity_certified':False}
    # IDs never inferred from identical spelling; only emit a profile for the exact
    # (ID, language, word) keys. If an ID has inconsistent spellings preserve both.
    profkeys=sorted((i,l,w) for (l,w),ls in ids.items() for i in ls)
    archive_bindings=[{'membership':m['id'],'lexeme':m['lexeme_id'],'sense':m['sense_id'],'family':m['family_id'],'model':m['model_id'],'archived_status':m['status'],'canonical_current_membership_inferred':False} for _,m in sorted(mem.items())]
    require(all(x['lexeme'] in lex and x['sense'] in senses for x in archive_bindings),'archive reference integrity')
    dump_rows(out/'archive-bindings.jsonl.gz',archive_bindings)
    dump_rows(out/'development-identities.jsonl.gz',development)
    dump_rows(out/'lexeme-source-observations.jsonl.gz',(profile(i,l,w) for i,l,w in profkeys))
    # Preserve prior archive source IDs and exact row-level locator, including exclusions.
    dump_rows(out/'archive-frequency-locators.jsonl.gz',({'frequency_id':r['id'],'membership':r['membership_id'],'lexeme':r['lexeme_id'],'source':r['source_id'],'lookup_form':r['lookup_form'],'old_IPM':r['ipm'],'old_status':r['status'],'locator':r['locator'],'old_scope':r['scope']} for r in freq_rows))
    dump_rows(out/'verified-head-routes.jsonl.gz',({'lexeme':i,**v} for i,v in sorted(routes.items())))
    dump_json(out/'receipt.json',{'schema':'archive-identity-frequency-recovery/1','archive_lexemes':len(lex),'archive_memberships':len(mem),'archive_frequency_rows':len(freq_rows),'development_memberships':len(development),'profile_keys':len(profkeys),'target_words':{l:len(ws) for l,ws in sorted(targets.items())},'delta_targets':{l:len(ws) for l,ws in sorted(delta.items())},'approved_sources':approved_receipts,'original_sources':original_receipts,'dictionary_locks':dictionary_locks,'verified_head_routes':len(routes),'counts':dict(counts),'canonical_v181_restored':False,'membership_changes':0,'model_changes':0,'production_changed':False,'sense_frequency_certified':False,'outputs':{p.name:sha(p) for p in sorted(out.iterdir()) if p.is_file()}})
if __name__=='__main__':main()
