"""Independently reopen the original POS ledger, both frozen articles and each DLE HTML."""
from pathlib import Path
import collections,gzip,hashlib,json,sys
from decimal import Decimal as D
from automatic_frequency import canon,digest,dbread
from importlib.machinery import SourceFileLoader
m=SourceFileLoader('strict_delta',str(Path(__file__).with_name('es-corpes-strict-delta.py'))).load_module()
from es_corpes_poly import verify_editor as editorial_verifier
idx,owner,lanes,lockfile,es,en,cache,packet=map(Path,sys.argv[1:])
c=dbread(idx);o=dbread(owner)
l=json.loads(lockfile.read_text())
raw=gzip.decompress(lanes.read_bytes());assert hashlib.sha256(raw).hexdigest()==l['pos_scope_sha256']
q={d['lexeme_id']:d for d in map(json.loads,raw.splitlines())}
p=list(map(json.loads,gzip.open(packet,'rt')))
assert len({r['lexeme'] for r in p})==len(p)
for edition,source in (('es',es),('en',en)):
    wanted={}
    for r in p:
        a,=[t for t in r['dictionary_heads'] if t['edition']==edition]
        assert a['line'] not in wanted; wanted[a['line']]=a
    sha=digest(source);seen=set();last=max(wanted)
    for i,rawline in enumerate(gzip.open(source,'rb'),1):
        if i>last:break
        if i not in wanted:continue
        r=wanted[i];j=json.loads(rawline)
        assert r['source_sha256']==sha and r['raw_sha256']==hashlib.sha256(rawline).hexdigest()
        assert (r['word'],r['pos'],'es')==(j['word'],j['pos'],j['lang_code'])
        assert [dict(slot=k,gloss=s['glosses']) for k,s in enumerate(j['senses']) if s.get('glosses') and not s.get('form_of') and not s.get('alt_of')]==r['exact_slots']
        seen.add(i)
    assert seen==set(wanted)
for r in p:
    i,w,s,lo=r['lexeme'],r['word'],r['source'],D(str(r['IPM'][0]))
    assert r['raw_sha256']==l['original_sha256'] and r['raw_original_reviewed_via_receipted_ledger_sha256']==l['pos_scope_sha256']
    assert r['raw_loci']==q[i]['exact_POS_loci'] and D(q[i]['positive_lemma_POS_ipm'])==lo==sum(D(t[3]) for t in r['raw_loci'])
    assert r['raw_pos']==q[i]['grammatical_code'] and all(t[1]==r['raw_pos'] and t[0]>0 for t in r['raw_loci'])
    assert editorial_verifier(cache/(w+'.html'),w,r['raw_pos'])==r['editorial_head']
    (a,)=r['archived_bindings']; arc=json.loads(o.execute('select payload from archival_diagnostic where id=?',(a['scope'],)).fetchone()[0])
    assert (arc['word'],arc['lexeme_id'],arc['sense_id'],arc['gloss'])==(w,i,a['sense_locator'],a['archived_reading'])
    eshead,=[t for t in r['dictionary_heads'] if t['edition']=='es']
    assert m.n(a['archived_reading']) in {m.n(g) for k in eshead['exact_slots'] for g in k['gloss']}
    assert c.execute('select m.id,m.sense_id,m.family,b.model_id from membership m join binding b on m.id=b.membership_id where m.lexeme_id=?',(i,)).fetchall()==[(a['scope'],a['sense_locator'],a['family'],a['model'])]
    assert c.execute("select state from ipm_lexeme_source where lexeme_id=? and source_id=?",(i,s)).fetchone()[0]!='verified_point'
    assert r['scope']=='verified_lexeme_not_sense' and r['sense_IPM_certified'] is False
print(canon(dict(schema='es-corpes-exact-verified-source-ledger/1',points=len(p),packet_sha256=digest(packet),original_ledger_sha256=l['pos_scope_sha256'],original_tsv_fresh_bytes=False,dle_publishers=len(p),no_mutation=True)))
