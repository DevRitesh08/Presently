import numpy as np


def pair_scores(
    embs: dict[str, np.ndarray],
    max_impostors: int = 200_000,
    seed: int = 0,
) -> tuple[np.ndarray, np.ndarray]:
    """Compute genuine (same-person) and impostor (cross-person) cosine similarities."""
    people = sorted(embs.keys())
    genuine_chunks = []
    for pid in people:
        vecs = embs[pid]
        if len(vecs) < 2:
            continue
        sim = vecs @ vecs.T
        iu = np.triu_indices(len(vecs), k=1)
        genuine_chunks.append(sim[iu])

    genuine = (
        np.concatenate(genuine_chunks).astype(np.float32)
        if genuine_chunks
        else np.empty(0, dtype=np.float32)
    )

    if len(people) < 2:
        return genuine, np.empty(0, dtype=np.float32)

    all_vecs = np.concatenate([embs[p] for p in people], axis=0)
    owner_ids = np.concatenate(
        [np.full(len(embs[p]), idx, dtype=np.int32) for idx, p in enumerate(people)]
    )
    n = len(all_vecs)
    total_cross = sum(
        len(embs[people[i]]) * len(embs[people[j]])
        for i in range(len(people))
        for j in range(i + 1, len(people))
    )

    if total_cross <= max_impostors:
        impostor_chunks = []
        for i in range(len(people)):
            for j in range(i + 1, len(people)):
                block = embs[people[i]] @ embs[people[j]].T
                impostor_chunks.append(block.ravel())
        impostor = (
            np.concatenate(impostor_chunks).astype(np.float32)
            if impostor_chunks
            else np.empty(0, dtype=np.float32)
        )
        return genuine, impostor

    rng = np.random.default_rng(seed)
    sampled = []
    batch = min(max_impostors * 2, 100_000)
    while len(sampled) < max_impostors:
        a = rng.integers(0, n, size=batch)
        b = rng.integers(0, n, size=batch)
        mask = owner_ids[a] != owner_ids[b]
        if not np.any(mask):
            continue
        dots = np.sum(all_vecs[a[mask]] * all_vecs[b[mask]], axis=1)
        sampled.extend(dots.tolist())
    impostor = np.asarray(sampled[:max_impostors], dtype=np.float32)
    return genuine, impostor


def far_frr_curve(
    genuine: np.ndarray,
    impostor: np.ndarray,
    thresholds: np.ndarray | None = None,
) -> dict:
    """Compute FAR and FRR across threshold values."""
    if thresholds is None:
        thresholds = np.round(np.arange(0.20, 0.805, 0.01), 2)
    far = [float(np.mean(impostor >= t)) if len(impostor) else 0.0 for t in thresholds]
    frr = [float(np.mean(genuine < t)) if len(genuine) else 0.0 for t in thresholds]
    return {
        "thresholds": [float(t) for t in thresholds],
        "far": far,
        "frr": frr,
    }


def equal_error_rate(curve: dict) -> tuple[float, float]:
    """Return (eer, threshold) where |FAR - FRR| is smallest."""
    far = curve["far"]
    frr = curve["frr"]
    thresholds = curve["thresholds"]
    if not thresholds:
        return 0.0, 0.5
    idx = min(range(len(thresholds)), key=lambda i: abs(far[i] - frr[i]))
    eer = (far[idx] + frr[idx]) / 2.0
    return float(round(eer, 4)), float(thresholds[idx])


def identification(
    embs: dict[str, np.ndarray],
    k_enroll: int = 3,
    threshold: float = 0.50,
) -> dict:
    """Evaluate 1:N open-set identification using first k_enroll images as gallery."""
    eligible = [pid for pid in sorted(embs.keys()) if len(embs[pid]) > k_enroll]
    if not eligible:
        return {"labels": [], "matrix": [], "accuracy": 0.0, "unknown_rate": 0.0}

    labels = [f"p{idx + 1:02d}" for idx in range(len(eligible))]
    gallery = []
    for pid in eligible:
        mean_vec = embs[pid][:k_enroll].mean(axis=0)
        norm = float(np.linalg.norm(mean_vec))
        gallery.append(mean_vec / norm if norm > 0 else mean_vec)
    gallery_mat = np.stack(gallery).astype(np.float32)

    n_cls = len(eligible)
    matrix = np.zeros((n_cls, n_cls + 1), dtype=np.int32)  # last col = unknown
    correct = 0
    unknown = 0
    total = 0

    for true_idx, pid in enumerate(eligible):
        probes = embs[pid][k_enroll:]
        sims = probes @ gallery_mat.T
        best_idx = np.argmax(sims, axis=1)
        best_sim = sims[np.arange(len(probes)), best_idx]
        for pred_idx, score in zip(best_idx.tolist(), best_sim.tolist()):
            total += 1
            if score < threshold:
                matrix[true_idx, n_cls] += 1
                unknown += 1
            else:
                matrix[true_idx, pred_idx] += 1
                if pred_idx == true_idx:
                    correct += 1

    return {
        "labels": labels,
        "matrix": matrix.tolist(),
        "accuracy": float(correct / total) if total else 0.0,
        "unknown_rate": float(unknown / total) if total else 0.0,
    }


def recommend_thresholds(curve: dict) -> dict:
    """Suggest high (FAR <= 0.1%) and low (FAR <= 1%) thresholds with their FRRs."""
    thresholds = curve["thresholds"]
    far = curve["far"]
    frr = curve["frr"]
    if not thresholds:
        return {}

    def _pick(max_far: float) -> dict:
        for t, fa, fr in zip(thresholds, far, frr):
            if fa <= max_far:
                return {"threshold": t, "far": fa, "frr": fr}
        return {"threshold": thresholds[-1], "far": far[-1], "frr": frr[-1]}

    return {"high": _pick(0.001), "low": _pick(0.01)}
