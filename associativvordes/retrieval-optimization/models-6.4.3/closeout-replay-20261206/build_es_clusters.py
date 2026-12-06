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

def run(index,owner,frequency,latin,capture,queue,out):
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
    require(digest_file(capture)=='78ba224355ff9ba79516be32fddb9d5a019c2f11bab80b3aa53b5cddfc2a8f6f','recovered source capture pin')
    require(digest_file(queue)=='dba8043df35b21719e51b1c72ebc66d382271593d5472e6e8b12a59fab3693b1','remaining scope queue pin')
    current={x['id'] for x in map(json.loads,gzip.open(queue,'rt'))}
    # Each entry is reviewed by exact article and part of speech; only listed
    # source slots are addressed. No stem-level or language-wide rule changes.
    P='stage643:model:'
    rules={
      12932:('efectivo','fac',range(5),1304,'fac:es:prefix:out:ex','ex-','RAE effectivus and documented historic lexical branch effectus/efficio both retain first ex-; the captured local derivation by efecto is only a later equivalent.'),
      12933:('efectivo','fac',range(2),1304,'fac:es:prefix:out:ex','ex-','Substantivized readings in the exact separate nominal article use the stated effectivus/efecto formation; the existing exact efecto formed through efficio proves ex- first.'),
      912275:('transformista','form',range(5),4451,'form:es:prefix:across:trans','trans-','Pinned article identifies French transformiste and transformar; RAE confirms the loan. The French and Spanish formations preserve the earlier transformare, trans- plus formare model.'),
      912274:('transformista','form',range(2),4451,'form:es:prefix:across:trans','trans-','Pinned noun slots are defined on the same transformiste history, not separately guessed from the adjective. First trans- predates its several occupational readings.'),
      893615:('transformismo','form',range(5),4451,'form:es:prefix:across:trans','trans-','Pinned article identifies French transformisme and transformar; RAE confirms the loan. Later -isme/-ismo does not alter first trans- of transformare.'),
      1008368:('tenencia','ten',(0,3),None,'ten:es:native-suffix:deverbal_action:-encia','-encia','Two possession/property slots only. Pinned article cites tener + -encia and the RAE historic possession reading corroborates identity. The two occupational slots may involve teniente/tenente and remain open.'),
      99031:('directiva','reg',range(3),9988,'reg:es:prefix:di','di-','Native article explicitly identifies female substantive of directivo. RAE directivus <- directus (dirigere), existing exact directo supplies first di-. Later substantive roles retain this earlier derivation.'),
      999306:('seccional','sec',range(3),10426,'sec:es:latin-pivot:sectio','-tio','Source explicitly derives the exact subdivision/institution concrete noun from sección + -al; current exact sección records earlier Latin sectio -tio before the later suffix.'),
      101435:('sobreviviente','viv',range(2),12643,'viv:es:prefix:beyond:super','super-','Exact article names supervivir partner through the synonym but expressly derives from sobrevivir + -nte. The exact model of sobrevivir already proves first super-; preserve later native suffix.'),
      902495:('animoso','anim',range(2),1817,'anim:es:latin-pivot:animosus','animosus_denominative_adjective_from_animus','RAE animosus; two exact resolve/goals senses match Latin animus-based L&S n2632, not n2631 (animating/air). The captured derivation ánimo + -oso leads to the same precise first formative.'),
      958604:('manecilla','manu',(0,1),None,'manu:es:native-suffix:denominal_diminutive:-cilla','-cilla','Pinned article explicitly documents mano + diminutive -cilla. RAE identifies mano as the base, and the two archived slots are lexicalized pointer/sign, not a mere size inflection.'),
      149199:('valorización','val',range(2),12391,'val:es:latin-pivot:ualor','-or','Exact article names valorizar + -ción. The bound same-family valorizar proof already gives valor/-or as the first formation; both senses remain later lexical readings.'),
      860608:('regularizar','regul',range(2),226,'regul:es:latin-pivot:regularis','-aris','Exact article identifies regular + -izar, with native meaning tied to norm/rule. Existing exact adjective regular from regularis establishes prior -aris.'),
      892994:('panero','pan',range(2),12988,'pan:es:latin-pivot:panarium','-arium:classical_receptacle_noun','RAE distinguishes noun panero1 from independent adjective panero2. The noun’s two exact readings share Latin panarium; Lewis–Short explicitly names panis and supports first receptacle -arium.'),
      1005967:('valedero','val',(0,1),None,'val:es:native-suffix:deverbal_qualification:-dero','-dero','Pinned adjective explicitly gives valer + -dero. Both validity and protective adjective readings attest the productive lexical suffix on the same approved first root, not an inflected form.'),
    }
    bases={1008368:('tener','ten'),958604:('mano','manu'),1005967:('valer','val')}
    latin_evidence={
      12932:[z for k in ('effectiuus','effectus') for z in heads[k] if z['entry']!='n15203'],
      12933:[z for k in ('effectiuus','effectus') for z in heads[k] if z['entry']!='n15203'],
      902495:[z for z in heads['animosus'] if z['entry']=='n2632'],
      892994:heads['panarium'],
    }
    sources={}
    for x in map(json.loads,gzip.open(capture,'rt')):
        n=x['line']
        if n not in rules:continue
        blob=base64.b64decode(x['raw_base64'],validate=True)
        a=hashlib.sha256(blob).hexdigest(); b0=hashlib.sha256(blob.rstrip(b'\r\n')).hexdigest()
        require(a==x['raw_sha256'] and b0==x['stripped_record_sha256'],'source bytes')
        da=json.loads(blob); require(n not in sources,'ambiguous article line')
        sources[n]=(x,da,a,b0)
    outrows=[]
    for id in sorted(current.intersection(pending)):
        if not id.startswith('s642:'):continue
        p=pending[id]
        if p['word'] not in {x[0] for x in rules.values()} or p['language']!='es':continue
        le=identity(id); x=le[-1]
        for n,(w,fam,slots,wit,key,comp,reason) in rules.items():
            if (w,'et11:family:'+fam)!=(le[4],le[2]):continue
            meta,da,h,h0=sources[n]
            if da['pos']!=x['pos']:continue
            matches=[loc for loc in x['source_loci'] if loc[0]=='es' and loc[4] in slots and
                     ((loc[1],loc[2],loc[3])==(meta['source_sha256'],n,h) or loc[3] in (h,h0))]
            if not matches:continue
            require(len(matches)==1,'first-formative source conflict '+id)
            exact=matches[0]; slot=exact[4]; sense=da['senses'][slot]
            require(not (sense.get('form_of') or sense.get('alt_of')) and da.get('etymology_texts'),'source only supports morphology of an inflection')
            d=dict(reason=reason,source_edition_sha256=meta['source_sha256'],original_line=n,raw_sha256=h,trimmed_raw_sha256=h0,
                 exact_authorized_scope_locus=exact,source_gloss=sense['glosses'],source_pos=da['pos'],stated_etymology=da['etymology_texts'],
                 capture_sha256=digest_file(capture),publisher='https://dle.rae.es/'+w,latin_evidence=latin_evidence.get(n))
            if wit:
                z=doc(euro(wit)); require(z['record']['documented_first_component']==comp,'witness drift '+w)
                d.update(witness_scope=euro(wit),witness_payload_sha256=digest(canon(z['record'])))
            else:
                bw,bf=bases[n]
                ar=b.execute("select id,payload from archival_diagnostic where status='base_classification_only' and word=? and family=? and language='es' and role='base'",(bw,'et11:family:'+bf)).fetchall()
                require(len(ar)==1 and json.loads(ar[0][1])['source_status']=='confirmed','base role not established')
                d.update(confirmed_base_scope=ar[0][0],confirmed_base_payload_sha256=digest(ar[0][1]))
            outrows.append(row(id,P+key,comp,d))
    require(len({x['scope'] for x in outrows})==len(outrows),'cluster overlaps')
    raw=''.join(canon(x)+'\n' for x in sorted(outrows,key=lambda r:r['scope'])).encode()
    out.mkdir(parents=True,exist_ok=False)
    (out/'exact-es-repeated-source-delta.jsonl.gz').write_bytes(gzip.compress(raw,mtime=0))
    receipt=dict(candidate_scopes=len(outrows),new_models=sorted({x['documented_model'] for x in outrows if not c.execute('select 1 from model where id=?',(x['documented_model'],)).fetchone()}),frequency_transfers=0,protected_changes=0,membership_changes=0,
                 baseline_sha256=digest_file(index),owner_sha256=OWNER_SHA,frequency_sha256=digest_file(frequency),latin_sha256=LS_SHA,
                 packet_sha256=digest_file(out/'exact-es-repeated-source-delta.jsonl.gz'),not_global_certification=True)
    (out/'receipt.json').write_text(canon(receipt)+'\n')
    print(canon(receipt))

if __name__=='__main__':
    a=argparse.ArgumentParser()
    for x in ('index','owner','frequency','latin','capture','queue','out'):a.add_argument('--'+x,type=Path,required=True)
    run(**vars(a.parse_args()))
