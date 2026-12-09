# Exact original V181 backup

This directory contains the complete, byte-exact historical SQLite V181 (less lane), compressed with Zstandard and split into three ordered binary parts. It is not a new index release.

From this directory:

```sh
sha256sum -c SHA256SUMS
cat V181.sqlite.zst.part-* > V181.sqlite.zst
echo 'e1cc60e569562e0bc552bef8739fde2e2a6d91a23f6a7ec46e31ecab8f0cd309  V181.sqlite.zst' | sha256sum -c -
zstd -d V181.sqlite.zst -o V181.sqlite
echo '79d722a6206626f1e1b0ede9cea15f09fe8540ab27a557366f1b5e65b088a0ff  V181.sqlite' | sha256sum -c -
```

The publication independently verifies archive and decompressed SHA-256, SQLite integrity and foreign keys, and core table counts. No production changes or new IPM decisions.
