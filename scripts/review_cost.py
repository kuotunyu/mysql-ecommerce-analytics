"""Compare published operating points only. No prediction or threshold fitting."""

import json
from fractions import Fraction
from pathlib import Path


def read(path):
    report = json.loads(path.read_bytes())
    test = next(r for r in report["split"] if r["split"] == "test")
    result = report["results"][0]
    matrix = report["confusion_at_threshold"]
    if not all(matrix[k] == result[k] for k in ("tn", "fp", "fn", "tp")):
        raise ValueError("inconsistent confusion matrix")
    if (
        test["rows"],
        test["months"],
        matrix["tp"] + matrix["fn"],
        sum(matrix[k] for k in ("tn", "fp", "fn", "tp")),
    ) != (18603, "2018-06~2018-08", 672, 18603):
        raise ValueError("test population changed")
    k = test["rows"] // 10
    (hits,) = [
        i for i in range(673) if round(i / k, 4) == report["precision_at_top10pct"]
    ]
    rows = {}
    for key, cm in [
        ("validation_f1", matrix),
        ("fixed_half", report["confusion_at_0.5"]),
        ("top_decile", {"tp": hits, "fp": k - hits}),
    ]:
        tp = cm["tp"]
        reviews = tp + cm["fp"]
        rows[key] = {
            "reviews": reviews,
            "hits": tp,
            "missed": 672 - tp,
            "break_even_value_per_hit": round(reviews / tp, 4) if tp else None,
            "net_in_review_units": {str(v): v * tp - reviews for v in (5, 8, 10, 15)},
        }
    a, b = rows["validation_f1"], rows["top_decile"]
    if a["reviews"] < b["reviews"]:
        a, b = b, a
    if not 0 < a["hits"] - b["hits"] <= a["reviews"] - b["reviews"]:
        raise ValueError("inconsistent ordering")
    return {
        "threshold": report["threshold_val_maxf1"],
        "policies": rows,
        "extra_reviews_per_extra_hit": float(
            Fraction(a["reviews"] - b["reviews"], a["hits"] - b["hits"])
        ),
    }


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1] / "results"
    old = read(root / "ml_metrics.json")
    new = read(root / "ml_metrics_as_of.json")
    print(json.dumps({"historical": old, "as_of": new}, indent=2))
