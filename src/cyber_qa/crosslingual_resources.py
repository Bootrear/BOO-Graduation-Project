"""Upstream Hugging Face pinned-revision LFS metadata access."""

import json
import re
import time
import urllib.request
from urllib.error import URLError


def upstream_manifest(model_id: str, revision: str, *, opener=urllib.request.urlopen) -> dict:
    if not re.fullmatch(r"[0-9a-f]{40}", revision):
        raise ValueError("model revision must be an immutable commit hash")
    url = f"https://huggingface.co/api/models/{model_id}/revision/{revision}?blobs=true"
    info = None
    for attempt in range(3):
        try:
            with opener(url, timeout=30) as response:
                info = json.load(response)
            break
        except (URLError, TimeoutError, ConnectionError, OSError):
            if attempt == 2:
                raise
            time.sleep(0.5 * (attempt + 1))
    if info is None:
        raise ValueError("upstream returned no model metadata")
    if info.get("id") != model_id or info.get("sha") != revision:
        raise ValueError("upstream model identity or revision mismatch")
    files, git_files = [], []
    for item in info.get("siblings", []):
        lfs = item.get("lfs")
        if lfs is None:
            blob = item.get("blobId")
            if isinstance(blob, str) and re.fullmatch(r"[0-9a-f]{40}", blob):
                git_files.append({"path": item["rfilename"], "blob_sha1": blob,
                                  "size": item.get("size")})
            continue
        size, digest = lfs.get("size"), lfs.get("sha256")
        if (type(size) is not int or size <= 0 or item.get("size") != size
                or not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest)):
            raise ValueError(f"invalid upstream LFS metadata: {item.get('rfilename')}")
        files.append({"path": item["rfilename"], "size": size, "sha256": digest})
    if not files:
        raise ValueError("upstream revision has no LFS files")
    return {"model_id": model_id, "revision": revision, "lfs_files": files, "git_files": git_files,
            "lfs_bytes": sum(item["size"] for item in files)}
