# Stage 6.4.1: repeated 567-scope audit and article-local candidate retrieval

The missing historical 567-record audit was redone from the locked retained source data, without relying on its lost results. The 567 exact development scopes include 555 of the original 800 gaps and 12 previously retrieved scopes. Scanned 87,671 distinct located source articles; 102 documented historical root heads/inflectional aliases were rebuilt from pinned historical articles. The all-800 diagnostic registry and all 567 individual rows, candidate witnesses, exact source pins, source slots, and experimental receipts are contained in redo567/verified.zip. The archive is byte-verified (SHA-256 b5dab0b34de2816515d6519df1955889d21707c9f2fda8b3e03ae0510e20befc).

The broad graph variants gave 6, 45, 49 and 58 newly covered non-excluded development spellings relative to the previous 6432/7108. Their candidate counts were 50, 121, 143 and 699 respectively. Because they can stitch title-only graph paths across different articles, they remain experiments. The retained article-local union gives 144 spelling pairs (140 registered-query pairs, plus four candidate pairs for the separately owner-authorized don scope), 117 initial-miss overlaps, 74 new non-excluded development spellings, and four hits on known excluded scopes. The last remain candidate-only and never change owner authority. The new layer uses complete explicit template paths in one article, retaining alternative terminal readings and historical language intermediates. It does not infer a canonical membership from spelling, gloss match, or an ancestry path alone. The extra 74 were inspected against their original worklist identities: 73 POS matches, 35 unique literal-gloss witness matches, 70 literal occurrences of the previously recorded corresponding form. Literal occurrence alone does not establish a non-deformed root boundary. Two of six proposed translation-based bindings were ambiguous within an article and are explicitly flagged; none automatically promotes a reading.

## Combined retrieval coverage
Original 6308/7108 (88.75%); before this run 6432/7108 (90.49%); now 6506/7108 (91.53%). These are development spelling and previously approved route counts, not independent recall or precision. The new search is measured on retained development-derived source caches, not a full raw dictionary rescan.

| Language | Original | Previous | Current |
| --- | ---: | ---: | ---: |
| de | 756/875 | 764/875 | 770/875 |
| en | 1519/1595 | 1536/1595 | 1541/1595 |
| es | 1093/1299 | 1108/1299 | 1151/1299 |
| fr | 1180/1249 | 1193/1249 | 1198/1249 |
| it | 1037/1301 | 1107/1301 | 1122/1301 |
| ru | 723/789 | 724/789 | 724/789 |

The 800 dispositions are 660 previous Stage 02 confirmations, 81 current owner routes, 13 later exclusions, 1 frequency-only hold, 45 provisional Stage 1.1 records. 545 of the 660 still lack a measured source search route. The provisional review contains 32 documented candidates, 3 forms/aliases, 8 open root boundaries, 1 unresolved language identity and 1 unresolved reading. All previous identifiers, sources and authority statuses stay intact. The original 543 unregistered development records remain outside this particular denominator.

## Verification and limitations
Re-run from locked inputs: all 13 output JSONL SHA-256 values were byte-identical across the two executions. Seven audit tests and two candidate-overlay tests passed locally. Retained-cache graph replay took 5.95 s / 231 MiB peak RSS; article-local pass 8.84 s / 909 MiB peak RSS. The original snapshot integrity was verified separately at the parent checkpoint. Run the experimental lookup with --article-local to expose the new candidate field. Existing scope resolution and decisions are not modified; production, quantitative criteria, models, frequencies and membership labels unchanged. No independent test labels used. All data and code are committed here. Full npm test and CI are configured for this exact revision, but acceptance requires a verified successful run. Full-source replay, independently measured linguistic false positives, and maximum achievable coverage remain unestablished. Do not mark the scientific stage as complete.
