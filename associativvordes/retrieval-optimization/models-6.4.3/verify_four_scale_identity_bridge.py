"""Audit exact development/legacy identifier coverage, not four modern runs or scores."""
from argparse import ArgumentParser
import ast
from collections import Counter, defaultdict
from hashlib import file_digest,sha256
import gzip,json
from pathlib import Path
import sqlite3

LEVELS=(1,5,25,100)
LANG={'de','en','es','fr','it','ru'}
CAT='328e40fe01297e9b4341af3edf465f5848352aea990884edd384b6dfbee6ccef'
PRE={
1:(2361,'c5aebc6a5a42dab19b09ceda5defced79cf9f3c1d442c5010f2138dc3cdf139c'),
5:(11711,'dadfdc1f9de414c09cf8edc11efef54a4514e16af61193b1f74a4f018ef47299'),
25:(58496,'47a8b80ce16ca05b6caccfb57d0268c1e228dff9f931bc0adf96746bda09d6d2'),
100:(233933,'4bd9c7ebe2ca10ec5a018689b4c35675e20568f72c887c4d133e52d3659f5b18')}
ALLOW={'unit':{'id','language','source_role','canonical_element_id','normative_status'},
       'alignment':{'unit','element_id'}}
ARCHIVE_ID='et11:family:'

def check(ok,why):
    if not ok: raise ValueError(why)
def digest(b):return sha256(b).hexdigest()
def auth(action,t,c,db,trigger):
    if action==sqlite3.SQLITE_SELECT or action==sqlite3.SQLITE_READ and db=='main' and c in ALLOW.get(t,()):
        return sqlite3.SQLITE_OK
    return sqlite3.SQLITE_DENY
def census(path):
    with path.open('rb') as f:check(file_digest(f,'sha256').hexdigest()==CAT,'legacy catalog digest drift')
    with sqlite3.connect(path.resolve().as_uri()+'?mode=ro&immutable=1',uri=True) as db:
        db.set_authorizer(auth)
        units=db.execute('SELECT id,language,source_role,canonical_element_id,normative_status FROM unit').fetchall()
        links=db.execute('SELECT unit,element_id FROM alignment ORDER BY unit,element_id').fetchall()
    return units,links

def scopes(units):
    historical=[];typed=defaultdict(list); seen=set()
    for u,l,r,k,s in units:
        check(k is None and s=='not_assessed' and u not in seen,'unexpected canonical assessment or repeated identity')
        seen.add(u)
        if u.startswith('E:'):
            check(r=='historical_anchor','wrong native role')
            historical.append((digest(('interal-61-native-v1:'+u[2:]).encode()),u))
        elif u.startswith('W:'):
            _,ed,ls=u.split(':');ln=int(ls)
            check(ed in ('ru','de') and 0<ln and r in {'root_source','affix_source','preposition_source','postposition_source'},'typed role drift')
            typed[ed,r,l if l in LANG else 'other'].append((digest(f'interal-stage61-element-source-frame-v1\0{ed}\0{ln}'.encode()),ln,u))
        else: raise ValueError('unrecognized identity kind')
    historical.sort()
    for a in typed.values():a.sort()
    previous=set()
    def cut(n,p):return (n*p+99)//100
    for p in LEVELS:
        frame={u for _,u in historical[:cut(len(historical),p)]}
        frame.update(u for a in typed.values() for _,_,u in a[:cut(len(a),p)])
        check((len(frame),digest('\n'.join(sorted(frame)).encode()))==PRE[p] and previous<frame,'legacy nested prefix drift')
        yield p, frame
        previous=frame
    check(previous==seen,'incomplete finite unit replay')

def read_gz(path,expected):
    b=gzip.decompress(path.read_bytes());check(digest(b)==expected,'overlay byte lock drift: '+path.name)
    return [json.loads(r) for r in b.splitlines()]

def exact_bridge(links,frame,a,m):
    active=[(u,e) for u,e in links if u in frame]
    f=Counter(e for u,e in active)
    check(all(n==1 for n in f.values()),'alignment not one-to-one')
    retained=sorted(set(f)&(a.keys()|m.keys()))
    suffixes=sorted({e.rsplit(':',1)[-1] for _,e in active if ARCHIVE_ID+e.rsplit(':',1)[-1] in (a.keys()|m.keys())})
    return dict(unverified_same_suffix_candidates=suffixes, explicit_alignment_units=len({u for u,e in active}), explicit_alignments=[dict(legacy_unit=u,element=e) for u,e in active],
                unit_count=len(frame), unit_count_without_explicit_alignment=len(frame)-len({u for u,e in active}),
                strictly_exact_element_id_modern_overlap=retained, archive_model_buckets_incident_to_exact_element_ids=sum(a[k] for k in retained),
                bound_models_incident_to_exact_element_ids=sum(m[k] for k in retained))

def scope_cli(path):
    b=path.read_bytes()
    options=sorted(t.args[0].value for t in ast.walk(ast.parse(b)) if isinstance(t,ast.Call)
                   and isinstance(t.func,ast.Attribute) and t.func.attr=='add_argument'
                   and t.args and isinstance(t.args[0],ast.Constant) and isinstance(t.args[0].value,str))
    check('--base' in options and '--out' in options and not any('scale' in x or 'frame' in x or 'universe' in x for x in options),
          'overlay scale interface changed')
    return {'driver_name':path.name,'driver_sha256':digest(b),'declared_argparse_options':options}

def run(catalog,overlay,expected,driver):
    r=json.loads(expected.read_bytes())
    check(not r['production_changed'] and r['certified_representatives']==0,'scope changed')
    ar=read_gz(overlay/'archived-group-blockers.jsonl.gz',r['archived_group_blockers_uncompressed_sha256'])
    mo=read_gz(overlay/'working-model-registry.jsonl.gz',r['working_model_registry_uncompressed_sha256'])
    check(len(ar)==4362 and sum(bool(x.get('working_representative')) for x in mo)==r['working_representatives_after'],'receipt census changed')
    a=Counter(x['family'] for x in ar);m=Counter(x['family'] for x in mo)
    check(a and m and all(k.startswith(ARCHIVE_ID) for k in a.keys()|m.keys()),'family namespace changed')
    units,links=census(catalog)
    check(len(links)==3 and len({u for u,e in links})==3 and len({e for u,e in links})==3,'legacy alignment identity drift')
    scale={p:exact_bridge(links,frame,a,m) for p,frame in scopes(units)}
    return dict(schema='stage643-legacy-to-current-explicit-alignment-bridge/1',
                artifact_origin='Wave08 06:59 UTC pinned tree; latest replay interface shipped in that tree is named parallel_0629',
                source_catalog_sha256=CAT, source_scale_digests=PRE, scale=scale,
                modern_overlay_blob_digests={k:r[k] for k in ('archived_group_blockers_uncompressed_sha256','working_model_registry_uncompressed_sha256')},
                archive_model_buckets=len(ar), archive_unique_families=len(a), working_bound_models=len(mo), model_families=len(m),
                working_representatives=r['working_representatives_after'], canonical_element_id_populated_units=0,
                exact_element_id_joins_are_diagnostic_only=True, overlay_cli=scope_cli(driver), run_arguments_support_scale_selection=False,
                current_modern_overlay_four_independent_runs=False, normative_denominator=None,
                estimate_of_unaligned_linguistic_universe=None, independently_scored=False, production_changed=False)
if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    for a in ['catalog','overlay','expected','driver','out']:p.add_argument('--'+a,required=True,type=Path)
    a=p.parse_args()
    a.out.write_text(json.dumps(run(a.catalog,a.overlay,a.expected,a.driver),ensure_ascii=False,sort_keys=True,indent=2)+'\n')
