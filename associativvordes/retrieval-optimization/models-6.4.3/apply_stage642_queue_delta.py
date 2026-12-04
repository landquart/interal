"""Append exact development-scope reviews to the existing Stage 642 overlay.
No protected labels, global ID assignment, model or frequency evaluation.
"""
import argparse, collections, gzip, hashlib, json, os, pathlib, shutil, sqlite3, tempfile
from apply_stage642_memberships import packet,sha,canonical,digest,read_rows,validate
HERE=pathlib.Path(__file__).resolve().parent
REVIEW='stage642-queue-review.jsonl.gz'
RECEIPT='stage642-queue-review-receipt.json'

def load_review(folder, prior):
    folder=pathlib.Path(folder); r=json.loads((folder/RECEIPT).read_text()); pin=r['source_lock']
    for key,name in [('review',REVIEW),('queue','stage642-development-membership-queue.jsonl.gz'),('editorial','stage642-queue-editorial-review.tsv'),('supplements','stage642-queue-supplemental-sources.json')]:
        if sha(folder/name)!=pin[key]: raise ValueError('review pin mismatch: '+key)
    if hashlib.sha256(gzip.decompress((folder/REVIEW).read_bytes())).hexdigest()!=r['review_uncompressed_sha256']:raise ValueError('review content mismatch')
    rows=read_rows(folder/REVIEW); expected={x['archived_scope']:x for x in prior if x['status']=='pending_current_admissibility'}
    if len(rows)!=len(expected) or {x['archived_scope'] for x in rows}!=set(expected):raise ValueError('incomplete or duplicated development review')
    for x in rows:
        q=expected[x['archived_scope']]
        if any(x[a]!=q[b] for a,b in [('archive_group','archive_group'),('family','family'),('language','language'),('word','word'),('lexeme_id','lexeme'),('sense_id','sense'),('original_registry_row','original_registry_row')]):raise ValueError('review identity drift')
        if x['verdict'] not in {'admit','hold'} or not x['finding'] or not (x['source_loci'] or x['supplemental_documentary_notes']):raise ValueError('incomplete documentary decision')
        if x['production'] or x['model_state']!='unassessed' or x['frequency_state']!='unassessed':raise ValueError('unapproved authority')
        if x['capture_sha256']!=r['source_capture']['sha256']:raise ValueError('capture pin mismatch')
    if dict(collections.Counter(x['verdict'] for x in rows))!=r['verdicts'] or len(rows)!=r['review_count']:raise ValueError('review receipt counts')
    if any(r[k] for k in ('protected_labels_accessed','production_changed','frequency_or_models_assigned','global_canonical_ids_assigned')):raise ValueError('unapproved receipt authority')
    return r,rows

def verify_old(db, e,d,m,q,g):
    for table,rows,key in [('stage642_membership_evidence',e,'id'),('stage642_membership_decision',d,'id'),('stage642_experimental_membership',m,'id'),('stage642_membership_queue',q,'archived_scope'),('stage642_group_transition',g,'old_model')]:
        if dict(db.execute('select id,payload from '+table))!={x[key]:canonical(x) for x in rows}:raise ValueError('prior overlay drift: '+table)

def merge(db, folder):
    prior,e,d,m,q,g,owner=packet(folder);r,rows=load_review(folder,q);verify_old(db,e,d,m,q,g)
    old_count=len(m);qmap={x['archived_scope']:x for x in q};new_e=[];new_d=[];new_m=[];new_q=[]
    for i,x in enumerate(rows,1):
        mid=x['archived_scope'];a=db.execute("select family,language,word,lexeme_id,sense_id,model_id,status,payload from archival_diagnostic where id=? and split='development'",(mid,)).fetchone()
        if not a or a[:7]!=(x['family'],x['language'],x['word'],x['lexeme_id'],x['sense_id'],x['archive_group'],'derivative_working_only'):raise ValueError('archive identity drift: '+mid)
        arc=json.loads(a[7]);
        if arc['source_status']!='confirmed' or arc['status']!='working_included':raise ValueError('archive status drift')
        if db.execute('select 1 from stage642_effective_decision where id=?',(mid,)).fetchone():raise ValueError('effective ID collision')
        if db.execute('select 1 from stage642_experimental_membership where family=? and language=? and word=?',(x['family'],x['language'],x['word'])).fetchone():raise ValueError('possible previous source-scoped duplicate')
        ref={'file':REVIEW,'file_sha256':r['source_lock']['review'],'row':i,'row_sha256':digest(x)}
        eid='s642:evidence:'+digest(ref);ev=dict(id=eid,archive_id=mid,family=x['family'],language=x['language'],word=x['word'],kind='exact_development_queue_review',original_status='confirmed',ref=ref,record=x)
        status='admitted_experimental' if x['verdict']=='admit' else 'held_current_boundary'
        de=dict(family=x['family'],language=x['language'],word=x['word'],status=status,membership_id=mid if status=='admitted_experimental' else None,archive_id=mid,reason=x['finding'],evidence_ids=[eid]);de['id']='s642:decision:'+digest(de)
        new_e.append(ev);new_d.append(de)
        if status=='admitted_experimental':
            new_m.append(dict(id=mid,family=x['family'],language=x['language'],word=x['word'],lexeme_id=x['lexeme_id'],sense_id=x['sense_id'],lexical_head_id='archive:'+x['lexeme_id'],canonical_id=None,gloss=arc['gloss'],pos=x['pos'],source_loci=x['source_loci'],archive_group=x['archive_group'],evidence_ids=[eid],decision_id=de['id'],model_state='unassessed',frequency_state='unassessed',production=False))
        qq=qmap[mid].copy();qq.update(status=status,adjudicated=True,review_evidence_id=eid,missing_evidence=None if status=='admitted_experimental' else x['finding'],next_source_action='model_and_frequency_review' if status=='admitted_experimental' else 'resolve_exact_documentary_boundary');new_q.append(qq);qmap[mid]=qq
    by=collections.defaultdict(list)
    for x in qmap.values():by[x['archive_group']].append(x)
    groups=[]
    for old in g:
        rs=by[old['old_model']];n=sum(x['status']=='admitted_experimental' for x in rs);groups.append(dict(old,total_retained=len(rs),admitted=n,unresolved=len(rs)-n,next_blocker='first_model_and_frequency_review' if n==len(rs) else 'membership_boundary_held'))
    updated=dict(prior,source_pins=dict(prior['source_pins'],**{REVIEW:r['source_lock']['review']}),source_evidence_rows=len(e)+len(new_e),experimental_memberships=old_count+len(new_m))
    validate(updated,e+new_e,d+new_d,m+new_m,list(qmap.values()),groups)
    return r,new_e,new_d,new_m,new_q,groups,g

def apply(base,out,folder=HERE,dry_run=False):
    base=pathlib.Path(base).resolve();out=pathlib.Path(out).resolve();folder=pathlib.Path(folder)
    if base==out or out.exists():raise ValueError('output must be new independent database')
    base_sha=sha(base)
    with sqlite3.connect(base.as_uri()+'?mode=ro',uri=True) as db:
        r,e,d,m,q,g,oldg=merge(db,folder)
        before=db.execute('select count(*),sum(working_membership) from stage642_effective_decision').fetchone()
    result={'input_sha256':base_sha,'reviewed':len(q),'new_memberships':len(m),'held':len(q)-len(m),'held_scopes':[x['archived_scope'] for x in q if x['status']!='admitted_experimental'],'previous_working_memberships':before[1],'working_memberships':before[1]+len(m),'groups_resolved_before':sum(x['unresolved']==0 for x in oldg),'groups_resolved_after':sum(x['unresolved']==0 for x in g),'groups_held_after':sum(x['unresolved']>0 for x in g),'protected_labels_accessed':False,'production_changed':False,'models_or_frequency_assigned':False,'dry_run':dry_run}
    if dry_run:return result
    out.parent.mkdir(parents=True,exist_ok=True);fd,tmp=tempfile.mkstemp(prefix=out.name+'.',dir=out.parent);os.close(fd)
    try:
        shutil.copyfile(base,tmp)
        with sqlite3.connect(tmp) as db:
            db.execute('pragma foreign_keys=ON');db.execute('BEGIN IMMEDIATE')
            db.executemany('insert into stage642_membership_evidence values (?,?)',[(x['id'],canonical(x)) for x in e]);db.executemany('insert into stage642_membership_decision values (?,?,?)',[(x['id'],x['status'],canonical(x)) for x in d]);db.executemany('insert into stage642_experimental_membership values (?,?,?,?,?,?,?,?,?)',[(x['id'],x['family'],x['language'],x['word'],x['lexeme_id'],x['sense_id'],x['lexical_head_id'],x['decision_id'],canonical(x)) for x in m]);db.executemany('update stage642_membership_queue set status=?,payload=? where id=?',[(x['status'],canonical(x),x['archived_scope']) for x in q]);db.executemany('update stage642_group_transition set payload=? where id=?',[(canonical(x),x['old_model']) for x in g]);db.execute('insert into stage642_membership_authority values (?,?)',('queue_review_receipt',canonical(r)))
            if db.execute('select count(*),sum(working_membership) from stage642_effective_decision').fetchone()!=(before[0]+len(m),before[1]+len(m)):raise ValueError('effective count drift')
            if db.execute("select count(*) from stage642_membership_queue where status='pending_current_admissibility'").fetchone()[0]:raise ValueError('queue remains unadjudicated')
            if db.execute('pragma foreign_key_check(stage642_experimental_membership)').fetchall():raise ValueError('membership FK violation')
            result['handoff_memberships']=db.execute('select count(*) from stage642_model_frequency_handoff').fetchone()[0];db.commit()
            if db.execute('pragma quick_check').fetchall()!=[('ok',)]:raise ValueError('SQLite integrity failure')
        if sha(base)!=base_sha:raise ValueError('input changed')
        result.update(input_unchanged=True,quick_check='ok',output_sha256=sha(tmp));os.replace(tmp,out);return result
    finally:
        if os.path.exists(tmp):os.unlink(tmp)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--base',required=True);p.add_argument('--out',required=True);p.add_argument('--packet-dir',default=HERE);p.add_argument('--dry-run',action='store_true');a=p.parse_args();print(json.dumps(apply(a.base,a.out,a.packet_dir,a.dry_run),ensure_ascii=False,sort_keys=True,indent=2))
