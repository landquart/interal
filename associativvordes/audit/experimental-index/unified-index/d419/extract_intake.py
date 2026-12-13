"""Export only the D418 development projection, with content-addressed provenance."""
from pathlib import Path
import gzip, hashlib, json, sqlite3, sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'d418'))
from extract import V25, sha, ro, dump, h
D414='ca1942ea31f7d1bf9e93378b085bff0f423983b4bac06d76e64ecb0863745a39'

PARENT='1499062ad925bd5fe4a6af3668e16787eed3a7e77167561e448d83d514de1065'


def extract(v25,source,parent):
    if not __debug__ or sha(parent)!=PARENT or sha(v25)!=V25 or sha(source)!=D414:
        raise ValueError('Input lock')
    c=sqlite3.connect(ro(parent),uri=True)
    q=c.execute
    q('attach ? as v',(ro(v25),))
    q('attach ? as src',(ro(source),))
    rows=dict(intake_detail=[],prior_hold=[],intake_origin=[],review_event=[],evidence_target=[],
              reading_boundary=[])
    for id_,family,lang,word,pos,lexeme,sense,head,did,ev,loc,active,raw,dec,ident,mh,dh in q("""
        select i.*,m.payload,d.payload,t.payload,r.membership_hash,r.decision_hash
        from intake i join intake_record r using(id)
        join v.stage642_experimental_membership m using(id)
        join v.stage642_membership_decision d on d.id=i.decision_id
        join src.intake_identity t using(id) order by i.id"""):
        assert h(raw)==mh and h(dec)==dh
        m,d,t=map(json.loads,(raw,dec,ident))
        for x in (m,t):
            assert [x[k] for k in ('id','family','language','word','pos','lexeme_id','sense_id','lexical_head_id',
                                  'decision_id','evidence_ids','source_loci')]==[
                              id_,family,lang,word,pos,lexeme,sense,head,did,json.loads(ev),json.loads(loc)]
        assert m['canonical_id'] is None and not m['production']
        assert [d[k] for k in ('id','membership_id','family','language','word','evidence_ids')]==[
            did,id_,family,lang,word,json.loads(ev)]
        prev=d.get('previous_head_membership')
        if prev:
            assert q('select family,language,word,head,lexeme from intake where id=?',(prev,)).fetchone()==(
                family,lang,word,head,lexeme)
        rows['intake_detail'].append([id_,d['reason'],d.get('authority'),prev,m.get('head_binding'),
             dump(m.get('source_reading_tags',[])),dump(m.get('source_aliases',[])),m.get('archive_group'),h(ident)])
        for old in d.get('supersedes_in_experiment',[]):
            status,record=q('select status,payload from v.stage642_membership_decision where id=?',(old,)).fetchone()
            assert status=='held_identity_conflict'
            rows['prior_hold'].append([id_,old,status,h(record)])
        origin=m.get('archive_scope_lineage')
        prior=d.get('archive_id') or d.get('archived_scope')
        guard=False
        if isinstance(origin,dict):
            assert origin['prior_membership_id']==prior and origin['no_automatic_transfer']
            guard=True
            assert q('select family from history where id=?',(prior,)).fetchone()==(origin['prior_family'],)
        elif origin:
            assert prior in (None,origin)
            prior=origin
        if prior:
            assert q('select language from history where id=?',(prior,)).fetchone()==(lang,)
            rows['intake_origin'].append([id_,prior,int(guard)])
    for key,raw,digest in q("""select w.id,e.payload,w.record_hash from witness w
           join v.stage642_membership_evidence e using(id) order by w.id"""):
        assert h(raw)==digest
        x=json.loads(raw)
        r=x['record']
        fields=('carrier','national_correspondence','retained_national_carrier','historical_path',
                'reason','reasons','rationale','independent_reference','source_url','etymology_texts',
                'sense_sha256','source_tags','reading','owner_condition','archive_gloss_not_certified')
        details={k:r[k] for k in fields if k in r}
        rows['evidence_target'].append([key,x['family'],x['language'],x['word'],x.get('pos'),
                                      x.get('original_status'),dump(details)])
    for key,f,lang,w,l,s,active,raw,replay in q("""select i.id,i.family,i.language,i.word,i.lexeme,i.sense,
        i.active,d.payload,r.payload from intake i join src.direct_model_review d on i.id=d.scope
        join src.stage643_replay_review r using(scope) order by i.id"""):
        d=json.loads(raw)
        r=json.loads(replay)
        assert r['published']==d
        assert [d[k] for k in ('scope','family','language','word','lexeme','sense')]==[key,f,lang,w,l,s]
        assert bool(active)==(d['status']=='documented_binding_applied')
        prev=r['previous']
        rows['review_event'].append([key,d['status'],d['reason'],prev.get('status') if prev else None,
                                 prev.get('reason') if prev else None,h(raw),h(replay)])
    for key,details in q("select target,details from correction where status='superseded_composite_reading'"):
        corr=json.loads(details)
        mid=corr['active_replacement']
        word,gloss,reason,cond=q("""select i.word,r.recorded_gloss,d.payload->>'$.reason',
             e.payload->>'$.record.owner_condition' from intake i join intake_record r using(id)
             join v.stage642_membership_decision d on d.id=i.decision_id
             join witness_link w using(id) join v.stage642_membership_evidence e on e.id=w.evidence_id
             where i.id=?""",(mid,)).fetchone()
        assert word=='panificador' and 'пекарь' in gloss and 'machine' in reason and cond
        rows['reading_boundary'].append([mid,key,json.loads(gloss),corr['unresolved_reading'],cond])
    c.close()
    return rows


if __name__=='__main__':
    v,s,p,out=map(Path,sys.argv[1:])
    rows=extract(v,s,p)
    raw=dump(rows).encode()
    print({t:len(v) for t,v in rows.items()},hashlib.sha256(raw).hexdigest())
    with out.open('xb') as f:
        f.write(gzip.compress(raw,mtime=0))
