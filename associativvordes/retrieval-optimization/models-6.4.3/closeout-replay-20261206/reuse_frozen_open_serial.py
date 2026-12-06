#!/usr/bin/env python3
"""Replay previously proved but unresolved exact graph edges when the parent is now bound."""
import collections,gzip,hashlib,json,sqlite3,sys
from pathlib import Path
w,d,base,out=map(Path,sys.argv[1:])
def load(p):
    with gzip.open(p,'rt') as f: return list(map(json.loads,f))
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def db(p):return sqlite3.connect(p.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
def canon(r):return json.dumps(r,ensure_ascii=False,sort_keys=True,separators=(',',':'))
c,b=map(db,[w/'index.sqlite',base])
q={r['id']:r for r in load(w/'remaining.jsonl.gz') if not r['protected'] and r['authority'] in ('fixed_642_intake','previous_admitted_archive_scope')}
p=d/'graph313/graph-open.jsonl.gz'
assert sha(p)=='1ee1898844fc8ba4f16047d70240075f6aea3493042e423a40a4db6fe7405a8f'
opens={t['id']:t['edges'] for t in load(p) if t['id'] in q}
rows={}
def identity(i):
    if i.startswith('s642:'):
        y=json.loads(c.execute('select payload from intake_identity where id=?',(i,)).fetchone()[0]); assert not y['production']
        return tuple(y[k] for k in ('lexeme_id','sense_id','family','language','word'))
    ar=b.execute('select lexeme_id,sense_id,family,language,word,status from archival_diagnostic where id=?',(i,)).fetchone()
    assert ar[-1]=='derivative_working_only'
    return ar[:-1]
while True:
    batch={}
    for i,edges in sorted(opens.items()):
        r=q[i]; pairs={(e['parent'],e['suffix']) for e in edges}
        if i in rows or len(pairs)!=1: continue
        pid,suffix=next(iter(pairs))
        parent=c.execute('select m.lexeme_id,m.sense_id,m.family,m.language,b.model_id,json_extract(m.payload,\'$.documented_first_component\'), l.word from membership m join binding b on b.membership_id=m.id join lexical_identity l on l.id=m.lexeme_id where m.id=?',(pid,)).fetchone()
        if parent is None and (x:=rows.get(pid)):
            parent=tuple(x[k] for k in ('lexeme','sense','family','language','documented_model','documented_first_component','word'))
        if parent is None:continue
        pl,ps,pf,lang,mid,comp,pword=parent
        assert lang==r['language'] and pf==r['family'] and comp and pid!=i
        assert all(e.get('parent_sense',ps)==ps for e in edges)
        assert c.execute('select family,language from model where id=?',(mid,)).fetchone()==(pf,lang)
        assert not c.execute('select 1 from residual where id in (?,?)',(i,pid)).fetchone()
        assert not c.execute('select 1 from binding where membership_id=?',(i,)).fetchone()
        assert not c.execute('select 1 from owner_model_resolution where scope=?',(i,)).fetchone()
        assert not b.execute("select 1 from owner_decision d join owner_entry e on e.id=d.entry_id where d.family_id=? and e.language=? and e.word=? and d.status='excluded'",(pf,lang,r['word'])).fetchone()
        lex,sense,f,l,wrd=identity(i)
        assert (lex,f,l,wrd)==tuple(r[k] for k in ('lexeme','family','language','word'))
        assert identity(pid)==(pl,ps,pf,lang,pword)
        for e in edges:
            if e['kind']=='exact_archived_native_serial_suffix':
                for locs,expected in [(e['source'],wrd),(e['parent_sources'],pword)]:
                    assert locs
                    for a in locs:
                        a,z=a['article'],a['slot']
                        assert a['word']==expected and a['language']==lang and not a['slots'][z]['form_of']
            else:
                assert e['kind']=='exact_admitted_native_serial_suffix' and lang=='es'
                a=e['source']['record']
                assert a['prior_confirmed_specific_correspondence']['id']==pid and a['prior_confirmed_specific_correspondence']['word']==pword
        fq=c.execute('select language,word,F_lower,F_upper from ipm_lexeme where id=?',(lex,)).fetchone()
        assert fq[:2]==(l,wrd)
        batch[i]=dict(r,scope=i,lexeme=lex,sense=sense,documented_model=mid,documented_first_component=comp,
            authority='exact_same_family_serial_graph',first_component_proven=True,development_only=True,
            frequency_transferred=False,membership_changed=False,parent_membership_id=pid,parent_lexeme_id=pl,
            parent_sense_id=ps,later_suffix=suffix,proof_edges=edges,frequency_F=list(fq[2:]),exact_frozen_graph_open_sha256=sha(p))
    if not batch:break
    rows.update(batch)
with out.open('wb') as f, gzip.GzipFile(fileobj=f,mode='wb',mtime=0,filename='') as z:
    z.write(''.join(canon(row)+'\n' for _,row in sorted(rows.items())).encode())
print(f'bytes {out.stat().st_size} sha256 {sha(out)} scopes {len(rows)}')
for i,r in sorted(rows.items()):print(i,r['language'],r['word'],r['documented_model'])
print('held from frozen graph:',len(opens)-len(rows), sorted(set(opens)-set(rows)))
