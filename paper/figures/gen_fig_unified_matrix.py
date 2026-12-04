"""Render the RQ3 evidence matrix from the frozen run02 and run03 records."""
import json
from pathlib import Path
from statistics import mean, median

import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, Rectangle

HERE = Path(__file__).resolve().parent
DATA = HERE.parents[1] / "experiments/run02/audit/01_matrix.json"
TARGETS = [
    ("spring", "canCallClass"), ("spring", "isAllowedToUse"),
    ("spring", "overridesMethod"), ("spring", "packageCallDependency"),
    ("spring", "packageInheritanceCall"), ("guava", "packageCallDependency"),
]
ARMS = ["typed", "graphrag", "qwen8b", "qwen32b"]
PATH_A = DATA.parents[2]
EXTENDED_ARMS = ["Qwen3-8B-thinking", "gpt-oss-20b"]
SOURCES = ["Typed-path", "GraphRAG", "Qwen3-8B", "Qwen3-8B (thinking)†", "GPT-OSS 20B†"]


def extended_row(project, target, arm):
    seeds, admitted = [], []
    for seed in range(3):
        cell = PATH_A / "run03" / arm / "formal" / project / target / str(seed) / arm
        status = json.loads((cell / "status.json").read_text())
        heldout = json.loads((cell / "heldout.json").read_text())
        if status["status"] != "completed":
            assert not (cell / "result.json").exists()
            continue
        result = json.loads((cell / "result.json").read_text())
        seeds.append({"timing": result["timing"]})
        final = heldout["final"]
        if final["status"] == "evaluated":
            admitted.append(final)
    assert len(seeds) == (1 if arm == "gpt-oss-20b" and target == "overridesMethod" else 3)
    faithful = sum((item.get("condition_fidelity") or {}).get("classification")
                   == "reference_conditions_present" for item in admitted)
    return dict(planned=3, seeds=seeds, admitted=len(admitted),
                mean_f1=mean(item["f1"] for item in admitted) if admitted else None,
                fidelity={"reference_conditions_present": faithful})


def draw_matrix(ax, grid):
    palette = ["#F2EFE9", "#7BC6A4", "#366E9D", "#1B436E"]
    legend_labels = ["0/3", "Partial", "3/3, F₁ < 1", "3/3, F₁ = 1"]
    labels = ["Class\ncalls", "Package\npolicy", "Overrides", "C1", "C2", "C3"]
    ax.set(xlim=(-.5, 5.5), ylim=(len(grid)-.5, -.5), xticks=range(6),
           xticklabels=labels, yticks=range(len(grid)), yticklabels=SOURCES)
    ax.tick_params(length=0)
    for spine in ax.spines.values():
        spine.set_visible(False)
    for i, rows in enumerate(grid):
        for j, row in enumerate(rows):
            n = row["admitted"]
            band = 0 if not n else 1 if n < row["planned"] else 2 if row["mean_f1"] < 1 else 3
            ax.add_patch(Rectangle((j-.5, i-.5), 1, 1, facecolor=palette[band],
                                   edgecolor="white", linewidth=1.2))
            marker = "‡" if len(row["seeds"]) == 1 else ""
            levels = [(f'{n}/{row["planned"]}{marker}', 8.5, "bold")]
            if n:
                levels.append((f'F₁ {row["mean_f1"]:.3f}', 7, "normal"))
                if j >= 3:
                    faithful = row["fidelity"]["reference_conditions_present"]
                    levels.append((f'{faithful}/{n} fid.', 7, "normal"))
            for k, (label, size, weight) in enumerate(levels):
                ax.text(j, i + .26 * (k - (len(levels)-1)/2), label,
                        ha="center", va="center", fontsize=size, weight=weight,
                        color="white" if band >= 2 else "#242424")
    ax.axvline(2.5, color="white", linewidth=4)
    for x, label in [(1, "Core (Spring)"), (4, "Cross-level (C1–C3)")]:
        tr = ax.get_xaxis_transform()
        ax.plot([x-1.42, x+1.42], [1.025, 1.025], transform=tr,
                color="#aab4bd", lw=.65, clip_on=False)
        ax.text(x, 1.042, label, transform=tr, ha="center", va="bottom", fontsize=8)
    ax.legend(handles=[Patch(facecolor=c, label=l) for c, l in zip(palette, legend_labels)],
              loc="upper center", bbox_to_anchor=(.5, -.19), ncol=4, frameon=False,
              fontsize=8, handletextpad=.35, columnspacing=.95)


def draw_timings(ax, grid):
    for i, rows in enumerate(grid):
        ax.axhspan(i-.5, i+.5, color="#eaf0f3" if i % 2 == 0 else "white")
        for j, row in enumerate(rows):
            color = "#384958" if j < 3 else "#AD421F"
            timings = [seed["timing"] for seed in row["seeds"]]
            starts = [t["first_admitted_s"] for t in timings if t["first_admitted_s"] is not None]
            ends = [t["search_s"] for t in timings]
            assert len(starts) == row["admitted"]
            y = i + (-.38, -.24, -.10, .10, .24, .38)[j]
            end = median(ends)
            coincident = False
            if starts:
                start = median(starts)
                coincident = abs(start / end - 1) < .001
                ax.hlines(y, start, end, color=color, lw=1, zorder=3)
                ax.hlines(y, min(starts), max(starts), color=color, lw=3, alpha=.31)
                ax.plot(start, y, marker="o", ms=6.2 if coincident else 4.4,
                        mfc="white", mec=color, mew=1.15, zorder=5)
            if len(ends) > 1:
                ax.hlines(y, min(ends), max(ends), color=color, lw=3, alpha=.31)
            ax.plot(end, y, marker="o", ms=2.4 if coincident else 3.4, color=color, zorder=6)
            label = ("Call", "Policy", "Ovr.", "C1", "C2", "C3")[j]
            if len(ends) == 1:
                label += "‡"
            ax.text(-.022, y, label,
                    transform=ax.get_yaxis_transform(), ha="right", va="center",
                    fontsize=6.5, color=color)
    ax.axvline(540, color="#53606b", linestyle="--", lw=.8)
    ax.set(xscale="log", ylim=(len(grid)-.5, -.5), yticks=range(len(grid)),
           xlabel="Search time (s, log scale)")
    ax.tick_params(axis="y", length=0, labelleft=False)
    ax.set_xticks([.1, 1, 10, 100, 540], labels=["0.1", "1", "10", "100", "540"])
    ax.grid(axis="x", color="#ccd5dc", linewidth=.5, alpha=.7)
    ax.set_axisbelow(True)
    handles = [
        Line2D([], [], color="#384958", lw=2, label="Core"),
        Line2D([], [], color="#AD421F", lw=2, label="Cross-level"),
        Line2D([], [], marker="o", color="#354552", mfc="white", ls="none",
               ms=4, label="First admission"),
        Line2D([], [], marker="o", color="#354552", ls="none", ms=4, label="Search end"),
    ]
    ax.legend(handles=handles, loc="upper center", bbox_to_anchor=(.5, -.19),
              ncol=4, frameon=False, handletextpad=.22, columnspacing=.8, fontsize=8)


def main():
    rows = json.loads(DATA.read_text())
    lookup = {(r["project"], r["target"], r["arm"]): r for r in rows}
    assert len(lookup) == len(TARGETS) * len(ARMS) == len(rows)
    grid = [[lookup[(*target, arm)] for target in TARGETS] for arm in ARMS[:3]]
    grid += [[extended_row(*target, arm) for target in TARGETS] for arm in EXTENDED_ARMS]
    assert all(len(row["seeds"]) == row["planned"] == 3 for row in rows)
    plt.rcParams.update({"pdf.fonttype": 42, "font.size": 8, "font.family": "DejaVu Sans", "axes.labelsize": 9,
                         "axes.spines.top": False, "axes.spines.right": False})
    fig, (matrix, timing) = plt.subplots(1, 2, figsize=(10.6, 5.1), sharey=True,
                                        gridspec_kw={"width_ratios": [1.22, 1]})
    fig.subplots_adjust(left=.155, right=.985, top=.84, bottom=.22, wspace=.17)
    draw_matrix(matrix, grid)
    draw_timings(timing, grid)
    matrix.set_title("(a) Rule admission and test F₁", weight="bold", fontsize=10, pad=21)
    timing.set_title("(b) Time to admission and search end", weight="bold", fontsize=10, pad=21)
    fig.savefig(HERE / "fig_unified_matrix.pdf", bbox_inches="tight", pad_inches=.04)


if __name__ == "__main__":
    main()
