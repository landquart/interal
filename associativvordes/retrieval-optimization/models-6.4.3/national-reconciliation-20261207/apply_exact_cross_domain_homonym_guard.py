#!/usr/bin/env python3
"""Verify and remove one exact unrelated taxonomic/geologic rank role."""
import argparse,base64,json,os,shutil,sqlite3,subprocess,tempfile
from pathlib import Path
from apply_indexed_national_morphology_clusters import CACHES
from apply_national_historical_scope_repair import KEY,RANKS
from attach_v12_documentary_evidence import sha
from integrate_national_competitor_evidence import load
from reconcile_national_formation import canon,digest,require

BASE={'less':'cdc34c9b3691ac3bb211dde6c286c41566ef3482086bd9efb2c84b1e23c33eff',
      'cond':'c91d823312cb99073f82d86e6f92be22b50e8d584568ee4dc468e2081daba6b9'}
RANK='stage643_v31_exact_cross_domain_comparison_guard'
DOC='stage643_v31_de_verified_historical_technical_readings'
M='stage643:model:archa:en:neo-latin-pivot:archaea'
PIN='bf60149d8a42224fe189c08a0441ff25d6e6e4e6440eb77188a8d395258a53e5'
def prove_source(home,p,data):
    r=p/'en-raw'
    for name,q in data['source_primary_proofs'].items():
        require(digest(r/name)==q['sha256'],'original primary source body altered')
    require('Paleoarchean' in (r/'ics-gssp.html').read_text() and 'Archean' in (r/'ics-gssp.html').read_text(),
            'exact international geology nomenclature absent')
    geo=' '.join(subprocess.check_output(['pdftotext','-layout','-f','27','-l','27',str(r/'geo-canada-2015.pdf'),'-']).decode().split())
    woese=' '.join(subprocess.check_output(['pdftotext','-layout','-f','1','-l','1',str(r/'woese-1990.pdf'),'-']).decode().split())
    require('Dana (1872' in geo and 'pertaining to the beginning' in geo and 'Archæan (or Arche’an)' in geo
            and 'Proposal for the domains' in woese and 'Archaea, Bacteria, and Eucarya' in woese,
             'original historical descriptions do not distinguish geology and taxonomy')
    f=home/'national/sealed-source-cache/en-physical-rows.jsonl.gz'
    require(digest(f)==CACHES['en'],'source cache drift')
    want={z['line']:z for z in data['source_locators']}; matches=set()
    for x in load(f):
        i=x['line']
        if i not in want:continue
        z=want[i];b=base64.b64decode(x['raw_base64'],validate=True);j=json.loads(b);s=j['senses']
        require(x['source_sha256']==data['pinned_dictionary_archive']['sha256'] and x['raw_sha256']==z['raw_sha256']==sha(b) and
                len(s)==1 and (j['word'],j['lang_code'],j['pos'],s[0]['id'],s[0]['glosses'])==(z['word'],'en',z['pos'],z['sense'],z['glosses'])
                and any(t['args']==z['literal_template'] for t in j['etymology_templates']),'changed lexical reading or historical base')
        matches.add(z['pos'])
    require(matches=={'adj','name'} and data['pos']=='adj' and data['word']=='Paleoarchean','no complete exact typed sense context')

def compare(db,lane,q):
    edits=[]
    for a in q['rank_records']:
        t=a['rank_table']
        if a['projection']!=lane:continue
        require(t in RANKS and a['model']==q['model']==M and not a['global_certified'] and
                q['forbid_global_certification'] and q['forbid_membership_change'] and q['forbid_IPM_change'],
                'unapproved broader scope')
        ps=db.execute('select payload from stage643_current_recorded_pool where model=? and rank_table=?',(M,t)).fetchone()[0]
        rs=db.execute('select payload from '+t+' where model=?',(M,)).fetchone()[0];p,r=map(json.loads,(ps,rs))
        old=a['exact_rank_row'];selector=old[1:3]
        require(sha(ps.encode())==a['pool_sha256'] and sha(rs.encode())==a['rank_payload_sha256']
                and a['rank_ordinal']==0 and p['recorded_competitors']==[old] and p['unbounded_or_overlapping_recorded_competitors']==[old]
                and old[:2]==['external','Paleoarchean\tadj'] and r['open_external_competitors']==[selector]
                and not r['open_internal_competitors'] and not r['open_prior_competitors']
                and not r['new_or_changed_model_competitor_coverage_requires_recheck'],'exact comparator not sole blocker')
        m,b=db.execute('select b.model_id,m.payload from binding b join membership m on b.membership_id=m.id where m.id=?',
                        (a['witness_scope'],)).fetchone()
        j=json.loads(b);win=a['recomputed_recorded_scope_only_leader']
        require(m==M and sha(b.encode())==a['witness_sha256'] and j['lexeme']==p['documented_representative']==r['documented_representative']==win
                and p['possible_documented_representatives']==[win] and not p['coverage_complete'] and not p['global_certified']
                and not r['global_certified'] and r[KEY] is None,'unproven or certified rank outcome')
        p['recorded_competitors']=[];p['unbounded_or_overlapping_recorded_competitors']=[]
        r['open_external_competitors']=[]
        p['strict_recorded_representative']=r[KEY]=win
        p['status']=r['current_recorded_pool_status']='unique_in_documented_and_current_recorded_pool'
        note=dict(word=q['word'],pos=q['pos'],scope='exact_wrong_geology_versus_organism_taxon_comparison',
                  removed_row=old,new_limited_leader=win,source_proof_sha256=PIN,other_head_pos_unchanged=True,global_certified=False)
        edits.append((t,r,p,note))
    require(len(edits)==2,'must preserve separated projection and rank tables')
    return edits

DE=('de-v30-pos-decisive-remaining-native-proofs.jsonl','33dd919a7a90bb8110cbed5aeeda109c6b813c02b86421fe3b0ebd12a50342a0')
TENS=('de-v30-tensid-exact-two-way-rank-hold.jsonl','10c3d858b33d8698ab7e7aca34a6853881e6f31dee14a1ca9ada4692f181fe27')
INS=('de-v30-insolvent-competing-routes-hold.json','492943bed0c7d02ed5988acccb112510b6e2db5727a3f1063c9dd7e1f50c75c7')
EN=('reviewed-english-v30-first-locus-cohorts-competitor-proof.jsonl','0a88d8c5ad07cd7d4d782abf61761c178fa279c45873e8d299dd3b172915538d')
def proof_docs(home,db,lane,s,lock):
    from apply_indexed_national_morphology_clusters import read_url,same_content
    from apply_next_shared_en_de_cohorts import en_source
    from verify_pinned_national_cache import verify_cache
    from attach_v12_documentary_evidence import Parse
    raw=s/'de-raw'
    c=home/'national/sealed-source-cache'
    def head_de(line):
        f=c/'de-physical-rows.jsonl.gz'
        require(digest(f)==CACHES['de'],'German dictionary cache drift')
        a,=[v for v in load(f) if v['line']==line]
        b=base64.b64decode(a['raw_base64'],validate=True);z=json.loads(b)
        require(sha(b)==a['raw_sha256'] and z['lang_code']=='de','exact DE physical record mismatched')
        return a,z
    out={}
    def add(m,ref,key,q,kind):
        k=m,ref,key
        require(k not in out,'duplicate exact evidence')
        out[k]=q|dict(classification=kind,membership_admitted=False,frequency_changed=False,rank_mutated=False,other_readings_remain_open=True)
    def pool(m,tab='stage643_model_rank'):
        p=db.execute('select payload from stage643_current_recorded_pool where model=? and rank_table=?',(m,tab)).fetchone()[0]
        return p,json.loads(p)
    def rank(m,tab='stage643_model_rank'):
        return db.execute('select payload from '+tab+' where model=?',(m,)).fetchone()[0]
    def ensure(m,ref,pin,i,v,tab='stage643_model_rank'):
        ps,pp=pool(m,tab)
        require(sha(ps.encode())==pin and pp['recorded_competitors'][i]==v and v[:2]==['external',ref],'scoped documentary comparison drift')
    # Preserve the three independently pinned German modern readings.
    manifest=s/'v30-direct-pinned-manifest.txt'
    require(digest(manifest)=='f20f0ab1d47f8b93dce8f997398762aa8011a73a155823d43d4afa0401bdd28a','technical original receipt changed')
    anchors={line.split()[0]:line.split()[3] for line in manifest.read_text().splitlines() if len(line.split())>=5}
    firm={
      'Diktatfrieden':('Diktatfrieden',['Diktat','dictatum','dictare']),
      'Erdölfraktion':('Erdölfraktion',['Fraktion','fractio']),
      'kontextsensitiv':('kontextsensitiv',['Kontext','contextus','contexere']),
    }
    for q in load(lock(DE)):
        if q['lane']!=lane:continue
        w,m,ref=q['word'],q['model'],q['exact_typed_reference']
        require(sha(rank(m).encode())==q['confirmed_current_rank_record_sha256'],'original exact DE specialist rank changed')
        for v in q['pool_locks']:ensure(m,ref,q['pool_sha256'],v['source_rank_ordinal'],v['source_rank_record'])
        want,terms=firm[w]; fingerprints=[]; corpus=[]
        for u in q['sources']:
            if 'informatik.hu-berlin' in u:continue # publisher returned error, not evidence
            b=read_url(raw,u)
            require(b and b[0]==anchors[u],'independent technical primary source checksum changed')
            matches=[t for t in (*terms,w) if same_content(b[1],t)]
            fingerprints.append(dict(url=u,source_sha256=b[0],verified_keys=matches))
            if same_content(b[1],w):corpus.append(u)
        slots=[]
        if w=='kontextsensitiv':
            a,j=head_de(110454);require(a['raw_sha256']=='82a232d598a76d8c79b50f7b377293b0a28177940b4eddbd709d0829c827c54f'
                                        and j['word']==w and j['pos']=='adj','exact grammar independent head drift')
            for i in [1,2]:slots.append(dict(slot=i,gloss=j['senses'][i]['glosses'],source_line=a['line'],raw_sha256=a['raw_sha256']))
        else: require(corpus,'missing actual specialist direct wording')
        require(all(any(t in x['verified_keys'] for x in fingerprints) for t in terms),
                'historical base evidence unavailable')
        add(m,ref,'de-specialist:'+w,q|dict(verified_exact_source_fingerprints=fingerprints,verified_frozen_scope_slots=slots),
            'verified_exact_national_specialist_reading')
    grammar=('de-v25-perfect-grammatical-exact-cohort.jsonl','c57c26bf48bf1c38037091476d9415495bc8485b64a0911b4ba0320b8979fcec')
    gram_lock=('de-fac-perfect-cohort-pinned-head-manifest.json','67282026270cc5d03fba9e27e08746b9aec26696ab74a992656517462792e033')
    gram=json.loads(lock(gram_lock).read_bytes());gs={}
    for z in gram['sources']:
        a=read_url(raw,z['url'])
        require(a and a[0]==z['sha256'],'grammatical source provenance changed')
        gs[z['url']]=(z,a[1])
    require('lateinisch perfectum (tempus)' in gs['https://www.duden.de/rechtschreibung/Perfekt'][1]
            and 'Partizip von: perficere' in gs['https://www.duden.de/rechtschreibung/perfekt'][1],
            'Latin first step or German grammatical noun exact reading not supported')
    for q in load(lock(grammar)):
        if q['lane']!=lane:continue
        w,m,ref=q['word'],q['model'],q['exact_typed_reference']
        require(sha(rank(m).encode())==q['confirmed_current_rank_record_sha256'] and
                m=='stage643:model:fac:de:prefix:completion:per' and ref==w+'\tnoun','wrong grammatical model rank match')
        for v in q['pool_locks']:ensure(m,ref,q['pool_sha256'],v['source_rank_ordinal'],v['source_rank_record'])
        loci=[];exact=[]
        for u in q['sources']:
            if u not in gs:continue
            g,txt=gs[u]
            if same_content(txt,w): exact.append(u)
            loci.append(dict(url=u,source_sha256=g['sha256'],file_page=g['file_page'],printed_page=g['printed']))
        require(exact or w=='Superperfekt','missing original exact grammatical head')
        frozen=None
        if w in gram['frozen_de_typed_heads']:
            n=gram['frozen_de_typed_heads'][w]; a,j=head_de(n['line'])
            require(a['raw_sha256']==n['sha256'] and j['word']==w and j['pos']=='noun' and n['slot']==0 and
                    j['senses'][0]['glosses'],'exact typed grammatical source line or scope drift')
            frozen=n|dict(gloss=j['senses'][0]['glosses'])
        add(m,ref,'de-grammatical:'+w,q|dict(verified_exact_grammar_sources=loci,verified_exact_grammar_head=exact,
                                            verified_frozen_grammar_reading=frozen,ordinary_adjective_not_used_as_german_base=True),
            'verified_exact_grammatical_perfectum_descendant_only')
    # Tensid is a substantive two-source disagreement, not a rank disqualification.
    for q in load(lock(TENS)):
        if q['lane']!=lane:continue
        m,t,ref=q['model'],q['rank_table'],q['exact_reference']; a=q['frozen_identity']
        ensure(m,ref,q['pool_sha256'],q['rank_ordinal'],q['rank_record'],t)
        require(sha(rank(m,t).encode())==q['rank_sha256'] and not any(q[k] for k in ('frequency_change','rank_change','membership_change')),
                'unapproved Tensid status changes')
        rawmeta,j=head_de(a['line'])
        pp=j['senses'][a['slot']]
        require(rawmeta['raw_sha256']==a['raw_sha256'] and (j['word'],j['pos'],pp['glosses'])==(q['word'],'noun',a['gloss'])
                and j.get('etymology_texts')==a['raw_etymology'] and any('lateinisch tensus' in b for b in j['etymology_texts']),
                'source alternative tensus no longer literal')
        for b in q['sources']:
            f=raw/b['file']; n=str(b['pdf_file_page'])
            require(digest(f)==b['source_sha256'],'Tensid thesis original bytes changed')
            tt=subprocess.check_output(['pdftotext','-layout','-f',n,'-l',n,str(f),'-']).decode()
            require(all(x in tt.casefold() for x in ('tensio','tensid','götte')),'actual source context for alternate route absent')
        if t=='stage643_model_rank':
            add(m,ref,'de-specialist:Tensid',q|dict(pos='noun'), 'tensus_or_tensio_conflict_keep_real_frequency_candidate')
    q=json.loads(lock(INS).read_bytes()); a=q['frozen_scope']; m='stage643:model:solu:de:latin-pivot:solvens-lexicalized-adjective'
    rawmeta,j=head_de(a['line'])
    require(rawmeta['raw_sha256']==a['raw_sha256'] and j['word']=='insolvent' and j['senses'][a['slot']]['glosses']==a['gloss']
            and q['do_not_apply_original_unconditional_packet'],'frozen exact insolvency scope drift')
    for b in q['pinned_sources']:
        require(digest(raw/b['local'])==b['sha256'],'original competing national etymology altered')
    ref='insolvent\tadj'
    for t in RANKS:
        _,ps=pool(m,t)
        require(sum(x[:2]==['external',ref] for x in ps['recorded_competitors'])==1,'insolvent candidate not preserved')
    add(m,ref,'de-historical:insolvent',q|dict(word='insolvent',language='de',pos='adj'),
        'grammatical_participle_vs_lexicalized_adjective_first_event_hold')
    en=[a for a in load(lock(EN)) if lane in a['base_attested_same_sense']]
    verify_cache(c/'en-physical-rows.jsonl.gz',CACHES['en'],en,'en',lambda d,r:en_source(d,r,lane))
    for q in en:
        m=q['target_model']; w=q['word'];pos=q['pos']; b=q['base_attested_same_sense'][lane]
        v=db.execute('''select m.sense_id,b.model_id,m.payload from binding b join membership m
              on b.membership_id=m.id where m.id=?''',(b['scope'],)).fetchone()
        require(v and (v[0],v[1],sha(v[2].encode()),json.loads(v[2])['gloss'])==
                (b['sense'],m,b['base_hash'],b['base_gloss']),'same-sense native first event detached')
        for ee in q['exact_competitor_links']:
            if ee['projection']!=lane:continue
            ref=w+'\t'+pos
            require(ee['model']==m and ee['reference']==ref,'exact native comparison displaced')
            ensure(m,ref,ee['pool_sha256'],ee['rank_ordinal'],ee['row'])
            add(m,ref,q['dictionary_sense'],q,'same_first_event_routed_through_confirmed_native_base')
    return out

def replay(home,lane,out):
    h=home/'national'; s=h/'v31-proof';p=h/'live-v30'/f'{lane}.sqlite'
    require(not out.exists() and digest(p)==BASE[lane],'output or base drift')
    def lock(spec):
        path=s/spec[0];require(digest(path)==spec[1],'proof packet baseline changed');return path
    q=json.loads(lock(('en-v30-paleoarchean-exact-wrong-model-rank-proof.json',PIN)).read_bytes())
    prove_source(home,s,q)
    with sqlite3.connect(p.resolve().as_uri()+'?mode=ro',uri=True) as db:
        mods=compare(db,lane,q); docs=proof_docs(home,db,lane,s,lock)
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        dst=Path(tmp)/'index.sqlite';shutil.copyfile(p,dst)
        with sqlite3.connect(dst) as db:
            db.execute('begin immediate')
            db.execute('create table '+RANK+'(rank_table text,model text,payload text not null,primary key (rank_table,model)) without rowid')
            db.execute('create table '+DOC+'(model text,reference text,reading text,payload text not null,primary key (model,reference,reading)) without rowid')
            db.executemany('insert into '+DOC+' values(?,?,?,?)',[(*k,canon(docs[k])) for k in sorted(docs)])
            for t,r,st,proof in mods:
                db.execute('update '+t+' set payload=? where model=?',(canon(r),M))
                db.execute('update stage643_current_recorded_pool set payload=? where rank_table=? and model=?',(canon(st),t,M))
                db.execute('insert into '+RANK+' values(?,?,?)',(t,M,canon(proof)))
            db.commit()
            require(db.execute('pragma quick_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
        os.replace(dst,out)
    result=dict(lane=lane,input_sha256=BASE[lane],output_sha256=digest(out),proof_rows=len(docs),rank_rows_repaired=len(mods),
                exact_model_new_strict_recorded_representative='et11:lexeme:1921',global_certifications=0,
                no_source_IPM_or_membership_change=True,development_partition_unchanged=True)
    out.with_suffix('.json').write_text(canon(result)+'\n');print(canon(result))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for x in ('root','out'):p.add_argument('--'+x,type=Path,required=True)
    p.add_argument('--lane',choices=tuple(BASE),required=True)
    a=p.parse_args();replay(a.root,a.lane,a.out)
