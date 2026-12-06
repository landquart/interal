#!/usr/bin/env python3
"""Read publisher bytes under exact Git/DSpace locks; store only finite locator ledgers."""
from pathlib import Path
import collections as C, gzip, hashlib, io, json, sqlite3, sys, tarfile, unicodedata as U, urllib.request, urllib.error, zipfile
from concurrent.futures import ThreadPoolExecutor
w,d,repo,owner=map(Path,sys.argv[1:])
LANG={'deu':'de','eng':'en','esp':'es','spa':'es','fra':'fr','ita':'it','rus':'ru'}
def hashfile(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def js(p):return json.loads(p.read_bytes())
def norm(word):return U.normalize('NFC',word).casefold().strip()
def db(p):return sqlite3.connect(p.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
def pack(p,ls):
    with p.open('wb') as f,gzip.GzipFile(filename='',fileobj=f,mode='wb',mtime=0) as g:
        for x in ls:g.write((json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n').encode())
def request(url):
    # Requests use the locked revision, preserve encoded raw bytes, and never
    # substitute another dataset after a mismatch.
    return urllib.request.urlopen(urllib.request.Request(url,headers={'Accept-Encoding':'identity','User-Agent':'Interal source-lock verification'}),timeout=40)
def split(raw):
    return raw.rstrip(b'\r\n').split(b'\t')
def decode(b):return b.decode('utf-8')
def allowed(a,pin,sz):
    return (len(a)==sz and hashlib.sha256(a).hexdigest()==pin)
def connection_meta(res):
    return {'http_status':res.status,'url_final':res.geturl(),'content_length':res.headers.get('Content-Length'),
            'etag':res.headers.get('ETag'),'last_modified':res.headers.get('Last-Modified')}
def failure(a,e):
    return {'artifact':a['id'],'url_locked':a['url'],'expected_sha256':a['sha256'],'expected_bytes':a['bytes'],
            'verified':False,'exception_type':type(e).__name__,'error':str(e),'http_status':getattr(e,'code',None)}
def add_edge(index, out, s, t, sp,tp, raw,line,relation, details):
    ne,nt=norm(s),norm(t)
    if ne==nt:return
    opts=[(index.get(ne,()),t,tp,'source'),(index.get(nt,()),s,sp,'target')]
    if not any(z[0] for z in opts):return
    h=hashlib.sha256(raw).hexdigest()
    for seeds,wrd,pos,side in opts:
        for m,scope in seeds:
            k=(m,wrd,pos)
            x=out.get(k)
            if x:
                x['observations']+=1
                continue
            out[k]={'raw_line':line,'raw_sha256':h,'member_endpoint':side,'anchor_scope':scope,'source_lemma':s,
                    'target_lemma':t,'source_POS':sp,'target_POS':tp,'relation_type':relation,'observations':1,**details}
def morph(a,index):
    out={}; counts=C.Counter();is_inf=a['format']=='morphynet_inflection'
    try:
        H=hashlib.sha256();nbytes=0
        with request(a['url']) as r:
            meta=connection_meta(r)
            clen=meta['content_length']
            if clen and int(clen)!=a['bytes']:raise ValueError(f'Unexpected HTTP Content-Length {clen}')
            if a.get('member'):
                b=r.read(a['bytes']+1);nbytes=len(b);H.update(b)
                assert allowed(b,a['sha256'],a['bytes']),'compressed member pin mismatch'
                f=zipfile.ZipFile(io.BytesIO(b)).open(a['member'])
            else:f=r
            mh=hashlib.sha256();mb=0
            for line,raw in enumerate(f,1):
                if a.get('member'):mh.update(raw);mb+=len(raw)
                else:
                    nbytes+=len(raw);H.update(raw)
                    if nbytes>a['bytes']:raise ValueError('Publisher exceeded locked byte length')
                counts['physical_lines']+=1
                cs=split(raw)
                if len(cs)!=(4 if is_inf else 6):
                    counts['malformed_columns']+=1;continue
                s,t=map(decode,cs[:2])
                if is_inf:
                    # Use exact lemma/form only as inflection/alias evidence.
                    # Never create or feed outside lexical candidate rows from
                    # this data lane, even where an inflection is a homograph.
                    if norm(s) in index:counts['matched_model_lemma_rows']+=1
                    if norm(t) in index:counts['matched_model_surface_rows']+=1
                else:
                    sp,tp,affix,op=map(decode,cs[2:])
                    add_edge(index,out,s,t,sp,tp,raw,line,'direct_derivation_claim',{'affix':affix,'operation':op})
        assert nbytes==a['bytes'] and H.hexdigest()==a['sha256'],'raw SHA mismatch'
        if a.get('member'):
            assert mb==a['member_bytes'] and mh.hexdigest()==a['member_sha256'],'inner raw SHA mismatch'
        return ({'artifact':a['id'],'language':LANG[a['language']],'format':a['format'],'url_locked':a['url'],**meta,
            'verified':True,'exact_bytes':nbytes,'exact_sha256':H.hexdigest(),'counts':dict(counts),
            'verified_member_sha256':a.get('member_sha256'),'verified_member_bytes':a.get('member_bytes')},out)
    except Exception as e:return (failure(a,e),{})
def parse_ud(a,b,index):
    assert allowed(b,a['sha256'],a['bytes']),'member SHA mismatch'
    source={};report=C.Counter();out={}
    with gzip.GzipFile(fileobj=io.BytesIO(b)) as g:
        for raw in g:
            fs=split(raw)
            if fs==[b'']:continue
            if len(fs)!=10:report['invalid_node_field_count']+=1;continue
            i,_,word,pos=fs[:4]
            assert i not in source,('duplicated UDer node',a['id'],i)
            source[i]=(decode(word),decode(pos))
    with gzip.GzipFile(fileobj=io.BytesIO(b)) as g:
        for line,raw in enumerate(g,1):
            report['physical_lines']+=1
            fs=split(raw)
            if len(fs)!=10:continue
            i,_,w,tpos,_,_,parent,rel,other,_=fs
            if other:report['secondary_relations_held']+=1
            if not parent:continue
            report['main_relations']+=1
            pairs={kv.split(b'=',1)[0]:kv.split(b'=',1)[1] for kv in rel.split(b'&') if b'=' in kv}
            typ=decode(pairs.get(b'Type',b'unspecified'))
            origins=pairs.get(b'Sources',parent).split(b',')
            for j in origins:
                if j not in source:report['main_source_missing']+=1;continue
                sw,spos=source[j]
                add_edge(index,out,sw,decode(w),spos,decode(tpos),raw,line,typ,{'native_parent':decode(j),'native_target':decode(i),'declared_primary_parent':decode(parent)})
    report['lexical_nodes']=len(source)
    return dict(report),out
def uder(A, indexes):
    sample=A[0];container=sample['container']; req=sample['url'].replace('http://','https://',1)
    try:
        with request(req) as r:
            meta=connection_meta(r)
            b=r.read(container['bytes']+1)
        assert allowed(b,container['sha256'],container['bytes']),'UDer container SHA mismatch'
        assert hashlib.md5(b).hexdigest()==container['md5']
        res=[]
        with tarfile.open(fileobj=io.BytesIO(b),mode='r|gz') as t:
            members={a['container']['member']:a for a in A}
            for member in t:
                a=members.get(member.name)
                if not a:continue
                try:
                    v=t.extractfile(member).read(a['bytes']+1);counts,out=parse_ud(a,v,indexes[a['language']])
                    info={'artifact':a['id'],'language':a['language'],'format':a['format'],'url_locked':a['url'],**meta,
                        'verified':True,'exact_sha256':a['sha256'],'exact_bytes':a['bytes'],'verified_container_sha256':container['sha256'],
                        'counts':counts,'exact_archive_member':member.name}
                    res.append((info,out))
                except Exception as e:res.append((failure(a,e),{}))
            done={i['artifact'] for i,_ in res}
            res.extend((failure(a,ValueError('locked container member absent')), {}) for a in A if a['id'] not in done)
        return res
    except Exception as e:return [(failure(a,e),{}) for a in A]
if __name__=='__main__':
    source=repo/'data/morphology-evidence/sources/source-lock.json'
    lock='0ca240e9c42334e04ff188d329433b8e476d88a54a80da60d54eca9edaa2bbad';assert hashfile(source)==lock
    approved=[a for a in js(source)['artifacts'] if a['source']!='GLeMM']; assert len(approved)==23
    curr=w/'index.sqlite'; h=hashfile(curr);assert hashfile(owner)=='dd9165474dab9b739e35a5e2c6b218dfe456c26ad7457bd24e9b884a03b858a1'
    c,o=map(db,[curr,owner]); M=C.defaultdict(lambda:C.defaultdict(set)); own=C.defaultdict(set)
    cur={i:(f,l) for i,f,l in c.execute('SELECT DISTINCT v.id,v.family,v.language FROM model v JOIN binding b ON b.model_id=v.id')}
    family=set()
    for m,f,l,wrd,i in c.execute('SELECT b.model_id,m.family,m.language,x.word,m.id FROM binding b JOIN membership m ON m.id=b.membership_id JOIN lexical_identity x ON x.id=m.lexeme_id'):
        nw=norm(wrd);family.add((f,l,nw)); M[l][nw].add((m,i));own[m].add(nw)
    M={l:{k:sorted(v) for k,v in m.items()} for l,m in M.items()}
    banned=set();archive=set()
    for f,l,wrd,st,pay in o.execute('SELECT family,language,word,status,payload FROM archival_diagnostic'):
        y=json.loads(pay)
        if not f:f=y.get('family_label_id','').replace('et11:archive-family:','et11:family:')
        archive.add((f,l,norm(wrd)))
        if 'exclu' in st or 'exclu' in y.get('status',''):banned.add((l,norm(wrd)))
    for l,wrd in o.execute("SELECT e.language,e.word FROM owner_decision d JOIN owner_entry e ON e.id=d.entry_id WHERE d.status='excluded'"):banned.add((l,norm(wrd)))
    with gzip.open(w/'remaining.jsonl.gz','rt') as f:q=list(map(json.loads,f))
    for r in q:
        if r['protected']:banned.add((r['language'],norm(r['word'])))
    queue={(r['family'],r['language'],norm(r['word'])) for r in q if not r['protected']}
    ads=C.defaultdict(C.Counter); ledger=[]; rs=[]
    def incorporate(receipt,raw):
        if not receipt['verified']:
            rs.append(receipt);print(receipt,file=sys.stderr,flush=True);return
        l=receipt['language']; ct=C.Counter()
        for (m,wrd,pos),ev in sorted(raw.items()):
            f,_=cur[m];nw=norm(wrd);k=(f,l,nw)
            if (l,nw) in banned:key='protected_or_excluded_held'
            elif nw in own[m]:key='existing_same_model_member_headword'
            elif k in family:key='exact_headword_already_active_other_model'
            elif k in queue:key='admitted_archive_queue_headword'
            elif k in archive:key='archived_but_not_admitted'
            else:key='outside_morphology_neighbor_only'
            ct[key]+=1;ads[m,receipt['artifact']][key]+=1
            if key=='outside_morphology_neighbor_only':
                ledger.append({'model':m,'word':wrd,'morphology_POS':pos,'family':f,'language':l,'source':receipt['artifact'],
                    'source_sha256':receipt['exact_sha256'],'first_exact_row_locator':ev,'candidate_model_assignment_awarded':False,'candidate_membership_awarded':False})
        receipt['candidate_route_counts']=dict(ct);rs.append(receipt);print(receipt,file=sys.stderr,flush=True)
    with ThreadPoolExecutor(max_workers=4) as pool:
        a=[a for a in approved if a['source']=='MorphyNet'];a.sort(key=lambda i:(i['format']!='morphynet_derivation',i['bytes'],i['id']))
        uder_assets=[a for a in approved if a['source']=='UDer'];uj=pool.submit(uder,uder_assets,M)
        for job in [pool.submit(morph,a,M[LANG[a['language']]]) for a in a]:
            incorporate(*job.result())
        for re,x in sorted(uj.result(),key=lambda z:z[0]['artifact']):incorporate(re,x)
    assert len(rs)==23 and hashfile(curr)==h
    paths=[d/'publisher-horizon-candidates.jsonl.gz',d/'publisher-horizon-by-model.jsonl.gz']
    pack(paths[0],sorted(ledger,key=lambda v:(v['model'],v['word'],v['morphology_POS'],v['source'])))
    baked={x['artifact']:x for x in rs}
    art=C.defaultdict(list)
    for a in approved:art[LANG.get(a['language'],a['language'])].append(a['id'])
    model_manifest=[]
    for m,(f,l) in sorted(cur.items()):
        status={}
        for i in sorted(art[l]):
            re=baked[i];k=dict(ads[m,i])
            state=('raw_source_unavailable_or_pin_mismatch' if not re['verified'] else
                'full_inflection_lane_read_no_derivative_search' if re['format']=='morphynet_inflection' else
                'outside_edges_under_exact_endpoint_rule' if k.get('outside_morphology_neighbor_only') else
                'only_known_or_held_edges_under_exact_rule' if k else 'no_model_match_under_exact_rule')
            status[i]={'state':state,'counts':k}
        model_manifest.append({'model':m,'language':l,'family':f,'source_model_states':status,'global_inventory_closed':False})
    pack(paths[1],model_manifest)
    dt={'index_sha256':h,'approved_source_lock_sha256':lock,'raw_verified_sources':sum(s['verified'] for s in rs),
        'raw_files_requested':len(rs),'active_models':len(cur),'outside_morphology_candidate_rows':len(ledger),
        'distinct_model_headwords':len({(r['model'],norm(r['word'])) for r in ledger}),
        'observed_models':len({r['model'] for r in ledger}),'source_receipts':sorted(rs,key=lambda r:r['artifact']),
        'no_new_membership_or_model_assignments':True,'global_inventory_closed':False,
        'output_hashes':{r.name:hashfile(r) for r in paths},
        'method_limits':['Inflections were screened only as inflected surface or direct lemma evidence, not lexical candidates.',
            'UDer source/target exact primary relations were screened; secondary relations held unless later individually retrieved.',
            'A MorphyNet or UDer relation is a documentary lead but not a proven Interal family, sense, first formative, or independent gold.']}
    (d/'publisher-horizon-receipt.json').write_text(json.dumps(dt,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
    print({k:v for k,v in dt.items() if k!='source_receipts'})
