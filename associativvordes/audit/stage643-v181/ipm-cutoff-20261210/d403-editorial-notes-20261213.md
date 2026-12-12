# D403N — three editorial notes on frozen senses

This append-only review records corrected interpretations of three exact national
scope rows. It is not a replay input or a change to the original glosses,
model assignments, memberships, exclusions, source observations, frequencies,
representatives, or production index. The checked baseline is D403N
`9e0e5c8cde379d98938f00222ff68ad0eff2936b`, as incorporated into the
unified snapshot at `88686291c26c98617abb13f401394843a194f08f`.
Exact coordinates below are scoped to that national view, not to an arbitrary
same-spelling entry or an unrelated namespace.

## EN effective — #44349:5 (FAC)

**Corrected reading:** Said of a group action in which the identity is the
only group element that fixes every point. It is not required that every
nonidentity element move every point; that stronger property is freeness.
The frozen wording fails to except the identity.

**Sense evidence:** [Getz and Goresky, Appendix B.1, pp. 176–177](https://www.math.ias.edu/~goresky/pdf/Master.pdf#page=184)
excepts the identity and distinguishes effectiveness from freeness.

**Formation check:** The technical usage is the adjective *effective*, not a
new suffixation or a distinct word. The [Oxford etymology](https://www.oxfordlearnersdictionaries.com/definition/english/effective)
documents Latin *effectivus* from *efficere* (ex- + *facere*); the general
lemma history does not itself assign this exact scope to a recorded head.
The existing development candidate is
`stage643:development-model:fac:en:latin-pivot:effectivus` (D335 continuation,
#44349:0–3). No recorded head edge was found for #44349:5 itself in the
checked D403 comparison. The same formation is supported for the corrected
technical reading; the proposed link is recorded here, not applied.

## DE kontextsensitiv — #110454:3 (TEX)

**Corrected reading:** *Eine kontextsensitive Sprache ist eine Sprache, die
durch eine kontextsensitive Grammatik erzeugt werden kann.* The frozen
definition uses *kontextfrei* where the Type 1 class is meant. Being
context-free is sufficient under the usual convention, but not necessary.

**Sense evidence:** [Chomsky, 1959, pp. 143, 146–148](https://doi.org/10.1016/S0019-9958(59)90362-6)
separates Types 1 and 2; [Rote, Freie Universität Berlin](https://page.mi.fu-berlin.de/rote/Lere/Grundlagen-der-theoretischen-Informatik-SS2021-Inhaltsverzeichnis.html)
documents the German terminology and the inclusion.

**Formation check:** The relevant TEX component is *Kontext*, not the final
adjective *sensitiv*. [Duden, Kontext](https://www.duden.de/rechtschreibung/Kontext)
documents Latin *contextus* / *contexere* from *texere*; the new technical
interpretation adds no new TEX formation element. The candidate supported by this inherited *con-* component is
`stage643:model:tex:de:prefix:together:con`, also the existing D403 rank
comparator. German compounding or calquing of the technical expression would
preserve the same component. The comparator itself is not a model binding.

## DE Mirakelfrucht — #578819:0 (MIR)

**Corrected reading:** *Synsepalum dulcificum*, ein Sapotengewächs
(Sapotaceae) mit roten, ovalen Früchten, deren Miraculin saure Speisen für
eine gewisse Zeit süß erscheinen lässt. This note preserves the plant
referent of the frozen row. It does not merge the plant with a fruit-only
sense. *Heidekrautgewächs* (Ericaceae) is the family error.

**Sense evidence:** [Royal Botanic Gardens, Kew](https://powo.science.kew.org/taxon/urn:lsid:ipni.org:names:789924-1)
identifies the species and family; [Biologie in unserer Zeit](https://www.biuz.de/index.php/biuz/article/download/4876/4562/22747#page=1)
connects the German name to the species and its fruit.

**Formation check:** *Mirakel* is the MIR component of *Mirakel + Frucht*.
[Duden, Mirakel](https://www.duden.de/rechtschreibung/Mirakel) directly
documents Latin *miraculum* (from *mirari*). The taxonomic correction
does not alter the component or add a new MIR model. The [Botanical Garden of the University of Bern](https://www.boga.unibe.ch/der_garten/bluehende_pflanzenvielfalt/2023/index_ger.html)
explicitly connects the name to *Wunder*, in its November species note. The
candidate for the preserved *Mirakel* anchor is
`stage643:model:mir:de:latin-pivot:miraculum`, also the D403 comparator.
The evidence does not require resolving independent compounding versus a calque.

## Disposition

These notes verify the editorial readings and document model candidates.
A frequency-bound comparator is not an applied model assignment. No exact
row was promoted or removed, and the 25 unresolved exact-scope rows of the
national snapshot are unchanged. The unified SQLite file is untouched.
