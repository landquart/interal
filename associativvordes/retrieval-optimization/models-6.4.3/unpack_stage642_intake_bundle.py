"""Verify and unpack the frozen Stage 6.4.2 development packet."""
import hashlib, io, json, pathlib, tarfile
HERE = pathlib.Path(__file__).resolve().parent
P = HERE / 'intake-publication'
def sha(data):
    return hashlib.sha256(data).hexdigest()
def require(value, message):
    if not value:
        raise ValueError(message)
def main():
    m = json.loads((P / 'stage642-intake-bundle-manifest.json').read_text())
    require(m['schema'] == 'stage642-publication/1', 'schema')
    chunks = []
    for part in m['parts']:
        name = part['name']
        require(pathlib.Path(name).name == name, 'invalid part name')
        b = (P / name).read_bytes()
        require(len(b) == part['bytes'] and sha(b) == part['sha256'], name)
        chunks.append(b)
    data = b''.join(chunks)
    require(len(data) == m['archive_bytes'] and sha(data) == m['archive_sha256'], 'archive digest')
    files = {}
    with tarfile.open(fileobj=io.BytesIO(data), mode='r:xz') as t:
        for member in t:
            path = pathlib.PurePosixPath(member.name)
            require(member.isfile() and not path.is_absolute() and '..' not in path.parts, 'unsafe archive path')
            require(member.name in m['files'] and member.name not in files, 'unexpected or repeated file')
            b = t.extractfile(member).read()
            require(sha(b) == m['files'][member.name], member.name)
            files[member.name] = b
    require(set(files) == set(m['files']), 'missing files')
    for name, b in files.items():
        dest = HERE / name
        require(dest.resolve().is_relative_to(HERE), 'unsafe destination')
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(b)
    print(f'Verified and unpacked {len(files)} frozen files.')
if __name__ == '__main__':
    main()
