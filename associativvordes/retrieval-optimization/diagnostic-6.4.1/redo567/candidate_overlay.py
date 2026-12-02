"""Read the immutable 6.4.1 article-local spelling route sidecar.

This module cannot create or modify any lexical membership, sense, role, model,
frequency, or prior decision. It loads only candidate hypotheses, with provenance.
"""
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile

ARCHIVE_SHA256 = 'b5dab0b34de2816515d6519df1955889d21707c9f2fda8b3e03ae0510e20befc'
ROUTES_SHA256 = 'e82fcc827950bce9ef650a0bbfb2f75c91730b0266d6946a60a851cbfdacb9bb'
LANGUAGES = frozenset(('de', 'en', 'es', 'fr', 'it', 'ru'))


def load_candidate_overlay(path):
    path = Path(path)
    with path.open('rb') as f:
        if hashlib.file_digest(f, 'sha256').hexdigest() != ARCHIVE_SHA256:
            raise ValueError('Stage 6.4.1 archive SHA-256 mismatch')
    with ZipFile(path) as archive:
        receipt = json.loads(archive.read('final/receipt.json'))
        content = archive.read('final/candidate-routes.jsonl')
    if (hashlib.sha256(content).hexdigest() != ROUTES_SHA256 or
            receipt['output_pins']['candidate-routes.jsonl'] != ROUTES_SHA256 or
            receipt['scientific_memberships_added'] != 0 or receipt['production_changed']):
        raise ValueError('Stage 6.4.1 candidate receipt mismatch')
    result = {}
    for row in map(json.loads, content.splitlines()):
        key = (row['query'], row['language'], row['word'])
        if (key in result or not isinstance(row['query'], str) or not row['query'] or
                row['language'] not in LANGUAGES or not row['word'] or
                row['status'] != 'candidate_only' or not row['witnesses']):
            raise ValueError(f'Unexpected candidate scope: {key}')
        if any(not w.get('source', {}).get('sha256') or not w.get('path') or
               not isinstance(w.get('template_slot'), int) or w['template_slot'] < 0
               for w in row['witnesses']):
            raise ValueError(f'Missing source witness: {key}')
        result[key] = row
    if len(result) != receipt['retained_union_pairs'] or len(result) != 144:
        raise ValueError('Stage 6.4.1 candidate census mismatch')
    return result


def attach_candidate(result, overlay, query, language, word):
    """Append a candidate field without mutating the existing authority result."""
    if overlay is None:
        return result
    return {**result, 'article_local_spelling_candidate': overlay.get((query, language, word))}
