#!/usr/bin/env python3
"""Render the evaluation map with one equal-width ribbon per study association."""
from collections import defaultdict
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.path import Path as DrawPath
from matplotlib.patches import PathPatch, Rectangle

OUT = Path(__file__).resolve().parent
AUDIT = OUT.parents[1] / "_internal/experiments/path_a"
BLUE, TEAL, AMBER, PURPLE = "#4A83B6", "#42A38F", "#D39B4C", "#8B75B2"
NEUTRAL = "#8A9AA5"
INK = "#253441"
W, H = 522, 224
UNIT = 5.0
BAR = 6.0


def ribbon(ax, x, y, end_x, end_y, color):
    bend = (end_x-x)*.48
    half = UNIT/2
    vertices = [(x,y+half),(x+bend,y+half),(end_x-bend,end_y+half),(end_x,end_y+half),
                (end_x,end_y-half),(end_x-bend,end_y-half),(x+bend,y-half),(x,y-half),(x,y+half)]
    path = DrawPath(vertices,[DrawPath.MOVETO,*[DrawPath.CURVE4]*3,DrawPath.LINETO,
                              *[DrawPath.CURVE4]*3,DrawPath.CLOSEPOLY])
    ax.add_patch(PathPatch(path,facecolor=color,edgecolor="none",alpha=.39,zorder=1))


def connect(ax, left, right, pairs, color_from_right):
    outgoing, incoming = defaultdict(list), defaultdict(list)
    for a,b in pairs:
        outgoing[a].append(b)
        incoming[b].append(a)
    start, end = {}, {}
    for a, neighbors in outgoing.items():
        for i,b in enumerate(sorted(neighbors,key=lambda key:right[key][1],reverse=True)):
            start[a,b] = left[a][1] + ((len(neighbors)-1)/2-i)*UNIT
    for b, neighbors in incoming.items():
        for i,a in enumerate(sorted(neighbors,key=lambda key:left[key][1],reverse=True)):
            end[a,b] = right[b][1] + ((len(neighbors)-1)/2-i)*UNIT
    for a,b in pairs:
        color = right[b][3] if color_from_right else left[a][3]
        ribbon(ax,left[a][0]+BAR,start[a,b],right[b][0],end[a,b],color)


def main():
    final = AUDIT/"run03/final_audit"
    run02 = json.loads((AUDIT/"run02_audit/reconciled/01_matrix.json").read_text())
    extra = json.loads((final/"candidate_timing_audit.json").read_text())
    replay = json.loads((final/"replay-verdict.json").read_text())
    assert replay["original_sha256"] == replay["replay_sha256"]
    runs = sum(row["planned"] for row in run02) + sum(row["units"] for row in extra.values())
    proofs = sum(replay["counts"].values())
    assert (runs,proofs)==(216,4068)

    subjects = {
        "spring":(85,188,"Spring",BLUE), "teammates":(85,154,"TEAMMATES",BLUE),
        "checkstyle":(85,123,"Checkstyle",TEAL), "guava":(85,92,"Guava",AMBER),
        "java":(85,62,"Four Java repos",PURPLE), "multi":(85,38,"Django / LLVM",PURPLE),
        "packages":(85,13,"Packaging apps",PURPLE),
    }
    protocols = {
        "main":(205,195,"Main & disjoint splits",BLUE),
        "codeql":(205,173,"CodeQL analysis",BLUE),
        "proof":(205,151,"Proof & negative audit",TEAL),
        "matrix":(205,127,f"{runs}-run matrix",AMBER),
        "calibration":(205,104,"Direct LLM / Popper",AMBER),
        "codex":(205,82,"Independent Codex",AMBER),
        "policy":(205,60,"Admission & policy",TEAL),
        "transfer":(205,38,"Java discovery / transfer",PURPLE),
        "language":(205,20,"Cross-language checks",PURPLE),
        "build":(205,6,"Packaging checks",PURPLE),
    }
    questions = {
        "rq1":(329,182,"RQ1 Correctness",BLUE), "rq2":(329,134,"RQ2 Verifiability",TEAL),
        "rq3":(329,85,"RQ3 Proposers",AMBER), "rq4":(329,34,"RQ4 Scope",PURPLE),
    }
    evidence = {
        "metrics":(423,194,"Label & split metrics",BLUE),
        "oracle":(423,165,"CodeQL cross-check",BLUE),
        "replay":(423,136,"Proof replay",TEAL),
        "neg":(423,104,"Removal & negatives",TEAL),
        "rules":(423,72,"Rule & defect audit",AMBER),
        "transfer":(423,40,"Query & transfer scoring",PURPLE),
        "build":(423,12,"Build / link / run",PURPLE),
    }
    subject_protocol = [
        ("spring","main"),("spring","codeql"),("spring","proof"),("spring","matrix"),
        ("spring","calibration"),("teammates","main"),("teammates","proof"),
        ("checkstyle","codeql"),("checkstyle","codex"),("checkstyle","policy"),
        ("guava","matrix"),("guava","build"),("java","transfer"),
        ("multi","language"),("packages","build"),
    ]
    protocol_question = [
        ("main","rq1"),("codeql","rq1"),("codeql","rq2"),("proof","rq1"),("proof","rq2"),
        ("matrix","rq3"),("calibration","rq3"),("codex","rq3"),
        ("policy","rq2"),("policy","rq4"),("transfer","rq4"),("language","rq4"),("build","rq4"),
    ]
    question_evidence = [
        ("rq1","metrics"),("rq1","oracle"),("rq1","neg"),
        ("rq2","oracle"),("rq2","replay"),("rq2","neg"),("rq2","rules"),
        ("rq3","metrics"),("rq3","replay"),("rq3","rules"),
        ("rq4","transfer"),("rq4","build"),
    ]
    plt.rcParams.update({"font.family":"Liberation Sans","pdf.fonttype":42,"svg.fonttype":"none"})
    fig = plt.figure(figsize=(W/72,H/72),facecolor="white")
    ax = fig.add_axes([0,0,1,1])
    ax.set(xlim=(0,W),ylim=(0,H))
    ax.set_axis_off()

    tables = [subjects,protocols,questions,evidence]
    connections = [subject_protocol,protocol_question,question_evidence]
    for i,pairs in enumerate(connections):
        connect(ax,tables[i],tables[i+1],pairs,color_from_right=i<2)

    for i,(column,title) in enumerate(zip(tables,["Subjects","Protocols","Research questions","Evidence"])):
        header_x = [43,205,329,473][i]
        ax.text(header_x,215,title,ha="center",va="center",fontsize=10,weight="bold",color=INK)
        for key,(x,y,label,color) in column.items():
            # Port counts are local to each stage; repeated names across stages
            # have distinct nodes.
            incoming = sum(b==key for _,b in connections[i-1]) if i else 0
            outgoing = sum(a==key for a,_ in connections[i]) if i<len(connections) else 0
            height = max(8,UNIT*max(incoming,outgoing))
            if i==0 and outgoing>1:
                color = NEUTRAL
            ax.add_patch(Rectangle((x,y-height/2),BAR,height,facecolor=color,
                                   edgecolor="white",lw=.55,zorder=3))
            if i==0:
                ax.text(x-5,y,label,ha="right",va="center",fontsize=8,color=INK,zorder=4)
            else:
                box = dict(facecolor="white",edgecolor="none",alpha=.89,pad=.8) if i<3 else None
                ax.text(x+BAR+4,y,label,ha="left",va="center",fontsize=8,color=INK,
                        weight="bold" if i==2 else "normal",bbox=box,zorder=4)
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    assert all(fig.bbox.contains(*t.get_window_extent(renderer).p0)
               and fig.bbox.contains(*t.get_window_extent(renderer).p1) for t in ax.texts)
    for suffix in ("pdf","svg","png"):
        fig.savefig(OUT/f"fig_evaluation_design_map.{suffix}",dpi=300)
    plt.close(fig)


if __name__ == "__main__":
    main()
