from pathlib import Path

from src.services.errors import ServiceError

EVAL_ROOT = Path("data/eval")
MAX_PEOPLE = 50
MAX_IMAGES_PER_PERSON = 20
MIN_IMAGES_PER_PERSON = 2
_IMAGE_EXTS = {".jpg", ".jpeg", ".png"}


def safe_dataset_path(name: str, root: Path = EVAL_ROOT) -> Path:
    """Resolve a dataset subfolder inside root, rejecting path traversal."""
    cleaned = (name or "").strip()
    if not cleaned or cleaned in (".", "..") or "/" in cleaned or "\\" in cleaned:
        raise ServiceError("Invalid dataset name")

    base = root.resolve()
    candidate = (base / cleaned).resolve()
    if candidate.parent != base or not candidate.is_dir():
        raise ServiceError("Dataset folder not found")
    return candidate


def load_dataset(root: Path) -> dict[str, list[Path]]:
    """Load labeled person folders from root, enforcing size and symlink rules."""
    base = root.resolve()
    if not base.is_dir():
        raise ServiceError("Dataset folder not found")

    dataset: dict[str, list[Path]] = {}
    for person_dir in sorted(base.iterdir(), key=lambda p: p.name):
        if person_dir.is_symlink() or not person_dir.is_dir():
            continue
        if person_dir.resolve().parent != base:
            continue

        images = []
        for item in sorted(person_dir.iterdir(), key=lambda p: p.name):
            if item.is_symlink() or not item.is_file():
                continue
            if item.suffix.lower() not in _IMAGE_EXTS:
                continue
            if item.resolve().parent != person_dir.resolve():
                continue
            images.append(item)
            if len(images) >= MAX_IMAGES_PER_PERSON:
                break

        if len(images) >= MIN_IMAGES_PER_PERSON:
            dataset[person_dir.name] = images
        if len(dataset) >= MAX_PEOPLE:
            break

    if not dataset:
        raise ServiceError("No valid person folders found (need at least 2 images per person)")
    return dataset
