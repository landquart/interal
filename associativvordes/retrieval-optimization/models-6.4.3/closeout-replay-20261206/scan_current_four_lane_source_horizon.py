#!/usr/bin/env python3
"""Documentary evidence horizon for old and new models on four independently pinned lanes."""
from pathlib import Path
import collections as C, gzip, hashlib, json, os, re, sqlite3, sys
from concurrent.futures import ProcessPoolExecutor
w,d,p,oldsrc,frsource,owner=map(Path,sys.argv[1:])
# The reusable scanner helpers expect five CLI paths at import; no code runs on import.
saved=sys.argv;sys.argv=[saved[0],str(w),str(d),str(p),str(oldsrc),str(owner)]
from rebuild_newmodel_frontier import get_edges,newedges,norm,key
sys.argv=saved
from build_graph import native_suffix
from bind_direct_archive_formations import derive
PLAIN={'noun','adj','verb','adv'}
def sha(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def db(path):return sqlite3.connect(path.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
def load(p):
    with gzip.open(p,'rt') as f:return list(map(json.loads,f))
def pack(p,ls):
    with p.open('wb') as f,gzip.GzipFile(filename='',fileobj=f,mode='wb',mtime=0) as g:
        for x in ls:g.write((json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n').encode())
def scan(l,path,pin,size,expected,anchors):
    assert size==path.stat().st_size and pin==sha(path)
    out=C.defaultdict(list); raw_count=0; reviewed=0; counters=C.Counter()
    if l=='fr':lang_headers=(b'"lang_code": "fr"', b'"lang_code":"fr"')
    else:lang_headers=(('"lang_code": "'+l+'"').encode(),('"lang_code":"'+l+'"').encode())
    with gzip.open(path,'rb') as f:
        for raw_count,raw in enumerate(f,1):
            # JSON shape from the two exact editions; do not broaden to matches
            # in examples or other languages. Full uncompressed extent counted.
            if not any(k in raw for k in lang_headers):continue
            if b'"etymology_templates"' not in raw and not (l=='fr' and b'"etymology_links"' in raw):continue
            a=json.loads(raw)
            if a.get('lang_code')!=l or a.get('pos') not in PLAIN or not isinstance(a.get('word'),str):continue
            reviewed+=1
            sense=[(s, x['glosses']) for s,x in enumerate(a.get('senses',[])) if x.get('glosses') and not x.get('form_of') and not x.get('alt_of')]
            if not sense:counters['no_lexical_reading']+=1;continue
            verbatim=a.get('etymology_texts',[]) or ([a['etymology_text']] if a.get('etymology_text') else [])
            word=a['word']; got=C.defaultdict(set)
            def record(k,t,edge,form):
                if t==(l,norm(word)):return
                for m,seed in anchors.get(key(t),()):
                    got[m].add((k,t[0],t[1],edge,form or '',seed))
            for j,t in enumerate(a.get('etymology_templates',[])):
                for fn in (get_edges,newedges):
                    for donor,edge,form in fn(t,l):
                        record(j,donor,edge,form)
            if l=='fr' and verbatim:
                # The FR publisher uses text/links, not English template
                # labels. Use strictly formatted local suffix rule, plus an
                # explicit Latin origin with an actual linked word.
                aa=dict(a,language=l,text=verbatim,links=a.get('etymology_links',[]),templates=a.get('etymology_templates',[]))
                local=native_suffix(aa,derive)
                if local:record(-1,(l,norm(local[0])),'FR_text_exact_suffix',local[1])
                for lines in verbatim:
                    m=re.match(r"^(?:Emprunté (?:au|du)|Du|Du bas) latin(?: (?:tardif|médiéval|vulgaire|classique))? ([\w]+)",lines,re.I)
                    if m and any(x[0]==m[1] and '#la' in x[1] for x in aa['links']):
                        record(-1,('la',m[1]),'FR_text_linked_Latin_origin',None)
            if not got:continue
            hs=hashlib.sha256(raw).hexdigest()
            for model,rs in sorted(got.items()):
                out[model,word,a['pos']].append({'line':raw_count,'article_raw_sha256':hs,'slots':sense,'edges':sorted(rs),'etymologies':verbatim})
    assert raw_count==expected,(l,raw_count,expected)
    return ({'language':l,'source_pin':pin,'compressed_bytes':size,'source_lines_all_languages':raw_count,
        'eligible_lexical_rows_screened':reviewed,'seed_keys':len(anchors),'no_lexical_reading_rows_skipped':counters['no_lexical_reading']},out)
if __name__=='__main__':
    index=w/'index.sqlite';indexsha=sha(index)
    assert sha(owner)=='dd9165474dab9b739e35a5e2c6b218dfe456c26ad7457bd24e9b884a03b858a1'
    c,o=map(db,[index,owner])
    models={i:(f,l) for i,f,l in c.execute('SELECT DISTINCT v.id,v.family,v.language FROM model v JOIN binding b ON b.model_id=v.id')}
    specs={l:(oldsrc/(l+'.gz'),hs,int(sz),{'de':371793,'en':1499161,'ru':443260}[l])
        for l,url,sz,hs in (r.split('\t') for r in (oldsrc/'sources.tsv').read_text().splitlines()) if l in ('en','de','ru')}
    specs['fr']=(frsource,'33c7b73bc11d2533c9c0e0be6484ded76bd9ff29337065f2070b4f1b7d2e4f3c',736596796,7497189)
    seeds=C.defaultdict(lambda:C.defaultdict(set));members=C.defaultdict(set);all_fam=set();bans=set(); archive=set()
    for m,f,l,wrd,i in c.execute('SELECT b.model_id,m.family,m.language,x.word,m.id FROM binding b JOIN membership m ON m.id=b.membership_id JOIN lexical_identity x ON x.id=m.lexeme_id'):
        nw=norm(wrd);all_fam.add((f,l,nw));members[m].add(nw)
        if l not in specs:continue
        seeds[l][(l,nw)].add((m,'exact_model_member:'+i))
        kinds=m.split(':')[4:]
        if len(kinds)==2 and kinds[0] in ('latin-pivot','late-latin-pivot','medieval-latin-pivot','native-pivot'):
            dl=l if kinds[0]=='native-pivot' else 'la'
            seeds[l][key((dl,kinds[1]))].add((m,'documented_model_named_pivot:'+kinds[1]))
    for f,l,wrd,st,pay in o.execute('SELECT family,language,word,status,payload FROM archival_diagnostic'):
        y=json.loads(pay)
        if not f: f=y.get('family_label_id','').replace('et11:archive-family:','et11:family:')
        archive.add((f,l,norm(wrd)))
        if 'exclu' in st or 'exclu' in y.get('status',''):bans.add((l,norm(wrd)))
    for l,wrd in o.execute("SELECT e.language,e.word FROM owner_decision d JOIN owner_entry e ON e.id=d.entry_id WHERE d.status='excluded'"):bans.add((l,norm(wrd)))
    q=load(w/'remaining.jsonl.gz')
    protected={(r['language'],norm(r['word'])) for r in q if r['protected']}
    admitted={(r['family'],r['language'],norm(r['word'])) for r in q if not r['protected']}
    pre=C.defaultdict(set)
    for x in load(d/'frontier126-documentary-routes.jsonl.gz'):
        pre[x['model']].add((x['word'],x['pos'],x['route']))
    prior=set(json.loads((d/'frontier126-receipt.json').read_text())['new_model_ids'])
    oldrank={a['model']:len(a.get('observed_outside_candidates',[])) for a in load(p/'cross-source-model-frontier-ranking.jsonl.gz')}
    oldreverse={a['model'] for a in load(p/'all-documented-model-reverse-neighbors.jsonl.gz')}
    visited=C.defaultdict(C.Counter);ov=[];reports=[]
    with ProcessPoolExecutor(max_workers=4) as pool:
        jobs={l:pool.submit(scan,l,*specs[l],dict(seeds[l])) for l in sorted(specs)}
        for l,fut in jobs.items():
            rep,found=fut.result();ex=C.Counter()
            for (m,wrd,pos),articles in sorted(found.items()):
                f,_=models[m];nw=norm(wrd);k=(f,l,nw)
                if (l,nw) in bans or (l,nw) in protected: status='held_before_adjudication_owner_or_protected'
                elif nw in members[m]:status='existing_same_model_member_headword'
                elif k in all_fam:status='same_family_headword_already_active_other_model'
                elif k in admitted:status='already_admitted_archive_queue_headword'
                elif k in archive:status='archived_but_not_admitted'
                else:status='outside_archive_documentary_lead'
                ex[status]+=1;visited[m][status]+=1
                if status=='outside_archive_documentary_lead':
                    ov.append({'model':m,'word':wrd,'language':l,'family':f,'pos':pos,'source_pin':rep['source_pin'],'articles':articles,
                               'finite_documentary_only':True,'candidate_membership_awarded':False,'candidate_model_assignment_awarded':False})
            rep['route_counts']=dict(ex);reports.append(rep);print(rep,file=sys.stderr,flush=True)
    aps={}
    for m,(f,l) in sorted(models.items()):
        if l in specs:
            counts=dict(visited[m])
            status='scanned_has_outside_leads' if visited[m]['outside_archive_documentary_lead'] else (
                'scanned_no_outside_under_documentary_predicate' if counts else 'scanned_no_hits_under_documentary_predicate')
        else:counts={};status='not_rescanned_this_run'
        aps[m]={'model':m,'family':f,'language':l,'legacy_cross_source_rank_outside_count':oldrank.get(m),
                'legacy_reverse_hit_evidence':m in oldreverse,'recipient_lane_20261206_replay126_status':(
                    'not_targeted' if m not in prior else ('hits' if m in pre else 'no_hits_under_original_documentary_predicate')),
                'replay126_archival_outside_route_count':sum(k[2].startswith('outside_archive_') for k in pre[m]),
                'replay131_lane_status':status,'route_counts':counts,'global_inventory_closed':False}
    outmodel=d/'frontier131-source-horizon-by-model.jsonl.gz';pack(outmodel,aps.values())
    outroute=d/'frontier131-four-lane-outside-routes.jsonl.gz';pack(outroute,ov)
    assert indexsha==sha(index)
    receipt={'index_sha256':indexsha,'active_models':len(models),'lanes':reports,'global_inventories_closed':0,
             'per_language_per_model_states':{l:dict(C.Counter(r['replay131_lane_status'] for r in aps.values() if r['language']==l)) for l in sorted({l for f,l in models.values()})},
             'outside_rows':len(ov),'outside_models':len({r['model'] for r in ov}),'new_bindings':0,
             'limits':['exact documentary edge predicate only; uncovered ways to find candidates remain open','headwords/POS, not independently accepted exact senses or membership',
                       'no corpora examined; no frequency floor moved',
                       'EN/DE/RU full approved language-specific editions and alternate French historical all-language dump screened; ES/IT previously screened subset of models, not repeated'],
             'model_manifest_sha256':sha(outmodel),'outside_routes_sha256':sha(outroute)}
    (d/'frontier131-four-lane-receipt.json').write_text(json.dumps(receipt,sort_keys=True,indent=2,ensure_ascii=False)+'\n')
    print(receipt)
