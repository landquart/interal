"""Finite conditional ranking of exact FR lumin 6736. No canonical binding."""
import gzip
import json
from pathlib import Path
import sys
import audit_es_asimil_compound_history_sensitivity as engine

SCOPE = 'et11:membership:6736'
FAMILY = 'et11:family:lumin'
NOUN_MODEL = 'stage643:model:lumin:fr:technical-suffix:state:-escence'
DIRECT_MODEL = 'counterfactual:fr:lumin:technical-suffix:state:-escent'
GLOSS = 'Émettant de la lumière sous certaines conditions physiques ou chimiques.'

def replay(root, owner, freq, pack):
    engine.LANG = 'fr'
    engine.FAMILY = FAMILY
    engine.ROWS = {SCOPE: ('luminescent', 'et11:lexeme:6736', 'et11:sense:6736')}
    engine.PATHS = {
        'French adjective derived from earlier French luminescence': NOUN_MODEL,
        'Direct adaptation of the Wiedemann adjective in -escent': DIRECT_MODEL,
    }
    source = engine.read(owner)
    archive = json.loads(source.execute('SELECT payload FROM archival_diagnostic WHERE id=?',(SCOPE,)).fetchone()[0])
    assert archive['status'] == 'working_included' and archive['gloss'] == GLOSS
    source.close()
    out = engine.run(root, owner, freq, pack)
    assert NOUN_MODEL in out['scenario_outcomes']['held']
    assert DIRECT_MODEL not in out['scenario_outcomes']['held']
    out['identity'][0]['frozen_gloss'] = GLOSS
    out['identity'][0]['frozen_locator'] = archive['locator']
    out['scope_ceiling'] = next(x['updated_F_upper'] for x in engine.rows(root/'remaining.jsonl.gz') if x['id']==SCOPE)
    out.pop('historical_primary_references', None)
    out['sources'] = {
        'Guillaume French exact nomenclature': {
            'url': 'https://cnum.cnam.fr/pgi/redir.php?ident=8SAR456&onglet=c',
            'locator': 'Cnum 8SAR456, Les rayons X et la photographie à travers les corps opaques, 1896, §9, printed p.26, image view 35, OCR lines 488–489',
            'reading': 'Guillaume attributes the named category phénomènes luminescents to E. Wiedemann, then uses corps luminescent in the exact scientific sense.',
        },
        'Wiedemann German primary 1888': {'url':'https://doi.org/10.1002/andp.18882700703','reading':'German paper establishes the exact technical adjectival and substantival stems in the donor, not a unique French derivational mechanism.'},
        'Usito exact French adjective': {'url':'https://usito.usherbrooke.ca/d%C3%A9finitions/luminescent','reading':'Dated from the 1889 Journal de Physique; direct adaptation of Wiedemann’s scientific adjective on Latin lumin- plus -escent.'},
        'Usito exact French noun': {'url':'https://usito.usherbrooke.ca/d%C3%A9finitions/luminescence','reading':'Dated 1888; earlier independently reported French noun keeps -escence then adjective viable.'},
        'TLFi competing French adjective': {'url':'https://www.cnrtl.fr/etymologie/luminescent','reading':'Derivation from luminescence. Its cited 1907 attestation is not earliest given the contemporary CNAM document.'},
        '1889 source discovery only': {'url':'https://books.google.bj/books?hl=fr&id=NFmqAAAAIAAJ&pg=PA182','locator':'Journal de Physique Théorique et Appliquée, 2e série, t. VIII, p.182ff; distinct similarly indexed 1889 notice p.482ff not conflated','reading':'Table of contents identifies a French Wiedemann report, not yet page text; not treated as lexical proof.'},
    }
    out['claim'] = ('French scientific usage and explicit named-category attribution are directly attested by Guillaume. '
                    'This strengthens Wiedemann transmission; it does not prove that the already attested French noun played no role. '
                    'Both models remain conditional. The alternate -escent identifier is not an applied model. '
                    'No membership, A, frequency input, association or protected decision is changed.')
    out['ranking_input_snapshot'] = root.name
    return out

if __name__ == '__main__':
    root, owner, freq, pack, outfile = map(Path, sys.argv[1:])
    x = replay(root, owner, freq, pack)
    outfile.write_bytes(gzip.compress((json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode(),mtime=0))
