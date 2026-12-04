#!/usr/bin/env python3
"""Render the hand-inked introduction figure from the frozen run02 and run03 audits."""
from pathlib import Path
import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
from matplotlib.path import Path as MPath
from matplotlib.patches import PathPatch, Circle, Arc, FancyBboxPatch, Polygon, Ellipse

OUT = Path(__file__).resolve().parent
matrix_path = OUT.parents[1] / "experiments/run02/audit/01_matrix.json"
rows = json.loads(matrix_path.read_text())
records = {(r["project"], r["target"], r["arm"]): r for r in rows}
assert len(records) == len(rows) == 24
targets = [
    ("spring", "canCallClass"), ("spring", "isAllowedToUse"),
    ("spring", "overridesMethod"), ("spring", "packageCallDependency"),
    ("spring", "packageInheritanceCall"), ("guava", "packageCallDependency"),
]


audit_dir = matrix_path.parents[2] / "run03/final_audit"
behavior = json.loads(matrix_path.with_name("02_agent_behavior.json").read_text())["summary"]
extended = json.loads((audit_dir / "candidate_timing_audit.json").read_text())
assert len(extended) == 8 and all(arm["units"] == 18 for arm in extended.values())
reasoning = ("gpt-oss-20b", "Qwen3-8B-thinking")
nonthinking = [arm for arm in extended if arm not in reasoning]
core = {target for _, target in targets[:3]}
groups = (targets[:3], targets[3:])
series = {}
for arm in ("typed", "graphrag"):
    series[arm] = [
        (sum(records[(*target, arm)]["admitted"] for target in group),
         sum(records[(*target, arm)]["planned"] for target in group))
        for group in groups
    ]

def rule_is_core(rule):
    return rule["cell"].split("/")[1] in core

for name, arms in (("reasoning", reasoning), ("nonthinking", nonthinking)):
    selected = [r for arm in arms for r in extended[arm]["rules"]]
    extra = 0 if name == "reasoning" else len(behavior)
    if extra:
        assert all(data["all"]["final_admitted"] == 0 for data in behavior.values())
    denominator = 9 * (len(arms) + extra)
    series[name] = [(sum(rule_is_core(r) for r in selected), denominator),
                    (sum(not rule_is_core(r) for r in selected), denominator)]

candidate_counts = [data["all"]["candidates"] for data in behavior.values()]
original_rejected = sum(c["invalid"] for c in candidate_counts)
original_candidates = sum(sum(c.values()) for c in candidate_counts)
rejected = original_rejected + sum(extended[a]["candidates"]["invalid"] for a in nonthinking)
candidates = original_candidates + sum(extended[a]["candidates"]["proposed"] for a in nonthinking)
formal_runs = sum(total for pairs in series.values() for _,total in pairs)
assert formal_runs == 216

W,H = 16.6,9.6
RIGHT_SHIFT = .6
PLOT_LEFT = 5.792
PLOT_SIZE = .565*H
INK,MUTED = "#293139","#58636F"
BLUE,ORANGE,GREEN,PURPLE = "#08689E","#BC5206","#087F62","#855A94"
PALE_BLUE,PALE_WARM = "#F1F5FA","#FBF7EE"
# Soft color distinguishes reply roles, while all avatars remain monochrome.
USER_FILL = "#E6E9EC"
LEFT_FILLS = {
    "GraphRAG":"#E4D8EE", "Zero-prior LLMs":"#F3DDCB",
    "Shared verifier":"#F2E6C0", "Proof engine":"#DDE8E1",
}
PARF_FILL = "#D7E6F8"
plt.rcParams.update({
    "font.family":"sans-serif",
    "font.sans-serif":["Liberation Sans","DejaVu Sans"],
    "font.size":16,"pdf.fonttype":42,"ps.fonttype":42,"svg.fonttype":"none",
    "figure.dpi":150,"savefig.dpi":300,
})
fig=plt.figure(figsize=(W,H),facecolor="white")
canvas=fig.add_axes([0,0,1,1])
canvas.set(xlim=(0,W),ylim=(0,H));canvas.axis("off")
texts=[]; bubbles=[]; highlight_jobs=[]
SUCCESS_HIGHLIGHT = "#A8DFBD"
FAILURE_HIGHLIGHT = "#F0AFB2"

def inked(artist, scale=.55):
    """A slight pen wobble on annotations only; numerical marks stay exact."""
    artist.set_sketch_params(scale=scale,length=145,randomness=1.5)
    return artist

def txt(x,y,s,size=16,color=INK,ha="left",weight="normal",**kw):
    t=canvas.text(x,y,s,fontsize=size,color=color,ha=ha,va="center",
                  weight=weight,linespacing=1.23,**kw)
    texts.append(t)
    return t

def bubble(x,y,w,h,s,side="right",face="white",edge=INK,size=17):
    """Rounded speech outline with a continuous tail and no internal seams."""
    r=.14
    v=[]; c=[]
    def move(a,b):v.append((a,b));c.append(MPath.MOVETO)
    def line(a,b):v.append((a,b));c.append(MPath.LINETO)
    def quad(cx,cy,a,b):
        v.extend([(cx,cy),(a,b)]);c.extend([MPath.CURVE3,MPath.CURVE3])
    move(x+r,y);line(x+w-r,y);quad(x+w,y,x+w,y+r)
    tail_y=y+h*.53
    if side=="right":
        line(x+w,tail_y-.09)
        line(x+w+.18,tail_y-.12)
        line(x+w,tail_y+.10)
    line(x+w,y+h-r);quad(x+w,y+h,x+w-r,y+h)
    line(x+r,y+h);quad(x,y+h,x,y+h-r)
    if side=="left":
        line(x,tail_y+.10)
        line(x-.18,tail_y-.12)
        line(x,tail_y-.09)
    line(x,y+r);quad(x,y,x+r,y)
    v.append((x+r,y));c.append(MPath.CLOSEPOLY)
    patch=inked(PathPatch(MPath(v,c),facecolor=face,edgecolor=edge,
                         lw=1.45,joinstyle="round",zorder=2))
    # Two transparent vector offsets produce a soft paper-like cast shadow.
    patch.set_path_effects([
        pe.SimplePatchShadow(offset=(2.9,-3.2),shadow_rgbFace="#343C48",alpha=.055,rho=1),
        pe.SimplePatchShadow(offset=(1.5,-1.8),shadow_rgbFace="#343C48",alpha=.13,rho=1),
        pe.Normal(),
    ])
    canvas.add_patch(patch)
    t=txt(x+.18,y+h/2,s,size=size)
    bubbles.append((t,x,y,w,h))
    return t

def mark_phrase(t,phrase,renderer,color):
    """Place a translucent hand-marker stroke behind an unchanged text span.

    Multiline offsets come from Matplotlib's actual rendered text layout, so
    highlighting does not change kerning, wrapping, or dialogue positioning.
    """
    font=t.get_fontproperties()
    em=renderer.points_to_pixels(font.get_size_in_points())
    anchor=t.get_transform().transform(t.get_position())
    matches=0
    for layout_line in t._get_layout(renderer)[1]:
        if len(layout_line)==3:  # Matplotlib 3.11: paired baseline offsets.
            line,_,(dx,dy)=layout_line
        else:
            line,_,dx,dy=layout_line
        if phrase not in line:
            continue
        matches+=1
        prefix=line[:line.index(phrase)]
        prefix_width=renderer.get_text_width_height_descent(prefix,font,False)[0]
        phrase_width=renderer.get_text_width_height_descent(phrase,font,False)[0]
        x0=anchor[0]+dx+prefix_width-.04*em
        x1=x0+phrase_width+.09*em
        baseline=anchor[1]+dy
        y0,y1=baseline-.13*em,baseline+.74*em
        # A slanted end and uneven top/bottom edges suggest a single pen pass.
        vertices=[(x0-.035*em,y0+.03*em),
                  (x0+.22*(x1-x0),y0),
                  (x0+.66*(x1-x0),y0+.025*em),
                  (x1-.025*em,y0+.01*em),
                  (x1+.035*em,y1-.025*em),
                  (x0+.72*(x1-x0),y1+.02*em),
                  (x0+.29*(x1-x0),y1-.025*em),
                  (x0+.02*em,y1)]
        points=canvas.transData.inverted().transform(vertices)
        canvas.add_patch(inked(Polygon(points,closed=True,facecolor=color,
                                       edgecolor="none",alpha=.84,zorder=2.5),.3))
    assert matches==1,(phrase,matches)

def human(x,y,scale=1):
    r=.21*scale
    canvas.add_patch(inked(Circle((x,y),r,edgecolor=INK,facecolor="#FFFDF9",lw=1.5)))
    canvas.add_patch(inked(Circle((x,y+.052*scale),.073*scale,edgecolor=INK,facecolor="none",lw=1.3),.3))
    canvas.add_patch(inked(Arc((x,y-.14*scale),.30*scale,.27*scale,theta1=15,theta2=165,color=INK,lw=1.4),.3))

def bot(x,y):
    w,h=.36,.25
    face="#FFFDFB"
    canvas.add_patch(inked(FancyBboxPatch((x-w/2,y-h/2),w,h,
                    boxstyle="round,pad=0,rounding_size=.11",
                    facecolor=face,edgecolor=INK,lw=1.5),.35))
    for dx in (-.072,.072):
        canvas.add_patch(Circle((x+dx,y+.015),.025,color=INK))
    canvas.add_patch(Arc((x,y-.015),.085,.075,theta1=200,theta2=340,color=INK,lw=1.2))
    canvas.plot([x,x],[y+h/2,y+h/2+.075],color=INK,lw=1.3)
    canvas.add_patch(Circle((x,y+h/2+.097),.025,facecolor=face,edgecolor=INK,lw=1.2))
    for side in (-1,1):
        canvas.add_patch(Arc((x+side*w/2,y),.10,.12,
                           theta1=90 if side==1 else -90,
                           theta2=270 if side==1 else 90,color=INK,lw=1.3))

def badge(x,y,ok):
    color=GREEN if ok else "#CA6571"
    canvas.add_patch(Circle((x,y),.10,facecolor=color,edgecolor="none"))
    if ok:
        canvas.plot([x-.05,x-.01,x+.055],[y,y-.035,y+.042],
                    color="white",lw=1.7,solid_capstyle="round")
    else:
        for sign in (-1,1):
            canvas.plot([x-.039,x+.039],[y-sign*.039,y+sign*.039],
                        color="white",lw=1.6,solid_capstyle="round")

canvas.add_patch(Polygon([(.15,.35),(6.1,.35),(10.5,9.0),(.15,9.0)],
                        facecolor=PALE_BLUE,edgecolor="none"))
canvas.add_patch(Polygon([(6.1,.35),(W-.15,.35),(W-.15,9.0),(10.5,9.0)],
                        facecolor=PALE_WARM,edgecolor="none"))
txt(W/2,9.32,"PARF: reusable rules, traceable answers",size=27,ha="center",weight="bold")
txt(W/2,8.70,"Illustrative dialogues and observed rule admission",
    size=18,ha="center",color=INK)

txt(2.18,8.20,"Blocked proposals",size=21,ha="center",weight="bold")
txt(2.18,7.88,"Caught by PARF's shared gate",size=15,ha="center",color=MUTED)
txt(13.28+RIGHT_SHIFT,8.20,"PARF",size=23,ha="center",weight="bold",color=ORANGE)
txt(13.28+RIGHT_SHIFT,7.88,"Verified guarded-path workflow",size=15,ha="center",color=MUTED)

turn_cursor={"left":7.63,"right":7.63}
dialogues={"left":[],"right":[]}
def turn(column,message,user=False,speaker=None,color=INK,highlights=(),
         highlight_color=SUCCESS_HIGHLIGHT):
    """Keep the conversation readable by growing each bubble with its text."""
    top=turn_cursor[column]
    if speaker:
        label_x=.73 if column=="left" else 11.45+RIGHT_SHIFT
        txt(label_x,top-.08,speaker,size=16,color=color,weight="bold")
        top-=.28
    lines=len(message.splitlines())
    h=.46+(lines-1)*.28
    y=top-h
    if column=="left":
        x,w=(.73,3.47) if user else (.38,3.82)
        avatar_x=.43 if user else 4.51
    else:
        x,w=(11.63,3.60) if user else (11.28,3.95)
        avatar_x=11.33 if user else 15.55
        x+=RIGHT_SHIFT
        avatar_x+=RIGHT_SHIFT
    if user:
        face,edge,side=USER_FILL,INK,"left"
        human(avatar_x,y+h/2,scale=.78)
    else:
        face=PARF_FILL if column=="right" else LEFT_FILLS[speaker]
        edge=INK
        side="right"
        bot(avatar_x,y+h/2)
    text_artist=bubble(x,y,w,h,message,side=side,face=face,edge=edge,size=16.5)
    highlight_jobs.extend((text_artist,phrase,highlight_color) for phrase in highlights)
    turn_cursor[column]=y-(.105 if column=="right" else .14)
    dialogues[column].append(dict(speaker="User" if user else speaker or "PARF",
                                  text=message))

rag_admitted, cross_runs = series["graphrag"][1]
reasoning_admitted, reasoning_total = series["reasoning"][1]
nonthinking_total = sum(n for _, n in series["nonthinking"])
rejection = f"{100*rejected/candidates:.1f}%"

turn("left", "Short witness paths can crowd\nout the five-hop call spine.",
     speaker="GraphRAG", color=PURPLE)
turn("left", "We generate path programs\nfrom schema and training pairs.",
     speaker="Zero-prior LLMs", color=ORANGE)
turn("left", "Do they pass the checks?", user=True)
turn("left", f"Static checks reject {rejection} of\n"
     f"non-thinking LLM candidates.\n"
     f"These LLMs admit 0/{nonthinking_total} runs.\n"
     f"Across cross-level targets,\n"
     f"reasoning LLMs admit {reasoning_admitted}/{reasoning_total},\n"
     f"and GraphRAG misses {cross_runs-rag_admitted}/{cross_runs}.",
     speaker="Shared verifier", color=MUTED,
     highlights=(rejection, f"0/{nonthinking_total}", f"{reasoning_admitted}/{reasoning_total}",
                 f"{cross_runs-rag_admitted}/{cross_runs}"),
     highlight_color=FAILURE_HIGHLIGHT)
turn("left", "What if no rule is admitted?", user=True)
turn("left", "The query returns\nINCONCLUSIVE.",
     speaker="Proof engine", color=MUTED,
     highlights=("INCONCLUSIVE.",), highlight_color=FAILURE_HIGHLIGHT)
badge(.65,turn_cursor["left"]-.12,False)
txt(.87,turn_cursor["left"]-.12,"Blocked · 0 false support",size=17,color="#AA5360",weight="bold")

center = PLOT_LEFT + PLOT_SIZE/2
txt(center,8.12,"Rule admission",size=21,ha="center",weight="bold")
ax=fig.add_axes([PLOT_LEFT/W,2.05/H,PLOT_SIZE/W,5.52/H],facecolor="none")
ax.set(xlim=(-.24,1.25),ylim=(-12,115),yticks=[0,50,100])
ax.set_ylabel("Admitted runs (%)",fontsize=16,labelpad=8,color=INK)
ax.set_xticks([0,1],["Core targets", "Cross-level targets"])
ax.tick_params(length=0,pad=7,labelsize=15)
ax.set_axisbelow(True)
ax.yaxis.grid(True,color="#CDD6DE",lw=.7)
for spine in ax.spines.values():
    spine.set_color("#293139")
    spine.set_linewidth(1.15)
styles = [
    ("typed", "PARF (Typed-path)", ORANGE, "-", "o", -.035, [(0,12),(0,12)], (.48,106)),
    ("graphrag", "GraphRAG", BLUE, "--", "s", .035, [(21,-12),(16,8)], (.64,64)),
    ("reasoning", "Reasoning LLMs (2)", GREEN, "-.", "D", 0,
     [(-4,12),(-12,18)], (.45,26)),
    ("nonthinking", "Non-thinking LLMs (8)", PURPLE, ":", "^", 0,
     [(0,-13),(15,-9)], (.49,-6)),
]
for arm,label,color,line,marker,offset,offsets,label_position in styles:
    pairs = series[arm]
    xs = [offset, 1+offset]
    ys = [100*n/d for n,d in pairs]
    for x,y in zip(xs,ys):
        for width,height,alpha in [(.22,15,.055),(.16,11,.075),(.10,7,.095)]:
            ax.add_patch(Ellipse((x,y),width,height,facecolor=color,
                                 edgecolor="none",alpha=alpha,zorder=1))
    ax.plot(xs,ys,color=color,ls=line,lw=3 if arm=="typed" else 2.2,
            marker=marker,ms=7,markerfacecolor=color if arm=="typed" else "white",
            markeredgewidth=1.4,zorder=3,label=label)
    ax.text(*label_position,label,ha="center",va="center",color=color,
            fontsize=21 if arm=="typed" else 16,weight="bold" if arm=="typed" else "normal")
    for x,y,(n,d),delta in zip(xs,ys,pairs,offsets):
        ax.annotate(f"{n}/{d}", (x,y), xytext=delta, textcoords="offset points",
                    ha="center", va="center", color=color, fontsize=14, weight="bold")

ax.legend(loc="upper center", bbox_to_anchor=(.5, -.085), ncol=2,
          frameon=False, fontsize=14, handlelength=1.8, columnspacing=1.1)

# Right: proposal, admission, a fresh query, grounded execution, and replay.
turn("right","PARF uses Typed-path: five-hop\ncall spine + importsClass guard.\nThis compiles to an executable rule.",color=ORANGE,
     highlights=("executable rule.",))
turn("right","Does it pass\nthe training check?",user=True)
turn("right","Yes. Training F1 is 1.000.\nThe verifier admits it;\nthis selected rule is reused.",color=ORANGE,
     highlights=("verifier admits it","rule is reused"))
turn("right","Now check A → B.\nShow me the evidence.",user=True)
turn("right","A contains the caller;\nB contains the callee.\nThe call and import facts\nsatisfy the selected rule.",color=ORANGE,
     highlights=("call and import facts",))
turn("right","Can I replay the answer?",user=True)
turn("right","Yes. Deterministic replay\nmatches across hash seeds\nwith fixed facts and bounds.",color=ORANGE,
     highlights=("Deterministic replay",))
badge(11.51+RIGHT_SHIFT,turn_cursor["right"]-.12,True)
txt(11.73+RIGHT_SHIFT,turn_cursor["right"]-.12,"SUPPORTED + replayable proof",size=17.5,color=GREEN,weight="bold")

fig.canvas.draw()
renderer=fig.canvas.get_renderer()
for text_artist,phrase,color in highlight_jobs:
    mark_phrase(text_artist,phrase,renderer,color)
for t in texts:
    b=t.get_window_extent(renderer)
    assert b.x0>=0 and b.y0>=0 and b.x1<=fig.bbox.width and b.y1<=fig.bbox.height,t.get_text()
for t,x,y,w,h in bubbles:
    b=t.get_window_extent(renderer)
    lo=canvas.transData.transform((x,y));hi=canvas.transData.transform((x+w,y+h))
    assert lo[0]<b.x0 and b.x1<hi[0] and lo[1]<b.y0 and b.y1<hi[1],t.get_text()
for suffix in ("pdf", "png"):
    fig.savefig(OUT/f"fig_intro_evidence.{suffix}",facecolor="white")
plt.close(fig)
