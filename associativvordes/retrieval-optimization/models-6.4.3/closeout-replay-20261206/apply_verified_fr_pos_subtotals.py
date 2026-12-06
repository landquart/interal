"""Apply French exact same-lexeme POS subtotals only; preserve separate aggregate and all memberships."""
import argparse,collections,csv,gzip,json,math,os,sqlite3,tempfile
from decimal import Decimal as D
from pathlib import Path
from automatic_frequency import canon,digest,intersect,recalc,dbread
from stage643_fr_lexical_ipm import BOOK,WEB,POS,PINS,rows

def optional_observed_ipm(value):
    return None if value in ("",None) else D(value)

def verify(index,books,wiki,packet):
    assert [digest(books),digest(wiki)]==[PINS[BOOK][0],PINS[WEB][0]]
    want=list(rows(packet)); words={x['word'] for x in want}; assert len(want)==len({(r['lexeme'],r['source']) for r in want})
    actual=collections.defaultdict(list)
    with books.open() as p:
        for n,r in enumerate(csv.DictReader(p,delimiter='\t',quoting=csv.QUOTE_NONE),2):
            w=r['lemme']
            if w in words and r['ortho']==w and r['islem']=='1':
                actual[BOOK,w].append((n,None,r['cgram'],optional_observed_ipm(r['freqlemlivres'])))
    with gzip.open(wiki,'rt',encoding='utf8',newline='') as p:
        for n,r in enumerate(csv.DictReader(p,delimiter='\t',quoting=csv.QUOTE_NONE),2):
            w=r['lemme']
            if w in words:
                actual[WEB,w].append((n,r['id_lemme'],r['upos'],optional_observed_ipm(r['freq_wikipedia'])))
    c=dbread(index); out=[]; old=[]
    for r in want:
        i,s,w=r['lexeme'],r['source'],r['word']
        tag=POS[r['expected_POS']][0] if s==BOOK else r['expected_POS']
        raw=actual[s,w]
        assert raw==[(n,k,t,optional_observed_ipm(v)) for n,k,t,v in r['source_raw_rows']]
        pool=collections.defaultdict(list)
        for n,k,t,v in raw:
            if v is not None and v>0:pool[t].append(v)
        assert len(pool)>1 and all(len(l)==1 for l in pool.values()), 'shared same-POS or no distinct part of speech'
        val=sum(x[0] for x in pool.values())
        lo,hi=r['IPM']; assert 0<lo==hi and math.isfinite(lo) and val==D(str(r['reconciled_approved_aggregate']))>D(str(lo))
        assert [x for x in raw if x[2]==tag and x[3] is not None and x[3]>0]==[(r['raw_line'],r['raw_id'],r['raw_POS'],D(str(lo)))]
        assert r['scope']=='verified_lexeme_POS_subtotal_not_sense' and r['sense_IPM_certified'] is False
        assert r['raw_sha256']==PINS[s][0] and c.execute('SELECT sha256 FROM ipm_source WHERE id=? AND language=?',(s,'fr')).fetchone()==(r['source_sha256'],)
        assert c.execute("SELECT id FROM ipm_lexeme WHERE language='fr' AND word=?",(w,)).fetchall()==[(i,)]
        assert c.execute("SELECT observed_ipm FROM ipm_spelling WHERE source_id=? AND language='fr' AND word=?",(s,w)).fetchone()==(float(val),)
        assert r['dictionary_heads'] and r['editorial_head'] and r['editorial_lexical_scope_reason']
        refs=c.execute('SELECT m.id,m.sense_id,m.family,b.model_id FROM membership m JOIN binding b ON b.membership_id=m.id WHERE m.lexeme_id=? ORDER BY m.id',(i,)).fetchall()
        assert refs==[(x['scope'],x['sense_locator'],x['family'],x['model']) for x in r['archived_bindings']]
        for scope,*_ in refs:
            assert not c.execute('SELECT 1 FROM residual WHERE id=? AND protected=1',(scope,)).fetchone()
            assert not c.execute('SELECT 1 FROM owner_model_resolution WHERE scope=?',(scope,)).fetchone()
        l,h,state,evidence=c.execute('SELECT ipm_lower,ipm_upper,state,evidence FROM ipm_lexeme_source WHERE lexeme_id=? AND source_id=?',(i,s)).fetchone()
        if state=='verified_point':
            assert l==h==lo and r in json.loads(evidence)['proofs'], 'previously published verified point must not change'
            old.append(r); continue
        assert l<=lo<=h
        out.append(r)
    c.close()
    return out,old

def apply(index,books,wiki,packet,out):
    expected,prior=verify(index,books,wiki,packet)
    if out.exists():raise FileExistsError(out)
    old=dbread(index)
    src={s:json.loads(p)['lock'] for s,p in old.execute("SELECT id,payload FROM ipm_source WHERE language='fr'")}
    grouped=collections.defaultdict(list)
    for r in expected:grouped[r['lexeme']].append(r)
    impacts=[]
    with tempfile.TemporaryDirectory(dir=out.parent,prefix='.fr-pos-proof-') as td:
        tmp=Path(td)/'index.sqlite'; d=sqlite3.connect(tmp);old.backup(d);d.execute('pragma foreign_keys=on')
        with d:
            for i,rs in sorted(grouped.items()):
                lo,hi,p=d.execute('SELECT F_lower,F_upper,payload FROM ipm_lexeme WHERE id=?',(i,)).fetchone()
                a=json.loads(p); assert not a['conflicts']
                for r in sorted(rs,key=lambda z:z['source']):
                    s=r['source']; iv=intersect(a['IPM'][s],r['IPM']); assert iv==r['IPM']
                    a['IPM'][s]=iv; a['source_evidence'].append(r)
                    p=json.loads(d.execute('SELECT evidence FROM ipm_lexeme_source WHERE lexeme_id=? AND source_id=?',(i,s)).fetchone()[0]); assert p['sense_IPM_certified'] is False
                    p['proofs'].append(r)
                    d.execute("UPDATE ipm_lexeme_source SET ipm_lower=?,ipm_upper=?,lexical_point_ipm=?,state='verified_point',evidence=? WHERE lexeme_id=? AND source_id=?",(*iv,iv[0],canon(p),i,s))
                a['source_F'],a['categories']=recalc(src,a['IPM']); a['F']=a['source_F']
                for _,iv in a['legacy_F_constraints']:a['F']=intersect(a['F'],iv)
                assert a['F'] and a['F'][0]>=lo-1e-10 and a['F'][1]<=hi+1e-10
                a['typed_frequency']=True
                d.execute('UPDATE ipm_lexeme SET F_lower=?,F_upper=?,payload=? WHERE id=?',(*a['F'],canon(a),i))
                d.execute('UPDATE binding SET F_lower=?,F_upper=?,typed_frequency=1 WHERE membership_id IN (SELECT id FROM membership WHERE lexeme_id=?)',(*a['F'],i))
                impacts.append({'lexeme':i,'word':a['word'],'before_F':[lo,hi],'after_F':a['F'],'points':len(rs)})
        assert d.execute('pragma integrity_check').fetchall()==[('ok',)] and not d.execute('pragma foreign_key_check').fetchall()
        for table in ('membership','lexical_identity','residual','owner_model_resolution','ipm_spelling','ipm_source'):
            q='SELECT * FROM '+table+' ORDER BY 1,2'; assert d.execute(q).fetchall()==old.execute(q).fetchall()
        q='SELECT membership_id,model_id FROM binding ORDER BY 1,2'; assert d.execute(q).fetchall()==old.execute(q).fetchall()
        d.close();old.close();os.replace(tmp,out)
    summary=dict(schema='stage643-fr-unique-POS-subtotal-apply/1',input_index_sha256=digest(index),delta_sha256=digest(packet),output_sha256=digest(out),lexeme_changes=impacts,counts=dict(new_lexical_source_points=len(expected),lexemes=len(grouped),already_applied=len(prior)),membership_changes=0,model_binding_changes=0,protected_changes=0)
    out.with_suffix('.json').write_text(canon(summary)+'\n')
    print(canon(summary['counts']))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for v in ('index','books','wiki','packet'):p.add_argument('--'+v,type=Path,required=True)
    p.add_argument('--out',type=Path)
    p.add_argument('--delta-sha',required=True)
    a=p.parse_args(); assert digest(a.packet)==a.delta_sha
    if a.out:apply(a.index,a.books,a.wiki,a.packet,a.out)
    else:
        new,prev=verify(a.index,a.books,a.wiki,a.packet)
        print(canon(dict(prospectively_verified=len(new),already_applied=len(prev),no_index_change=True)))
