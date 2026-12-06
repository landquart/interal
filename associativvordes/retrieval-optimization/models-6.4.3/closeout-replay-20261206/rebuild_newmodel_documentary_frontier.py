#!/usr/bin/env python3
"""Read-only, SHA-locked source pass against genuinely new canonical model IDs."""
import collections as C, gzip, hashlib, json, os, re, sqlite3, sys, unicodedata as U
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
w,d,p,editions,owner=map(Path,sys.argv[1:])
sys.path.insert(0,str(p))
from scan_all_documented_model_neighbors import get_edges,norm
from automatic_frequency import recalc
from reopen_classical_model_chains import latin
PLAIN={'noun','adj','verb','adv'}
LANG_LINES={'de':371793,'en':1499161,'es':814137,'fr':404127,'it':624122,'ru':443260}
OLD='d1ed30d8945b064d2f6ce25c4de66bb0a7ab4f3c9294877fdfb6d64fd994bbaf'
OWNER='dd9165474dab9b739e35a5e2c6b218dfe456c26ad7457bd24e9b884a03b858a1'
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def db(p):return sqlite3.connect(p.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
def load(p):
    with gzip.open(p,'rt') as f:return list(map(json.loads,f))
def pack(p,rows):
    with p.open('wb') as f,gzip.GzipFile(filename='',fileobj=f,mode='wb',mtime=0) as g:
        for x in rows:g.write((json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n').encode())
def newedges(t,l):
    a=t.get('args') or {}
    if t.get('name') not in ('ety','etymon') or a.get('1')!=l:return
    act=a.get('2')
    if act==':af' and not any(a.get(str(i)) for i in range(5,10)):
        x=a.get('3','').split('<',1)[0];y=a.get('4','').split('<',1)[0]
        if x and y:
            if x.endswith('-') and y.isalpha():yield (l,norm(y)),'modern_affix_prefix',x
            elif y.startswith('-') and x.isalpha():yield (l,norm(x)),'modern_affix_suffix',y
    elif act in (':bor',':inh',':lbor',':der',':slbor',':ubor',':clq'):
        x=a.get('3','').split('<',1)[0]
        if ':' in x:
            lang,x=x.split(':',1)
            if x and lang:yield ('la' if lang.startswith('la-') else lang,norm(x)),'modern_documented_donor:'+act,None
def key(edge):
    l,w=edge
    return (l,latin(w)) if l=='la' else (l,w)
def scan(l,pin,size,anchors):
    path=editions/(l+'.gz')
    if path.stat().st_size!=size or sha(path)!=pin:raise ValueError('edition pin '+l)
    if not anchors:
        return {'language':l,'input_sha256':pin,'status':'pin_verified_no_target_model'},[]
    hits=[];n=0
    with gzip.open(path,'rb') as f:
        for n,raw in enumerate(f,1):
            if b'"etymology_templates"' not in raw:continue
            a=json.loads(raw)
            if a.get('lang_code')!=l or a.get('pos') not in PLAIN or not isinstance(a.get('word'),str):continue
            word=a['word']
            slots=[(j,s['glosses']) for j,s in enumerate(a.get('senses',[])) if s.get('glosses') and not s.get('form_of') and not s.get('alt_of')]
            if not slots:continue
            got=C.defaultdict(set)
            for k,t in enumerate(a.get('etymology_templates',[])):
                for route,fn in (('original',get_edges),('modern',newedges)):
                    for donor,edge,form in fn(t,l):
                        if donor==(l,norm(word)):continue
                        for model,proofseed,anchor in anchors.get(key(donor),()):
                            got[model].add((route,k,donor[0],donor[1],edge,form or '',proofseed,anchor))
            if not got:continue
            es=a.get('etymology_texts',[]) or ([a['etymology_text']] if a.get('etymology_text') else [])
            for k,v in sorted(got.items()):
                hits.append({'model':k,'language':l,'word':word,'pos':a['pos'],'source_pin':pin,'line':n,'raw_sha256':hashlib.sha256(raw).hexdigest(),
                    'slots':slots,'edges':sorted(v),'etymology':es})
    if n!=LANG_LINES[l]:raise ValueError('edition count '+l+' '+str(n))
    return {'language':l,'input_sha256':pin,'status':'complete_documentary_pass','source_rows':n,'article_model_hits':len(hits),'anchor_keys':len(anchors)},hits
if __name__=='__main__':
    base=d/'owner6495/index.sqlite';assert sha(base)==OLD and sha(owner)==OWNER
    index=w/'index.sqlite'; input_before=sha(index)
    c,h,o=map(db,[index,base,owner])
    old={x for x, in h.execute('SELECT DISTINCT model_id FROM binding')}
    live={i:(f,l) for i,f,l in c.execute('SELECT DISTINCT v.id,v.family,v.language FROM model v JOIN binding b ON b.model_id=v.id')}
    new={i:f for i,f in live.items() if i not in old}
    registered=set(x for x, in c.execute('SELECT id FROM model'))
    prior={r['model'] for r in load(p/'cross-source-model-frontier-ranking.jsonl.gz')}
    prev_direct={r['model'] for r in load(p/'all-documented-model-reverse-neighbors.jsonl.gz')}
    prev_bound={r['model'] for r in load(p/'outside-model-neighbor-spelling-bounds.jsonl.gz')}
    aliases={a['alias_model'] for a in json.loads((p/'closeout-replay-20261206/reviewed-latin-model-aliases-1.json').read_text())['canonical_model_aliases']}
    new={i:f for i,f in new.items() if i not in aliases}
    seeds=C.defaultdict(lambda:C.defaultdict(set));members=C.defaultdict(set); exact_known=C.defaultdict(set); floors=C.defaultdict(float)
    family_heads=set(); archive_holds=set(); all_arch=set()
    for row in c.execute("SELECT b.model_id,m.family,m.language,l.word,b.F_lower,m.id,m.payload FROM membership m JOIN lexical_identity l ON l.id=m.lexeme_id JOIN binding b ON b.membership_id=m.id"):
        m,f,l,wrd,lo,i,j=row
        family_heads.add((f,l,norm(wrd))); exact_known[f,l,norm(wrd)].add(m)
        if m not in new:continue
        members[m].add(norm(wrd))
        if lo is not None:floors[m]=max(floors[m],lo)
        y=json.loads(j); comp=y.get('documented_first_component')
        if not comp: raise ValueError('absent first formative '+i)
        seeds[l][(l,norm(wrd))].add((m,'bound_exact_local_scope',i))
        cut=m.split(':')[4:]
        if len(cut)==2 and cut[0]=='latin-pivot':
            seeds[l][('la',latin(cut[1]))].add((m,'documented_model_named_latin_pivot',cut[1]))
        if len(cut)==2 and cut[0]=='native-pivot':
            seeds[l][(l,norm(cut[1]))].add((m,'documented_model_named_native_pivot',cut[1]))
    for i,f,l,wrd,st,pay in o.execute('SELECT id,family,language,word,status,payload FROM archival_diagnostic'):
        y=json.loads(pay)
        if not f: f=y.get('family_label_id','').replace('et11:archive-family:','et11:family:')
        all_arch.add((f,l,norm(wrd)))
        if 'exclu' in st or 'exclu' in y.get('status',''):archive_holds.add((l,norm(wrd)))
    for l,wrd in o.execute("SELECT e.language,e.word FROM owner_decision d JOIN owner_entry e ON e.id=d.entry_id WHERE d.status='excluded'"):
        archive_holds.add((l,norm(wrd)))
    special={i for i, in c.execute('SELECT id FROM residual')}
    pending={(r['family'],r['language'],norm(r['word'])) for r in load(w/'remaining.jsonl.gz') if r['id'] not in special}
    targets={l:{k:sorted(v) for k,v in dct.items()} for l,dct in seeds.items()}
    pins={l:(hsh,int(sz)) for l,url,sz,hsh in (x.split('\t') for x in (editions/'sources.tsv').read_text().splitlines())}
    with ProcessPoolExecutor(max_workers=5) as pool:
        jobs={l:pool.submit(scan,l,*pins[l],targets.get(l,{})) for l in sorted(pins)}
        lanes,raw=[],[]
        for l,j in jobs.items():
            info,rows=j.result();lanes.append(info);raw.extend(rows)
            print(info,file=sys.stderr,flush=True)
    by=C.defaultdict(list); counts=C.Counter()
    for r in sorted(raw,key=lambda a:(a['language'],a['model'],norm(a['word']),a['pos'],a['line'])):
        m,l,wrd,pos=(r[k] for k in ('model','language','word','pos'));f,_=new[m];k=(f,l,norm(wrd))
        if (l,norm(wrd)) in archive_holds:
            counts['excluded_spelling_filtered_before_review']+=1;continue
        if norm(wrd) in members[m]:lane='same_model_admitted_headword_existing'
        elif k in family_heads:lane='same_family_admitted_headword_other_model_review_only'
        elif k in pending:lane='already_admitted_queue_headword_review_only'
        elif k in all_arch:lane='archive_headword_not_admitted_no_promotion'
        else:lane='outside_archive_documentary_lead_no_membership'
        counts[lane]+=1
        by[m,l,wrd,pos,lane].append(r)
    configs=C.defaultdict(dict)
    for i,l,pa in c.execute('SELECT id,language,payload FROM ipm_source'):configs[l][i]=json.loads(pa)['lock']
    out=[]; no_freq=0
    for (m,l,wrd,pos,lane),arts in sorted(by.items()):
        upper={}
        for i,v,s in c.execute('SELECT source_id,upper_ipm,state FROM ipm_spelling WHERE language=? AND word=?',(l,wrd)):
            if i in configs[l]:
                upper[i]=[0,v]
        if not upper:no_freq+=1
        obs={i:upper.get(i,[0,None]) for i in configs[l]};freq,cats=recalc(configs[l],obs)
        f,_=new[m]; distinct=len({(a['line'],a['raw_sha256']) for a in arts})
        spelling={i:r[1] for i,r in obs.items()}
        out.append({'model':m,'language':l,'family':f,'word':wrd,'pos':pos,'route':lane,'article_count':distinct,'articles':arts,
            'known_same_family_models_for_headword':sorted(exact_known.get((f,l,norm(wrd)),())),
            'verified_existing_admitted_lower_F':floors[m],'conditional_F_without_positive_lexical_claim':freq,
            'pinned_existing_spelling_source_upper_IPM':spelling,
            'strictly_dominated_even_if_same_model':freq[1]<floors[m],
            'candidate_membership_awarded':False,'candidate_model_assignment_awarded':False,'pool_complete':False})
    ra=sorted({m for m,l,word,ps,lane in by if lane.startswith('outside_archive_')}); scope_ct=len([x for x in out if x['route'].startswith('outside_archive_')])
    ov=[x for x in out if x['route'].startswith('outside_archive_')]
    outp=d/'frontier126-documentary-routes.jsonl.gz';pack(outp,out)
    (d/'frontier126-outside-ranking.json').write_text(json.dumps(sorted(ov,key=lambda x:(-x['conditional_F_without_positive_lexical_claim'][1],-x['verified_existing_admitted_lower_F'],x['model'],x['word']))[:35],indent=2,ensure_ascii=False)+'\n')
    assert sha(index)==input_before
    report={'index_sha256':input_before,'baseline_sha256':OLD,'canonical_new_models':len(new),'current_active_model_ids':len(live),'current_registered_model_ids':len(registered),
        'prior_frontier_ID_counts':{k:{'current_covered':len(v&set(live)),'new_covered':len(v&set(new)),'current_missing':len(set(live)-v)} for k,v in [('cross_source_rank',prior),('direct_neighbors',prev_direct),('outside_bounds',prev_bound)]},
        'lane_receipts':lanes,'no_catalog_or_production_mutation':True,'model_pools_certified_complete':0,
        'candidate_routes':dict(C.Counter(x['route'] for x in out)),'article_route_counts':dict(counts),
        'outside_routes':scope_ct,'outside_models':len(ra),'outside_dominated':sum(x['strictly_dominated_even_if_same_model'] for x in ov),
        'no_saved_exact_spelling_frequency_rows':no_freq,'output_sha256':sha(outp),
        'new_model_ids':sorted(new),'no_candidate_model_ids':sorted(set(new)-set(x['model'] for x in out))}
    (d/'frontier126-receipt.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
    print({k:v for k,v in report.items() if k not in ('new_model_ids','no_candidate_model_ids')})
