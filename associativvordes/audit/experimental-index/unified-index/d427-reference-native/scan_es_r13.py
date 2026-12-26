"""One fixed candidate occurrence per FineWeb2 document for manual sense review."""
import hashlib
import io
import json
from pathlib import Path
import re
import sys
import zstandard

PINS = {
    "Interal_ES_Clean_1.jsonl.zst": "f4f0afb0a0996fabab57ee4109d275f8121deb33022c983922ffedde7d8be728",
    "Interal_ES_Clean_2.jsonl.zst": "a6fd4c3db3385b057e4998c0418b092da8eedf867a9fb3ea3cd6124bde049104",
}
FORMS = {
    "abolir": r"abol(?:ir|ido|ida|idos|idas|ió|ieron|imos|irá|irán|iendo|e|en)",
    "punir": r"pun(?:ir|ido|ida|idos|idas|ió|ieron|imos|irá|irán|iendo|e|en)",
    "definir": r"defin(?:ir|e|en|ió|ieron|imos|ía|ido|ida|idos|idas|iendo|irá|irán)",
    "invitar": r"invit(?:ar|a|an|amos|ó|aron|aba|ado|ada|ados|adas|ando|ará|arán)",
    "investir": r"invest(?:ir|ido|ida|idos|idas|ió|ieron|imos|irá|irán|iendo|e|en)",
}
CUES = {
    "definir": re.compile(r"\b(?:término|palabra|significado|concepto|definición|expresión|diccionario)\b",re.I),
    "invitar": re.compile(r"\b(?:a participar|a asistir|a venir|a acudir|a presenciar|a unirse|a concurrir|al evento|a la reunión|a la fiesta|a su casa)\b",re.I),
}
WORDS = re.compile(r"(?<![\w-])(?:"+"|".join(f"(?P<{k}>{v})" for k,v in FORMS.items())+r")(?![\w-])",re.I)


def scan(paths):
    candidates = {word:{} for word in FORMS}
    sources = {}
    for path in map(Path,paths):
        with path.open("rb") as file:
            sha = hashlib.file_digest(file,"sha256").hexdigest()
        if sha != PINS.get(path.name):
            raise ValueError(f"Unverified corpus part {path.name}")
        sources[path.name] = sha
        with path.open("rb") as stream:
            for line in io.BufferedReader(zstandard.ZstdDecompressor().stream_reader(stream)):
                if not any(w in line for w in (b"boli", b"puni", b"unida", b"defin", b"nvit", b"nvest")):
                    continue
                row = json.loads(line)
                identity,text = row["id"],row["text"]
                for hit in WORDS.finditer(text):
                    word = hit.lastgroup
                    prefix, suffix = text[max(0,hit.start()-75):hit.end()+102],text[hit.end():hit.end()+42]
                    cue = CUES.get(word)
                    if cue and not (cue.search(prefix) or (word=="definir" and re.match(r"\s+como\b",suffix,re.I))):
                        continue
                    if identity in candidates[word]:
                        continue
                    position = [path.name,identity,hit.start(),hit.group()]
                    rank = hashlib.sha256(f"D427-r13|{word}|{identity}|{hit.start()}".encode()).hexdigest()
                    candidates[word][identity] = [rank,position,prefix]
    return {"sources":sources,"rows":{
        word:{"M":len(rows),"sample":sorted(rows.values())[:48]} for word,rows in sorted(candidates.items())
    }}


if __name__ == "__main__":
    print(json.dumps(scan(sys.argv[1:]), ensure_ascii=False))
