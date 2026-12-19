import random
import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
from db import (db_connection, init_db, add_defect, list_defects, count_by_cause,
                fix_times, count_by_defects_per_week, severity_vs_fix_time,
                count_by_cause_and_module)

DB = "defects.db"

NAVY = "#1F3A5F"
BG = "#F4F6F8"
ROYAL = "#2E5BBA"
BRIGHT = "#6EA8FE"
# two extra tints, only used for the 4th and 5th module in the stratified chart
TINT1 = "#A9C6F5"
TINT2 = "#8A9BB0"
PALETTE = [NAVY, ROYAL, BRIGHT, TINT1, TINT2]

plt.rcParams.update({
    "figure.facecolor": BG,
    "axes.facecolor": BG,
    "savefig.facecolor": BG,
    "axes.edgecolor": NAVY,
    "axes.labelcolor": NAVY,
    "text.color": NAVY,
    "xtick.color": NAVY,
    "ytick.color": NAVY,
})

# cause -> fishbone category
CATEGORY = {
    "coding mistake": "People",
    "skill gap": "People",
    "bad test data": "Materials",
    "faulty library": "Materials",
    "poor design": "Work methods",
    "missed code review": "Work methods",
    "server config": "Environment",
    "OS mismatch": "Environment",
    "slow build tool": "Equipment",
    "hardware limits": "Equipment",
    "missing test case": "Measurement",
    "wrong test criteria": "Measurement",
}
TOP = ["People", "Materials", "Work methods"]
BOTTOM = ["Environment", "Equipment", "Measurement"]

st.title("Bug Tracker - 7 QC Tools")

with db_connection(DB) as cur:
    init_db(cur)

# 1. Check sheet
st.header("1. Check sheet")
title = st.text_input("Title")
module = st.text_input("Module")
cause = st.text_input("Cause")
severity = st.selectbox("Severity", ["low", "medium", "high"])
fix_time = st.number_input("Fix time (hours, 0 = not fixed yet)", min_value=0.0, step=0.5)

if st.button("Add"):
    if title and module and cause:
        with db_connection(DB) as cur:
            add_defect(cur, title, module, cause, severity,
                       Fix_time=fix_time if fix_time > 0 else None)
        st.success("Defect added")
    else:
        st.error("Fill title, module and cause")

with db_connection(DB) as cur:
    rows = list_defects(cur)
    causes = count_by_cause(cur)
    fixes = [f[0] for f in fix_times(cur)]
    weekly = count_by_defects_per_week(cur)
    sev_fix = severity_vs_fix_time(cur)
    cause_module = count_by_cause_and_module(cur)

if not rows:
    st.info("Add some defects to see the charts")
    st.stop()

total = len(rows)
tally_rows = "".join(
    f"<tr><td style='padding:6px'>{c}</td>"
    f"<td style='letter-spacing:2px;padding:6px'>{'卌 ' * (n // 5)}{'|' * (n % 5)}</td>"
    f"<td style='text-align:center;padding:6px'>{n}</td></tr>"
    for c, n in causes
)
st.markdown(
    f"""
    <div style="background:{BG};color:{NAVY};padding:16px;border-radius:8px;font-size:20px;max-width:700px;margin:auto;">
    <h4 style="text-align:center;margin:0 0 8px 0;color:{NAVY};font-size:26px;">CHECK SHEET</h4>
    <div style="display:flex;justify-content:space-between;margin-bottom:8px">
      <span>Product: Bug Tracker</span><span>Defects logged: {total}</span>
    </div>
    <table style="width:100%;border-collapse:collapse">
      <tr style="background:{NAVY};color:white">
        <th style="text-align:left;padding:6px">Defect cause</th>
        <th style="text-align:left;padding:6px">Check</th>
        <th style="padding:6px">Total</th></tr>
      {tally_rows}
      <tr style="background:{BRIGHT};font-weight:bold">
        <td style="padding:6px">Total</td><td></td><td style="text-align:center">{total}</td></tr>
    </table></div>
    """,
    unsafe_allow_html=True,
)

with st.expander("All defects"):
    df = pd.DataFrame(rows, columns=["ID", "Title", "Module", "Cause", "Severity", "Created_at", "Fix_time"])
    st.dataframe(df)

# 2. Pareto
st.header("2. Pareto chart")
labels = [c[0] for c in causes]
counts = [c[1] for c in causes]
cumulative = [sum(counts[:i + 1]) / total * 100 for i in range(len(counts))]
fig, ax = plt.subplots()
ax.bar(labels, counts, color=NAVY)
ax.set_ylabel("Count")
ax2 = ax.twinx()
ax2.plot(labels, cumulative, color=BRIGHT, marker="o", linewidth=2)
ax2.set_ylim(0, 110)
ax2.set_ylabel("Cumulative %")
plt.setp(ax.get_xticklabels(), rotation=45, ha="right")
fig.tight_layout()
st.pyplot(fig)

# 3. Histogram
st.header("3. Histogram (fix time)")
if fixes:
    fig, ax = plt.subplots()
    ax.hist(fixes, bins=6, color=ROYAL, edgecolor=BG)
    ax.set_xlabel("Fix time (hours)")
    ax.set_ylabel("Number of defects")
    st.pyplot(fig)
else:
    st.info("No fix times recorded yet")

# 4. Control chart (c-chart)
st.header("4. Control chart (defects per week)")
weeks = [w[0] for w in weekly]
wcounts = [w[1] for w in weekly]
mean = sum(wcounts) / len(wcounts)
ucl = mean + 3 * mean ** 0.5
lcl = max(0, mean - 3 * mean ** 0.5)
fig, ax = plt.subplots()
ax.plot(weeks, wcounts, marker="o", color=NAVY, linewidth=2)
ax.axhline(mean, color=ROYAL, label="Mean")
ax.axhline(ucl, color=BRIGHT, linestyle="--", linewidth=2, label="UCL")
ax.axhline(lcl, color=BRIGHT, linestyle="--", linewidth=2, label="LCL")
ax.set_xlabel("Week number")
ax.set_ylabel("Defects")
ax.legend()
st.pyplot(fig)

# 5. Scatter diagram
st.header("5. Scatter diagram (severity vs fix time)")
if sev_fix:
    fig, ax = plt.subplots()
    ax.scatter([s[0] + random.uniform(-0.15, 0.15) for s in sev_fix],
               [s[1] for s in sev_fix], color=ROYAL, alpha=0.7)
    ax.set_xticks([1, 2, 3])
    ax.set_xticklabels(["low", "medium", "high"])
    ax.set_xlabel("Severity")
    ax.set_ylabel("Fix time (hours)")
    st.pyplot(fig)
else:
    st.info("No fix times recorded yet")

# 6. Stratification
st.header("6. Stratification (cause by module)")
sdf = pd.DataFrame(cause_module, columns=["Cause", "Module", "Count"])
pivot = sdf.pivot(index="Cause", columns="Module", values="Count").fillna(0)
fig, ax = plt.subplots()
pivot.plot(kind="bar", stacked=True, ax=ax,
           color=[PALETTE[i % len(PALETTE)] for i in range(len(pivot.columns))])
ax.set_ylabel("Count")
plt.xticks(rotation=45, ha="right")
fig.tight_layout()
st.pyplot(fig)

# 7. Cause and effect (fishbone)
st.header("7. Cause and effect diagram")
bones = {name: [] for name in TOP + BOTTOM}
for c, n in causes:
    bones[CATEGORY.get(c, "Materials")].append((c, n))

fig, ax = plt.subplots(figsize=(14, 5))
ax.annotate("", xy=(12.3, 0), xytext=(0.3, 0),
            arrowprops=dict(arrowstyle="-|>", color=NAVY, lw=3))
ax.text(13.4, 0, "Defects", ha="center", va="center", fontweight="bold",
        fontsize=12, color="white",
        bbox=dict(boxstyle="round,pad=0.6", fc=NAVY, ec=NAVY))

xs = [3.8, 7.4, 11.0]
for side, names in ((1, TOP), (-1, BOTTOM)):
    for x, name in zip(xs, names):
        ax.plot([x - 1.0, x], [side * 2.3, 0], color=NAVY, linewidth=2)
        ax.text(x - 1.0, side * 2.75, name, ha="center", va="center",
                fontweight="bold", color=NAVY,
                bbox=dict(boxstyle="square,pad=0.5", fc=BRIGHT, ec=NAVY))
        items = bones[name]
        for j, (c, n) in enumerate(items):
            t = (j + 1) / (len(items) + 1)
            px = x - 1.0 + 1.0 * t
            py = side * 2.3 * (1 - t)
            ax.plot([px - 0.6, px], [py, py], color=ROYAL)
            ax.text(px - 0.65, py, f"{c} ({n})", ha="right", va="center",
                    fontsize=9, color=NAVY)

# lines = ["Mapping (cause -> category)"]
# for cat in TOP + BOTTOM:
#     names = [c for c, k in CATEGORY.items() if k == cat]
#     lines.append(f"{cat}: {', '.join(names)}")
# ax.text(-4.9, 3.3, "\n".join(lines), ha="left", va="top", fontsize=8,
#         color=NAVY, linespacing=1.6,
#         bbox=dict(boxstyle="round,pad=0.5", fc=BG, ec=NAVY))

ax.set_xlim(-5, 14.8)
ax.set_ylim(-3.4, 3.4)
ax.axis("off")
st.pyplot(fig)