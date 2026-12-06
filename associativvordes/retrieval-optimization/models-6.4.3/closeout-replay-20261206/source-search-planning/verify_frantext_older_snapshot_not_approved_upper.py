"""Audit whether the public older Frantext token table can be used as an upper.

This is a non-transfer receipt, not a proof of absence from an approved corpus.
"""
from collections import Counter
import csv
from decimal import Decimal
import gzip
from pathlib import Path
import re
import sys
from restore_stage643_locked_projection import require,sha,canon

def verify(raw,books):
    h1='8a90c8f6581c5059d64d3e0432eaf6e6b32255f90a38eb5f0b180ab782704c3b'
    h2='637ba37a767a66679c48371d673ece50cbf541b49a4e40e598963d4f3fbce52b'
    require(sha(raw)==h1 and sha(books)==h2,'wrong compared public / approved editions')
    counts=Counter(); n=0; malformed=[]
    with raw.open(encoding='utf-8',newline='') as f:
        for i,row in enumerate(csv.DictReader(f,delimiter='\t',quoting=csv.QUOTE_NONE),2):
            c=row['count'] or ''
            if not re.fullmatch('[0-9]+',c):
                malformed.append([i,row['item'],row['count']])
                continue
            counts[row['item'].casefold()]+=int(c);n+=1
    witnesses=[]
    with books.open(encoding='utf-8',newline='') as f:
        for i,row in enumerate(csv.DictReader(f,delimiter='\t',quoting=csv.QUOTE_NONE),2):
            w=row['ortho']
            if not re.fullmatch('[a-z]{3,}',w) or row['nbhomogr']!='1': continue
            # Deliberately round down with a full centi-IPM slack and the lower
            # documented denominator. This only tests the proposed count transfer.
            rate=Decimal(row['freqlivres'])
            expected_lower=int(max(rate-Decimal('.01'),0)*Decimal('14.7'))
            if expected_lower>max(20,counts[w]):
                witnesses.append(dict(literal=w,books_line=i,published_books_IPM=str(rate),
                    conservative_books_count_lower=expected_lower,public_other_edition_count=counts[w]))
    witnesses.sort(key=lambda q:(-(q['conservative_books_count_lower']-q['public_other_edition_count']),q['literal']))
    require(witnesses and witnesses[0]['literal']=='steppe','transfer-control set changed')
    return dict(schema='stage643-fr-older-public-book-source-nontransfer/1',
      current_index_sha256='a8ad9f9a6ad32dbb66557187ae67063b5690fcd86f07d40fc00535efdb2c9750',
      public_token_table={'uri':'https://www.lexique.org/databases/Frantext/Frantext.tsv','sha256':h1,
         'published_metadata':'https://github.com/chrplr/openlexicon/blob/master/datasets-info/Frantext/README-Frantext.md',
         'published_descriptor':'Frantext queried April 2000, different declared corpus size', 'numeric_rows':n,
         'sum_of_numeric_counts':sum(counts.values()),'malformed_or_empty_rows':malformed,
         'literal_casefolded_counts_other_edition_only':{w:counts[w] for w in ('traict','traicts','flotte','flottes','renégation')}},
      approved_lexique_books={'sha256':h2,'documentation':'https://www.lexique.org/databases/Lexique382/Manuel_Lexique3.html',
         'publisher_describes':'218 novels; 14.7 million items, lemma normalization divides raw counts by 14.8 million'},
      legacy_publisher_endpoints_checked={'https://www.lexique.org/public/FreqFrant.php':'HTTP 404',
                                          'https://www.lexique.org/moteur/':'HTTP 404'},
      simple_literal_controls_showing_nontransferability=len(witnesses),
      controls=witnesses[:12], exact_missing_source='Complete raw counts for the same approved collection or proven publisher ceiling for exact old traict forms',
      proposition_defeated='Do not use the older public token table as a monotone raw ceiling on the approved Lexique books corpus without new exact corpus inclusion and normalization proof. Even if subset inclusion existed, the literal counts do not validate direct transfer.',
      new_source_points=0, new_intervals=0, catalogue_or_membership_mutations=0, stage_completed=False)

if __name__=='__main__':
    raw,books,out=map(Path,sys.argv[1:])
    result=verify(raw,books)
    out.write_bytes(gzip.compress((canon(result)+'\n').encode(),mtime=0))
