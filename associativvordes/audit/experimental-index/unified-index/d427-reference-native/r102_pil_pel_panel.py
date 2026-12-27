"""Extend the pinned pil/pel diagnostic with exact French and Italian observations."""
import gzip
import hashlib
import json
from pathlib import Path

from standardize_root_position import choose

HERE = Path(__file__).resolve().parent
PINS = {
    "r101-pil-pel-panel.json": "b141e7907f8fcd2c94b25813eaac82986adc76cdf6ae4df02f16f8afc77754a3",
    "r69-gated-ranks.json.gz": "2217f4423c28b0ad3f0eb973e1fca655d11a4c71a8fe5cf63e92c52fa5411806",
}
OBSERVATIONS = (
    ("fr", "épiler", "i", "[epile]", "https://www.cnrtl.fr/definition/%C3%A9piler",
     "TLFi, Prononciation; stem of épilation and épilatoire."),
    ("fr", "épilation", "i", "[epilasjɔ̃]", "https://www.cnrtl.fr/definition/%C3%A9pilation",
     "TLFi, Prononciation and Etymology: épiler + -(a)tion."),
    ("fr", "dépilatoire", "i", "[depilatwaʀ]", "https://www.cnrtl.fr/definition/d%C3%A9pilatoire",
     "TLFi, Prononciation and Etymology: Latin depilare through its supine stem."),
    ("it", "pelo", "e", "pélo", "https://www.treccani.it/vocabolario/pelo/",
     "Treccani headword with acute accent on closed e, from Latin pilus. This observation does not adjudicate primary scope."),
    ("it", "depilare", "i", "/depiˈlare/", "https://it.wiktionary.org/wiki/depilare",
     "Italian entry, Pronuncia; origin separately documented at https://www.treccani.it/vocabolario/depilare/."),
    ("it", "depilazione", "i", "/depilatˈtsjone/", "https://it.wiktionary.org/wiki/depilazione",
     "Italian entry, Pronuncia; origin separately documented at https://www.treccani.it/vocabolario/depilazione/."),
)


def read_pinned(name):
    raw = (HERE / name).read_bytes()
    if hashlib.sha256(raw).hexdigest() != PINS[name]:
        raise ValueError(f"Unexpected revision of {name}")
    return json.loads(gzip.decompress(raw) if name.endswith(".gz") else raw)


def build():
    baseline = read_pinned("r101-pil-pel-panel.json")
    inventory = read_pinned("r69-gated-ranks.json.gz")
    lemmas = list(baseline["lemmas"])
    for lang, word, segment, pronunciation, url, note in OBSERVATIONS:
        rates = {}
        for source in inventory["files"]:
            if source["language"] != lang:
                continue
            hits = source["hits"].get(word, [])
            if len(hits) > 1:
                raise ValueError(f"Ambiguous source key for {lang}:{word}")
            if hits and hits[0][1] != word:
                raise ValueError(f"Mismatched lemma in frequency source: {lang}:{word}")
            rates[source["file"]] = hits[0][2] if hits else None
        if not any(rate is not None for rate in rates.values()):
            raise ValueError(f"No observed IPM for {lang}:{word}")
        lemmas.append({
            "l": lang, "lemma": word, "IPM": rates, "source": url + " — " + note,
            "pronunciations": [{"id": "dictionary", "segment": segment, "transcription": pronunciation}],
        })
    result = choose(["i","e"],lemmas,baseline["groups"],baseline["distances"])
    return {
        "panel_scope": "Observed six-control-language subpanel for p_V_l; not an exhaustive or normative result.",
        "decision": "insufficient_coverage_for_standardization",
        "withheld": {
            "fr:poil": {"reason": "TLFi [pwal] requires a separate alignment of /wa/; no e/i vote assigned.",
                        "source": "https://www.cnrtl.fr/definition/poil"},
            "fr:pelage": {"reason": "Requires a separately documented alignment and distance for the modern vowel.",
                          "source": "https://www.cnrtl.fr/definition/pelage"},
        },
        "lemmas": lemmas, "result": result,
        "baseline_result": baseline["result"], "input_sha256": PINS,
    }


if __name__ == "__main__":
    print(json.dumps(build(), ensure_ascii=False, indent=2, sort_keys=True))
