"""Content-addressed object store (local folder now; MinIO/S3 adapter deferred, same interface)."""
import hashlib
from pathlib import Path


class LocalObjectStore:
    def __init__(self, root: Path):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)

    def put(self, data: bytes) -> str:
        key = hashlib.sha256(data).hexdigest()
        path = self.root / key[:2] / key
        if not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        return key

    def get(self, key: str) -> bytes:
        return (self.root / key[:2] / key).read_bytes()

    def exists(self, key: str) -> bool:
        return (self.root / key[:2] / key).exists()
