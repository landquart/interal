#!/usr/bin/env python3
"""Source-version gates and conservative candidate privacy/period review; outputs IDs and counts only, no text samples."""
import argparse,hashlib,io,json,re,unicodedata as U,collections as C,os
from pathlib import Path
import zstandard as z
from fr_verify_corpus import EMAIL,PHONE
from fr_balance import fixed_license
BOT=re.compile(r'(?im)^[ \t]*(?:[.·: \t]*les statistiques de ce (?:canal|chan)|[-\[\]=]*trivbot|\[kribot\]|(?:premier|deuxième|dernier) indice\s*:|en attente d.un deuxième joueur|une partie commence entre|.{0,15}tapez !morpion|.{0,20}question bonus.{0,12}points|.{0,20}tapez le \(?.?mot|\[\d{2}:\d{2}\]\s*[^ ]+\|away)')
WEX=re.compile(r'(?i)^(?:anglais|arabe|chinois|allemand|espagnol|néerlandais|italien|thaï|japonais|hébreu|langues construites|langage (?:c|java)|le langage|programmation|algorithmique|rédiger son cv)(?:\s*(?:/|:|$)|\s+(?:pour|au|dans|niveau))|(?:^|/)(?:exercices?|quiz|corrigés?|devoir|travaux pratiques|examen|solutions?|vocabulaire|à vous de jouer|sujets? de baccalauréat)(?:/|$)|CV pour l.Angleterre')
TECH=re.compile(r'<!--|--> |</?(?:div|ref|script|nowiki|small|span)(?:\s|>)|!\[[^\]\n]*\]\(|(?:^|\n)[ \t]*\|(?:[-:]|[^\n]{0,80}\|[^\n]{0,80}\|)')
assert BOT.search("Bonjour\n-=[TrivBot2003]=- Qui est la star ?") and not BOT.search("Je n'ai jamais aimé les devinettes de ce jeu.")
assert WEX.search("Néerlandais/Dans le secondaire/l’itinéraire") and not WEX.search("Voyage en France")
assert TECH.search("<!-- image -->") and not TECH.search("Le moratoire et son influence sont traités ci-dessous.")
def gate(d):
 s=d['source'];g=d['genre'];t=d['text'];o=str(d['original_id']);l=[]
 if s=='comere_intermittent':l.append('third_party_social_text_rights_held')
 if s.startswith('comere_getalp/') and BOT.search(t):l.append('automated_chat_or_game_template')
 if s in ('wikiversity','wikibooks') and WEX.search(str(d.get('title') or '')):l.append('tutorial_language_or_student_exercise')
 if g in ('science_official','news','encyclopedia') and TECH.search(t):l.append('technical_markup_or_table')
 if s=='ia_author_fiction' and o=='NouvellesGiroux':l.append('conflicting_CC_ND_book_versus_archive')
 if s=='claire/FREDSum' and not d.get('year'):l.append('undated_1974_plus_interview_set')
 if g in ('discussion','speech') and (EMAIL.search(t) or PHONE.search(t)):l.append('possible_contact_in_interaction')
 if s=='wikinews' and d.get('year') in (2005,2025):
  fixed_license(d)
  if 'publication-date regime' not in d['license']:l.append('year_at_regime_transition_without_exact_date')
 return l
def run(folder):
 folder=Path(folder);hfile=folder/'candidate-holds.jsonl';tmp=hfile.with_suffix('.tmp');qc=C.defaultdict(C.Counter); metas=C.defaultdict(C.Counter)
 with open(folder/'clean.zst','rb') as fi,z.ZstdDecompressor().stream_reader(fi) as rr,open(tmp,'w') as w:
  for line in io.TextIOWrapper(rr,encoding='utf8'):
   d=json.loads(line);s=d['source'];k=s+'|'+str(d.get('license'))+'|'+str(d.get('distribution') or '')
   metas[k]['records']+=1;metas[k]['words']+=d['words'];metas[k]['lid_rows_populated']+=int(d.get('lang_confidence') is not None)
   fl=gate(d)
   if not fl:continue
   for f in fl:qc[s+'|'+f]['records']+=1;qc[s+'|'+f]['words']+=d['words']
   w.write(json.dumps({'id':d['id'],'reasons':fl},ensure_ascii=False,separators=(',',':'))+'\n')
 tmp.replace(hfile);qn=folder/'candidate-holds-statistics.json';qn.write_text(json.dumps({'input_sha256':hashlib.file_digest(open(folder/'clean.zst','rb'),'sha256').hexdigest(),'flags':qc,'source_rights_records':metas},ensure_ascii=False,indent=2));print(folder.name,dict(qc),flush=True)
if __name__=='__main__':
 for p in __import__('sys').argv[1:]:run(p)

