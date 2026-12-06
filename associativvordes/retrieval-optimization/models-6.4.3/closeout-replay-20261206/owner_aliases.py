"""Reconcile pending archive IDs with their exact owner-approved working identities."""
import argparse,collections,hashlib,gzip,json,sqlite3
from pathlib import Path
from build_exact import canon, digest, digest_file, ro, require, OWNER_SHA

def run(index,owner,frequency,out):
    require(digest_file(owner)==OWNER_SHA,'owner lock')
    i,o,f=map(ro,(index,owner,frequency))
    bound={row[0] for row in i.execute('select membership_id from binding')}
    blocked={row[0] for row in i.execute('select id from residual')}|{row[0] for row in i.execute('select scope from owner_model_resolution')}
    ordinary={id:json.loads(p) for id,p in f.execute('select scope,payload from pending') if id not in bound and id not in blocked}
    approved=collections.defaultdict(list)
    for cid,decision,fa,language,w,lex,se,mp,dp in o.execute("""select m.id,m.decision_id,m.family_id,m.language,m.word,m.lexeme_id,m.sense_id,m.payload,d.payload from owner_confirmed_membership m join owner_decision d on d.id=m.decision_id where d.status='eligible' and d.family_id=m.family_id"""):
        approved[(fa,language,w,lex,se)].append((cid,decision,mp,dp))
    rs=[]; misses=[]; unsafe=[]
    for id,p in sorted(ordinary.items()):
        r=o.execute('select family,language,word,lexeme_id,sense_id,status,payload from archival_diagnostic where id=?',(id,)).fetchone()
        if r is None or r[5]!='owner_scope_retained':continue
        require(r[:4]==tuple(p[k] for k in ('family','language','word','lexeme')),id+' archive drift')
        xs=approved[r[:5]]
        if len(xs)!=1:
            unsafe.append(id); continue
        cid,decision,mp,dp=xs[0]
        if cid not in bound:
            misses.append(dict(scope=id,canonical_membership=cid,owner_decision=decision));continue
        z=i.execute('select m.family,m.language,l.word,m.lexeme_id,m.sense_id,b.model_id,json_extract(m.payload,\'$.documented_first_component\') from membership m join lexical_identity l on l.id=m.lexeme_id join binding b on b.membership_id=m.id where m.id=?',(cid,)).fetchone()
        require(z[:5]==r[:5] and z[6],cid+' bound identity drift')
        gl=json.loads(r[6]).get('gloss')
        rs.append(dict(scope=id,canonical_membership=cid,decision_id=decision,authoritative_status='eligible',using_existing_binding=True,
             family=r[0],language=r[1],word=r[2],lexeme=r[3],sense=r[4],archive_gloss=gl,documented_model=z[5],documented_first_component=z[6],
             pending_scope_sha256=digest(canon(p)),archive_payload_sha256=digest(r[6]),owner_membership_payload_sha256=digest(mp),owner_decision_payload_sha256=digest(dp),
             membership_changed=False,duplicate_binding_created=False,protection_changed=False,no_new_frequency=True))
    out.mkdir(exist_ok=False)
    pp=out/'exact-owner-archive-aliases.jsonl.gz'
    pp.write_bytes(gzip.compress(''.join(canon(x)+'\n' for x in rs).encode(),mtime=0))
    receipt=dict(ordinary_scopes=len(ordinary),verified_existing_aliases=len(rs),unbound_owner_canonical_holds=misses,unsafe_owner_holds=unsafe,new_model_bindings=0,
                 baseline_sha256=digest_file(index),owner_sha256=OWNER_SHA,frequency_sha256=digest_file(frequency),sidecar_sha256=digest_file(pp))
    (out/'receipt.json').write_text(canon(receipt)+'\n')
    print(canon(receipt))

if __name__=='__main__':
    a=argparse.ArgumentParser()
    for x in ('index','owner','frequency','out'):a.add_argument('--'+x,type=Path,required=True)
    run(**vars(a.parse_args()))
