V85 exact page deltas from V52, each independently reconstructed and compared.
1. Verify the input V52 pair against v52-recovery/*.restore.json and the base SHA in this directory's create receipts.
2. Run sha256sum -c SHA256SUMS.
3. cat LANE.delta.gz.part* > LANE.delta.gz
4. python3 replay_national_sqlite_page_delta.py restore ORIGINAL_V52.sqlite NEW_V85.sqlite LANE.delta.gz --expected-delta-sha256 DELTA_SHA
   Replace the uppercase names and SHA from the corresponding lane's receipt.
The restored file must match V85 exactly. Original databases and proof ledgers are not altered.
