# STEP 2 - Read the files in "inbox", check them, calculate KPIs, find problems, write the Excel report.

import pandas as pd
import matplotlib.pyplot as plt
from openpyxl.drawing.image import Image

# ---------- PART 1: load the files and check them ----------
needed = {                                   # which columns each file must have
    "deliveries.csv": ["month", "supplier", "checked", "bad", "late_days"],
    "audits.csv": ["month", "score"],
    "production.csv": ["month", "planned", "actual"],
}
tables = {}
for filename, columns in needed.items():
    table = pd.read_csv("inbox/" + filename)
    missing = [c for c in columns if c not in table.columns]
    if missing:                              # stop with a clear message instead of a wrong report
        raise SystemExit(f"STOP: {filename} is missing columns {missing}")
    tables[filename] = table

data = tables["deliveries.csv"]
audits = tables["audits.csv"]
production = tables["production.csv"]

if (data["bad"] > data["checked"]).any():
    raise SystemExit("STOP: a delivery has more bad parts than checked parts")

# ---------- PART 2: KPIs per supplier ----------
data["on_time"] = data["late_days"] == 0                       # True = delivered on time

suppliers = data.groupby("supplier").agg(
    checked=("checked", "sum"),
    bad=("bad", "sum"),
    deliveries=("on_time", "count"),
    on_time=("on_time", "sum"),
)
suppliers["PPM"] = suppliers["bad"] / suppliers["checked"] * 1_000_000      # bad parts per million
suppliers["FPY_%"] = (1 - suppliers["bad"] / suppliers["checked"]) * 100     # % good first time
suppliers["OTD_%"] = suppliers["on_time"] / suppliers["deliveries"] * 100    # % on-time deliveries
late = data[data["late_days"] > 0]                                           # only the late deliveries
suppliers["avg_days_late"] = late.groupby("supplier")["late_days"].mean()    # how late when late
suppliers = suppliers.round(1)

# ---------- PART 3: control chart for Supplier C ----------
c = data[data["supplier"] == "Supplier C"].groupby("month")[["checked", "bad"]].sum()
c["rate"] = c["bad"] / c["checked"]
calm = c.loc[1:6]                                              # January-June = normal period
p_bar = calm["bad"].sum() / calm["checked"].sum()              # normal average defect rate
spread = (p_bar * (1 - p_bar) / c["checked"]) ** 0.5           # normal wobble
c["UCL"] = p_bar + 3 * spread
c["LCL"] = (p_bar - 3 * spread).clip(lower=0)
c["alarm"] = c["rate"] > c["UCL"]
alarm_months = list(c[c["alarm"]].index)

# ---------- PART 4: plan attainment (planning & control KPI) ----------
production["attainment_%"] = (production["actual"] / production["planned"] * 100).round(1)
production = production.set_index("month")

# ---------- PART 5: audit grade ----------
def grade(score):
    if score >= 90:
        return "A"
    if score >= 80:
        return "B"
    return "C"
audits["grade"] = audits["score"].apply(grade)

# ---------- PART 6: corrosion risk (links to my published coating research) ----------
# A weak coating lets corrosion start later. So if the coating process is out of control,
# the likelihood of corrosion goes up. Scores are simple assumptions on a 1 (low) to 5 (high) scale.
likelihood_bushing = 4 if alarm_months else 2
risk = pd.DataFrame({
    "part": ["Coated bushing (Supplier C)", "Cylinder head (Supplier B)", "Crankshaft (Supplier A)"],
    "likelihood": [likelihood_bushing, 2, 1],
    "severity": [4, 3, 3],
})
risk["risk_score"] = risk["likelihood"] * risk["severity"]      # risk = likelihood x severity

def risk_level(score):
    if score >= 12:
        return "High"
    if score >= 6:
        return "Medium"
    return "Low"
risk["level"] = risk["risk_score"].apply(risk_level)

# ---------- PART 7: one monthly table (easy to use in Power BI) ----------
monthly = c[["rate", "UCL", "LCL", "alarm"]].join(production[["planned", "actual", "attainment_%"]])
monthly = monthly.join(audits.set_index("month")[["score", "grade"]])

# ---------- PART 8: findings in plain words ----------
findings = []
worst_quality = suppliers["PPM"].idxmax()
findings.append(f"Quality: {worst_quality} has the highest PPM ({suppliers.loc[worst_quality, 'PPM']:.0f}); the others are about 1,000.")
worst_delivery = suppliers["OTD_%"].idxmin()
findings.append(f"Delivery: {worst_delivery} has the lowest on-time delivery ({suppliers.loc[worst_delivery, 'OTD_%']:.0f}%) and is on average {suppliers.loc[worst_delivery, 'avg_days_late']} days late when late.")
if alarm_months:
    findings.append(f"Control chart: Supplier C was out of control in months {alarm_months}.")
    in_alarm = production.loc[alarm_months, "attainment_%"].mean()
    other = production.drop(alarm_months)["attainment_%"].mean()
    findings.append(f"Production: plan attainment was {in_alarm:.1f}% in those months versus {other:.1f}% in the other months.")
findings.append(f"Audit: grade C in months {list(audits[audits['grade'] == 'C']['month'])}.")
top_risk = risk.sort_values("risk_score", ascending=False).iloc[0]
findings.append(f"Corrosion risk: {top_risk['part']} scores {top_risk['risk_score']} ({top_risk['level']}).")

# ---------- PART 9: charts ----------
plt.figure(figsize=(9, 4))
plt.plot(c.index, c["rate"] * 100, marker="o", label="Defect rate")
plt.plot(c.index, c["UCL"] * 100, "r--", label="Upper limit (UCL)")
plt.plot(c.index, c["LCL"] * 100, "g--", label="Lower limit (LCL)")
plt.axhline(p_bar * 100, color="grey", linestyle=":", label="Normal average")
plt.title("Supplier C: defect rate per month")
plt.xlabel("Month")
plt.ylabel("Bad parts (%)")
plt.legend()
plt.savefig("control_chart.png", dpi=120, bbox_inches="tight")

plt.figure(figsize=(9, 4))
plt.bar(production.index, production["attainment_%"], color="#1F4E79")
plt.axhline(100, color="red", linestyle="--", label="Plan = 100%")
plt.ylim(80, 102)
plt.title("Production plan attainment per month")
plt.xlabel("Month")
plt.ylabel("Cars built / cars planned (%)")
plt.legend()
plt.savefig("plan_chart.png", dpi=120, bbox_inches="tight")

# ---------- PART 10: write the Excel report ----------
with pd.ExcelWriter("quality_report.xlsx", engine="openpyxl") as writer:
    pd.DataFrame({"Findings": findings}).to_excel(writer, sheet_name="Findings", index=False)
    suppliers.to_excel(writer, sheet_name="Supplier KPIs")
    monthly.to_excel(writer, sheet_name="Monthly summary")
    risk.to_excel(writer, sheet_name="Corrosion risk", index=False)
    c.to_excel(writer, sheet_name="Control chart")
    production.to_excel(writer, sheet_name="Plan vs actual")
    audits.to_excel(writer, sheet_name="Audits", index=False)
    writer.sheets["Findings"].column_dimensions["A"].width = 120
    writer.sheets["Control chart"].add_image(Image("control_chart.png"), "I2")
    writer.sheets["Plan vs actual"].add_image(Image("plan_chart.png"), "G2")

print(suppliers)
print()
for line in findings:
    print("-", line)
