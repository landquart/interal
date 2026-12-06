"""Reopen receipt-pinned whole-lemma source, official publisher checks and two frozen dictionaries."""
from collections import defaultdict
import gzip
import json
import hashlib
from pathlib import Path
import sys
from restore_stage643_locked_projection import require, ro, sha
from apply_dlexdb_ipm import RAW_SHA, SOURCE, rows


def run(index, native, global_de, packet):
    sources=Path(__file__).resolve().parent
    records=list(rows(packet))
    count={'dfd75cc73d299ec3d445f7625aa0517272ce1f4cb2a6fac06578c243287ddcf7':21}.get(sha(packet),8)
    require(len(records)==len({r['lexeme'] for r in records})==count,'wrong dLex scope count')
    ledger=b''.join(f.read_bytes() for f in sorted(sources.glob('dlexdb-v2-final-39-lexical-ledger.json.gz.part-*')))
    expected='4a89359e6bd20a69dd9c5096f2011f83a700285317045734c70a65a289031503'
    require(hashlib.sha256(ledger).hexdigest()==expected,'retained lemma source mismatch')
    rows_by_id={r['lexeme']:r for r in json.loads(gzip.decompress(ledger))['candidates']}
    duden=sources/'dlexdb-v2-final-publisher-homonym-check.json.gz'
    publisher_sha='85e03df5b820f1bfc42fda0eb64d91424810edb6d3ae895fbf48dde6f26cf131'
    require(sha(duden)==publisher_sha,'prior publisher evidence mismatch')
    publ=json.loads(gzip.decompress(duden.read_bytes()))['canonical_articles']
    wanted=defaultdict(dict)
    for r in records:
        i,w=r['lexeme'],r['word']
        source=rows_by_id[i]
        require(not r['fresh_exact_lemma_member_verified'] and r['raw_exact_lemma_row_sha256'] is None and
                not r['sense_IPM_certified'] and not r['token_POS_certified'] and
                r['source']==SOURCE and r['raw_sha256']==r['source_historical_full_lemma_sha256']==RAW_SHA,
                'wrong whole lemma evidence grade')
        require(r['source_historical_pinned_lexical_ledger_sha256']==expected and
                r['source_historical_publisher_ledger_sha256']==publisher_sha and
                r['raw_lemma_line']==source['raw_lemma_line'] and r['IPM']==source['source_IPM'],
                'original lemma or score does not reconcile')
        ph,pr=publ[w],r['publisher']
        require(ph['head']==pr['audited_headings'] and ph['sha256']==pr['file_sha256'] and
                ph['final']==pr['url'] and ph['pos']==['Adjektiv'] and not ph['homonym_blocks'] and not ph['possible_sibling_links'],
                'publisher head or competing lexeme changed')
        require({h['edition'] for h in r['dictionaries']}=={'de','en'},'incomplete dictionary heads')
        for h in r['dictionaries']:
            d=wanted[h['edition']]
            require(h['line'] not in d,'duplicate dictionary proof')
            d[h['line']]=h
        with ro(index) as db:
            binding=db.execute("""select m.id,m.sense_id,m.family,b.model_id
                from membership m join binding b on m.id=b.membership_id where m.lexeme_id=? order by m.id""",(i,)).fetchall()
            require([list(t) for t in binding]==source['scope_bindings'],'German current exact ID or model changed')
    words={r['word'].casefold() for r in records}
    for ed,path in (('de',native),('en',global_de)):
        d=wanted[ed]; h=sha(path); seen=set(); variants=defaultdict(list)
        search=[('"'+w+'"').encode() for w in words]
        search += [('"'+w.capitalize()+'"').encode() for w in words]
        with gzip.open(path,'rb') as f:
            for i,raw in enumerate(f,1):
                if i not in d and not any(w in raw for w in search):continue
                v=json.loads(raw)
                if v.get('lang_code')!='de' or v.get('word','').casefold() not in words:continue
                slots=[[j,s['glosses'],s.get('form_of',[]),s.get('alt_of',[])] for j,s in enumerate(v['senses'])
                       if s.get('glosses') and not s.get('form_of') and not s.get('alt_of')]
                if not slots:continue
                variants[v['word'].casefold()].append(i)
                if i not in d:continue
                q=d[i]
                require(h==q['source_sha256'] and hashlib.sha256(raw).hexdigest()==q['raw_line_sha256'],
                        'frozen dictionary locus changed')
                require((v['word'],v['pos'],v['lang_code'])==(q['word'],q['pos'],'de') and
                        not v.get('etymology_number') and slots==q['slot_glosses'],'exact lexical head or sense layout drift')
                seen.add(i)
        require(set(d)==seen and all(len(variants[w])==1 for w in words),'missing or multiple German lexical heads')
    print(json.dumps({'exact_german_lexical_points_checked':len(records),'frozen_lexical_heads_reopened':2*count,
                     'prior_locked_lemma_ledger_sha256':expected,'fresh_original_raw_reopened':False,
                     'no_token_or_sense_frequency_claim':True},sort_keys=True))


if __name__=='__main__':
    run(*map(Path,sys.argv[1:]))
