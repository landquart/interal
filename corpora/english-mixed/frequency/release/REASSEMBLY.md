# Reassemble the checked English mixed frequency archive

From this directory:

```sh
cat archive/part-*.bin > Interal_EN_Mixed_English_Frequencies.zip
printf '85ff5cb324af319efbd7e1489c4bf9604229cb02ebc4c3f9cdb29b0ed139a6d8  Interal_EN_Mixed_English_Frequencies.zip\n' | sha256sum -c -
```

The archive contains aggregate results and QA. It is an experimental evaluation output, not a production deployment.
