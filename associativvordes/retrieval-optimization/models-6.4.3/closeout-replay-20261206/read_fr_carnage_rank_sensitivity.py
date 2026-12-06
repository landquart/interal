"""Finite conditional ranking on exact archive carnage, no new model binding."""
import gzip,json,sys
from pathlib import Path
import audit_es_asimil_compound_history_sensitivity as engine
root,owner,freq,pack,out=map(Path,sys.argv[1:])
engine.ROWS={"et11:membership:13117":("carnage","et11:lexeme:13117",None)}
engine.PATHS={"Old French charn with -age, surviving as Normanno-Picard carnage":"counterfactual:fr:carn:native-suffix:-age",
              "Direct descendant of Low Latin carnaticum":"counterfactual:fr:carn:latin-pivot:carnaticum",
              "Possibly independent Occitan carnatge contribution":"counterfactual:fr:carn:occitan-pivot:carnatge"}
engine.FAMILY='et11:family:carn';engine.LANG='fr'
x=engine.run(root,owner,freq,pack)
assert x['identity'][0]['sense']=='et11:sense:13117'
x['historical_primary_references']={'earliest primary exact Old French printed text':'https://archive.org/download/ausderchansonde00toblgoog/ausderchansonde00toblgoog_djvu.txt',
    'critical edition reference and text history':'https://www.arlima.net/ad/auberi_le_bourguignon.html',
    'parallel Occitan text, Peire Cardenal':'https://www.sundaysw.com/trobs/000980.html',
    'TLFi competing timelines':'https://www.cnrtl.fr/etymologie/carnage/nom','Academie historical analysis':'https://www.dictionnaire-academie.fr/article/A9C0855',
    'Littre printed word history':'https://www.littre.org/definition/carnage'}
x['historical_notes']={
    'tobler_1870_printed_location':'p.85 line 20, manuscript before transition to 65r (at line 22); edition glossary explicitly identifies massacre, not eating during nonfast.',
    'tobler_1870_OCR_sha256':'98001f516144c462062d173ffa49eab8922101ce89ea79dfacfd20776d23e4ac',
    'limits':'Priority of these manuscript attestations supports existence of the native route and possible Occitan influence. It does not resolve origin of all later French use, prove direct Occitan borrowing, or erase the history of the exact archived decision. The retained scope is the exact massacre noun.'}
x['claim']='No actual model or entry changed or certified. These are separate plausible first-formative paths, not three competing physical catalogue entries.'
out.write_bytes(gzip.compress((json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode(),mtime=0))
