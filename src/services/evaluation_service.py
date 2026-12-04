import importlib.util

from src.eval.dataset import EVAL_ROOT, load_dataset, safe_dataset_path
from src.eval.embed import embed_dataset
from src.eval.metrics import (
    equal_error_rate,
    far_frr_curve,
    identification,
    pair_scores,
    recommend_thresholds,
)
from src.services.errors import ServiceError
from src.services.face_encoder import get_encoder_by_name
from src.utils import config


def list_datasets() -> list[str]:
    """List valid dataset subfolder names inside data/eval/."""
    if not EVAL_ROOT.is_dir():
        return []
    return sorted(
        p.name
        for p in EVAL_ROOT.iterdir()
        if p.is_dir() and not p.is_symlink() and not p.name.startswith(".")
    )


def available_encoders() -> list[str]:
    """Return encoder names whose underlying package can be loaded."""
    encoders = []
    if importlib.util.find_spec("insightface") is not None:
        encoders.append("insightface")
    if importlib.util.find_spec("face_recognition") is not None:
        encoders.append("dlib")
    if config.ENCODER_BACKEND == "fake":
        encoders.append("fake")
    return encoders


def run_evaluation(dataset_name: str, encoder_name: str) -> dict:
    """Embed dataset, compute verification & identification metrics, return JSON-safe dict."""
    folder = safe_dataset_path(dataset_name)
    dataset = load_dataset(folder)
    encoder = get_encoder_by_name(encoder_name)
    embs, stats = embed_dataset(encoder, encoder_name, dataset)
    if len(embs) < 2:
        raise ServiceError("Need at least 2 people with detected faces to evaluate")

    genuine, impostor = pair_scores(embs)
    curve = far_frr_curve(genuine, impostor)
    eer, eer_threshold = equal_error_rate(curve)
    recs = recommend_thresholds(curve)

    id_by_threshold = {}
    for t in curve["thresholds"]:
        id_by_threshold[f"{t:.2f}"] = identification(embs, k_enroll=3, threshold=t)

    default_key = f"{config.HIGH_THRESHOLD:.2f}"
    default_id = id_by_threshold.get(
        default_key, identification(embs, k_enroll=3, threshold=config.HIGH_THRESHOLD)
    )

    return {
        "dataset": dataset_name,
        "encoder": encoder_name,
        "dim": encoder.dim,
        "people_count": len(embs),
        "stats": stats,
        "genuine_pairs": int(len(genuine)),
        "impostor_pairs": int(len(impostor)),
        "eer": eer,
        "eer_threshold": eer_threshold,
        "curve": curve,
        "recommendations": recs,
        "identification_default": default_id,
        "identification_by_threshold": id_by_threshold,
    }
