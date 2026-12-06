"""One original itWaC observation per verified head/POS; multiple exact readouts, never new membership."""
from argparse import ArgumentParser
from decimal import Decimal as D, ROUND_HALF_UP
from pathlib import Path
import json, os, sqlite3, tempfile
from automatic_frequency import canon, digest, intersect, recalc, dbread
from apply_itwac_ipm import SOURCE,RAW_SHA
PIN='cbb4d933efc88622f949656f93c767d1ec57d077510aabff1b23962c906b869e'
LOCK='aa1dc78b2bcf1eb34c47c34a47c315933b2ea914e4059281321efdfb531493a1'
CTL='e4a0d9dd6fa3de3b219220d8ee5620c607bcec78cc6e03d48722027a5d36b543'
HEADS={'giudiziario':('ADJ',138842,{3745,5701},{5797}),'giurisdizione':('NOUN',44495,{3749,5786},set())}

def apply(a):
    assert digest(a.delta)==PIN
    x=json.loads(a.delta.read_text()); assert x['original_controls_sha256']==CTL and x['separate_source_observations']==2
    assert {r['word'] for r in x['items']}==set(HEADS) and len(x['items'])==2
    assert x['cross_family_frequency_allocation_requires_exact_shared_source_guard'] and not x['profile_changes_applied']
    old=dbread(a.index); owner=dbread(a.owner)
    src={i:json.loads(p)['lock'] for i,p in old.execute("select id,payload from ipm_source where language='it'")}
    assert src[SOURCE]['sha256']==LOCK
    if a.out.exists():raise FileExistsError(a.out)
    changes=[]; seen=set()
    with tempfile.TemporaryDirectory(dir=a.out.parent,prefix='.linked-itwac-') as td:
        temp=Path(td)/'index.sqlite'; c=sqlite3.connect(temp);old.backup(c);c.execute('pragma foreign_keys=on')
        with c:
            for r in x['items']:
                w=r['word'];pos,n,live,quarantine=HEADS[w]
                key=r['one_distinct_source_identity']; assert key==f'itwac-covered-lemma-with-original-pos:{w}:{pos}' and key not in seen;seen.add(key)
                assert r['source_sha256']==LOCK and r['raw_archive_sha256']==RAW_SHA and r['source_denominator']==1559249022
                assert not r['sense_IPM_certified'] and r['no_double_source_count_allocation'] and r['does_not_merge_both_model_memberships']
                raw=r['raw_loci']; assert sum(z[2] for z in raw)==n and all(z[0]>0 and z[1]==w for z in raw)
                assert len(raw)==len({z[0] for z in raw})
                point=r['one_exact_approved_IPM_point']; assert D(str(point))==(D(n)*D(1000000)/D(1559249022)).quantize(D('.000001'),rounding=ROUND_HALF_UP)
                observed=c.execute("select observed_ipm from ipm_spelling where source_id=? and language='it' and word=?",(SOURCE,w)).fetchone()
                assert observed==(point,)
                cc=r['technical_source_query_controls']; assert len(cc)==2 and {q['spec'][1] for q in cc}=={True,False}
                assert all(q['word']==w and q['count']==q['pinned_exact_lower_raw']==n and q['finished'] and q['exact_identity_match'] and any(z[-1]==f'/{w}/{pos}' for z in q['tagged_KWIC_fragments']) for q in cc)
                assert r['original_pos']==pos and all(z[1]==z[2]==w and z[3].split(':')[0].split('-')[0]==pos for z in r['original_Morph_it_loci'])
                identities={v for v, in c.execute("select id from ipm_lexeme where language='it' and word=?",(w,))}
                assert identities=={f'et11:lexeme:{i}' for i in live|quarantine}
                assert {int(z['lexeme'].split(':')[-1]) for z in r['scope_specific_evidence']}==live
                assert {int(z['lexeme'].split(':')[-1]) for z in r['prohibited_scope_quarantine']}==quarantine
                for z in r['prohibited_scope_quarantine']+r['scope_specific_evidence']:
                    old_arc,=owner.execute('select payload from archival_diagnostic where id=?',(z['archived_scope'],)).fetchone();old_arc=json.loads(old_arc)
                    assert (old_arc['lexeme_id'],old_arc['sense_id'],old_arc['language'],old_arc['word'],old_arc['gloss'],old_arc['locator'],old_arc['status'])==(
                        z['lexeme'],z['exact_sense'],'it',w,z['archive_gloss'],z['archive_locator'],z['archive_status'])
                    if z.get('must_not_be_touched'):
                        assert not c.execute('select 1 from binding where membership_id=?',(z['archived_scope'],)).fetchone()
                        assert z['archive_status']=='excluded_from_working_register'
                assert len({z['archive_gloss'] for z in r['scope_specific_evidence']})==1
                for z in sorted(r['scope_specific_evidence'],key=lambda t:t['lexeme']):
                    i,m=z['lexeme'],z['active_binding']
                    rows=c.execute('select b.membership_id,m.sense_id,m.family,b.model_id,b.typed_frequency from binding b join membership m on b.membership_id=m.id where m.lexeme_id=?',(i,)).fetchall()
                    assert len(rows)==1 and rows[0][:4]==(m,z['exact_sense'],z['family'],z['model'])
                    assert not c.execute('select 1 from residual where protected=1 and id in (?,?)',(m,z['archived_scope'])).fetchone()
                    f0,f1,v=c.execute('select F_lower,F_upper,payload from ipm_lexeme where id=?',(i,)).fetchone();v=json.loads(v)
                    assert not v['conflicts'] and v['IPM'][SOURCE][0]<point==v['IPM'][SOURCE][1]
                    e,pt=c.execute('select evidence,lexical_point_ipm from ipm_lexeme_source where lexeme_id=? and source_id=?',(i,SOURCE)).fetchone()
                    e=json.loads(e); assert pt is None and not e['sense_IPM_certified']
                    proof=dict(evidence_id=key,linked_shared_source_observation=True,word=w,language='it',lexeme=i,scope='verified_lexeme_not_sense',
                               source=SOURCE,source_sha256=LOCK,raw_sha256=RAW_SHA,IPM=[point,point],sense_IPM_certified=False,
                               model=z['model'],shared_source_control_sha256=PIN,original_token_count=n,original_pos=pos)
                    e['proofs'].append(proof);v['source_evidence'].append(proof)
                    v['IPM'][SOURCE]=[point,point];v['source_F'],v['categories']=recalc(src,v['IPM']);v['F']=v['source_F']
                    for _,lim in v['legacy_F_constraints']:
                        v['F']=intersect(v['F'],lim);assert v['F'] is not None
                    assert v['F'][0]>f0 and v['F'][1]<=f1+1e-10
                    v['typed_frequency']=True
                    c.execute("update ipm_lexeme_source set ipm_lower=?,ipm_upper=?,lexical_point_ipm=?,state='verified_point',evidence=? where lexeme_id=? and source_id=?",(point,point,point,canon(e),i,SOURCE))
                    c.execute('update ipm_lexeme set F_lower=?,F_upper=?,payload=? where id=?',(*v['F'],canon(v),i))
                    c.execute('update binding set F_lower=?,F_upper=?,typed_frequency=1 where membership_id=?',(*v['F'],m))
                    changes.append(dict(lexeme=i,word=w,source_evidence=key,before_F=[f0,f1],after_F=v['F'],new_typed_profile=not bool(rows[0][4])))
        assert c.execute('pragma integrity_check').fetchall()==[('ok',)] and not c.execute('pragma foreign_key_check').fetchall()
        for table in ('membership','lexical_identity','residual','owner_model_resolution','ipm_spelling','ipm_source'):
            sql='select * from '+table+' order by 1,2';assert c.execute(sql).fetchall()==old.execute(sql).fetchall()
        assert c.execute('select membership_id,model_id from binding order by 1,2').fetchall()==old.execute('select membership_id,model_id from binding order by 1,2').fetchall()
        for table in ('ipm_lexeme','ipm_lexeme_source'):
            key='id' if table=='ipm_lexeme' else 'lexeme_id'
            sql=f"select * from {table} where {key}='et11:lexeme:5797' order by 1,2";assert c.execute(sql).fetchall()==old.execute(sql).fetchall()
        c.close();owner.close();old.close();os.replace(temp,a.out)
    d=dict(schema='stage643-itwac-shared-point-profile/1',input_index_sha256=digest(a.index),output_sha256=digest(a.out),delta_sha256=PIN,
           membership_changes=0,model_binding_changes=0,protected_changes=0,counts=dict(new_distinct_source_points=len(seen),lexical_profiles=len(changes),new_typed_profiles=sum(x['new_typed_profile'] for x in changes)),lexeme_changes=changes)
    a.out.with_suffix('.json').write_text(json.dumps(d,ensure_ascii=False,indent=2,sort_keys=True)+'\n')

if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    for k in ('index','owner','delta','out'):p.add_argument('--'+k,type=Path,required=True)
    apply(p.parse_args())
