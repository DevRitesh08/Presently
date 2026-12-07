"""Generate docs/evaluation.md and docs/eval_curve.png from a labeled dataset."""

import argparse
from pathlib import Path

from src.services.evaluation_service import run_evaluation
from src.utils import config


def build_evaluation_markdown(result: dict) -> str:
    """Format an evaluation result dict as clean Markdown without real names."""
    stats = result["stats"]
    recs = result["recommendations"]
    high = recs.get("high", {})
    low = recs.get("low", {})
    default_id = result["identification_default"]

    lines = [
        "# Evaluation Report",
        "",
        f"- Dataset: `{result['dataset']}` ({result['people_count']} people)",
        f"- Encoder: `{result['encoder']}` ({result['dim']}-d)",
        (
            f"- Images: {stats['images_used']} used / {stats['images_total']} total "
            f"({stats['images_skipped']} skipped)"
        ),
        (
            f"- Pairs evaluated: {result['genuine_pairs']} genuine, "
            f"{result['impostor_pairs']} impostor"
        ),
        "",
        "## Summary metrics",
        "",
        f"- Equal Error Rate (EER): {result['eer']:.2%} at threshold {result['eer_threshold']:.2f}",
        (
            f"- Suggested high threshold (FAR <= 0.1%): {high.get('threshold', 0.0):.2f} "
            f"(FAR {high.get('far', 0.0):.2%}, FRR {high.get('frr', 0.0):.2%})"
        ),
        (
            f"- Suggested low threshold (FAR <= 1.0%): {low.get('threshold', 0.0):.2f} "
            f"(FAR {low.get('far', 0.0):.2%}, FRR {low.get('frr', 0.0):.2%})"
        ),
        (
            f"- Identification accuracy at {config.HIGH_THRESHOLD:.2f}: "
            f"{default_id['accuracy']:.2%} (unknown rate {default_id['unknown_rate']:.2%})"
        ),
        "",
        "![FAR and FRR curve](eval_curve.png)",
        "",
        "## Dataset note",
        "",
        "Results reflect this specific dataset and lighting conditions. Small or clean datasets "
        "produce optimistic numbers; classroom lighting and camera distance differ.",
        "",
    ]
    return "\n".join(lines)


def _save_curve_plot(result: dict, out_path: Path) -> None:
    import matplotlib.pyplot as plt

    curve = result["curve"]
    thresholds = curve["thresholds"]
    plt.figure(figsize=(7, 4))
    plt.plot(thresholds, curve["far"], label="FAR", color="#D9604C")
    plt.plot(thresholds, curve["frr"], label="FRR", color="#5FB98A")
    plt.axvline(result["eer_threshold"], linestyle="--", color="#8E8C88", label="EER")
    plt.xlabel("Cosine similarity threshold")
    plt.ylabel("Rate")
    plt.title(f"FAR / FRR ({result['encoder']} on {result['dataset']})")
    plt.legend()
    plt.tight_layout()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(out_path, dpi=150)
    plt.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Write docs/evaluation.md and eval_curve.png.")
    parser.add_argument("--dataset", required=True, help="Folder name inside data/eval/")
    parser.add_argument("--encoder", default="insightface", help="insightface or dlib")
    args = parser.parse_args()

    result = run_evaluation(args.dataset, args.encoder)
    docs_dir = Path("docs")
    docs_dir.mkdir(parents=True, exist_ok=True)
    _save_curve_plot(result, docs_dir / "eval_curve.png")
    (docs_dir / "evaluation.md").write_text(build_evaluation_markdown(result), encoding="utf-8")
    print("Wrote docs/evaluation.md and docs/eval_curve.png")


if __name__ == "__main__":
    main()
