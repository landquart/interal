"""Article-local etymology search; preserve all terminal witnesses; candidate-only."""
import collections as C, gzip, json, pathlib as P, re, sqlite3, sys, time, unicodedata as U, resource
from redo_audit import articles, rows, sha, canon, write, key, LANG, HIST
PARSER_PIN='fa44d7c82fecbe4ab40bcd98a762228e8517343fee1896d8a4374ab0a4d97b4d'
NATIVE='3307 10005 11479 11480 12206 4619 4974 2511 4988 5631 10562 10568 12190 12189 4961 5597 9964'
EDITION='1632 1635 1642 1636 1637 1641 3802 5002 5700 8000 8001 7995 7993 13054 13069 10007 10573 10579 11035 11199 4972 10231 9576 1568 3095 503'
REL={'bor','bor+','lbor','slbor','obor','ubor','inh','inh+','der','der+','borrowed','learned borrowing','inherited','derived','from','affix','af','prefix','suffix','compound','confix','back-form','backformation','blend','univerbation','nominalization','nominalisation'}
def walk(group,path=()):
    rel=group.get('keyword')
    if rel not in REL:return
    for n in group.get('terms',[]):
        if not isinstance(n,dict) or n.get('is_uncertain') or n.get('is_hypothetical') or n.get('status') in ('missing','uncertain','hypothetical'):continue
        l,w=n.get('lang'),n.get('term')
        if not isinstance(l,str) or not re.fullmatch(r'[a-z][a-z0-9]*(?:-[a-z0-9]+)*',l) or not isinstance(w,str) or not w or w.strip()!=w or re.search(r'[\[\]{}<>|#:;]',w):continue
        p=(*path,{'language':l,'term':w,'relation':rel,'source_gloss':n.get('gloss'),'source_id':n.get('id'),'status':n.get('status')});yield p
        for child in n.get('children',[]):
            if isinstance(child,dict):yield from walk(child,p)
def groups(t,l,parser):
    a=t.get('args',{});n=t.get('name')
    if not isinstance(a,dict) or a.get('1')!=l:return
    # Keep one complete article path, including intervening historical language labels.
    for g in parser.tree_groups(t):yield 'tree',g
    if n in {'bor','bor+','lbor','slbor','obor','ubor','inh','inh+','der','der+'}:
        yield 'explicit',{'keyword':n,'terms':[{'lang':a.get('2'),'term':a.get('3'),'gloss':a.get('t'),'id':a.get('id')}]}
    elif n=='ety' and a.get('2','').startswith(':') and a['2'][1:] in REL and not a.get('4'):
        lang,sep,w=a.get('3','').partition(':');m=re.fullmatch(r'([^<>]+)((?:<(?:alt|id|t|gloss):[^<>]+>)*)',w)
        if sep and m:
            mods=dict(re.findall(r'<([^:<>]+):([^<>]+)>',m[2]));yield 'explicit',{'keyword':a['2'][1:],'terms':[{'lang':lang,'term':m[1],'gloss':mods.get('t',mods.get('gloss')),'id':mods.get('id')}]}
    elif n in ('af','affix','prefix','suffix','compound','confix'):
        for i in sorted(int(k) for k in a if k.isdecimal() and int(k)>=2):
            lang,w=a.get(f'lang{i-1}',l),a[str(i)]
            if isinstance(w,str) and ':' in w:
                x,_,y=w.partition(':')
                if re.fullmatch(r'[a-z][a-z0-9-]*',x):lang,w=x,y
            yield 'explicit',{'keyword':n,'terms':[{'lang':lang,'term':w}]}
def main(root,inp,redo,out):
    start=time.monotonic();out.mkdir(parents=True,exist_ok=True);old=json.loads((redo/'receipt.json').read_text())
    for p,h in old['pins'].items():assert sha(root/p)==h,p
    for p,h in old['database_pins'].items():assert sha(inp/p)==h,p
    for p,h in old['output_pins'].items():assert sha(redo/p)==h,p
    assert sha(root/'publish/current_chain_audit.py')==PARSER_PIN
    sys.path.insert(0,str(root/'publish'));import current_chain_audit as parser
    db=sqlite3.connect((inp/'base.sqlite').resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
    for n in ('chain','glemm'):db.execute('attach database ? as '+n,((inp/(n+'.sqlite')).resolve().as_uri()+'?mode=ro&immutable=1',))
    def present(k):return any(db.execute(f'select 1 from {t} where (query,language,word)=(?,?,?)',k).fetchone() for t in ('proposal','owner_proposal','chain.delta','glemm.delta'))
    chain=C.defaultdict(set)
    for q,n,l,w in db.execute("select w.query,n.id,n.language,n.word from chain.witness w join chain.node n on n.id=w.node where n.language in ('la','grc') order by w.query,n.id"):chain[(l,w)].add((q,n))
    roots=C.defaultdict(list);rootdata=parser.get_anchors(root/'64_resume/unresolved-final/historical-articles.jsonl.gz')
    for family,a in rootdata.items():
        for alias in a['aliases'].values():
            k=key(a['language'],alias['form'])
            if k:roots[k].append({'query':'et11:element:'+family,'source':{x:a['source'][x] for x in ('edition','line','raw_sha256')},'headword':a['headword'],'form':alias,'homonym_guard':a['homonym_guard']})
    modes={n:C.defaultdict(list) for n in ('chain_explicit','chain_article_tree','root_article_tree')};seen=set()
    for a,loc in articles(root):
        if not isinstance(a,dict) or a.get('lang_code') not in LANG or not loc.get('sha256') or not loc.get('edition') or not isinstance(loc.get('line'),int):continue
        locid=loc['edition'],loc['sha256'],loc.get('url')
        if locid in seen:continue
        seen.add(locid)
        for slot,t in enumerate(a.get('etymology_templates',[])):
            for kind,g in groups(t,a['lang_code'],parser):
                for path in walk(g):
                    last=path[-1];k=key(last['language'],last['term']) if last['language'] in HIST else None
                    if k is None:continue
                    ev={'source':loc,'pos':a.get('pos'),'glosses':[s.get('glosses',[]) for s in a.get('senses',[])],'template_slot':slot,'kind':kind,'path':list(path)}
                    for q,n in sorted(chain.get(k,())):
                        target=(q,a['lang_code'],a['word']);w={'anchor_node':n,**ev};modes['chain_article_tree'][target].append(w)
                        if kind=='explicit':modes['chain_explicit'][target].append(w)
                    for anchor in roots.get(k,[]):modes['root_article_tree'][(anchor['query'],a['lang_code'],a['word'])].append({'historical_anchor':anchor,**ev})
    for d in modes.values():
        for k,v in d.items():d[k]=[json.loads(s) for s in sorted({canon(x) for x in v})]
    dev=[r for r in rows(inp/'frozen.jsonl.gz') if r['split']=='development' and r['registered']];assert len(dev)==7108
    misses={(r['query'],r['language'],r['word']):r for r in dev if not present((r['query'],r['language'],r['word']))};assert len(misses)==800
    owner=set();exclude=set()
    for r in misses.values():
        statuses={x[0] for x in db.execute('select d.status from owner_decision d join owner_entry e on e.id=d.entry_id where d.family_id=? and e.language=? and e.word=? and e.lexeme_id=? and e.sense_id=?',(r['family'],r['language'],r['word'],r['lexeme_id'],r['sense_id']))}
        if 'excluded' in statuses:exclude.add(r['id'])
        elif 'eligible' in statuses:owner.add(r['id'])
    prior=owner|{'et11:membership:'+i for i in (NATIVE+' '+EDITION).split()};assert (len(prior),len(owner),len(exclude))==(124,81,13),(len(prior),len(owner),len(exclude))
    metrics={};newsets={}
    def metric(ids):
        novel=ids-prior-exclude;return {'hits':len(ids),'novel_nonexcluded_hits':len(novel),'known_excluded_hits':sorted(ids&exclude),'novel_ids':sorted(novel),'by_language':dict(C.Counter(r['language'] for r in misses.values() if r['id'] in novel))}
    for mode,d in modes.items():
        new={k:v for k,v in d.items() if not present(k)};newsets[mode]=new;hits={misses[k]['id'] for k in new.keys()&misses.keys()};metrics[mode]={'new_pairs':len(new),'witnesses':sum(map(len,new.values())),**metric(hits)}
        write(out/(mode+'.jsonl'),[{'query':k[0],'language':k[1],'word':k[2],'status':'candidate_only','witnesses':v} for k,v in sorted(new.items())])
    for n,v in old['variants'].items():metrics['redo_'+n]={'new_pairs':v['new_pairs'],**metric(set(v['hit_ids']))}
    union=C.defaultdict(list)
    for n in ('chain_article_tree','root_article_tree'):
        for k,v in newsets[n].items():union[k].extend({'mode':n,**e} for e in v)
    hits={misses[k]['id'] for k in union.keys()&misses.keys()};novel=hits-prior-exclude
    write(out/'candidate-routes.jsonl',[{'query':k[0],'language':k[1],'word':k[2],'status':'candidate_only','witnesses':v} for k,v in sorted(union.items())])
    ledger=[];oldrows={r['id']:r for r in rows(redo/'audit-567.jsonl')}
    for k,r in sorted(misses.items()):
        prev=oldrows.get(r['id']);ledger.append({'id':r['id'],'query':r['query'],'family':r['family'],'language':r['language'],'word':r['word'],'lexeme_id':r['lexeme_id'],'sense_id':r['sense_id'],'prior_route':r['id'] in prior,'owner_excluded':r['id'] in exclude,'candidate_route':k in union,'new_nonexcluded_route':r['id'] in novel,'redo567_reason':prev['reason'] if prev else None,'scientific_label':None})
    write(out/'all-800-reconciled.jsonl',ledger)
    fixed=[]
    for r in oldrows.values():
        g=C.defaultdict(set)
        for m in r['translation_slot_matches']:g[canon(m['source'])].add(m['slot'])
        if g and not(r['prior_reading_bound'] or r['unique_literal_gloss_matches']):fixed.append({'id':r['id'],'word':r['word'],'candidate_slots_by_article':[{'source':json.loads(k),'slots':sorted(v)} for k,v in sorted(g.items())],'ambiguous_in_any_article':any(len(v)>1 for v in g.values()),'reading_confirmed':False})
    write(out/'translation-slot-review.jsonl',fixed)
    bylang={l:{'total':sum(r['language']==l for r in dev),'baseline':sum(r['language']==l for r in dev)-sum(r['language']==l for r in misses.values()),'previous_combined':sum(r['language']==l for r in dev)-sum(r['language']==l and r['id'] not in prior for r in misses.values()),'new_nonexcluded_candidate_hits':sum(r['language']==l and r['id'] in novel for r in misses.values())} for l in sorted(LANG)}
    for x in bylang.values():x['final_combined']=x['previous_combined']+x['new_nonexcluded_candidate_hits']
    receipt={'schema':'stage641-article-local/1','pins':old['pins'],'database_pins':old['database_pins'],'redo_output_pins':old['output_pins'],'parser_sha256':PARSER_PIN,'historical_roots':len(rootdata),'distinct_modern_articles':len(seen),'prior_hits':6308+len(prior),'prior_excluded_misses':len(exclude),'metrics':metrics,'retained_union_pairs':len(union),'retained_union':metric(hits),'final_combined':6432+len(novel),'denominator':7108,'by_language':bylang,'redo567_intersection_with_800':sum(r['redo567_reason'] is not None for r in ledger),'translation_review_count':len(fixed),'translation_ambiguous_count':sum(r['ambiguous_in_any_article'] for r in fixed),'scientific_memberships_added':0,'scientific_false_positive_rate':None,'independent_test_used':False,'production_changed':False,'seconds':time.monotonic()-start,'peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'output_pins':{p.name:sha(p) for p in sorted(out.glob('*.jsonl'))}}
    tmp=out/'receipt.partial';tmp.write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n');tmp.replace(out/'receipt.json');print(json.dumps({k:v for k,v in receipt.items() if k not in ('pins','database_pins','redo_output_pins','output_pins')},ensure_ascii=False,indent=2))
if __name__=='__main__':main(*map(P.Path,sys.argv[1:]))
