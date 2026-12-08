"""Admit exact conditional formation evidence, without adding membership or changing rank."""
import argparse,collections,gzip,hashlib,itertools,json,re,shutil,sqlite3
from pathlib import Path
BASE='e7d9718615a99f38094cb182ba944d1998cbc86dede0e98b5e4f9fbe14d7c8b1'
QUEUE='13c9dcbeba6cebe56ca3fbf37c494a0f12f0f24a4805ccc86ef1f1d0b413974b'
METH='2870f54af9ace3200707fa967fe99b040da825e9eb5dbbeeb6db15b5022a3d4c'
T='stage643_conditional_exact_quantified_domain_heads_20261208'
def J(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def H(x):return hashlib.sha256(J(x).encode()).hexdigest()
def sha(p):
 with open(p,'rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
def req(ok,s):
 if not ok:raise ValueError(s)
def ro(p):return Path(p).resolve().as_uri()+'?immutable=1'
