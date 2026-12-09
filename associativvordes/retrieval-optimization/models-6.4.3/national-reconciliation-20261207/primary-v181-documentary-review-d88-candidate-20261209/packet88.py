#!/usr/bin/env python3
"""Replay the D88 documentary-only package without mutating its exact inputs."""
import gzip, hashlib, json, sqlite3, sys
from pathlib import Path

def sha(path):
    with open(path,'rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()
def key(row):
    return row['family'],row['census_key'],tuple(row.get('slot',row)['source'])
def encode(row):
    return (json.dumps(row,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n').encode()
p=Path(sys.argv[1])
db=Path(sys.argv[2]).resolve()
out=Path(sys.argv[3])
locks={
 'remaining.jsonl.gz':'b6ed6ea3ababfe366abef6a1e14aab7e399151af0972e683d98bd8e00ce380ae',
 'frontier.gz':'c5c4e17a2a027af5b109b8fa29c7307510ad544ebe3dae8e81de4efac5d71d8e',
 'authority.json':'5672f9ec2f27969ba6a2b22a9184f12d6ff91c51edff7d101587e06f1b89bb50',
 'd87.json':'40e63b16378b6635f45b80e49f57f49fcf70dbf472fd518383b0fc57076ca396',
}
for name,digest in locks.items():
    if sha(p/name)!=digest: raise ValueError(f'input mismatch: {name}')
db_sha=sha(db)
if db_sha!='a04bd1575730bebcbf0519b10e94eb10636cf00a833d22f9726ed16ca3b0a8ad':
    raise ValueError('registry digest mismatch')
def unique(rows):
    result={key(r):r for r in rows}
    if len(result)!=len(rows): raise ValueError('duplicate full scope')
    return result
with gzip.open(p/'remaining.jsonl.gz','rt') as f: original=unique([json.loads(l) for l in f])
with gzip.open(p/'frontier.gz','rt') as f: frontier=unique(json.load(f))
if len(original)!=551 or len(frontier)!=52 or not frontier.keys()<=original.keys():
    raise ValueError('unreconciled frontier')
authority=json.loads((p/'authority.json').read_text())
batch=next(r for r in authority if r['dependency_batch']=='register_en_st_stabulum')
st_keys={(f,c,tuple(s)) for f,c,s in batch['exact_keys']}
d87=next(r for r in json.loads((p/'d87.json').read_text()) if r['dependency']=='en_st_stabulum')
if st_keys!=unique(d87['scopes']).keys(): raise ValueError('unstable batch identity')
notes={
 (44482,0):'Archived exact reversible verb attributed to Wheeler 1992; independent token not retrieved. Do not equate to adjective unstable.',
 (307646,0):'Equine exact separate stablemate sense in Oxford points to the shelter stable.',
 (307646,1):'Organization sense in Oxford is distinct in archival identity and figuratively continues the nominal compound.',
 (297276,0):'TfL operational terminology outstabling continues the railway sense of stable, not the fixed-state adjective.',
 (625252,0):'Historic England exact stableyard, with independent National Trust use in the equine built environment.',
 (574818,0):'The Chipperfield circus programme explicitly uses solid stablemaster for the person responsible for its horses.',
 (578411,0):'Australian primary racing qualification directly attests the solid compound and the staff role.',
 (129947,0):'The nineteenth-century equestrian manual independently attests solid stableman with the exact equine staff sense.',
}
def scope(k,note,attestation):
    a=original[k];b=frontier[k]
    if (a['reference'],a['language'])!=(b['reference'],b['language']):
        raise ValueError('scope label mismatch')
    return dict(family=k[0],census_key=k[1],source=k[2],language=a['language'],
                reference=a['reference'],archived_glosses=a['slot']['glosses'],
                exact_scope_finding=note,independent_usage_status=attestation)
with sqlite3.connect(db.as_uri()+'?mode=ro&immutable=1',uri=True) as c:
    existing={i:hashlib.sha256(raw.encode()).hexdigest() for i,raw in c.execute(
        'SELECT id,payload FROM model WHERE family=? AND language=? ORDER BY id',
        ('et11:family:st','en'))}
if not any(i.endswith(':stabilis') for i in existing) or any('stabulum' in i or 'bulum' in i for i in existing):
    raise ValueError('registry dependency changed; re-audit required')
st=[]
for k in sorted(st_keys,key=lambda x:(x[2][1],x[2][2])):
    o=k[2][1:3]
    st.append(scope(k,notes[o],'archived_only' if o==(44482,0) else 'independent_exact_usage_or_inflection'))
common=dict(canonical_changes=False,counted_resolution=False,model_reference=None,frequency_transferred=False)
delivered=[dict(common,dependency='en_st_stabulum',status='unregistered_documentary_candidate',
    first_significant_formative='-bulum',family_process='Latin deverbal place noun: stāre → stabulum; Old French stable → English stable noun and its continuing formations',
    existing_registry_hashes=existing,scopes=st,
    reject_transfer=['English fixed-state adjective via Latin stabilis','Latin statio branch'],
    sources=list(dict.fromkeys(d87['source_urls']+[
      'https://dcc.dickinson.edu/es/grammar/latin/derivation-nouns',
      'https://perso.atilf.fr/ebuchi/wp-content/uploads/sites/7/2015/10/Buchi-Chauveau-2015.pdf#page=14',
      'https://la.wikisource.org/wiki/Institutiones_grammaticae/Liber_IV',
      'https://archicedac.archiui.com/cataloga/media/archicedac/images/1/4/62092_ca_object_representations_media_1408_original.pdf#page=4',
    ])),next_gate='Confirm an exact registry entry under the project workflow; separately verify the original equine unstable token. Keep all eight open.')]
def singleton(line,slug,note,sources,next_gate):
    k,= [k for k in frontier if k[2][1:3]==(line,0)]
    delivered.append(dict(common,dependency=slug,status='held_exact_archival_sense',scopes=[scope(k,note,'not_unambiguously_established')],sources=sources,next_gate=next_gate))
singleton(161824,'en_pan_companionate',
    "Lindsey explicitly distinguishes nonprocreative relations in existing marriages from the proposed legal program. Wells documents an intentionally childless legal design. Dix independently characterizes the proposed tie as childless and without duties but also invokes a temporary license; her statement supports a critical usage, not the no-legal-obligations clause without qualification. Landau distinguishes no support obligation from the status as a legal form, and confirms that no alimony or support cannot alone mean no obligations.",
    ['https://www.renodivorcehistory.org/wp-content/uploads/imported-library/reno-divorce-racket-1931.pdf#page=64',
     'https://www.gutenberg.org/files/77242/77242-h/77242-h.htm#:~:text=He%20has%20proposed%20a%20type',
     'https://oregonnews.uoregon.edu/lccn/sn96088460/1927-11-04/ed-1/seq-5/',
     'https://germanhistorydocs.org/en/weimar-germany-1918-1933/lola-landau-the-companionate-marriage-1929.pdf#page=2'],
    'Need unqualified exact evidence for absence of mutual legal obligations in this sense, or an authorized exact successor gloss. Do not alter archived gloss.')
singleton(133145,'en_merc_aftermarket_verb',
    'The archive trail introduced the unquoted verb in January 2020 with a narrower equipment/software sales gloss, then broadened it in May. The independently attested commercial object phrases use sell plus attributive aftermarket, not the archived transitive verb.',
    ['https://en.wiktionary.org/w/index.php?oldid=58496326&title=aftermarket',
     'https://en.wiktionary.org/w/index.php?diff=prev&oldid=59404943&title=aftermarket',
     'https://patents.google.com/patent/US20080183633A1/en'],
    'Require independent verbal usage meaning sell goods or services in the aftermarket, not an attributive noun or an installation verb.')
if sha(db)!=db_sha: raise ValueError('immutable registry changed')
out.mkdir()
data=encode(delivered)
(out/'scope-evidence.json').write_bytes(data)
(out/'receipt.json').write_bytes(encode(dict(schema='interal-v181-d88/1',input_locks=locks,
    registry_sha256=db_sha,evidence_sha256=hashlib.sha256(data).hexdigest(),
    exact_scopes=sum(len(x['scopes']) for x in delivered),new_documented=0,
    documented=len(original)-len(frontier),open=len(frontier),canonical_changes=False)))
