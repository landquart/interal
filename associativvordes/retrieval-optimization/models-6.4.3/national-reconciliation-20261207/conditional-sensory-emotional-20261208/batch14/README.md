## Exact archived comparison reconciliation
Use Python 3.13/SQLite 3.46.1. Pass batch13's exact SQLite and generated
intermediate queue to reconcile.py via --base and --queue, and the original
v163/integrate163.py from the national reconciliation V163 replay package
via --v163-script. Set --output and --audit to the generated database.
Use this audit with queue_after.py on the same initial queue. The original
ranking procedure is verified by file digest. Model-level source evidence
and restored frequency intervals are recorded for each of the two exact
source senses; any other reading or conversion remains out of scope.
