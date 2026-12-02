"""Audit dictionary headwords and explicit form records with per-edition checkpoints."""

from collections import defaultdict
import gzip
import hashlib
import json
from pathlib import Path
import tempfile
import unicodedata

from retrieval import check_pin

PINS = {
    "de": ("3405adc801ae68406304f9317421d3df6bca74ffcaa041a88afc44c5a5debcbe", 1_344_153),
    "ru": ("98bebfb8013064d23bc6f0981b64cd097f64e098c9e434ebb97684c9606cc2da", 2_737_018),
}


def record_key(language, word):
    return language, unicodedata.normalize("NFC", word).casefold()


def scan(dictionary, edition, wanted, cache_dir):
    pin, census = PINS[edition]
    check_pin(dictionary, pin)
    cache_dir.mkdir(parents=True, exist_ok=True)
    identity = hashlib.sha256(json.dumps(sorted(wanted), ensure_ascii=False).encode()).hexdigest()
    destination = cache_dir / f"dictionary-{edition}-{pin[:12]}-{identity}.json"
    if destination.exists():
        cached = json.loads(destination.read_text())
        if cached["source"] != pin or cached["keys"] != identity or cached["census"] != census:
            raise ValueError(f"Dictionary checkpoint mismatch: {destination.name}")
        if hashlib.sha256(json.dumps(cached["witnesses"], sort_keys=True).encode()).hexdigest() != cached["output_sha256"]:
            raise ValueError(f"Dictionary checkpoint witnesses changed: {destination.name}")
        return cached["witnesses"]

    output = defaultdict(list)
    languages = {language for language, _ in wanted}
    line = 0
    with gzip.open(dictionary, "rb") as stream:
        for line, raw in enumerate(stream, 1):
            article = json.loads(raw)
            language = article.get("lang_code")
            word = article.get("word")
            if language not in languages or not isinstance(word, str):
                continue
            root = record_key(language, word)
            forms = article.get("forms") or ()
            matching = {(root, "headword", None, word)} if root in wanted else set()
            for slot, form in enumerate(forms):
                if not isinstance(form, dict) or not isinstance(form.get("form"), str):
                    continue
                value = form["form"]
                key = record_key(language, value)
                if key in wanted and value != word:
                    matching.add((key, "form", slot, value))
            if not matching:
                continue
            raw_digest = hashlib.sha256(raw).hexdigest()
            for key, kind, slot, spelling in sorted(matching):
                locator = {
                    "language": language, "article": word, "spelling": spelling,
                    "pos": article.get("pos"), "line": line, "edition": edition,
                    "sha256": raw_digest, "kind": kind, "slot": slot,
                }
                if slot is not None:
                    locator["tags"] = forms[slot].get("tags", [])
                output[key].append(locator)
    if line != census:
        raise ValueError(f"Wrong dictionary census for {edition}: {line}")
    witnesses = [locator for key in sorted(output) for locator in output[key]]
    payload = {
        "source": pin, "keys": identity, "census": census, "witnesses": witnesses,
        "output_sha256": hashlib.sha256(json.dumps(witnesses, sort_keys=True).encode()).hexdigest(),
    }
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=cache_dir, delete=False) as out:
        json.dump(payload, out, ensure_ascii=False, sort_keys=True)
    Path(out.name).replace(destination)
    return witnesses
