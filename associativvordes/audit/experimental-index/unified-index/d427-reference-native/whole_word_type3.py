"""Apply the existing D427 whole-word comparison to a reviewed lexical panel."""

import ast
import re
import unicodedata
from pathlib import Path


# R29 is an archived SQLite replay whose top-level code cannot be imported.
source = ast.parse(Path(__file__).with_name('r29_sense_routes.py').read_text(encoding='utf-8'))
comparison = ast.Module(body=[node for node in source.body if isinstance(node, ast.FunctionDef)
                              and node.name in ('norm', 'calc')], type_ignores=[])
exec(compile(comparison, 'r29_sense_routes.py', 'exec'))


def assess(panel, target, languages):
    if panel['target'] != target:
        raise ValueError('whole-word evidence refers to another target')
    pos = panel['pos']
    if not pos or not panel['ref']:
        raise ValueError('whole-word panel needs a part of speech and a source')
    forms = panel['forms']
    eligible = [row for row in forms if row['lang'] in languages
                and row['target'] == target and row['pos'] == pos
                and row['exact_meaning'] is True and row['ref'] and norm(row['word'])]
    anchors = sorted({row['word'] for row in eligible})
    votes = {anchor: sorted({row['lang'] for row in eligible if calc(anchor, row['word'])[2]})
             for anchor in anchors}
    maximum = max(map(len, votes.values()), default=0)
    return {'votes_by_anchor': votes, 'maximum': maximum, 'confirmed': maximum >= 5}
