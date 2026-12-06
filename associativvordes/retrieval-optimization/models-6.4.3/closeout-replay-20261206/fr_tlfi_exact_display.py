"""Recognize original documented alternate display forms, without aliasing corpus input."""
import re
from lxml import html
from stage643_fr_lexical_ipm import read_tlfi as original,POS,fold
from automatic_frequency import digest
_TITLES={
 'contextuel':('contextuel, contextuelle','contextuel, elle'),
 'extractif':('extractif, extractive','extractif, ive'),
 'factuel':('factuel, factuelle','factuel'),
 'ferromagnétisme':('ferromagnétisme','ferro-magnétisme, ferromagnétisme'),
 'intercontinental':('intercontinental, intercontinentale','intercontinental, -ale, -aux'),
 'pensif':('pensif, pensive','pensif, -ive'),
 'tangentiel':('tangentiel, tangentielle','tangentiel, -elle'),
}
def read_tlfi(path,w,p):
    if w=='contextualiser' and p=='VERB' and path.is_file():
        d=html.parse(str(path))
        grammars={n.text_content().strip() for n in d.xpath("//*[text()='verbe transitif direct']")}
        if (d.xpath('string(//h1)').strip()=='contextualiser' and
            [n.text_content().strip().lstrip('✻') for n in d.xpath('//h2[@class="s_Entree"]')]==['CONTEXTUALISER'] and
            [n.text_content().strip() for n in d.xpath('//span[@class="s_Def"]')]==['Mettre, replacer un mot, une phrase, un passage dans son contexte.'] and
            grammars=={'verbe transitif direct'}):
            return dict(raw_sha256=digest(path),head='CONTEXTUALISER',pos='verbe transitif direct',
                source='Dictionnaire de l’Académie française, 10e édition',url='https://dictionnaire-academie.fr/article/B0C00100')
        return None
    standard=original(path,w,p)
    if standard or not path.is_file() or w not in _TITLES:return standard
    d=html.parse(str(path)); title=d.xpath('string(//h1)').strip().casefold()
    expected_title, exact_header=_TITLES[w]
    if title!=expected_title:return None
    entries=[]
    for h in d.xpath('//h2[contains(concat(\' \',normalize-space(@class),\' \'),\' s-entry \')]'):
        form=h.text_content().strip()
        if re.fullmatch(re.escape(fold(w))+r'\s*\d+',fold(form)):
            return None
        if form.casefold().rstrip(',').strip()==exact_header:
            gram=h.getparent().text_content()[len(h.text_content()):].strip()
            entries.append((form,gram))
    expected=POS[p][2]
    if len(entries)!=1 or not (' '+expected+' ' in ' '+entries[0][1].casefold()+' '):return None
    # The ordinary head label stays the raw final header; explicit alternate spellings are not used in corpus lookup.
    return dict(raw_sha256=digest(path),head=entries[0][0],pos=entries[0][1],source='TLFi (ATILF/CNRS)',url='https://www.cnrtl.fr/definition/'+w)
