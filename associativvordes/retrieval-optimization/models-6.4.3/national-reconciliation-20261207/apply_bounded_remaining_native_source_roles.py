#!/usr/bin/env python3
"""Replay physically anchored hard-case mismatches and alternate-source witnesses."""
import argparse,base64,json,os,shutil,sqlite3,tempfile
from pathlib import Path
from apply_english_exact_historical_comparisons import source_gcide
from apply_indexed_national_morphology_clusters import CACHES,read_url,same_content
from integrate_national_competitor_evidence import load
from attach_v12_documentary_evidence import Parse,sha
from reconcile_national_formation import canon,digest,require

BASE={'less':'139eab2b1d923bacdc0124311f09d66cde6f4c2d46640198031eeb14a950bfab',
      'cond':'b904e05323daf73da11bd6202050b28b884cd4b1f7c72aeb8b88c805ac18e075'}
TABLE='stage643_v32_remaining_native_source_roles_and_limits'
FROZEN=('en-v31-sole-overlap-exact-roles-and-holds.jsonl','7962654a47ea2cf48356d34e57f33b5849b3033d5d5cde457ce296ae1f434053')
ALTS=('en-v30-alternate-source-no-frozen-head-witnesses.jsonl','e76b58fa5918d5880ea07f2879f23a883c56fb5556a94bbc568f4643f68362b5')
MAN=('english-primary/manifest.json','158d7ee4326745338686db3fc5e13cd429bdb0ad6225e0eb7d12169397293e47')
SAN={
 'sanicle-acad.html':('https://dictionnaire-academie.fr/article/A9S0375','058b919b1a6627f94c51ea7d08dcbecfc6ec20e97fb2fb1ecbbe7511beddc0bd',('sanicula','dérivé de sanus')),
 'sanicle-saob.html':('https://www.saob.se/artikel/?unik=S_00849-0151.OEPj','ed26280e0186698c5bc1bd922b36053b851dc081727213ee4252a5da94b2d810',('sanicula','sanus')),
 'sanicle-bsbi.html':('https://fermanagh.bsbi.org/sanicula-europaea-l','1b91360c3a2a76829099e4941bbb2e64f78e9fecc8afae011e775b1c180fc4bc',('sanus','sanare','incorrect and impossible')),
}
SANCIDE=dict(member='gcide-0.54/CIDE.S',offset=349292,printed_head='Sanicle',printed_pos='n.',
            source_sha256='22416f6f36175b160dc388b7547512514d464473cf7d7c898d738efb26c51d42',
            raw_sha256='6e0fab4cfffe6e0ba0f02f754a043cc2bf5d80dfd591f332d62dd5928068fd92',ety='[F., from L. sanare to heal.]')

def docs(home,db,lane,s,lock,gc):
    from apply_english_exact_historical_comparisons import CIDE
    cache=home/'national/sealed-source-cache/en-physical-rows.jsonl.gz'
    require(digest(cache)==CACHES['en'],'physical dictionary source changed')
    raw={x['line']:x for x in load(cache)}
    alt=list(load(lock(ALTS))); fdoc=list(load(lock(FROZEN)))
    source_gcide(gc,[SANCIDE]+[m for a in alt for m in a['GCIDE_loci']])
    manifest={a['url']:a for a in json.loads(lock(MAN).read_bytes())}
    def txt(path):
        b=path.read_bytes();p=Parse();p.feed(b.decode(errors='replace'));return sha(b),' '.join(' '.join(p.body).split())
    out={}
    def cp(m,t='stage643_model_rank'):
        p=db.execute('select payload from stage643_current_recorded_pool where model=? and rank_table=?',(m,t)).fetchone()[0]
        return p,json.loads(p)
    def add(m,q,key,kind):
        ref=q['word']+'\t'+q['pos']; k=m,ref,key
        require(k not in out,'duplicate exact evidence')
        out[k]=q|dict(language='en',classification=kind,membership_admitted=False,frequency_changed=False,rank_mutated=False,other_readings_remain_open=True)
    for a in alt:
        w,m,ref=a['word'],a['model'],a['word']+'\t'+a['pos']
        p,v=cp(m); sources=[]
        for u in a['public_source_urls']:
            q=manifest[u]
            if 'error' in q:continue
            hh,t=txt(s/'english-primary'/q['file']);require(hh==q['sha256'],'unverified alternate source received')
            if w=='self-management' and 'cambridge' in u:
                require('self-management' in t,'Cambridge exact head absent')
            sources.append(dict(url=u,source_sha256=hh))
        require(sources or a['GCIDE_loci'],'alternative head lacks primary dictionary evidence')
        for q in a['rank_records']:
            if q['projection']!=lane:continue
            require(sha(p.encode())==q['pool_sha256'] and v['recorded_competitors'][q['ordinal']]==q['exact_typed_rank_row'] and
                    q['exact_typed_rank_row'][:2]==['external',ref],'exact alternate head rank record drift')
            b=db.execute('''select m.payload,b.model_id from membership m join binding b on m.id=b.membership_id
                            where m.id=?''',(q['archival_anchor'],)).fetchone()
            require(b and b[1]==m and sha(b[0].encode())==q['archival_anchor_sha256'],'exact alt head prior model base changed')
        add(m,a|dict(verified_alternate_source_locators=sources),'new_source_located_no_membership_admission',
            'separate_public_dictionary_exact_comparison_not_frequency_transfer')
    for a in fdoc:
        m=a['model'];w=a['word'];ln=a['source_line']; z=raw[ln]
        b=base64.b64decode(z['raw_base64'],validate=True);j=json.loads(b)
        require(z['source_sha256']==a['source_sha256'] and z['raw_sha256']==a['raw_sha256']==sha(b) and
                (j['word'],j['lang_code'],j['pos'])==(w,'en',a['pos']) and all(a[k] for k in ('forbid_frequency_mutation','forbid_membership_mutation','forbid_rank_mutation')),
                'unapproved lexical hypothesis or source mismatch')
        any_ok=False
        for r in a['rank_rows']:
            if r.get('projection',r.get('lane'))!=lane:continue
            validate_held_rank(db,m,w,a['pos'],r)
            any_ok=True
        if not any_ok:continue
        add(m,a,'frozen_named_route_hold',a['status'])
    # An explicit historic publication conflict does not permit deleting the
    # last eligible comparison. Retain the positive Latin sanare route and
    # preserve the independently evidenced Medieval Latin sanicula from sanus.
    m='stage643:model:san:en:latin-pivot:sanare';z=raw[105162]
    b=base64.b64decode(z['raw_base64'],validate=True);j=json.loads(b)
    require(sha(b)==z['raw_sha256']=='27e37e84871e60de1fc416eaa6fbdcb87a94f3565c3a8e6ca14623e17d03fa3b' and
            j['word']=='sanicle' and j['pos']=='noun' and 'Latin sanare' in j['etymology_text'] and len(j['senses'])==1,
            'exact plant-name source no longer archived')
    refs=[]
    for f,(u,pin,terms) in SAN.items():
        hd,t=txt(s/'english-primary'/f)
        require(hd==pin and all(x in t for x in terms),'verifiable plant etymology original changed')
        refs.append(dict(url=u,source_sha256=hd,confirmed_terms=terms))
    p,v=cp(m); (ord,r),=[(i,x) for i,x in enumerate(v['recorded_competitors']) if x[:2]==['external','sanicle\tnoun']]
    require(r[-1]>=v['representative_F_lower'],'sanicle candidate comparison unexpectedly dominated')
    add(m,dict(word='sanicle',pos='noun',frozen_source_line=105162,frozen_source_sha256=z['raw_sha256'],
              frozen_exact_reading=j['senses'][0]['glosses'],source_GCIDE=SANCIDE,original_named_latin_route_alternative=refs,
              conservative_rank_left_in_place=r,pool_sha256=sha(p.encode()),rank_ordinal=ord),
        'documented_Latin_sanare_vs_sanus','explicit_historical_first_event_conflict_unresolved')
    return out

def validate_held_rank(db,m,w,pos,r):
    t=r['rank_table']; ref=w+'\t'+pos
    require(t in ('stage643_model_rank','stage643_working_rank'),'unknown case rank table')
    a=db.execute('select payload from stage643_current_recorded_pool where model=? and rank_table=?',(m,t)).fetchone()[0]
    b=db.execute('select payload from '+t+' where model=?',(m,)).fetchone()[0]
    require(sha(a.encode())==r['pool_sha256'] and sha(b.encode())==r['rank_sha256']
            and r['row'][:2]==['external',ref] and json.loads(a)['recorded_competitors'][r['ordinal']]==r['row'],
            'exact held rank scope drift')
    base=db.execute('''select m.payload,b.model_id from membership m join binding b on m.id=b.membership_id
                        where m.id=?''',(r['base_scope'],)).fetchone()
    require(base and base[1]==m and sha(base[0].encode())==r['base_scope_sha256'],'older exact held source base shifted')

DE=('de-v31-manu-and-optical-scoped-proofs.jsonl','b3f2561ba3b183fb25b2a1ccb6f1df74e199081e2d340dac7e3723819d5b1ad0')
DEMAN=('v31-native-pinned-manifest.txt','e54c03e7fcdfa5a2332100535fa79239e6795e329ebc670d7420a0add6d70236')
def de_docs(home,db,lane,s,lock):
    p=s/'de-raw'
    src=home/'national/sealed-source-cache/de-physical-rows.jsonl.gz'
    require(digest(src)==CACHES['de'],'native German cache altered')
    lex={a['line']:a for a in load(src)}
    keys={'manövrieren':(68980,0,'77407c0c'),
          'monokular':(807989,0,'3866ace5')}
    js={}
    for w,(l,k,prefix) in keys.items():
        a=lex[l];b=base64.b64decode(a['raw_base64'],validate=True);z=json.loads(b)
        require(sha(b)==a['raw_sha256'] and a['raw_sha256'].startswith(prefix) and z['word']==w and z['lang_code']=='de',
                'exact German native source anchor mismatch')
        js[w]=dict(line=l,raw_sha256=a['raw_sha256'],slot=k,gloss=z['senses'][k]['glosses'])
    man={a.split()[0]:a.split()[3] for a in lock(DEMAN).read_text().splitlines() if len(a.split())>=5}
    alt='https://dserver.bundestag.de/btd/19/192/1919240.pdf#page=62'
    man[alt]='ae54a40fc2069cdaae2dd99ecda016d08839643b5bd2020b2c529073566bd5bd'
    out={}
    for q in load(lock(DE)):
        if q['lane']!=lane:continue
        w,m,ref=q['word'],q['model'],q['exact_typed_reference']
        j=db.execute('select payload from stage643_model_rank where model=?',(m,)).fetchone()[0]
        u=db.execute("select payload from stage643_current_recorded_pool where model=? and rank_table='stage643_model_rank'",(m,)).fetchone()[0]
        require(ref==w+'\t'+q['pos'] and q['mutation_policy']=='none' and sha(j.encode())==q['confirmed_current_rank_record_sha256']
                and sha(u.encode())==q['pool_sha256'],'scoped German comparator context changed')
        cc=json.loads(u)['recorded_competitors']
        for k in q['pool_locks']:
            require(cc[k['source_rank_ordinal']]==k['source_rank_record'] and cc[k['source_rank_ordinal']][:2]==['external',ref],
                    'German exact current comparison scope drift')
        uris=[alt if 'bundesgerichtshof' in u else u for u in q['sources']]; actual={}
        for u in uris:
            h,txt=read_url(p,u);require(h==man[u],'German source digest changed')
            actual[u]=(h,txt)
        def has(term):return any(same_content(z[1],term) for z in actual.values())
        required={'manövrieren':['manœuvrer','manu operare'],'monokular':['oculus','ocularis'],'Insolvenzgefahr':['Insolvenzgefahr']}[w]
        require(all(has(term) for term in required),'previously observed scoped technical article no longer verifies')
        out[m,ref,'de-scoped-native:'+w]=q|dict(verified_frozen_reading=js.get(w),
            verified_original_sources=[dict(url=u,source_sha256=h,verified_terms=[v for v in required if same_content(t,v)]) for u,(h,t) in actual.items()],
            membership_admitted=False,frequency_changed=False,rank_mutated=False,other_readings_remain_open=True,
            classification=('scoped_independent_modern_donor_proof' if w=='manövrieren' else 'documentary_model_uncertainty_hold_no_rank_change'))
    return out

def replay(home,lane,out,gc):
    h=home/'national';s=h/'v32-proof';p=h/'live-v31'/f'{lane}.sqlite'
    require(not out.exists() and digest(p)==BASE[lane],'output or baseline drift')
    def lock(pin):
        f=s/pin[0];require(digest(f)==pin[1],'proof packet SHA drift');return f
    with sqlite3.connect(p.resolve().as_uri()+'?mode=ro',uri=True) as db:
        data=docs(home,db,lane,s,lock,gc); data.update(de_docs(home,db,lane,s,lock))
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        dst=Path(tmp)/'index.sqlite';shutil.copyfile(p,dst)
        with sqlite3.connect(dst) as db:
            db.execute('begin immediate')
            db.execute('create table '+TABLE+'(model text,reference text,reading text,payload text not null,primary key (model,reference,reading)) without rowid')
            db.executemany('insert into '+TABLE+' values(?,?,?,?)',[(*k,canon(data[k])) for k in sorted(data)])
            db.commit()
            require(db.execute('pragma quick_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
        os.replace(dst,out)
    result=dict(lane=lane,input_sha256=BASE[lane],output_sha256=digest(out),proof_rows=len(data),source_IPM_or_membership_changes=0,
                validation_partition_changed=False,rank_changes=0,global_certifications=0)
    out.with_suffix('.json').write_text(canon(result)+'\n');print(canon(result))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for x in ('root','out','gcide'):p.add_argument('--'+x,type=Path,required=True)
    p.add_argument('--lane',choices=tuple(BASE),required=True)
    a=p.parse_args();replay(a.root,a.lane,a.out,a.gcide)
