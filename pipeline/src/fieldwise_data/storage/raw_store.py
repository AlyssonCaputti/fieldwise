import json
import re
from datetime import datetime
from pathlib import Path

from fieldwise_data.sources.base import RawAsset

# A chave vira nome de arquivo, então eu barro qualquer coisa que saia da pasta.
SAFE_NAME_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
META_SUFFIX = ".meta.json"


class RawStore:
    """Guarda o bruto em <root>/<fonte>/<chave>, com um .meta.json da origem ao lado."""

    def __init__(self, root: Path) -> None:
        self.root = root

    def has(self, source: str, key: str) -> bool:
        content_path, meta_path = self._paths(source, key)
        return content_path.exists() and meta_path.exists()

    def save(self, asset: RawAsset) -> None:
        content_path, meta_path = self._paths(asset.source, asset.key)
        content_path.parent.mkdir(parents=True, exist_ok=True)
        content_path.write_bytes(asset.content)
        meta = {
            "url": asset.url,
            "retrieved_at": asset.retrieved_at.isoformat(),
            "metadata": dict(asset.metadata),
        }
        # Gravo o meta por último: sem ele não há cache, então download pela metade não vale.
        meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")

    def load(self, source: str, key: str) -> RawAsset:
        content_path, meta_path = self._paths(source, key)
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        return RawAsset(
            source=source,
            key=key,
            content=content_path.read_bytes(),
            url=str(meta["url"]),
            retrieved_at=datetime.fromisoformat(meta["retrieved_at"]),
            metadata={str(k): str(v) for k, v in meta["metadata"].items()},
        )

    def _paths(self, source: str, key: str) -> tuple[Path, Path]:
        for name in (source, key):
            if not SAFE_NAME_PATTERN.match(name):
                raise ValueError(f"Nome inseguro para o cache: {name!r}")
        content_path = self.root / source / key
        return content_path, content_path.with_name(key + META_SUFFIX)
