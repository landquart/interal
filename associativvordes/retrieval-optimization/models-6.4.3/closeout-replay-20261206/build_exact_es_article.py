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

def run(index,owner,frequency,latin,es,prior,out):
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
    es_hash='206001cbdfc783cf4076789366e2c0cb27860da739ddfcc0189c4c878b189da1'
    expected_prior='f8ee1a3ca2c25654d132dc430ffb783d49882d1b8421a18e135e0eb611f45489'
    require(digest_file(es)==es_hash,'Spanish publisher edition')
    require(digest_file(prior)==expected_prior,'exact prior parent packet')
    previous={v['scope']:v for v in map(json.loads,gzip.open(prior,'rt'))}
    target={
      91314:('corrección','Del latín correctĭo.',('reg',),euro(9986),'Latin correctio explicitly derives from corrigo in Lewis–Short. RAE and exact source action noun agree; the documented same branch in correcto retains the first con-/cor- intensive prefix.'),
      95844:('sostenimiento','De sostener y el sufijo -miento',('ten',),euro(11804),'Documented sostener + -miento on the exact shared article; spelling-identical readings are assigned only by exact admitted sense slots. The earlier conformed Latin sustinere documents sub-.'),
      109720:('sostenedor','De sostener y el sufijo -dor.',('ten',),euro(11804),'Exact adjective named from sostener plus -dor; the first sub- belongs to the documented parent.'),
      109721:('sostenedor','De sostener y el sufijo -dor.',('ten',),euro(11804),'Article-level native formation applies to exact approved slots; substantivized readings retain the documented earlier sub- component.'),
      115594:('correctivo','De correcto y el sufijo -ivo (de corregir)',('reg',),euro(9986),'Both correctus (correcto) and corrigo (corregir) are explicitly identified; either immediate analysis retains the same proven Latin intensive con- first component.'),
      115595:('correctivo','De correcto y el sufijo -ivo (de corregir)',('reg',),euro(9986),'Exact noun slots in the same etymological article; substantive senses do not add a first root formative. Both candidate parents continue corrigo.'),
      482649:('modificador','De modificar y el sufijo -dor. Del latín modificātor, modificātōris, derviado de modificāre.',('fac','mod'),None,'Exact article names modern modificar + -dor and Latin modificator derived from modificare; RAE records the Latin loan. Both candidates preserve the earlier modus + facere compound and its existing first formative for this scope’s family.'),
      482650:('modificador','De modificar y el sufijo -dor. Del latín modificātor, modificātōris, derviado de modificāre.',('fac','mod'),None,'Exact nominal article names the same later formation. Only frozen 6.4.2 slot identities are accepted; terminology senses continue the same exact lexical head.'),
      886636:('incorrecto','Del prefijo in- y correcto',('reg',),euro(9986),'Exact adjective adding in- to the already derived correcto; the first chronological formative relative to reg remains intensive con-. Compare current French incorrect under the identical root-first sequence.'),
    }
    ARCHIVE={91314:(9987,0),886636:(9995,0)}
    articles={}
    with gzip.open(es,'rb') as p:
        for n,line in enumerate(p,1):
            if n in target:
                articles[n]=(json.loads(line),hashlib.sha256(line).hexdigest(),hashlib.sha256(line.rstrip(b'\r\n')).hexdigest())
            if n>=max(target):break
    byword={}
    for n,(w,_,_,_,_) in target.items(): byword.setdefault(w,[]).append(n)
    outrows=[]
    bound={x[0] for x in c.execute('select membership_id from binding')}
    for id,p in sorted(pending.items()):
        if p['language']!='es' or p['word'] not in byword or p.get('protected'):continue
        if id in bound:continue
        if id.startswith('et11:') and id not in {euro(num) for num,_ in ARCHIVE.values()}:continue
        if id.startswith('et11:'): le=identity(id)
        else:
            x=c.execute('select payload from intake_identity where id=?',(id,)).fetchone()
            if not x:continue
            le=identity(id)
        for n in byword[p['word']]:
            w,etym,families,parent,reason=target[n]; obj,full,trim=articles[n]
            if le[2].split(':')[-1] not in families:continue
            require(obj['word']==w and obj['lang_code']=='es' and obj['etymology_texts']==[etym],'pinned raw article mismatch')
            if n in ARCHIVE:
                num,slot=ARCHIVE[n]
                if euro(num)!=id:continue
                g=le[-1]['gloss']; allowed={'corrección':{'Acción o efecto de corregir o de enmendar.'},'incorrecto':{'Que no es correcto.','Incorrect.'}}
                require(g in allowed[w],id+' archive gloss: '+g)
                loc={'frozen_archive_gloss':g,'pinned_gloss':obj['senses'][slot]['glosses']}
            else:
                x=le[-1]; exact=[]
                for l in x['source_loci']:
                    ed,edition,ln,sh,slot=l
                    if ed=='es' and (edition,ln,sh)==(es_hash,n,full) or ed=='es' and sh==trim:
                        if obj['pos']==x['pos']:exact.append((slot,l))
                if not exact:continue
                require(len(exact)==1,id+' ambiguous pinned source')
                slot,l=exact[0]
                loc={'authoritative_source_locus':l,'pinned_gloss':obj['senses'][slot]['glosses']}
            require(not obj['senses'][slot].get('form_of') and not obj['senses'][slot].get('alt_of'),'grammatical reading')
            wit=parent or (euro(1324) if le[2]=='et11:family:fac' else euro(7665))
            if wit in previous:
                z=previous[wit]; mid=z['documented_model']; comp=z['documented_first_component']; wproof={'parent_packet_sha256':expected_prior,'parent_row_sha256':digest(canon(z))}
            else:
                z=doc(wit);mid=z['model'];comp=z['record']['documented_first_component'];wproof={'parent_record_sha256':digest(canon(z['record']))}
            outrows.append(row(id,mid,comp,dict(wproof,reason=reason,parent_scope=wit,publisher='https://dle.rae.es/'+w,source_edition_sha256=es_hash,
                               original_line=n,raw_sha256=full,trimmed_raw_sha256=trim,sense_slot=slot,pos=obj['pos'],stated_etymology=etym,
                               exact_scope_match=loc,latin_witness=heads['correctio'][0] if n==91314 else None)))
    require(len({x['scope'] for x in outrows})==len(outrows),'multiple analyses')
    raw=''.join(canon(x)+'\n' for x in sorted(outrows,key=lambda r:r['scope'])).encode()
    out.mkdir(parents=True,exist_ok=False)
    (out/'exact-es-native-article-model-delta.jsonl.gz').write_bytes(gzip.compress(raw,mtime=0))
    receipt=dict(candidate_scopes=len(outrows),new_models=[],frequency_transfers=0,protected_changes=0,membership_changes=0,
                 baseline_sha256=digest_file(index),owner_sha256=OWNER_SHA,frequency_sha256=digest_file(frequency),latin_sha256=LS_SHA,
                 packet_sha256=digest_file(out/'exact-es-native-article-model-delta.jsonl.gz'),not_global_certification=True)
    (out/'receipt.json').write_text(canon(receipt)+'\n')
    print(canon(receipt))

if __name__=='__main__':
    a=argparse.ArgumentParser()
    for x in ('index','owner','frequency','latin','es','prior','out'):a.add_argument('--'+x,type=Path,required=True)
    run(**vars(a.parse_args()))
