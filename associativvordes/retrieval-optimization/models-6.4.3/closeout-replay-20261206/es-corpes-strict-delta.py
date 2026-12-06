"""Approved original POS ledger + exact frozen sense + independent exact DLE gloss."""
from pathlib import Path
import gzip,json,sys,hashlib
from decimal import Decimal as D
from lxml import html
from automatic_frequency import canon,digest,dbread,intersect,recalc
from es_corpes_editorial import editorial,strict,n
SOURCE='es/corpes_xxi.lemma.cleaned_ipm6.json'
ANCHORS={
'accesible':'De fácil acceso o trato','altruista':'Que profesa el altruismo',
'consentimiento':'Acción y efecto de consentir','contextualizar':'Situar algo en un determinado contexto',
'corruptible':'Que puede corromperse','datación':'Acción y efecto de datar',
'elaboración':'Acción y efecto de elaborar','evocador':'Que evoca',
'ferromagnético':'Perteneciente o relativo al ferromagnetismo','incorrecto':'No correcto',
'infinitivo':'Forma no personal del verbo','intercontinental':'Que llega de un continente a otro',
'intermedio':'Que está entre los extremos de lugar, tiempo','internet':'Red informática mundial, descentralizada',
'involuntariamente':'De manera involuntaria','involuntario':'No voluntario',
'libertino':'Que transgrede las normas morales','moderación':'Acción y efecto de moderar',
'modernización':'Acción y efecto de modernizar','modernizar':'Hacer que alguien o algo pase a ser moderno',
'monumental':'Perteneciente o relativo a un monumento','objetivo':'Perteneciente o relativo al objeto en sí mismo',
'pedaleo':'Acción y efecto de pedalear','reconstrucción':'Acción y efecto de reconstruir',
'redistribución':'Acción y efecto de redistribuir','reflector':'Dicho de un cuerpo, que refleja',
'regresión':'Retrocesión o acción de volver hacia atrás','signatario':'Dicho de una persona, que firma',
'solipsismo':'solo existe aquello de lo que es consciente el propio yo','subsecuente':'subsiguiente',
'superviviente':'Que sobrevive','tractor':'Vehículo automotor, con gran capacidad de tracción',
'transcurrir':'Dicho generalmente del tiempo: Pasar, correr','validación':'Acción y efecto de validar',
}
def verify_editor(path,w,code):
    e=editorial(path,w,code)
    if e is None or w not in ANCHORS:return None
    d=html.parse(str(path));ar=d.xpath('//article[@class="o-main__article"]')[0]
    hits=[(i,x.text_content().strip()) for i,x in enumerate(ar.xpath('.//span[@class="dle24-definition"]')) if n(ANCHORS[w]) in n(x.text_content().strip())]
    assert len(hits)>=1
    e['exact_editorial_branch']=dict(definition_indices=[i for i,t in hits],anchor=ANCHORS[w])
    return e
def run(root,owner,census,cache,lanes,lockfile,out):
    d=json.load(gzip.open(census,'rt')); selected=strict(d['review_candidates'])
    lock=json.loads(lockfile.read_text())
    raw=gzip.decompress(lanes.read_bytes());assert hashlib.sha256(raw).hexdigest()==lock['pos_scope_sha256'] and lock==d['raw_POS_source']
    approved={(t['lexeme_id'],t['sense_id']):t for t in map(json.loads,raw.splitlines())}
    c=dbread(root/'index.sqlite');o=dbread(owner)
    src={i:json.loads(p)['lock'] for i,p in c.execute("select id,payload from ipm_source where language='es'")}
    result=[]
    for w in sorted(set(ANCHORS)&selected.keys()):
        b=selected[w]; q=b['lane']; i,se=q['lexeme_id'],q['sense_id']
        assert approved[(i,se)]==q
        arch=verify_editor(cache/(w+'.html'),w,q['grammatical_code'])
        if arch is None:continue
        row=c.execute('select m.id,m.sense_id,m.family,b.model_id,m.payload from binding b join membership m on m.id=b.membership_id where m.lexeme_id=?',(i,)).fetchall()
        assert len(row)==1 and (row[0][0],row[0][1],row[0][2],row[0][3])==(b['scope'],se,q['family'],b['model'])
        assert not c.execute('select 1 from residual where protected=1 and id=?',(b['scope'],)).fetchone()
        assert not c.execute('select 1 from owner_model_resolution where scope=?',(b['scope'],)).fetchone()
        assert not o.execute("select 1 from owner_decision o join owner_entry a on a.id=o.entry_id where a.language='es' and a.word=?",(w,)).fetchone()
        arc=json.loads(o.execute('select payload from archival_diagnostic where id=?',(b['scope'],)).fetchone()[0]); assert (arc['word'],arc['lexeme_id'],arc['sense_id'],arc['gloss'])==(w,i,se,b['archived_reading'])
        assert c.execute("select id from ipm_lexeme where language='es' and word=?",(w,)).fetchall()==[(i,)]
        a=c.execute("select state,ipm_lower,ipm_upper from ipm_lexeme_source where lexeme_id=? and source_id=?",(i,SOURCE)).fetchone()
        if a[0]=='verified_point':continue
        value=D(q['positive_lemma_POS_ipm']); loci=q['exact_POS_loci']
        assert value==sum(D(r[3]) for r in loci) and all(t[0]>0 and t[1]==q['grammatical_code'] for t in loci)
        spell,=c.execute("select observed_ipm from ipm_spelling where source_id=? and language='es' and word=?",(SOURCE,w)).fetchone()
        assert D(str(spell))>=value>0 and a[1]<=float(value)<=a[2]
        p=json.loads(c.execute("select payload from ipm_lexeme where id=?",(i,)).fetchone()[0]);assert not p['conflicts']
        ipm=p['IPM'].copy();ipm[SOURCE]=intersect(ipm[SOURCE],[float(value),float(value)]); f,_=recalc(src,ipm)
        for _,iv in p['legacy_F_constraints']:f=intersect(f,iv)
        assert f
        result.append(dict(language='es',word=w,lexeme=i,source=SOURCE,source_sha256=src[SOURCE]['sha256'],IPM=[float(value)]*2,
            raw_sha256=lock['original_sha256'],raw_url=lock['original_source'],
            raw_line=min(t[0] for t in loci),raw_pos=q['grammatical_code'],raw_loci=loci,
            archived_bindings=[dict(scope=b['scope'],sense_locator=se,family=q['family'],model=b['model'],archived_reading=b['archived_reading'])],
            dictionary_heads=b['dictionary_hits'],editorial_head=arch,scope='verified_lexeme_not_sense',sense_IPM_certified=False,
            raw_original_reviewed_via_receipted_ledger_sha256=lock['pos_scope_sha256'],
            evidence_id=f"stage643-es-corpus-POS:{lock['original_sha256']}:{i}"))
    out.write_bytes(gzip.compress(''.join(canon(x)+'\n' for x in sorted(result,key=lambda r:r['lexeme'])).encode(),mtime=0))
    print(len(result),digest(out),sorted(x['word'] for x in result))
if __name__=='__main__':run(*map(Path,sys.argv[1:]))
