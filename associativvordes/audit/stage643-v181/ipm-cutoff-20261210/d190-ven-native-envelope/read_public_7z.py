"""Stream exactly one public 7z data member with libarchive; never extract paths."""
from ctypes import CDLL,c_char_p,c_int,c_size_t,c_ssize_t,c_void_p,create_string_buffer,byref
from ctypes.util import find_library
from pathlib import Path
import os
import sys

def member_bytes(path,expected=None):
    l=CDLL(find_library("archive") or "libarchive.so.13")
    signatures={
      "archive_read_new":(c_void_p,()),"archive_read_support_format_7zip":(c_int,(c_void_p,)),
      "archive_read_open_filename":(c_int,(c_void_p,c_char_p,c_size_t)),
      "archive_read_next_header":(c_int,(c_void_p,c_void_p)),"archive_entry_pathname":(c_char_p,(c_void_p,)),
      "archive_read_data":(c_ssize_t,(c_void_p,c_void_p,c_size_t)),
      "archive_error_string":(c_char_p,(c_void_p,)),"archive_read_free":(c_int,(c_void_p,))
    }
    for k,(restype,args) in signatures.items():
        x=getattr(l,k);x.restype=restype;x.argtypes=args
    arc=l.archive_read_new()
    if not arc:raise MemoryError("libarchive init")
    def check(v):
        if v<0:raise ValueError(l.archive_error_string(arc))
        return v
    try:
        check(l.archive_read_support_format_7zip(arc))
        check(l.archive_read_open_filename(arc,os.fsencode(path),262144))
        e=c_void_p();z=check(l.archive_read_next_header(arc,byref(e)))
        if z:raise ValueError("no sole member header")
        name=os.fsdecode(l.archive_entry_pathname(e))
        if expected is not None and name!=expected:raise ValueError("unexpected data member "+name)
        buf=create_string_buffer(262144)
        while (n:=check(l.archive_read_data(arc,buf,len(buf)))):
            yield buf.raw[:n]
        if check(l.archive_read_next_header(arc,byref(e)))!=1:raise ValueError("multiple members")
    finally:
        l.archive_read_free(arc)

if __name__=="__main__":
    for chunk in member_bytes(Path(sys.argv[1]),sys.argv[2] if len(sys.argv)>2 else None):
        sys.stdout.buffer.write(chunk)
