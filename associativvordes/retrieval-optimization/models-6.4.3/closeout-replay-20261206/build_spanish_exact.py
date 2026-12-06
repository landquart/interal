"""Generate exact reviewed Spanish model proofs, no writes to the index."""
import argparse, base64, hashlib, gzip, json, sqlite3
from pathlib import Path
from reopen_classical_model_chains import read_classical

LS_SHA='933ba8fde0ef06823f69a130c95ba6f345ece3cb1603514b17972d1edd421d32'
OWNER_SHA='dd9165474dab9b739e35a5e2c6b218dfe456c26ad7457bd24e9b884a03b858a1'

def digest_file(p):
    with open(p,'rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def digest(s): return hashlib.sha256(s.encode()).hexdigest()
def canon(r): return json.dumps(r,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False)
def ro(p): return sqlite3.connect(Path(p).resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
def require(cond, reason):
    if not cond: raise ValueError(reason)
def euro(n):return f'et11:membership:{n}'
def native(s):return 's642:membership:'+s

RECIPIENTS=[
    (1313,1312,9983,'rectificación','Acción o efecto de rectificar','rectificatio','rectus-facio','https://dle.rae.es/rectificaci%C3%B3n','Rectificatio expressly analyzed as rectus + facio in L&S; RAE etymon and sole adopted sense agree. The companion reg evidence concerns this same historical noun, not the current fac component.'),
    (1325,1324,7667,'modificación','La acción y el efecto de modificar.','modificatio','modificor','https://dle.rae.es/modificaci%C3%B3n','RAE 1a, not biological 1b; L&S gives direct edge to modificor, and already reviewed exact recipient donor identifies the compound with modus.'),
    (1327,1326,None,'significación','Importance, signification.','significatio','id.','https://dle.rae.es/significaci%C3%B3n','RAE 3 corroborates the exact importance reading. In L&S n44218 id. refers to the same parent as immediately preceding n44217, significantia < significo; RAE donor agrees.'),
    (10672,10671,None,'significación','Importance, signification.','significatio','id.','https://dle.rae.es/significaci%C3%B3n','RAE 3 corroborates the exact importance reading. In L&S n44218 id. refers to the same parent as immediately preceding n44217, significantia < significo; RAE donor agrees. The first element for sign is the compound factitive, not the signi- component of fac.'),
]
CHILDREN=[
    ('3c35fd693a83b8e39cd138d3d43212dbe52dad0ad6edbd7773d39c344cfac29b','1aa43551ddab3bea30bf7fea741f2a84bf5d40a5a10846f99c31c91376630579','dignificante','-nte'),
    ('42f0e2851ace599d4a6dbe56ee303061562b7f17c856ffbf2591c0dbae604b72','c44275439ca505aa6a492dd1c53062f48f9f9c02ca3540f8f7d6be218f163c51','dignificación','-ción'),
    ('b91ffd57cf962b32c0be19f7ad9b1bcfb0efe84e2e366be55c37ff6ca0b0940c','00751073378817d6e88e2b4414049f1cee356a20c07841622f20ea7c60b61d0f','dignificable','-ble'),
]
DIGNMODEL='stage643:model:fac:es:latin-pivot:dignifico'
DIGNCOMP='digni-:lexical_compound'

def run(index,owner,frequency,latin,out):
    require(digest_file(owner)==OWNER_SHA,'owner lock')
    require(digest_file(latin)==LS_SHA,'L&S lock')
    c,b,f=map(ro,(index,owner,frequency))
    heads=read_classical(latin)
    h2=heads['significantia']
    print('significantia',h2)
    require(any(x['entry']=='n44217' and x['stated_parent_keys']==('significo',) for x in h2),'significatio id. antecedent not proven')
    pending={j:json.loads(p) for j,p in f.execute("select scope,payload from pending")}
    def doc(id):
        z=c.execute("select m.lexeme_id,m.sense_id,m.family,m.language,l.word,b.model_id,m.payload from membership m join lexical_identity l on l.id=m.lexeme_id join binding b on b.membership_id=m.id where m.id=?",(id,)).fetchone()
        require(z,'missing proof witness '+id)
        return dict(zip(('lexeme','sense','family','language','word','model','record'),(*z[:6],json.loads(z[-1]))))
    def identity(id):
        if id.startswith('et11:'):
            r=b.execute('select lexeme_id,sense_id,family,language,word,status,payload from archival_diagnostic where id=?',(id,)).fetchone()
            require(r and r[5]=='derivative_working_only','archival scope not eligible '+id)
            d=json.loads(r[-1]); require(d['source_status']=='confirmed' and d['id']==id,'archival status '+id)
            return (*r[:5],d)
        s=c.execute('select payload from intake_identity where id=?',(id,)).fetchone()
        require(s,'intake scope not found')
        x=json.loads(s[0]); require(x['production'] is False and x['id']==id and x['source_loci'],'intake identity')
        return (*(x[k] for k in ('lexeme_id','sense_id','family','language','word')),x)
    def row(id,mid,comp,proof):
        lex,sense,fam,lang,word,source=identity(id)
        p=pending[id]
        require(not p.get('protected') and (fam,lang,word,lex)==tuple(p[k] for k in ('family','language','word','lexeme')), 'scope drift '+id)
        for sql in ('select 1 from residual where id=?','select 1 from binding where membership_id=?','select 1 from owner_model_resolution where scope=?'):
            require(not c.execute(sql,(id,)).fetchone(), 'closed/protected '+id)
        require(not b.execute("select 1 from owner_decision d join owner_entry e on e.id=d.entry_id where d.family_id=? and e.language=? and e.word=? and d.status='excluded'",(fam,lang,word)).fetchone(),'owner exclusion '+id)
        x=c.execute('select language,word,F_lower,F_upper from ipm_lexeme where id=?',(lex,)).fetchone()
        require(x[:2]==(lang,word),'frequency identity')
        y=c.execute('select family,language from model where id=?',(mid,)).fetchone()
        require(y in (None,(fam,lang)),'model scope')
        return dict(p,scope=id,lexeme=lex,sense=sense,documented_model=mid,documented_first_component=comp,
                   authority='reviewed_exact_recipient_reuse_v1',first_component_proven=True,development_only=True,
                   frequency_transferred=False,membership_changed=False,frequency_F=list(x[2:]),
                   exact_identity_payload_sha256=digest(canon(source)),proof=proof)
    outrows=[]
    for n,parent,peer,word,gloss,head,etymon,url,reason in RECIPIENTS:
        id=euro(n); z=doc(euro(parent))
        require(identity(id)[-1]['gloss']==gloss and identity(id)[4]==word and z['family']==pending[id]['family'],'recipient scope')
        h=heads[head]
        require(len(h)==1 and h[0]['documentary_etymon_text']==etymon,'Latin entry')
        witnesses=[dict(scope=euro(parent),payload_sha256=digest(canon(z['record'])),role='same_family_model')]
        if peer:
            p=doc(euro(peer));require(p['word']==word and p['language']=='es','other-family bridge wrong recipient')
            witnesses.append(dict(scope=euro(peer),payload_sha256=digest(canon(p['record'])),role='independently_reviewed_recipient_provenance'))
        outrows.append(row(id,z['model'],z['record']['documented_first_component'],dict(reason=reason,witnesses=witnesses,
                   publisher=url,archive_gloss=gloss,latin_source_sha256=LS_SHA,latin_entries=h+(h2 if head=='significatio' else []))))
    z=doc(euro(3787))
    q=identity(euro(1317))
    require(z['word']==q[4]=='dignificar' and z['record']['archived_source_row']['raw']['sense']==q[-1]['gloss'],'dignificar exact gloss')
    readings=z['record']['source_readings']
    require(len(readings)==1 and readings[0]['article']['text']==['Del latín dignificāre.'],'dignificar donor')
    require(readings[0]['article']['slots'][0]['glosses']==[q[-1]['gloss']],'dignificar cited exact slot')
    require('dignus (“worthy”) + ficare' in z['record']['archived_source_row']['raw']['formal_chain'],'dignificare constituent')
    outrows.append(row(euro(1317),DIGNMODEL,DIGNCOMP,dict(reason='RAE and exact cited Spanish witness agree on dignificare. Its documented dignus + ficare compound establishes digni- as first element relative to fac, not -ficare (the separately bound dign family).',
           publisher='https://dle.rae.es/dignificar',source_reading=readings[0],source_witness=euro(3787),source_witness_payload_sha256=digest(canon(z['record'])))))
    for scope,peer,word,suffix in CHILDREN:
        id=native(scope); mate=native(peer); p=doc(mate)
        x=identity(id)[-1]; y=identity(mate)[-1]
        require(x['word']==y['word']==word and p['lexeme']==x['lexeme_id']==y['lexeme_id'] and p['sense']==x['sense_id']==y['sense_id'] and x['source_loci']==y['source_loci'],'cross-family exact reading drift')
        require(p['record']['parent_membership_id']==euro(3787) and p['record']['later_suffix']==suffix,'direct parent disagreement')
        require(p['record']['proof_edges'],'source edges missing')
        outrows.append(row(id,DIGNMODEL,DIGNCOMP,dict(reason='Identical admitted lexeme, sense, POS and pinned source location as reviewed dign counterpart; later documented suffix remains subsequent to target fac parent dignificar.',
               other_family_witness=mate,other_family_witness_payload_sha256=digest(canon(p['record'])),source_loci=x['source_loci'],
               proof_edges=p['record']['proof_edges'],later_suffix=suffix,parent_scope=euro(1317))))
    raw=''.join(canon(x)+'\n' for x in sorted(outrows,key=lambda r:r['scope'])).encode()
    out.mkdir(parents=True,exist_ok=False)
    (out/'spanish-exact-recipient-model-delta.jsonl.gz').write_bytes(gzip.compress(raw,mtime=0))
    receipt=dict(candidate_scopes=len(outrows),new_models=[DIGNMODEL],frequency_transfers=0,protected_changes=0,membership_changes=0,
                 baseline_sha256=digest_file(index),owner_sha256=OWNER_SHA,frequency_sha256=digest_file(frequency),latin_sha256=LS_SHA,
                 packet_sha256=digest_file(out/'spanish-exact-recipient-model-delta.jsonl.gz'),not_global_certification=True)
    (out/'receipt.json').write_text(canon(receipt)+'\n')
    print(canon(receipt))

if __name__=='__main__':
    a=argparse.ArgumentParser()
    for x in ('index','owner','frequency','latin','out'):a.add_argument('--'+x,type=Path,required=True)
    run(**vars(a.parse_args()))
