import argparse, collections, gzip, json, sqlite3, tempfile, os, math
from pathlib import Path
from automatic_frequency import canon, digest, intersect, recalc, dbread
SOURCE='de/dlexdb.lemma.cleaned_ipm6.json'
RAW_SHA='62d06b766e3c7e890fd9d497fdc7b91608846bc86404f5c3eca8da4283d40fe2'
def rows(f):
    with gzip.open(f,'rt') as fp:
        yield from map(json.loads,fp)
def apply(a):
    if digest(a.delta)!=a.delta_sha:raise ValueError('bad delta lock')
    old=dbread(a.index); roster=collections.defaultdict(list); keys=set()
    src={i:json.loads(p)['lock'] for i,p in old.execute("select id,payload from ipm_source where language='de'")}
    protected={i for i, in old.execute('select id from residual where protected=1')}
    for r in rows(a.delta):
        i,s=r['lexeme'],r['source']; key=(i,s)
        if key in keys or s!=SOURCE or RAW_SHA!=r['raw_sha256'] or src[s]['sha256']!=r['source_sha256']:
            raise ValueError('duplicate evidence or wrong source pin')
        keys.add(key); lo,hi=r['IPM']
        if r['scope']!='verified_lexeme_not_sense' or r['sense_IPM_certified'] or r['language']!='de' or not (0<lo==hi and math.isfinite(lo)) or not r['raw_lemma_line']:
            raise ValueError('evidence outside permitted lexical interval')
        if old.execute("select id from ipm_lexeme where language='de' and word=?",(r['word'],)).fetchall()!=[(i,)]:
            raise ValueError('lexical identity no longer unique')
        actual=old.execute("select observed_ipm from ipm_spelling where source_id=? and language='de' and word=?",(s,r['word'])).fetchone()
        from decimal import Decimal
        from decimal import ROUND_HALF_UP
        l,w,ct,reported=r['raw_lemma_line']; den=122322977
        raw=ct*Decimal(1000000)/Decimal(den); reconstructed=raw.quantize(Decimal('0.000001'),rounding=ROUND_HALF_UP)
        if not actual or not actual[0] or Decimal(str(actual[0]))!=Decimal(str(lo)) or reconstructed!=Decimal(str(lo)) or abs(raw-Decimal(reported))>Decimal('0.000001') or w!=r['word'] or l<2 or r['denominator']!=den or r['token_POS_certified'] or r['publisher']['POS']!='Adjektiv':
            raise ValueError('raw German lemma or independent lexical evidence do not reconcile')
        if any(x['word']!=r['word'] or x['pos']!='adj' or x['form_of'] or not x['exact_slots'] for x in r['dictionaries']) or {x['source_sha256'] for x in r['dictionaries']}!={'3405adc801ae68406304f9317421d3df6bca74ffcaa041a88afc44c5a5debcbe','e16ea346863a1d0bc9e0533f83015b3847ec8b0a065ad2620b76a19bb005b520'}:
            raise ValueError('not exactly supported by two scoped linguistic snapshots')
        comparable={j for j,p in old.execute("select id, word from ipm_lexeme where language='de'") if p.casefold()==r['word'].casefold()}
        if comparable!={i} or old.execute("select 1 from residual r join membership m on m.id=r.id where r.protected=1 and m.lexeme_id=?",(i,)).fetchone():
            raise ValueError('competing casefolded lexeme or protected scope')
        for x in r['archived_bindings']:
            m=old.execute('select lexeme_id,sense_id,family from membership where id=?',(x['scope'],)).fetchone()
            if m!=(i,x['sense_locator'],x['family']) or x['scope'] in protected:
                raise ValueError('original binding is not unchanged: '+x['scope'])
        roster[i].append(r)
    if a.out.exists():raise FileExistsError(a.out)
    a.out.parent.mkdir(parents=True,exist_ok=True)
    stats=collections.Counter(); changes=[]
    with tempfile.TemporaryDirectory(dir=a.out.parent,prefix='.es-proof-') as td:
        tmp=Path(td)/'index.sqlite'; c=sqlite3.connect(tmp);old.backup(c);c.execute('pragma foreign_keys=on')
        with c:
            for i,proofs in sorted(roster.items()):
                lo,hi,p=c.execute('select F_lower,F_upper,payload from ipm_lexeme where id=?',(i,)).fetchone();v=json.loads(p)
                if v['conflicts']:raise ValueError('existing corpus conflict requires separate review')
                old_records={x.get('evidence_id'):x for x in v['source_evidence'] if x.get('evidence_id')}
                applied=[]
                for proof in sorted(proofs,key=lambda x:x['source']):
                    s=proof['source']; z=intersect(v['IPM'][s],proof['IPM'])
                    if z is None:raise ValueError('source bounds contradict the evidence')
                    eid=proof['evidence_id']
                    if eid in old_records:
                        if old_records[eid]!=proof:raise ValueError('evidence id drift')
                        stats['already_applied']+=1; continue
                    v['IPM'][s]=z; v['source_evidence'].append(proof)
                    l,h=z; p=json.loads(c.execute('select evidence from ipm_lexeme_source where lexeme_id=? and source_id=?',(i,s)).fetchone()[0]);p['proofs'].append(proof)
                    assert not p['sense_IPM_certified'] and l==h
                    c.execute("update ipm_lexeme_source set ipm_lower=?,ipm_upper=?,lexical_point_ipm=?,state='verified_point',evidence=? where lexeme_id=? and source_id=?",(l,h,l,canon(p),i,s))
                    stats['new_lexical_source_points']+=1;applied.append(eid)
                if not applied:continue
                was_typed=v['typed_frequency'];v['source_F'],v['categories']=recalc(src,v['IPM']);v['F']=v['source_F']
                for scope,iv in v['legacy_F_constraints']:
                    v['F']=intersect(v['F'],iv)
                    if v['F'] is None:raise ValueError('frequency proof contradicts locked prior score')
                v['typed_frequency']=True; assert v['F'][0]>=lo-1e-10 and v['F'][1]<=hi+1e-10
                c.execute('update ipm_lexeme set F_lower=?,F_upper=?,payload=? where id=?',(*v['F'],canon(v),i))
                c.execute("update binding set F_lower=?,F_upper=?,typed_frequency=1 where membership_id in (select id from membership where lexeme_id=?)",(*v['F'],i))
                stats['lexemes']+=1;stats['newly_typed_lexemes']+=not was_typed
                changes.append(dict(lexeme=i,word=v['word'],before_F=[lo,hi],after_F=v['F'],source_evidence=applied))
        assert c.execute('pragma integrity_check').fetchall()==[('ok',)]
        assert not c.execute('pragma foreign_key_check').fetchall()
        for table in ('membership','lexical_identity','residual','owner_model_resolution','ipm_spelling','ipm_source'):
            q='select * from '+table+' order by 1,2'
            assert c.execute(q).fetchall()==old.execute(q).fetchall(),table
        assert c.execute('select membership_id,model_id from binding order by 1,2').fetchall()==old.execute('select membership_id,model_id from binding order by 1,2').fetchall()
        c.close();old.close();os.replace(tmp,a.out)
    rec=dict(schema='stage643-dlexdb-exact-adjective-lexical-ipm-applied/1',input_index_sha256=digest(a.index),delta_sha256=a.delta_sha,
             output_sha256=digest(a.out),membership_changes=0,model_binding_changes=0,protected_changes=0,counts=dict(stats),lexeme_changes=changes)
    a.out.with_suffix('.json').write_text(json.dumps(rec,ensure_ascii=False,indent=2,sort_keys=True)+'\n')
    print(json.dumps(rec['counts'],sort_keys=True))
if __name__=='__main__':
    p=argparse.ArgumentParser(description='Apply qualified, source-locked dlexDB exact-case adjective lexical scores')
    for n in ('index','delta','out'):p.add_argument('--'+n,type=Path,required=True)
    p.add_argument('--delta-sha',required=True)
    apply(p.parse_args())
