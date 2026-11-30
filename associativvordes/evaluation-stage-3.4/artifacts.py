"""Durable immutable reports and content-addressed capture checkpoints."""
import os
import tempfile
from pathlib import Path

from inputs import canonical, digest, read


def atomic(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as file:
        temporary = Path(file.name)
        file.write(data)
        file.flush()
        os.fsync(file.fileno())
    try:
        os.link(temporary, path)
    except FileExistsError:
        if path.read_bytes() != data:
            raise ValueError(f'refusing to overwrite immutable result {path.name}')
    finally:
        temporary.unlink()


def checkpoint(path):
    if not path.exists():
        return None
    value = read(path)
    if digest(canonical(value['data'])) != value['data_sha256']:
        raise ValueError('corrupt checkpoint')
    return value
