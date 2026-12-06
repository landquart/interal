"""Read-only reproduction of three exact Spanish documentary conflicts."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import gzip, json, sys

import audit_es_asimil_compound_history_sensitivity as engine

CASES={
    'tendinitis':{
        'family':'tend','lock':('s642:membership:e6f7c7f3b4a9cdcc9d1b1c9682844a60c167f618c78f7f55f890f795460300b0','s642:lexeme:1eb6dd40cff926436f6a9cb957754eb0afbbbf8374c6bf7f7cd7d104932b9fab',None),
        'paths':{'Spanish denominal technical formation, tender to tendón first':'counterfactual:es:tend:native-suffix:-on','International hybrid with the anatomical Latin stem':'counterfactual:es:tend:latin-pivot:tendo-tendinis'},
        'sources':{'RAE gives tender for Spanish tendón':'https://dle.rae.es/tend%C3%B3n','Exact technical medical etymology':'https://dicciomed.usal.es/palabra/tendinitis','History of Latin anatomical form and Greek relationships':'https://dicciomed.usal.es/palabra/tendon','NAVARRO technical terminology':'https://www.tremedica.org/wp-content/uploads/n17-18_tradyterm-Minidiccionario.pdf#page=8'},
        'claim':'This is scenario analysis on the already admitted exact inflammation sense only. The Spanish parent alone is insufficient to settle the conflict, neither scenario reopens a standalone tendon or changes a binding.'},
    'fondeo':{
        'family':'fund','lock':('s642:membership:de700eb2092567d16b5aa56508045bc67370504a72358b2738e2bb67fb0aab12','s642:lexeme:c6efca5afe48dc386a371c9ef032333676bc26c3134575567c47f80433f7297e',None),
        'paths':{'Direct fondo then -eo':'counterfactual:es:fund:native-suffix:-eo','Fondo then -ear in fondear before -eo':'stage643:model:fund:es:native-suffix:denominal_verb:-ear'},
        'sources':{'Academy action noun with three separately linked senses':'https://dle.rae.es/fondeo','Early definition of the distinct nautical unloading sense, not explicit morphology':'https://lalengua.es/d/autoridades/fondeo','Corominas with early verb and noun lacking separate etymology':'https://bibliamedieval.es/bibliateca.es/corominas/DATA/HTML/hondo.html'},
        'claim':'Early dequeued vessel sense in Autoridades is not the fixed source sense; the old attestation helps date the word but cannot resolve the frozen meaning’s first formative. Modern definitions cannot alone override a conflicting pinned etymology.'},
    'dignatario':{
        'family':'dign','lock':('et11:membership:3788','et11:lexeme:3788','et11:sense:3788'),
        'paths':{'Digno then -atario':'counterfactual:es:dign:native-suffix:-atario','Via dignidad and Latin dignitas':'stage643:model:dign:es:latin-pivot:dignitas'},
        'sources':{'Academy exact noun':'https://dle.rae.es/dignatario','Corominas-Pascual directly analyzes learned derivation from Latin dignitas':'https://bibliamedieval.es/bibliateca.es/corominas/DATA/HTML/digno.html','Historical direct-subject alternatives':'https://lalengua.es/palabra/dignatario','Same lexicalized use attested 1838 in Gaceta de Madrid':'https://www.boe.es/diario_gazeta/comun/pdf.php?do=1&p=1838%2F10%2F05%2Fpdfs%2FGMD-1838-1419.pdf#page=2'},
        'claim':'Corominas-Pascual explicitly derives the exact noun from Latin dignitas with analogical influence; historical authors and the frozen input differ. Prefer dignitas as the most documented historical account, but retain sensitivity to a distinct first formative. Frozen membership is not altered.'},
    'luminiscencia':{
        'family':'lumin','lock':('et11:membership:6743','et11:lexeme:6743','et11:sense:6743'),
        'paths':{'German named formation from Latin lumin-':'counterfactual:es:lumin:technical-coined:-escence','English adjective-derived noun before recipient borrowing':'stage643:model:lumin:es:native-suffix:state:-escent'},
        'sources':{'Original German named noun alongside derivative, Annalen der Physik p.447 in 1888':'https://doi.org/10.1002/andp.18882700703','Exact historical Spanish technical usage and attribution, Crónica Científica 10 Jan 1890 XIII issue 292 p.13':'https://zaguan.unizar.es/record/171475/files/Texto%20Completo.pdf#page=18','RAE 24th edition separate donor analysis':'https://dle.rae.es/luminiscencia','September 1889 English article printed as a translation from the author supplied German offprint':'https://doi.org/10.1080/14786448908619853','original English printed page 151':'https://upload.wikimedia.org/wikipedia/commons/c/c8/The_London%2C_Edinburgh_and_Dublin_philosophical_magazine_and_journal_of_science_%28IA_londonedinburgh5281889lon%29.pdf#page=165'},
        'claim':'A Spanish chronicle of 10 January 1890 and the September 1889 English translation both carry the original author’s named term. This is evidence against treating the early noun as an unrelated English coinage, but does not prove its sole Spanish transmission route or exclude later influence. Model the competing RAE adjective analysis using the exact already-bound recipient adjective model; do not make a duplicate model.'}
}

def run(job):
    word,case,args=job
    identity,lexeme,sense=case['lock']
    engine.ROWS={identity:(word,lexeme,sense)}
    engine.PATHS=case['paths']
    engine.FAMILY='et11:family:'+case['family']
    result=engine.run(*args)
    result['historical_primary_references']=case['sources']
    result['claim']=case['claim']
    if word=='luminiscencia':
        result['original_spanish_issue_pdf_sha256']='c10e1927a710874c1ba7b0e3cfded26b18908ab7a59070487d15481d6ca0129f'
        result['original_english_volume_pdf_sha256']='6769562d68d262ce1fc54007720c439f219d58d1ceac98d0314bd565c475a38e'
    return word,result

if __name__=='__main__':
    root,owner,freq,pack,out=map(Path,sys.argv[1:])
    with ProcessPoolExecutor(max_workers=3) as pool:
        report=dict(pool.map(run,((word,case,(root,owner,freq,pack)) for word,case in CASES.items())))
    out.write_bytes(gzip.compress((json.dumps(report,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode(),mtime=0))
