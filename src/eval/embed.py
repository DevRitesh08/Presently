import hashlib
from pathlib import Path

import numpy as np

from src.services.face_encoder.base import FaceEncoder
from src.utils.images import to_rgb_array

CACHE_ROOT = Path("data/eval_cache")


def cache_key(encoder_name: str, dataset: dict[str, list[Path]]) -> str:
    """Build a short hash from encoder name and image paths, sizes, and mtimes."""
    h = hashlib.sha256()
    h.update(encoder_name.encode("utf-8"))
    for person_id in sorted(dataset.keys()):
        for path in dataset[person_id]:
            st = path.stat()
            line = f"{person_id}|{path.resolve()}|{st.st_size}|{st.st_mtime_ns}\n"
            h.update(line.encode("utf-8"))
    return h.hexdigest()[:16]


def _largest_face(faces):
    return max(faces, key=lambda f: max(0, f.box[2] - f.box[0]) * max(0, f.box[3] - f.box[1]))


def embed_dataset(
    encoder: FaceEncoder,
    encoder_name: str,
    dataset: dict[str, list[Path]],
    cache_dir: Path = CACHE_ROOT,
) -> tuple[dict[str, np.ndarray], dict]:
    """Compute or load cached unit embeddings for each person in dataset."""
    key = cache_key(encoder_name, dataset)
    cache_path = cache_dir / f"{encoder_name}_{key}.npz"
    if cache_path.is_file():
        data = np.load(cache_path, allow_pickle=False)
        stats_arr = data["__stats__"]
        stats = {
            "images_total": int(stats_arr[0]),
            "images_used": int(stats_arr[1]),
            "images_skipped": int(stats_arr[2]),
        }
        embs = {k: data[k] for k in data.files if k != "__stats__"}
        return embs, stats

    embs: dict[str, np.ndarray] = {}
    images_total = 0
    images_used = 0
    images_skipped = 0

    for person_id in sorted(dataset.keys()):
        vecs = []
        for path in dataset[person_id]:
            images_total += 1
            rgb = to_rgb_array(path)
            faces = encoder.detect(rgb)
            if not faces:
                images_skipped += 1
                continue
            face = _largest_face(faces)
            vec = np.asarray(face.embedding, dtype=np.float32)
            norm = float(np.linalg.norm(vec))
            if norm == 0.0:
                images_skipped += 1
                continue
            vecs.append(vec / norm)
            images_used += 1
        if len(vecs) >= 2:
            embs[person_id] = np.stack(vecs).astype(np.float32)

    stats = {
        "images_total": images_total,
        "images_used": images_used,
        "images_skipped": images_skipped,
    }
    cache_dir.mkdir(parents=True, exist_ok=True)
    save_payload: dict[str, np.ndarray] = dict(embs)
    save_payload["__stats__"] = np.asarray(
        [images_total, images_used, images_skipped], dtype=np.int64
    )
    np.savez(cache_path, **save_payload)
    return embs, stats
