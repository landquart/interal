#!/usr/bin/env python3
"""Read-only, twelve-file raw GLeMM candidate census; morphology is discovery only."""
from pathlib import Path
import bz2,collections as C,gzip,hashlib,io,json,sqlite3,sys,unicodedata as U,zipfile
from concurrent.futures import ProcessPoolExecutor
w,d,repo,ga,owner=map(Path,sys.argv[1:])
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def db(p):return sqlite3.connect(p.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
def js(p):return json.loads(p.read_bytes())
def norm(word):return U.normalize('NFC',word).casefold().strip()
def pack(p,ls):
    with p.open('wb') as f,gzip.GzipFile(filename='',fileobj=f,mode='wb',mtime=0) as g:
        for x in ls:g.write((json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n').encode())
LANG={'deu':'de','eng':'en','esp':'es','fra':'fr','ita':'it','rus':'ru'}
def scan(a,source_count,anchors):
    with zipfile.ZipFile(ga) as z: raw=z.read(a['path'])
    assert len(raw)==a['bytes'] and hashlib.sha256(raw).hexdigest()==a['sha256']
    f=bz2.BZ2File(io.BytesIO(raw))
    cols=f.readline().decode().rstrip('\r\n').split('\t')
    assert cols[:7]==['lemma1','cat1','lemma2','cat2','stem','exponent1','exponent2']
    records=0; linked=0; hit=C.defaultdict(C.Counter); loc={}
    for line,buf in enumerate(f,2):
        fields=buf.rstrip(b'\r\n').split(b'\t');records+=1
        assert len(fields)==len(cols)
        w1,w2=fields[0].decode(),fields[2].decode()
        n1,n2=norm(w1),norm(w2)
        if n1==n2:continue
        one,two=anchors.get(n1,()),anchors.get(n2,())
        if not one and not two:continue
        linked+=1
        h=hashlib.sha256(buf).hexdigest()
        for seeds,wrd,pos,i in ((one,w2,fields[3].decode(),1),(two,w1,fields[1].decode(),2)):
            for m,scope in seeds:
                k=m,wrd,pos
                hit[k]['matching_seed_scope_edges']+=1
                if k not in loc:
                    loc[k]={'line':line,'raw_row_sha256':h,'anchored_scope':scope,'anchored_endpoint':i,
                            'exact_endpoints':[w1,w2],'endpoint_morphology_tags':[fields[1].decode(),fields[3].decode()]}
    assert records==source_count,(a['id'],records,source_count)
    return ({'artifact':a['id'],'language':LANG[a['language']],'approved_sha256':a['sha256'],'approved_bytes':a['bytes'],
             'physical_rows':records,'linked_physical_rows':linked,'provenance_dependency':a.get('lineage')},loc,hit)
if __name__=='__main__':
    assert sha(ga)=='192fc1cb8b9521f68c57b6b80d4afad50e94fe0847c3da11bab2a7fc1c3ecd40'
    lock=repo/'data/morphology-evidence/sources/source-lock.json'
    A=js(lock)['artifacts']; G={a['id']:a for a in A if a['source']=='GLeMM'}
    old=js(repo/'audit/associative-index-stage-4.4/glemm-archive-recovery-receipt.json')
    expected={a['artifact']:a['records'] for a in old['artifacts']};assert set(G)==set(expected) and len(G)==12
    with zipfile.ZipFile(ga) as z:
        inside=json.loads(z.read('source-lock.json'))['artifacts']
        assert len(inside)==12 and {a['id']:a['sha256'] for a in inside}=={i:a['sha256'] for i,a in G.items()}
    curr=w/'index.sqlite'; H=sha(curr); assert sha(owner)=='dd9165474dab9b739e35a5e2c6b218dfe456c26ad7457bd24e9b884a03b858a1'
    c,o=map(db,[curr,owner]); M=C.defaultdict(lambda:C.defaultdict(set)); own=C.defaultdict(set)
    cur={i:(f,l) for i,f,l in c.execute('SELECT DISTINCT v.id,v.family,v.language FROM model v JOIN binding b ON b.model_id=v.id')}
    family=set()
    for m,f,l,wrd,i in c.execute('SELECT b.model_id,m.family,m.language,x.word,m.id FROM binding b JOIN membership m ON m.id=b.membership_id JOIN lexical_identity x ON x.id=m.lexeme_id'):
        nw=norm(wrd);family.add((f,l,nw)); M[l][nw].add((m,i));own[m].add(nw)
    banned=set()
    archive=set()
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
    ads=C.defaultdict(C.Counter); ledger=[]; reps=[]; accum=0
    with ProcessPoolExecutor(max_workers=4) as pool:
        futures=[(i,pool.submit(scan,a,expected[i],{k:sorted(v) for k,v in M[LANG[a['language']]].items()})) for i,a in sorted(G.items())]
        for i,j in futures:
            r,locs,h=j.result();l=r['language'];accum+=r['physical_rows'];counter=C.Counter()
            for (m,wrd,pos),ev in sorted(locs.items()):
                f,_=cur[m];nw=norm(wrd);k=(f,l,nw)
                if (l,nw) in banned:key='protected_or_excluded_held'
                elif nw in own[m]:key='existing_same_model_member_headword'
                elif k in family:key='exact_headword_already_active_other_model'
                elif k in queue:key='admitted_archive_queue_headword'
                elif k in archive:key='archived_but_not_admitted'
                else:key='outside_morphology_neighbor_only'
                counter[key]+=1;ads[m,i][key]+=1
                if key=='outside_morphology_neighbor_only':
                    ledger.append({'model':m,'word':wrd,'morphology_POS':pos,'family':f,'language':l,'source':r['artifact'],
                                   'source_sha256':r['approved_sha256'],'first_exact_row_locator':ev,
                                   'matching_seed_scope_edges':h[m,wrd,pos]['matching_seed_scope_edges'],
                                   'link_direction_verified':False,'candidate_model_assignment_awarded':False,'candidate_membership_awarded':False})
            r['candidate_route_counts']=dict(counter);reps.append(r);print(r,file=sys.stderr,flush=True)
    assert accum==2802615 and sha(curr)==H
    led=d/'frontier131-glemm-candidates.jsonl.gz';pack(led,ledger)
    artifact_for_language=C.defaultdict(list)
    for i,a in sorted(G.items()):artifact_for_language[LANG[a['language']]].append(i)
    locked_by_lang=C.defaultdict(list)
    for a in A:
        l=LANG.get(a['language'],a['language'])
        if a['source']=='GLeMM':continue
        locked_by_lang[l].append(a['id'])
    status=[]
    for m,(f,l) in sorted(cur.items()):
        s={i:dict(ads[m,i]) for i in artifact_for_language[l]};status.append({'model':m,'family':f,'language':l,
            'sources_scanned_exact_endpoint':{i:{'status':('outside_neighbors' if n.get('outside_morphology_neighbor_only') else
                'only_existing_queue_or_held' if n else 'no_hits_under_exact_endpoint_rule'),'counts':n} for i,n in s.items()},
            'other_approved_morphology_raw_files_not_rescanned_for_current_models':sorted(locked_by_lang[l]),'global_inventory_closed':False})
    ids=d/'frontier131-glemm-by-model.jsonl.gz';pack(ids,status)
    rt={'index_sha256':H,'glemm_zip_sha256':sha(ga),'approved_source_lock_sha256':sha(lock),'physical_rows':accum,
        'verified_raw_glemm_files':len(reps),'glemm_files':reps,'approved_morphology_files_not_located_as_full_raw_bytes':[
            {'id':a['id'],'language':LANG.get(a['language'],a['language']),'path':a['path'],'sha256':a['sha256'],
             'bytes':a['bytes'],'in_checked_out_source_directory':(lock.parent/a['path']).is_file()}
            for a in A if a['source']!='GLeMM'],
        'active_models':len(cur),'outside_candidate_routes':len(ledger),'outside_candidate_models':len({r['model'] for r in ledger}),
        'by_language_no_outside_at_exact_endpoint_rule':dict(C.Counter(x['language'] for x in status if not any(t['status']=='outside_neighbors' for t in x['sources_scanned_exact_endpoint'].values()))),
        'any_global_inventory_closed':False,'membership_admissions':0,'routes_sha256':sha(led),'model_coverage_sha256':sha(ids)}
    (d/'frontier131-glemm-receipt.json').write_text(json.dumps(rt,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
    print({k:v for k,v in rt.items() if k not in ('glemm_files','approved_morphology_files_not_located_as_full_raw_bytes')})
