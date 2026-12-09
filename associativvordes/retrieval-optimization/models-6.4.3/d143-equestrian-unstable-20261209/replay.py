"""Advance one exact D142 source gate; leave normative state and all other scopes unchanged."""
import hashlib
import json
import sys
from pathlib import Path

PIN = "ff4fa228a5e4314522502e0c682d11c040064534db53b02beed144f3affa2417"
def apply(raw):
    if hashlib.sha256(raw).hexdigest() != PIN:
        raise ValueError("not exact D142 full queue")
    rows = [json.loads(l) for l in raw.splitlines()]
    targets = [x for x in rows if x['scope_key'][2][1:3] == [44482, 0] and x['scope_key'][2][4] == 'en-unstable-en-verb-LTLQyp7D']
    if len(targets) != 1 or targets[0]['counted_as_resolved']:
        raise ValueError("identity or status mismatch")
    row = targets[0]
    row['evidence'].extend(["d143_tennant_1822_literary_equestrian_participle",
                            "d143_doubleday_transitive_passive_release_from_a_stable",
                            "d143_century_dictionary_reversative_formation_figurative_witness_distinct"])
    row['d142_source_gate'] = "literal_release_verb_supported_by_converging_originals_not_only_nineteenth_century_privative_adjective"
    row['next_gate'] = "require_exact_admissibility_and_registry_authority_do_not_research_equestrian_verb_again"
    return ''.join(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n' for x in rows).encode()

if __name__ == "__main__":
    result = apply(Path(sys.argv[1]).read_bytes())
    Path(sys.argv[2]).write_bytes(result)
    print(hashlib.sha256(result).hexdigest())
