"""Experimental candidate generation from existing owner decisions, never from evaluation rows."""
import argparse
from collections import Counter, defaultdict, deque
import gzip
import hashlib
import json
from pathlib import Path
import sqlite3
import time
import resource

LANGUAGES = frozenset(('en','de','fr','es','it','ru'))
PINS = {'base.sqlite':'dd9165474dab9b739e35a5e2c6b218dfe456c26ad7457bd24e9b884a03b858a1','chain.sqlite':'dfd6842ddac741f42910969fbb77e424d42fbf6e126afff22efa84c2dcdc2cce','glemm.sqlite':'f68be30b6a2e7b0cec18287702c124f020b57c7c6688d8b9d56cf3934971bc1f','frozen.jsonl.gz':'ead42bff3094f77529d55c0fab820ea92cd15b7cb5b248a99fbc00c2de19a3f6'}


def digest(path):
    with path.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()


def query_id(family):
    return 'et11:element:'+family.split(':',2)[-1] if family.startswith('et11:family:') else family


def candidates(seeds, nodes, outgoing, strict, transitive):
    """Keep exact seed provenance. Edges are oriented; no cross-family confirmations."""
    found = defaultdict(list)
    for seed in seeds:
        q, lang, word, start, decision, lexeme, sense, source = seed
        seen = {start}
        queue = deque([(start, ())])
        while queue:
            node, path = queue.popleft()
            for edge in outgoing.get(node, ()):
                eid, target, kind, edition, line, sha = edge
                if not path and strict and not (any(r.get('edition') == edition and r.get('line') == line and sha in (r.get('raw_sha256'),r.get('line_without_eol_sha256')) for r in source if isinstance(r,dict))):
                    continue
                if target in seen: continue
                target_lang, target_word = nodes[target]
                if target_lang != lang or kind not in ('modern_derived','retained_typed_link'): continue
                seen.add(target)
                next_path = path + (eid,)
                found[q,target_lang,target_word].append({'seed_decision':decision,'seed_lexeme':lexeme,'seed_sense':sense,'seed_word':word,'edges':list(next_path)})
                if transitive: queue.append((target,next_path))
    return found


def run(inputs, output):
    started=time.perf_counter()
    for file,pin in PINS.items():
        if digest(inputs/file)!=pin: raise ValueError(f'Input checksum mismatch: {file}')
    db=sqlite3.connect(f'file:{inputs / "base.sqlite"}?mode=ro',uri=True)
    db.execute('ATTACH DATABASE ? AS chain',(f'file:{inputs / "chain.sqlite"}?mode=ro',))
    db.execute('ATTACH DATABASE ? AS glemm',(f'file:{inputs / "glemm.sqlite"}?mode=ro',))
    nodes=dict((i,(l,w)) for i,l,w in db.execute('SELECT id,language,word FROM chain.node'))
    lookup={key:i for i,key in nodes.items()}
    outgoing=defaultdict(list)
    for eid,src,dst,kind,edition,line,sha in db.execute('SELECT id,source,target,kind,edition,line,raw_sha256 FROM chain.edge ORDER BY id'):
        if kind in ('modern_derived','retained_typed_link'):
            outgoing[src].append((eid,dst,kind,edition,line,sha))
    seeds=[]; missing=[]; all_owner=0
    for family,lang,word,decision,lexeme,sense,payload in db.execute('''SELECT m.family_id,m.language,m.word,m.decision_id,m.lexeme_id,m.sense_id,m.payload FROM owner_confirmed_membership m JOIN owner_decision d ON d.id=m.decision_id WHERE d.status='eligible' ORDER BY m.id'''):
        all_owner+=1
        source=json.loads(payload).get('source_reading') or []
        if isinstance(source,dict): source=[source]
        node=lookup.get((lang,word))
        if node is None: missing.append(decision); continue
        seeds.append((query_id(family),lang,word,node,decision,lexeme,sense,source))
    variants={}; timings={}
    for name,strict,transitive in [('exact_article_direct',True,False),('exact_article_transitive',True,True),('headword_direct',False,False),('headword_transitive',False,True)]:
        t=time.perf_counter(); found=candidates(seeds,nodes,outgoing,strict,transitive)
        for k in list(found):
            if any(db.execute(f'SELECT 1 FROM {table} WHERE query=? AND language=? AND word=?',k).fetchone() for table in ('proposal','owner_proposal','chain.delta','glemm.delta')): del found[k]
        variants[name]=found; timings[name]=time.perf_counter()-t
    rows=[]
    with gzip.open(inputs/'frozen.jsonl.gz','rt',encoding='utf-8') as f:
        for line in f:
            r=json.loads(line)
            if r.get('split')=='development' and r.get('registered') is True: rows.append(r)
    def baseline(key):
        return any(db.execute(f'SELECT 1 FROM {table} WHERE query=? AND language=? AND word=?',key).fetchone() for table in ('proposal','owner_proposal','chain.delta','glemm.delta'))
    rowkey=lambda r:(r['query'],r['language'],r['word'])
    initial=[r for r in rows if baseline(rowkey(r))]
    misses=[r for r in rows if not baseline(rowkey(r))]
    exclusions={(query_id(f),l,w) for f,l,w in db.execute("SELECT d.family_id,e.language,e.word FROM owner_decision d JOIN owner_entry e ON e.id=d.entry_id WHERE d.status='excluded'")}
    scope_exclusions={(f,l,x,s) for f,l,x,s in db.execute("SELECT d.family_id,e.language,e.lexeme_id,e.sense_id FROM owner_decision d JOIN owner_entry e ON e.id=d.entry_id WHERE d.status='excluded'")}
    assert len(rows)==7108 and len(misses)==800
    def excluded(r):return (r['family'],r['language'],r['lexeme_id'],r['sense_id']) in scope_exclusions
    result={'pins':PINS,'owner_seeds':all_owner,'graph_seeds':len(seeds),'missing_graph_seed_decisions':missing,'development':len(rows),'baseline_hits':len(initial),'baseline_misses':len(misses),'excluded_baseline_hits':[r['id'] for r in initial if excluded(r)],'excluded_baseline_misses':[r['id'] for r in misses if excluded(r)],'variants':{},'independent_test_used':False,'new_memberships':0,'production_changed':False}
    for name,found in variants.items():
        hits=[r for r in misses if rowkey(r) in found]
        result['variants'][name]={'novel_pairs':len(found),'by_language':dict(Counter(k[1] for k in found)),'development_hits':len(hits),'development_hits_by_language':dict(Counter(r['language'] for r in hits)),'development_hit_ids':[r['id'] for r in hits],'known_excluded_spelling_overlap':len(set(found)&exclusions),'linguistic_false_positives':None,'seconds':round(timings[name],6),'removed_baseline_candidates':0}
    result['seconds']=round(time.perf_counter()-started,6);result['peak_rss_kib']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    output.mkdir(parents=True,exist_ok=True)
    for name,found in variants.items():
        with (output/(name+'.jsonl')).open('w',encoding='utf-8') as f:
            for key,paths in sorted(found.items()):f.write(json.dumps({'query':key[0],'language':key[1],'word':key[2],'status':'candidate_only','witnesses':paths},ensure_ascii=False,sort_keys=True)+'\n')
    (output/'owner-anchor-experiment.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print(json.dumps(result,ensure_ascii=False,indent=2))
    db.close()

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--inputs',type=Path,required=True);parser.add_argument('--output',type=Path,required=True);args=parser.parse_args();run(args.inputs,args.output)
