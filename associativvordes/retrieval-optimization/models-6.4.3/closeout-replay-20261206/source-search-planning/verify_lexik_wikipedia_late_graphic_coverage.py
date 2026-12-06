"""Reopen the publication containing the exact approved LeXiK lemma edition."""
import csv
import gzip
import hashlib
import io
from pathlib import Path
import sys
import zipfile
from restore_stage643_locked_projection import canon,require,sha

def verify(raw):
    zip_pin='30e9a320fecdddd4e1c533c58764243dbba8e097e3c438ab63186f298ec877db'
    form_pin='43df3316f4efb4b4192bbd04e15a2abf647b92839313132ffac470008f1bdf6d'
    lemma_pin='a4ed2ad413883f1adc116fd99cabc1dc64568deed8e096247dbe749d6e819c23'
    require(sha(raw)==zip_pin,'incorrect publisher release')
    with zipfile.ZipFile(raw) as z:
        prefix='LeXiK-1.0/'
        names={'corporaliser#VERB':39,'supposable#ADJ':2}
        data={k:[] for k in names}
        for name,pin in [('lexik_lemmes.tsv.gz',lemma_pin),('lexik_formes_mots.tsv.gz',form_pin)]:
            with z.open(prefix+name) as f:
                require(hashlib.file_digest(f,'sha256').hexdigest()==pin,'incorrect model-source member')
        with io.TextIOWrapper(gzip.GzipFile(fileobj=z.open(prefix+'lexik_formes_mots.tsv.gz')),
                              encoding='utf8',newline='') as f:
            for i,r in enumerate(csv.DictReader(f,delimiter='\t',quoting=csv.QUOTE_NONE),2):
                k=r['id_lemme']
                if k in data:
                    data[k].append(dict(line=i,spelling=r['ortho'],pos=r['upos'],graph_IPM=r['freq_wikipedia'] or None,
                        analysis_parts=r['parts_wikipedia'] or None))
        require(all(len(data[k])==n==len({r['spelling'] for r in data[k]}) and all(r['graph_IPM'] is None for r in data[k])
                    for k,n in names.items()),'publisher graphic observations changed')
    return dict(schema='stage643-fr-exact-lexik-original-graph-coverage/1',
        archive_url='https://lexique.lectura.world/telechargements/lexik/LeXiK-1.0.zip',
        publisher_archive_sha256=zip_pin,approved_lemma_member_sha256=lemma_pin,
        original_graph_member_sha256=form_pin,
        method_documentation='https://lexique.lectura.world/documentation',
        current_index_sha256='a8ad9f9a6ad32dbb66557187ae67063b5690fcd86f07d40fc00535efdb2c9750',
        original_exact_lexeme_form_rows=data,
        actual_missing_original_proof='Printed cells are empty for every targeted form. This is not a numeric zero, proof of exhaustive coverage of the modeled candidate, or an authorized cutoff. Form counts from raw matching Wikipedia edition or an explicit source omission rule remain necessary.',
        new_dominance_proofs=0,new_source_points=0,frequency_mutations=0,stage_completed=False)

if __name__=='__main__':
    raw,out=map(Path,sys.argv[1:])
    out.write_bytes(gzip.compress((canon(verify(raw))+'\n').encode(),mtime=0))
