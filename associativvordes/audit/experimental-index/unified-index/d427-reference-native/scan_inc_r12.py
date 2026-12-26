"""Find reviewable Italian verb contexts in the frozen INC text, before POS attribution."""
import hashlib
import json
import re
import sys
import zipfile

PIN = "7ac0d7839d0a9018f616cf8bc20bde16c0124d327f47a7b2c709152a9d08e06b"
STEMS = {
    "abolire": r"abolir(?:e|anno|à|ebbe)|abolit[oaie]|abolis(?:ce|cono|ci|co|se|sero)|abolend[oa]",
    "punire": r"punir(?:e|anno|à|ebbe)|punit[oaie]|punis(?:ce|cono|ci|co|se|sero)|punendo",
    "definire": r"definir(?:e|anno|à|ebbe)|definit[oaie]|definis(?:ce|cono|ci|co|se|sero)|definendo",
    "investire": r"investir(?:e|anno|à|ebbe)|investit[oaie]|invest(?:e|ono|i|o|ì|isse|irono)|investendo",
    "invitare": r"invitar(?:e|anno|à|ebbe)|invitat[oaie]|invit(?:a|ano|i|o|ò|asse|arono)|invitando",
}
FORMS = re.compile(r"(?<![\w-])(?:" + "|".join(f"(?P<{word}>{pattern})" for word,pattern in STEMS.items())
                   + r")(?![\w-])", re.I)

CUES = {
    "definire": re.compile(r"\b(?:termine|parola|concetto|definizione|espressione|lessico|dizionario)\b",re.I),
    "invitare": re.compile(r"\b(?:partecipare|cena|pranzo|presenziare|intervenire|recarsi|venire|ospiti|cerimonia|convegno|incontro)\b",re.I),
}


DEFINITION = re.compile(r"\bdefin(?:ire|it[oaie]|isc[eo]no|isce|endo)\s+(?:come|con (?:il|la) significato|nel senso)\b",re.I)

LEXICAL = re.compile(
    r"\b(?:termine|termini|parola|parole|concetto|concetti|espressione|significato|accezione|definizione|lessico|dizionario|vocabolario)\b",
    re.I,
)
LEXICAL_FORMS = re.compile(
    r"(?<![\w-])(?P<definire>defin(?:ire|ir[àò]|iranno|iscono|isce|ito|ita|iti|ite|endo|iva|ivano|i|ì|iamo|iscono|issero))(?=[^\w-]|$)",
    re.I,
)

def scan(path, focused=False, all_sources=False, definition=False, lexical=False):
    digest = hashlib.sha256()
    matches = {word: {} for word in STEMS}
    with zipfile.ZipFile(path) as archive, archive.open("corpus.jsonl") as stream:
        for line in stream:
            digest.update(line)
            row = json.loads(line)
            key, text = row["id"], row["text"]
            if not all_sources and not key.startswith("L:"):
                continue
            if lexical and not LEXICAL.search(text):
                continue
            for hit in (LEXICAL_FORMS if lexical else FORMS).finditer(text):
                if focused and (hit.lastgroup not in CUES or not CUES[hit.lastgroup].search(text[max(0,hit.start()-75):hit.end()+85])):
                    continue
                if definition and (hit.lastgroup != "definire" or not DEFINITION.match(text, hit.start())):
                    continue
                if lexical and not LEXICAL.search(text[max(0,hit.start()-115):hit.end()+115]):
                    continue
                loc = [key,hit.start(),hit.group()]
                rank = hashlib.sha256(f"{key}|{hit.start()}".encode()).hexdigest()
                matches[hit.lastgroup].setdefault(key,[rank,loc,text])
    if digest.hexdigest() != PIN:
        raise ValueError("Wrong official INC Stage1 corpus")
    return {word:sorted(rows.values())[:1500 if lexical else 190] for word,rows in matches.items()}


if __name__ == "__main__":
    print(json.dumps(scan(sys.argv[1], "--focused" in sys.argv[2:], "--all-sources" in sys.argv[2:], "--definition" in sys.argv[2:], "--lexical" in sys.argv[2:]),ensure_ascii=False))
