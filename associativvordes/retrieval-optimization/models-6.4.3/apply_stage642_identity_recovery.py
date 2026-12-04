"""Resolve stale archive labels using explicit previous_labels metadata; preserve old decisions.
Link source aliases to heads without conflating senses or creating new lexical memberships.
"""
import argparse,collections,gzip,json,pathlib,sqlite3,shutil,tempfile,os
from apply_stage642_memberships import packet,canonical,digest,sha
HERE=pathlib.Path(__file__).parent

def recover(db,folder):
    r,e,d,m,q,g,owner=packet(folder); E={x['id']:x for x in e}
    labels=collections.defaultdict(list)
    for i,f,p in db.execute("select id,form,payload from query_metadata where origin='archive_metadata'"):
        for old in json.loads(p).get('previous_labels',[]):labels[old].append((i,f,json.loads(p)))
    grouped=collections.defaultdict(list)
    for x in d:
        if x['status']=='held_identity_conflict':grouped[x['archive_id']].append(x)
    bindings=[];new_e=[];new_d=[];new_m=[]
    for aid,ds in sorted(grouped.items()):
        old=ds[0]['family'].split(':')[-1];items=labels[old]
        if len(items)!=1 or any(x['family']!=ds[0]['family'] for x in ds):raise ValueError('ambiguous family metadata')
        element,form,metadata=items[0];family='et11:family:'+form
        arc=db.execute("select family,language,word,lexeme_id,sense_id,status,payload from archival_diagnostic where id=? and split='development'",(aid,)).fetchone()
        if not arc or arc[0] is not None or arc[5]!='role_unresolved':raise ValueError('archive identity changed')
        a=json.loads(arc[-1]);lang,word,lid,sid=arc[1:5]
        if a['family_label_id']!='et11:archive-family:'+old or a['source_status']!='confirmed' or a['status']!='excluded_from_working_register':raise ValueError('archive label/status drift')
        if any((x['language'],x['word'])!=(lang,word) for x in ds):raise ValueError('word identity drift')
        evidence=[E[j] for x in ds for j in x['evidence_ids']];latest=evidence[-1];z=latest['record'];verdict=latest['original_status']
        if z['exact_reading']!=a['gloss'] or z['lexeme_id']!=lid or z['sense_id']!=sid:raise ValueError('documentary reading mismatch')
        status={'documentary_non_deformation_supported':'admit_experimental','non_deformation_refuted_proposed':'retain_excluded_documentary_negative','unresolved_national_boundary':'hold_boundary'}[verdict]
        # Never reinstate an explicit owner decision or a production exclusion. Here the prior
        # screen is explicitly provisional; preserve it and append only an experimental overlay.
        owner_dec=db.execute('select d.id,d.status from owner_decision d join owner_entry e on e.id=d.entry_id where e.language=? and e.word=? and d.family_id in (?,?)',(lang,word,family,ds[0]['family'])).fetchall()
        batch=db.execute('select decision_id from batch_owner_review where scope_id=?',(aid,)).fetchall()
        if owner_dec or batch:status='hold_owner_review'
        if status=='admit_experimental':
            if any(y['original_status']=='non_deformation_refuted_proposed' for y in evidence):raise ValueError('conflicting documentary evidence')
            if db.execute('select 1 from stage642_effective_decision where id=? or (family=? and language=? and word=?)',(aid,family,lang,word)).fetchone():raise ValueError('membership collision')
            if not any(y['record'].get('stage11',{}).get('class')=='provisional_form_screen' for y in evidence):raise ValueError('not provisional')
        row=dict(archive_id=aid,archive_family=a['family_label_id'],element_id=element,family=family,metadata_locator=metadata['locator'],metadata_sha256=digest(metadata),language=lang,word=word,lexeme_id=lid,sense_id=sid,prior_decisions=[x['id'] for x in ds],evidence_ids=[x['id'] for x in evidence],documentary_verdict=verdict,status=status,reason=z['reason'],owner_decisions=owner_dec,batch_owner_decisions=batch,production=False)
        bindings.append(row)
        if status=='admit_experimental':
            ref={'file':'stage642-identity-recovery.json','row_sha256':digest(row),'archive_id':aid};eid='s642:evidence:'+digest(ref);ev=dict(id=eid,kind='archive_family_label_recovery',archive_id=aid,family=family,language=lang,word=word,original_status=verdict,ref=ref,record=row)
            dec=dict(family=family,language=lang,word=word,archive_id=aid,membership_id=aid,status='admitted_experimental',reason=z['reason'],evidence_ids=[eid],supersedes_in_experiment=row['prior_decisions']);dec['id']='s642:decision:'+digest(dec)
            pos=next(y['record']['pos'] for y in reversed(evidence) if y['record'].get('pos'))
            mem=dict(id=aid,family=family,language=lang,word=word,lexeme_id=lid,sense_id=sid,lexical_head_id='archive:'+lid,canonical_id=None,gloss=a['gloss'],pos=pos,source_loci=[],archive_group=None,evidence_ids=[eid],decision_id=dec['id'],model_state='unassessed',frequency_state='unassessed',production=False)
            new_e.append(ev);new_d.append(dec);new_m.append(mem)
    aliases=[]
    anchor={'actos':('acto','1604'),'recursos':('recurso','3296'),'existencias':('existencia','3995'),'efectos':('efecto','1304'),'facilidades':('facilidad','1301'),'graciosísimo':('gracioso','5216'),'Mercantilismo':('mercantilismo','7102')}
    for x in d:
        if x['status']!='held_existing_head_link':continue
        rr=[E[i]['record'] for i in x['evidence_ids']];review=next(y for y in rr if y.get('documentary_verdict')=='link_existing');loc=x['source_locus'];word=x['word']
        if (review['native_archive_sha256'],review['native_line'],review['native_raw_sha256'],review['native_slot'])!=tuple(loc[1:]):raise ValueError('alias locus mismatch')
        head=None;relation='source_reading_under_lexical_head';target_sense=None;lexeme=None;parent=None
        if word in anchor:
            lemma,n=anchor[word];a=db.execute("select family,language,word,lexeme_id,sense_id from archival_diagnostic where id=? and split='development'",('et11:membership:'+n,)).fetchone()
            if not a or a[:3]!=(x['family'],x['language'],lemma):raise ValueError('alias target identity drift')
            lexeme=a[3];head='archive:'+lexeme
            if word=='Mercantilismo':relation='orthographic_variant';target_sense=a[4]
            elif word=='graciosísimo':relation='grammatical_superlative'
            else:relation='plural_reading_under_lexical_head'
        elif word=='accesoria':
            lemma='accesorias';head='DLE:24:es:accesoria:plural-rooms:noun';relation='editorial_plural_reading';
        elif word=='criarse':
            lemma='criar';head='DLE:24:es:criar:verb';relation='pronominal_reading_under_documented_head'
        elif word=='tendido':
            lemma='tendido';head='s642:head:'+digest([loc[0],loc[1],loc[2],loc[3],'adj']);relation='lexicalized_adjectival_reading';a=db.execute("select family,language,word,lexeme_id from archival_diagnostic where id='et11:membership:11890' and split='development'").fetchone()
            if not a or a[:3]!=(x['family'],'es','tender'):raise ValueError('derivation anchor drift')
            parent='archive:'+a[3]
        else:raise ValueError('unknown alias')
        aliases.append(dict(decision_id=x['id'],family=x['family'],language=x['language'],word=word,source_locus=loc,exact_reading=review['reading'],head_lemma=lemma,lexical_head_ref=head,archive_lexeme_id=lexeme,target_sense_id=target_sense,source_reading_ref='s642:source-reading:'+digest(loc),relation=relation,derivation_parent=parent,evidence_ids=x['evidence_ids'],reason=review['reasons'],sources=review['sources'],new_membership=False,canonical_id=None,production=False))
    if len(bindings)!=76 or sum(len(x['prior_decisions']) for x in bindings)!=85 or len(aliases)!=15:raise ValueError('identity recovery coverage drift')
    if len({x['source_reading_ref'] for x in aliases})!=15:raise ValueError('duplicate alias reading')
    return dict(schema='stage642-identity-recovery/1',family_bindings=bindings,alias_bindings=aliases,evidence=new_e,decisions=new_d,memberships=new_m,protected_labels_accessed=False,production_changed=False)

def apply(base,out,folder,packet_out):
    base=pathlib.Path(base).resolve();out=pathlib.Path(out).resolve();folder=pathlib.Path(folder);packet_out=pathlib.Path(packet_out)
    if base==out or out.exists():raise ValueError('output must be independent')
    base_pin=sha(base)
    with sqlite3.connect(base.as_uri()+'?mode=ro',uri=True) as db:
        p=recover(db,folder);before=db.execute('select count(*),sum(working_membership) from stage642_effective_decision').fetchone()
    if packet_out.exists():
        if json.loads(gzip.decompress(packet_out.read_bytes()))!=p:raise ValueError('recovery packet replay differs')
    else:packet_out.write_bytes(gzip.compress((json.dumps(p,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode(),mtime=0))
    pin=sha(packet_out);m=p['memberships'];e=p['evidence'];d=p['decisions'];out.parent.mkdir(parents=True,exist_ok=True);fd,tmp=tempfile.mkstemp(prefix=out.name+'.',dir=out.parent);os.close(fd)
    try:
        shutil.copyfile(base,tmp)
        with sqlite3.connect(tmp) as db:
            db.execute('pragma foreign_keys=ON');db.executescript('''BEGIN IMMEDIATE;
CREATE TABLE stage642_archive_family_binding(id TEXT PRIMARY KEY,payload TEXT NOT NULL);
CREATE TABLE stage642_source_alias_binding(id TEXT PRIMARY KEY,head_ref TEXT NOT NULL,payload TEXT NOT NULL);
CREATE VIEW stage642_model_frequency_source_links AS SELECT id,head_ref,payload FROM stage642_source_alias_binding;
''')
            db.executemany('insert into stage642_archive_family_binding values (?,?)',[(x['archive_id'],canonical(x)) for x in p['family_bindings']]);db.executemany('insert into stage642_source_alias_binding values (?,?,?)',[(x['source_reading_ref'],x['lexical_head_ref'],canonical(x)) for x in p['alias_bindings']]);db.executemany('insert into stage642_membership_evidence values (?,?)',[(x['id'],canonical(x)) for x in e]);db.executemany('insert into stage642_membership_decision values (?,?,?)',[(x['id'],x['status'],canonical(x)) for x in d]);db.executemany('insert into stage642_experimental_membership values (?,?,?,?,?,?,?,?,?)',[(x['id'],x['family'],x['language'],x['word'],x['lexeme_id'],x['sense_id'],x['lexical_head_id'],x['decision_id'],canonical(x)) for x in m]);db.execute('insert into stage642_membership_authority values (?,?)',('identity_recovery',canonical(dict(packet_sha256=pin,production=False))))
            if db.execute('select count(*),sum(working_membership) from stage642_effective_decision').fetchone()!=(before[0]+len(m),before[1]+len(m)):raise ValueError('count drift')
            if db.execute('pragma foreign_key_check(stage642_experimental_membership)').fetchall():raise ValueError('FK violation')
            db.commit();
            if db.execute('pragma quick_check').fetchall()!=[('ok',)]:raise ValueError('integrity failure')
            handoff=db.execute('select count(*) from stage642_model_frequency_handoff').fetchone()[0]
        if sha(base)!=base_pin:raise ValueError('input changed')
        result=dict(input_sha256=base_pin,output_sha256=sha(tmp),packet_sha256=pin,archive_decision_links=85,distinct_archive_scopes=76,alias_readings=15,archive_dispositions=dict(collections.Counter(x['status'] for x in p['family_bindings'])),new_memberships=len(m),working_memberships=before[1]+len(m),handoff_memberships=handoff,quick_check='ok',input_unchanged=True,production_changed=False,protected_labels_accessed=False);os.replace(tmp,out);return result
    finally:
        if os.path.exists(tmp):os.unlink(tmp)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--base',required=True);p.add_argument('--out',required=True);p.add_argument('--packet-dir',default=HERE);p.add_argument('--recovery-packet',default=HERE/'stage642-identity-recovery.json.gz',type=pathlib.Path);a=p.parse_args();print(json.dumps(apply(a.base,a.out,a.packet_dir,a.recovery_packet),ensure_ascii=False,indent=2,sort_keys=True))
