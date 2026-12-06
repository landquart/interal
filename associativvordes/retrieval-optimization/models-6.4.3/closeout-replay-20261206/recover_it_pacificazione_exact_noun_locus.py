"""Model exact archive noun pacificazione despite elliptical, adjective-looking gloss."""
from recover import Batch,Path,source
import sys
n=449635
PIN='075c981ca609a66d62471b9484b612b3269843aa6790806acd4bbb7615811d80'
j,h,trim=source(Path(sys.argv[2]),{n},PIN)[n]
assert j['word']=='pacificazione' and j['lang_code']=='it' and j['pos']=='noun'
assert j['etymology_texts']==['dal latino pacificatio']
assert not (j['senses'][0].get('form_of') or j['senses'][0].get('alt_of'))
assert j['senses'][0]['glosses']==['relativo alla pace individuale o esterna']
b=Batch(Path(sys.argv[1]))
for i,f,component,witness in ((1383,'fac','paci-:lexical_compound',1380),(8575,'pac','-fic-:lexical_compound',8572)):
 d=b.archive(i)
 assert j['senses'][0]['glosses']==[d['gloss']] and d['word']=='pacificazione'
 b.use(i,f+':it:latin-pivot:pacifico',component,{
 'publisher':'https://www.treccani.it/vocabolario/pacificazione/',
 'source_documents':[
  'https://kaikki.org/itwiktionary/Italiano/meaning/p/pa/pacificazione.html',
  'https://www.treccani.it/vocabolario/pacificazione/',
  'https://dizionario.internazionale.it/parola/pacificazione',
  'https://fr.wikisource.org/wiki/Page:Gaffiot_-_Dictionnaire_illustr%C3%A9_Latin-Fran%C3%A7ais.djvu/1108',
  'https://www.treccani.it/vocabolario/pacificare/',
 ],
 'reason':'The exact suspicious archive gloss is literal slot zero of the frozen native NOUN head, not an adjective record. It is an elliptical gloss of the same headword, which declares Latin pacificatio for the head as a whole; no replacement gloss, POS or other sense is inserted. Independent Treccani (including pacification of minds and peoples) and De Mauro likewise treat it as one noun; Gaffiot explicitly derives Latin pacificatio from the pacifico verb. Treccani confirms that verb compounded pax and facere before the action noun. Using the established same-family verbal model, not an assumption that all pacific- words derive through the adjectival pacificus.',
 'lemma':j['word'],'original_line':n,'source_edition_sha256':PIN,'raw_sha256':h,'trimmed_raw_sha256':trim,'source_pos':j['pos'],
 'stated_etymology':j['etymology_texts'],'sense_slots':{0:j['senses'][0]['glosses']}
 },witness=witness)
b.write(sys.argv[3],2)
