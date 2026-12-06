"""Reopen the original and both replicas and verify that only the exact authorized F evidence changed."""
import argparse
from collections import defaultdict
import csv
from decimal import Decimal
import gzip
import json
from pathlib import Path

from restore_stage643_locked_projection import canon, require, ro, sha
from verify_stage643_post_frequency_delta import FILES


def rows(packet):
    with gzip.open(packet,'rt') as f:
        return list(map(json.loads,f))


def split_full_and_subtotal(packet, directory):
    groups={'verified_lexeme_not_sense':[], 'verified_lexeme_POS_subtotal_not_sense':[]}
    seen=set()
    for r in rows(packet):
        k=(r['lexeme'],r['source'])
        require(k not in seen,'duplicate cross-method control point')
        seen.add(k)
        groups[r['scope']].append(r)
    for (name,group),tag in zip(groups.items(),('full','subtotal')):
        require(group,'empty reviewed '+name+' portion')
        (directory/(tag+'.jsonl.gz')).write_bytes(gzip.compress(
            ''.join(canon(row)+'\n' for row in sorted(group,key=lambda v:(v['lexeme'],v['source']))).encode(),mtime=0))


def join_receipts(first,second,packet,out):
    r,s=(json.loads(p.read_text()) for p in (first,second))
    require(r['output_sha256']==s['input_index_sha256'],'frequency subgroup chain drift')
    for key in ('membership_changes','model_binding_changes','protected_changes'):
        require(r[key]==s[key]==0,'frequency subgroup changed catalogue')
    grouped={}
    for change in r['lexeme_changes']+s['lexeme_changes']:
        k=change['lexeme']
        previous=grouped.get(k)
        if previous is None:
            grouped[k]=change
            continue
        require(previous['word']==change['word'] and previous['after_F']==change['before_F'],
                'overlapping lexeme frequency impact does not form an exact chain')
        require('source_evidence' in previous and 'points' in change and 'points' not in previous,
                'overlapping lexeme frequency impact is not one full-then-subtotal chain')
        grouped[k]=dict(previous,after_F=change['after_F'],points=change['points'])
    a=list(grouped.values())
    out.write_text(canon({'schema':'stage643-fr-combined-exact-lexical-source/1',
                         'input_index_sha256':r['input_index_sha256'],
                         'output_sha256':s['output_sha256'],'delta_sha256':sha(packet),
                         'lexeme_changes':a,'exact_source_points':r['counts']['new_lexical_source_points']+s['counts']['new_lexical_source_points'],
                         'membership_changes':0,'model_binding_changes':0,'protected_changes':0})+'\n')


def locked_originals(books, wiki, packet):
    from stage643_fr_lexical_ipm import BOOK, WEB, PINS, POS
    from recover_corpus_pos_strata import read_fr
    want = rows(packet)
    words={r['word'] for r in want}
    require((sha(books),sha(wiki))==(PINS[BOOK][0],PINS[WEB][0]),'original corpus edition drift')
    actual=defaultdict(list)
    with books.open() as fp:
        for i,r in enumerate(csv.DictReader(fp,delimiter='\t',quoting=csv.QUOTE_NONE),2):
            word=r['lemme']
            if word in words and r['ortho']==word and r['islem']=='1':
                n=Decimal(r['freqlemlivres'])
                if n>0:
                    actual[BOOK,word].append((i,None,r['cgram'],n))
    for i,raw_id,word,tag,n in read_fr(wiki,words):
        if n>0:
            actual[WEB,word].append((i,raw_id,tag,n))
    for r in want:
        source,word=r['source'],r['word']
        tag=POS[r['expected_POS']][0] if source==BOOK else r['expected_POS']
        require(r['raw_POS']==tag and r['raw_sha256']==PINS[source][0],'original POS/evidence pin mismatch')
        require(actual[source,word]==[(r['raw_line'],r['raw_id'],tag,Decimal(str(r['IPM'][0])))],
                'original source has nonunique or different positive evidence '+word)


def verify(baseline,left,right,packet):
    contextual=packet.name.endswith('.json.gz')
    points=json.loads(gzip.decompress(packet.read_bytes()))['rows'] if contextual else rows(packet)
    italian=any('proposed_IPM_interval' in r for r in points)
    contextual=contextual or italian
    lexical={(r['lexeme'],r['source']):r for r in points}
    require(points and len(points)==len(lexical),'duplicate frequency point')
    digests={k:sha(left/k) for k in FILES}
    require(all(sha(right/k)==h for k,h in digests.items()),'independent duplicate builds disagree')
    receipt=json.loads((left/'receipt.json').read_text())
    require(receipt['input_index_sha256']==sha(baseline/'index.sqlite'),'frequency baseline drift')
    require(receipt['delta_sha256']==sha(packet) and receipt['output_sha256']==digests['index.sqlite'],'frequency receipt drift')
    require(digests['remaining.jsonl.gz']==sha(baseline/'remaining.jsonl.gz'),'the morphology queue changed')
    with ro(left/'index.sqlite') as db:
        db.execute('attach ? as old',((baseline/'index.sqlite').resolve().as_uri()+'?mode=ro&immutable=1',))
        immutable=('meta','membership','model','lexical_identity','residual','owner_model_resolution','intake_identity','archive_group',
                   'restored_binding_provenance','ipm_source','ipm_spelling','ipm_scope','ipm_replay_meta')
        for table in immutable:
            for a,b in (('main','old'),('old','main')):
                require(not db.execute(f'select 1 from (select * from {a}.{table} except select * from {b}.{table}) limit 1').fetchone(),
                        'immutable table changed: '+table)
        q='select membership_id,model_id from {}.binding'
        for a,b in (('main','old'),('old','main')):
            require(not db.execute('select 1 from ('+q.format(a)+' except '+q.format(b)+') limit 1').fetchone(),'scope or model binding changed')
        sources={(r[0],r[1]):r[2:] for r in db.execute('select * from main.ipm_lexeme_source except select * from old.ipm_lexeme_source')}
        vanished={(r[0],r[1]) for r in db.execute('select * from old.ipm_lexeme_source except select * from main.ipm_lexeme_source')}
        require(set(sources)==set(lexical)==vanished,'unexpected changed lexical frequency source')
        for (i,s),r in lexical.items():
            n=db.execute('select ipm_lower,ipm_upper,state,evidence from main.ipm_lexeme_source where lexeme_id=? and source_id=?',(i,s)).fetchone()
            o=db.execute('select ipm_lower,ipm_upper,state from old.ipm_lexeme_source where lexeme_id=? and source_id=?',(i,s)).fetchone()
            expected_state='verified_exact_contextual_lexical_floor' if contextual else 'verified_point'
            evidence=json.loads(n[3])['proofs']
            matches=(any(p.get('full_packet_sha256')==sha(packet) and p.get('strict_lower_bound_typed_count')==r['strict_lower_bound_typed_count'] and p.get('IPM')==r['IPM'] for p in evidence)
                     if contextual and not italian else r in evidence)
            ipm=r['proposed_IPM_interval'] if italian else r['IPM']
            require(not r['sense_IPM_certified'] and n[:2]==tuple(ipm) and n[2]==expected_state and matches,
                    'source observation not represented exactly')
            require(o[2]!='verified_point' and (o[0] is None or o[0]<=n[0]) and (o[1] is None or n[1]<=o[1]),'verified prior point or interval changed')
        ids={r['lexeme'] for r in points}
        require({r[0] for r in db.execute('select * from main.ipm_lexeme except select * from old.ipm_lexeme')}==ids,'unexpected lexical F mutations')
        require(not db.execute('''select 1 from binding b join membership m on m.id=b.membership_id
                    join ipm_lexeme l on l.id=m.lexeme_id
                    where b.F_lower!=l.F_lower or b.F_upper!=l.F_upper limit 1''').fetchone(),'F binding not synchronized')
        require(db.execute('pragma integrity_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'integrity failure')
    keys=('admitted_finite_winners','captured_finite_winners','open_comparisons','globally_certified')
    def rank(d):
        stats=json.loads((d/'rank/receipt.json').read_text())['counts']
        return {k:stats[k] for k in keys}
    return {'schema':'stage643-verified-exact-frequency-increment/1','stage_completed':False,'evidence_packet_sha256':sha(packet),
            'new_source_points':0 if contextual else len(points),
            **({'new_contextual_lower_bounds':len(points)} if contextual else {}),'lexemes':len(ids),'lexical_ids':sorted(ids),'frequency_intervals_changed':receipt['lexeme_changes'],
            'same_independent_outputs':True,'immutables_checked':list(immutable),'rank_before':rank(baseline),'rank_after':rank(left),
            'output_sha256':digests,'verified_sense_frequencies':0}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('baseline','left','right','packet','out'):
        p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args()
    d=verify(a.baseline,a.left,a.right,a.packet)
    with a.out.open('x') as out:
        out.write(json.dumps(d,ensure_ascii=False,indent=2,sort_keys=True)+'\n')
