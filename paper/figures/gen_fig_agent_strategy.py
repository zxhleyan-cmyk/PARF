#!/usr/bin/env python3
"""Plot candidate dispositions from the final RQ3 audit."""
import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

from gen_fig_unified_matrix import DATA, PATH_A

OUT = Path(__file__).resolve().parent
RUN03 = PATH_A / "run03"
GROUPS = [
    ("16K non-thinking", [
        ("SmolLM3-3B", "SmolLM3-3B"),
        ("Qwen2.5-3B-Instruct", "Qwen2.5-3B"),
        ("Llama-3.2-3B-Instruct", "Llama-3.2-3B"),
        ("Phi-4-mini-instruct", "Phi-4-mini"),
        ("Qwen2.5-7B-Instruct", "Qwen2.5-7B"),
        ("qwen8b", "Qwen3-8B"),
        ("qwen32b", "Qwen3-VL-32B"),
    ]),
    ("8K non-thinking", [("Meta-Llama-3-8B-Instruct", "Meta-Llama-3-8B")]),
    ("16K reasoning", [("Qwen3-8B-thinking", "Qwen3-8B (thinking)"),
                       ("gpt-oss-20b", "GPT-OSS 20B")]),
]
RED, BLUE, TEAL = "#BE7771", "#5B8FC9", "#5FBFAC"
COLORS = [RED, "#D6D6D6", BLUE, TEAL]
KINDS = ["Compiler rejected", "Duplicate", "Below threshold / TO", "Admitted"]


def main():
    run02 = json.loads(DATA.with_name("02_agent_behavior.json").read_text())["summary"]
    run03 = json.loads((RUN03/"final_audit/candidate_timing_audit.json").read_text())
    with (RUN03/"run03_final_126.csv").open(newline="") as stream:
        gpt_overflow_exits = sum(row["model"] == "gpt-oss-20b"
                                 and row["failure"].startswith("context_overflow:")
                                 for row in csv.DictReader(stream))
    plt.rcParams.update({"font.family":"Liberation Sans", "font.size":7,
                         "pdf.fonttype":42, "axes.linewidth":.6,
                         "axes.spines.top":False, "axes.spines.right":False})
    fig = plt.figure(figsize=(3.65, 3.12))
    ax = fig.add_axes([.36,.24,.61,.73])
    ax.set_axisbelow(False)
    ax.grid(axis="x", color="#D6D6D6", lw=.55, ls=":")
    ys, labels = [], []
    y = 0
    for group, rows in GROUPS:
        if y:
            ax.axhline(y-.35, color="#9EA8B0", lw=.55, ls=(0,(3,3)))
            y += .10
        ax.text(0, y, group, va="center", fontsize=7, style="italic", color="#52616E")
        y += .78
        for key,label in rows:
            stats = run02[key]["all"] if key in run02 else run03[key]
            counts = stats["candidates"]
            values = [counts.get("invalid",0), counts.get("duplicate",0),
                      sum(counts.get(k,0) for k in
                          ("f1_zero","f1_below_threshold","below_threshold","timeout")),
                      counts.get("eligible",0)]
            assert sum(values) == counts.get("proposed",sum(counts.values()))
            left = 0
            for value,color in zip(values,COLORS):
                if value:
                    ax.barh(y, value, left=left, height=.63, color=color)
                left += value
            callouts = {
                "SmolLM3-3B": f'{stats.get("stops",{}).get("length",0)} trunc.',
                "Meta-Llama-3-8B-Instruct": "7 trunc. · 11 OVF",
                "Qwen3-8B-thinking": "29 trunc. · 3/18 adm.",
                "gpt-oss-20b": f"{gpt_overflow_exits} OVF · 3/18 adm.",
            }
            callout = callouts.get(key)
            if callout:
                label_text = f"{left} ({callout})"
            else:
                label_text = str(left)
            ax.text(left+4,y,label_text,va="center",fontsize=5.6 if key in ("Meta-Llama-3-8B-Instruct","gpt-oss-20b") else 6.1)
            ys.append(y)
            labels.append(label)
            y += 1
    ax.set(xlim=(0,345),ylim=(y-.3,-.45),yticks=ys,yticklabels=labels,
           xticks=[0,70,140,210,280],xlabel="Parsed candidates")
    ax.tick_params(axis="y",length=0,pad=4)
    ax.tick_params(axis="x",length=2.5,pad=2)
    fig.legend(handles=[Patch(facecolor=c,label=l) for c,l in zip(COLORS,KINDS)],
               bbox_to_anchor=(.5,.105),loc="upper center",ncol=2,frameon=False,
               fontsize=6.6,handlelength=1.15,columnspacing=1.3)

    for suffix in ("pdf","png"):
        fig.savefig(OUT/f"fig_agent_strategy.{suffix}",dpi=300)
    plt.close(fig)


if __name__ == "__main__":
    main()
