#!/usr/bin/env python3
"""Build a read-only membership/frequency handoff from reviewed exact EN/DE/RU proof."""
import argparse, collections, json, sqlite3
from pathlib import Path
from integrate_national_competitor_evidence import canonical_model, load
from reconcile_national_formation import canon, digest, require

def evidence(lane, db, spelling, papers):
    intake=collections.defaultdict(list)
    for (p,) in db.execute('select payload from intake_identity'):
        r=json.loads(p)
        if r['language'] not in {'en','de','ru'}: continue
        for anchor in r.get('source_loci',[]):
            if isinstance(anchor,list) and len(anchor)==5 and anchor[0]=='en':
                scope=(r['language'],r['family'],r['word'],r.get('pos'),*anchor[1:])
                intake[scope].append(r)
    ranks={k:json.loads(p) for k,p in db.execute('select model,payload from stage643_model_rank')}
    lex={k:(a,b) for k,a,b in db.execute("select id,F_lower,F_upper from ipm_lexeme where language in ('en','de','ru')")}
    surface={(r['language'],r['word']):r for r in spelling}
    edges={}
    for x in papers:
        if x.get('status')!='documented_same_first_event_for_exact_dictionary_reading': continue
        for li in x['exact_competitor_links']:
            if li['projection']!=lane: continue
            loc=x['source']; sk=(x['language'],x['family'],x['word'],x['pos'],loc['sha256'],loc['line'],loc['raw_sha256'],x.get('dictionary_sense_slot',0))
            model=canonical_model(x['target_model'])
            require(canonical_model(li['model'])==model,'inadmissible alias')
            sid=x.get('dictionary_sense') or f"{loc['sha256']}:{loc['line']}:{x['dictionary_sense_slot']}"
            k=(model,li['reference'],sid)
            require(k not in edges,'duplicate exact handoff '+str(k))
            existing=sorted({r['lexeme_id'] for r in intake[sk] if r['lexeme_id'] in lex})
            q=surface.get((x['language'],x['word']))
            require(q is not None,'missing predecessor spelling evidence '+x['word'])
            require(all(p[0]==0 for p in q['IPM'].values()),'unexpected positive spelling floor')
            current=ranks[model]
            incumbent_id=current.get('documented_representative')
            incumbent=next((d for d in current['documented_candidates'] if d['lexeme']==incumbent_id),None)
            exact=lex[existing[0]] if len(existing)==1 else None
            edges[k]=dict(language=x['language'],family=x['family'],pos=x['pos'],word=x['word'],
                          sense=sid,source=loc,current_model=model,comparison_link=li['reference'],
                          exact_documentary_formation_proved=True,admission_granted_by_this_report=False,
                          membership_predecessor_ids=sorted({m['id'] for m in intake[sk]}),lexical_id_matches=existing,
                          typed_lexeme_F_if_unique=exact,spelling_only_IPM=q['IPM'],
                          spelling_minimum_does_not_establish_absence=True,current_documented_comparison=incumbent,
                          strict_lexical_overtake=bool(exact and incumbent and exact[0]>incumbent['F'][1]),
                          required_next='prove admissible lexical identity and approved lemma/POS frequency before any ranking change')
    return [edges[k] for k in sorted(edges)]

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--root',type=Path,required=True);p.add_argument('--packet',type=Path,nargs='+',required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    papers=[x for f in a.packet for x in load(f)]
    a.out.mkdir(parents=True,exist_ok=True)
    for l in ['less','cond']:
        path=a.root/'current'/l/'index.sqlite'
        src=a.root/'base'/f'external-{l}.jsonl.gz'
        with sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True) as db:
            rows=evidence(l,db,load(src),papers)
        fn=a.out/f'frequency-handoff-{l}.jsonl.gz'
        import gzip
        fn.write_bytes(gzip.compress(''.join(canon(v)+'\n' for v in rows).encode(),mtime=0))
        out=dict(input_sha256=digest(path),spelling_evidence_sha256=digest(src),
            packet_sha256={f.name:digest(f) for f in a.packet},output_sha256=digest(fn),
            proof_rows=len(rows),with_known_comparison=sum(v['current_documented_comparison'] is not None for v in rows),
            links_by_language=dict(collections.Counter(v['language'] for v in rows)),
            same_lexeme_exact_matches=sum(len(v['lexical_id_matches'])==1 for v in rows),
            proved_positive_same_lexeme_F_lower=sum(bool(v['typed_lexeme_F_if_unique'] and v['typed_lexeme_F_if_unique'][0]>0) for v in rows),
            established_higher_F_than_incumbent=sum(v['strict_lexical_overtake'] for v in rows))
        (a.out/f'frequency-handoff-receipt-{l}.json').write_text(canon(out)+'\n')
        print(l,canon(out))
if __name__=='__main__': main()
