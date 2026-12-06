#!/usr/bin/env python3
"""Read-only replay-133 partial documentary frontier: exact POS, all locations, upper F only."""
from pathlib import Path
import collections as C,gzip,hashlib,json,re,sqlite3,sys,unicodedata as U
w,d,p,frq,owner=map(Path,sys.argv[1:]);sys.path.insert(0,str(p))
from automatic_frequency import recalc,scan,observation
from replay_raw_ipm_sources import broad,norm
def sha(x):
    with x.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def db(x):return sqlite3.connect(x.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
def load(p):
    with gzip.open(p,'rt') as f:return list(map(json.loads,f))
def dump(obj):return json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def pack(p,ls):
    with p.open('wb') as f,gzip.GzipFile(filename='',fileobj=f,mode='wb',mtime=0) as g:
        for x in ls:g.write((dump(x)+'\n').encode())
def stable(x):return U.normalize('NFC',x).casefold().strip()
def nolex(a):
    # This rejects only an explicitly grammatical/inflectional description
    # in every candidate slot. Lexicalized lexical adjectives remain.
    G=re.compile(r'^(?:compound of (?:the infinitive |the imperative |.*?past participle of )|gerund of .*? with |infinitive of .*? with |inflection of |plural form of |simple past tense and past participle of |(?:first|second|third)[- ]person .*? of )',re.I)
    return bool(a['slots']) and all(g and all(G.search(s) for s in g) for _,g in a['slots'])
if __name__=='__main__':
    h=sha(w/'index.sqlite');current=db(w/'index.sqlite'); base=db(owner)
    assert sha(owner)=='dd9165474dab9b739e35a5e2c6b218dfe456c26ad7457bd24e9b884a03b858a1'
    source=d/'frontier131-four-lane-outside-routes.jsonl.gz'
    source_hash='23db59a10688d6154d1018332b5fa0d57f31f2770ba7783bfbf9091c06c2a4b9'
    assert sha(source)==source_hash
    raw=load(source); assert len(raw)==5438
    legacy=p/'cross-source-model-frontier-ranking.jsonl.gz';assert sha(legacy)=='350ffdfc3790b5db9e58b0621b93468089ca5202b6a6b0dd3005f20eb7a6d196'
    original=load(legacy);O={r['model']:r for r in original}
    older=d/'frontier126-partial-rank-overlay.jsonl.gz'; assert sha(older)=='48bd6bc8483c2a1fa02e82d57bce607f613579fe7762f23ed7f78d675ff215bd'
    P={r['model']:r for r in load(older)}
    alias_file=p/'closeout-replay-20261206/reviewed-latin-model-aliases-1.json'
    A={r['alias_model']:r['canonical_model'] for r in json.loads(alias_file.read_bytes())['canonical_model_aliases']}
    outkey=C.defaultdict(set); outword=C.defaultdict(set); captures=set()
    for prior, lane in ((O,'historical_rank'),(P,'partial_126')):
        for m,r in sorted(prior.items()):
            if lane=='historical_rank':captures.add(A.get(m,m))
            for s in r.get('observed_outside_candidates',[]):
                for o in s['observations']:
                    wrd=o['word'];pos=o.get('pos',o.get('POS'))
                    if not pos:continue
                    ident=(A.get(m,m),wrd,pos)
                    outkey[ident].add((lane,s['key']))
                    outword[A.get(m,m),wrd].add((lane,s['key'],pos))
    mod={i:(f,l) for i,f,l in current.execute('SELECT DISTINCT v.id,v.family,v.language FROM model v JOIN binding b ON b.model_id=v.id')}
    active_tokens={(l,f,stable(wrd)) for f,l,wrd in current.execute('SELECT m.family,m.language,z.word FROM membership m JOIN lexical_identity z ON z.id=m.lexeme_id')}
    held={(r['language'],stable(r['word'])) for r in load(w/'remaining.jsonl.gz') if r['protected']}
    excluded={(l,stable(x)) for l,x in base.execute("SELECT e.language,e.word FROM owner_decision d JOIN owner_entry e ON e.id=d.entry_id WHERE d.status='excluded'")}
    excluded.update((l,stable(x)) for l,x in base.execute("SELECT language,word FROM archival_diagnostic WHERE status like '%exclu%' OR json_extract(payload,'$.status') like '%exclu%'"))
    floors=C.defaultdict(float)
    for m,f in current.execute('SELECT model_id,max(F_lower) FROM binding WHERE typed_frequency=1 GROUP BY model_id'):
        floors[A.get(m,m)]=max(floors[A.get(m,m)],f)
    subjects=C.defaultdict(set); records={}; rejected=C.Counter(); releases=C.Counter()
    for x in raw:
        mi,l,f,wrd,pos=(x[k] for k in ('model','language','family','word','pos'));m=A.get(mi,mi)
        if mod.get(m)!=(f,l):rejected['model_no_longer_active_in_same_family_language']+=1;continue
        if (l,stable(wrd)) in held or (l,stable(wrd)) in excluded:rejected['protected_or_owner_excluded_spelling_all_senses']+=1;continue
        if (l,f,stable(wrd)) in active_tokens:rejected['newly_documented_active_family_headword']+=1;continue
        good=[]
        for a in x['articles']:
            if nolex(a):releases['clear_nonlexical_article_held']+=1;continue
            good.append(a)
        if not good:rejected['all_articles_explicit_inflection_or_clitic']+=1;continue
        subjects[l].add(wrd)
        k=m,wrd,pos;v=records.setdefault(k,{'model':m,'language':l,'family':f,'word':wrd,'pos':pos,'source_loci':{}})
        for a in good:
            loc=x['source_pin'],a['line'],a['article_raw_sha256']
            hit=v['source_loci'].setdefault(loc,{'raw_model_ids':set(),'slots':set(),'directed_edge_types':set()})
            hit['raw_model_ids'].add(mi);hit['slots'].update(z[0] for z in a['slots']);hit['directed_edge_types'].update(z[3] for z in a['edges'])
    cfg=C.defaultdict(dict)
    for i,l,pa in current.execute('SELECT id,language,payload FROM ipm_source'):cfg[l][i]=json.loads(pa)['lock']
    wanted={l:{broad(wrd) for wrd in tokens} for l,tokens in subjects.items()}
    fd=C.defaultdict(dict); check={}
    for l in sorted(wanted):
        rows={}
        for i,s in sorted(cfg[l].items()):
            src,st=scan(s,frq/i,wanted[l],broad,None,None,True)
            rows[i]=src;check[i]={'sha256':s['sha256'],'status':st,'approved_rows':s['records'],'target_keys_found':len(src)}
            print(i,st,len(src),file=sys.stderr,flush=True)
        for wrd in sorted(subjects[l]):
            bounds={i:observation(s,wrd,rows[i].get(broad(wrd),[]),check[i]['status']=='verified_scan',norm) for i,s in sorted(cfg[l].items())}
            F,cats=recalc(cfg[l],{i:x['IPM'] for i,x in bounds.items()});fd[l][wrd]=(F,bounds)
    group=C.defaultdict(dict); ledger=[]; packs=C.Counter(); top=[]; demote=set()
    for (m,wrd,pos),v in sorted(records.items()):
        l=v['language']; F,details=fd[l][wrd]
        k=f'{wrd}\t{pos}'
        locs=[{'source_sha256':z[0],'line':z[1],'raw_sha256':z[2],'raw_model_ids':sorted(t['raw_model_ids']),
               'exact_slots':sorted(t['slots']),'template_relation_types':sorted(t['directed_edge_types'])}
              for z,t in sorted(v['source_loci'].items())]
        p0=sorted(outkey.get((m,wrd,pos),[]))
        pword=sorted(outword.get((m,wrd),[]))
        priority='already_same_headword_POS_in_legacy_frontier' if p0 else (
            'new_POS_for_known_headword' if pword else 'new_headword_for_this_model')
        packs[priority]+=1
        if any(s[0]=='historical_rank' for s in p0):packs['overlap_exact_with_legacy']+=1
        if any(s[0]=='partial_126' for s in p0):packs['overlap_exact_with_partial_126']+=1
        if m in captures:demote.add(m)
        bound_packet={'language':l,'word':wrd,'pos':pos,'F':F,
                      'approved_source_IPM_envelopes':{i:x['IPM'] for i,x in details.items()},
                      'positive_ipm_is_spelling_only':True,'prior_observation_keys':p0,'prior_same_spelling_different_or_same_POS_keys':pword,
                      'strict_conditional_dominance':F[1]<floors[m],'file_pins':{i:check[i]['sha256'] for i in details},'sources':locs}
        group[m][k]={'key':k,'highest_observed_ceiling':F[1],'observations':[{'word':wrd,'pos':pos,'source_loci':locs,
              'approved_source_upper_IPM':{s:o['IPM'][1] for s,o in details.items()}}],
              'every_observed_reading_is_excluded_from_this_model_only':False,
              'every_observed_reading_is_grammatical_or_owner_excluded':False}
        ledger.append({'model':m,**bound_packet})
        ipm=max(o['observed_exact_spelling_IPM'] or 0 for o in details.values())
        if m in captures and ipm and F[1]>=floors[m]:
            top.append((ipm,m,wrd,pos,F[1],floors[m],priority))
    for m in sorted(group):
        assert len(group[m]) and all(row['observations'] for row in group[m].values())
    overlay=[{'model':m,'finite_documentary_only':True,'global_candidate_inventory_closed':False,
              'invalidate_legacy_captured_finite_claim':m in demote,'observed_outside_candidates':list(v.values())}
             for m,v in sorted(group.items())]
    pko=d/'frontier133-four-lane-overlay.jsonl.gz';pack(pko,overlay)
    bds=d/'frontier133-four-lane-bounds.jsonl.gz';pack(bds,ledger)
    assert sha(w/'index.sqlite')==h
    counts=C.Counter(x['language'] for x in ledger)
    receipt={'index_sha256':h,'prior_four_lane_routes_sha256':source_hash,'input_routes':len(raw),'aliases_lock_sha256':sha(alias_file),
        'legacy_rank_sha256':sha(legacy),'earlier_partial_rank_sha256':sha(older),'kept_distinct_model_headword_POS':len(ledger),'active_models_with_routes':len(overlay),
        'new_vs_prior':dict(packs),'artifact_level_article_counts':dict(releases),'filtered_route_counts':dict(rejected),
        'canonical_duplicate_key_collapse':len(raw)-sum(rejected.values())-len(ledger),
        'old_captured_models_requiring_conservative_invalidation':len(demote),'old_model_ids_to_invalidate':sorted(demote),
        'strict_conditional_dominated_routes':sum(r['strict_conditional_dominance'] for r in ledger),'rank_capture_claims_added':0,
        'typed_current_incumbents_on_target_models':sum(floors[m]>0 for m in group),'routes_by_language':dict(counts),
        'frequency_source_pins':check,'highest_open_spelling_leads_with_historical_pool':sorted(top,key=lambda z:(-z[0],z[1:]))[:25],
        'out_sha256':sha(pko),'bounds_packet_sha256':sha(bds),'catalog_mutation':False,'outside_positive_frequency_claims':0}
    pkr=d/'frontier133-four-lane-overlay-receipt.json';pkr.write_text(json.dumps(receipt,sort_keys=True,ensure_ascii=False,indent=2)+'\n')
    print({k:v for k,v in receipt.items() if k not in ('old_model_ids_to_invalidate','frequency_source_pins','highest_open_spelling_leads_with_historical_pool')})
