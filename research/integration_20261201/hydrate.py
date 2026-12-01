"""Restore compressed own-experiment inputs with exact SHA-256 verification."""
import gzip,hashlib,json
from pathlib import Path
P=Path(__file__).parent
manifest=json.loads((P/'checkpoint_manifest.json').read_text())
for rec in manifest['files']:
    source=P/rec['archive'];compressed=source.read_bytes()
    assert hashlib.sha256(compressed).hexdigest()==rec['archive_sha256']
    data=gzip.decompress(compressed);assert hashlib.sha256(data).hexdigest()==rec['sha256']
    dest=P/rec['path'];dest.parent.mkdir(exist_ok=True,parents=True)
    if dest.exists():assert hashlib.sha256(dest.read_bytes()).hexdigest()==rec['sha256']
    else:dest.write_bytes(data)
print('verified/restored',len(manifest['files']),'files')
