"""Generate lightweight SVG figures from paper immediate analysis tables."""

from __future__ import annotations

import csv
from collections import defaultdict
from pathlib import Path
from typing import Dict, Iterable, List, Mapping, Tuple


ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "Rulelearning/output/paper_immediate_updates_20260529"
FIG_DIR = DATA_DIR / "figures"


METHOD_LABELS = {
    "pure_popper": "Popper",
    "pure_llm": "LLM",
    "nshrl": "Agent‑Symbolic Hybrid Rule Learning (AS-HRL)",
}
COLORS = {
    "pure_popper": "#7a869a",
    "pure_llm": "#d9822b",
    "nshrl": "#2f80ed",
}


def main() -> None:
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    rows = read_csv(DATA_DIR / "analysis_rows.csv")
    noise = read_csv(DATA_DIR / "noise_robustness.csv")
    write_bar_figure(
        FIG_DIR / "fig_success_rate.svg",
        "Strict OK Rate",
        aggregate(rows, "ok"),
        y_label="OK rate",
        y_max=1.0,
    )
    write_bar_figure(
        FIG_DIR / "fig_mean_duration.svg",
        "Mean Wall-clock Duration",
        aggregate(rows, "duration_seconds"),
        y_label="seconds",
        y_max=None,
    )
    write_noise_heatmap(FIG_DIR / "fig_noise_f1_heatmap.svg", noise)


def aggregate(rows: List[Mapping[str, str]], metric: str) -> Dict[Tuple[str, str], float]:
    groups: Dict[Tuple[str, str], List[float]] = defaultdict(list)
    for row in rows:
        groups[(row["project"], row["method"])].append(float(row[metric] or 0.0))
    return {key: sum(vals) / len(vals) for key, vals in groups.items() if vals}


def write_bar_figure(path: Path, title: str, values: Mapping[Tuple[str, str], float], y_label: str, y_max: float | None) -> None:
    projects = ["teammates-5.110", "spring-framework"]
    methods = ["pure_popper", "pure_llm", "nshrl"]
    width, height = 820, 420
    margin_left, margin_bottom, margin_top = 70, 70, 50
    plot_w, plot_h = 700, 290
    max_val = y_max if y_max is not None else max(values.values()) * 1.12
    lines = svg_header(width, height)
    lines.append(f'<text x="{width/2}" y="28" text-anchor="middle" font-size="18" font-weight="700">{title}</text>')
    lines.append(f'<text x="16" y="{margin_top + plot_h/2}" transform="rotate(-90 16 {margin_top + plot_h/2})" font-size="12">{y_label}</text>')
    lines.append(f'<line x1="{margin_left}" y1="{margin_top}" x2="{margin_left}" y2="{margin_top+plot_h}" stroke="#333"/>')
    lines.append(f'<line x1="{margin_left}" y1="{margin_top+plot_h}" x2="{margin_left+plot_w}" y2="{margin_top+plot_h}" stroke="#333"/>')
    for tick in range(6):
        value = max_val * tick / 5
        y = margin_top + plot_h - (value / max_val) * plot_h
        lines.append(f'<line x1="{margin_left-4}" y1="{y:.1f}" x2="{margin_left+plot_w}" y2="{y:.1f}" stroke="#e6e8eb"/>')
        lines.append(f'<text x="{margin_left-8}" y="{y+4:.1f}" text-anchor="end" font-size="10">{value:.1f}</text>')
    group_w = plot_w / len(projects)
    bar_w = 42
    for pi, project in enumerate(projects):
        group_x = margin_left + pi * group_w + group_w / 2
        lines.append(f'<text x="{group_x}" y="{height-28}" text-anchor="middle" font-size="12">{project}</text>')
        for mi, method in enumerate(methods):
            value = values.get((project, method), 0.0)
            x = group_x - 75 + mi * 55
            h = (value / max_val) * plot_h if max_val else 0
            y = margin_top + plot_h - h
            lines.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bar_w}" height="{h:.1f}" fill="{COLORS[method]}"/>')
            lines.append(f'<text x="{x+bar_w/2:.1f}" y="{y-5:.1f}" text-anchor="middle" font-size="10">{value:.2f}</text>')
    legend_x = margin_left + plot_w - 240
    for i, method in enumerate(methods):
        x = legend_x + i * 80
        lines.append(f'<rect x="{x}" y="34" width="12" height="12" fill="{COLORS[method]}"/>')
        lines.append(f'<text x="{x+16}" y="44" font-size="11">{METHOD_LABELS[method]}</text>')
    lines.append("</svg>")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_noise_heatmap(path: Path, rows: List[Mapping[str, str]]) -> None:
    selected = [r for r in rows if r["project"] == "spring-framework"]
    tasks = ["isAllowedToUse", "canCallClass", "overridesMethod"]
    noises = ["clean", "label_flip_10", "missing_bk_20", "irrelevant_bk_30"]
    lookup = {(r["task_name"], r["noise_profile"]): float(r["mean_f1_all_cases_no_output_zero"]) for r in selected}
    cell_w, cell_h = 140, 44
    width, height = 700, 270
    left, top = 170, 60
    lines = svg_header(width, height)
    lines.append('<text x="350" y="28" text-anchor="middle" font-size="18" font-weight="700">Spring AS-HRL Noise Robustness (F1)</text>')
    for j, noise in enumerate(noises):
        lines.append(f'<text x="{left+j*cell_w+cell_w/2}" y="{top-16}" text-anchor="middle" font-size="11">{noise}</text>')
    for i, task in enumerate(tasks):
        lines.append(f'<text x="{left-12}" y="{top+i*cell_h+28}" text-anchor="end" font-size="12">{task}</text>')
        for j, noise in enumerate(noises):
            value = lookup.get((task, noise), 0.0)
            color = heat_color(value)
            x, y = left + j * cell_w, top + i * cell_h
            lines.append(f'<rect x="{x}" y="{y}" width="{cell_w-2}" height="{cell_h-2}" fill="{color}" stroke="#fff"/>')
            lines.append(f'<text x="{x+cell_w/2}" y="{y+27}" text-anchor="middle" font-size="12">{value:.3f}</text>')
    lines.append("</svg>")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def heat_color(value: float) -> str:
    value = max(0.0, min(1.0, value))
    red = int(230 - 130 * value)
    green = int(90 + 130 * value)
    blue = int(75 + 50 * value)
    return f"#{red:02x}{green:02x}{blue:02x}"


def svg_header(width: int, height: int) -> List[str]:
    return [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="white"/>',
        '<style>text { font-family: Arial, sans-serif; fill: #222; }</style>',
    ]


def read_csv(path: Path) -> List[Dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


if __name__ == "__main__":
    main()
