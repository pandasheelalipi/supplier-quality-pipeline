# STEP 1 - Make pretend ("synthetic") data from three departments and save it in the "inbox" folder.
#   deliveries.csv  = from Logistics / Quality: what each supplier delivered, how many bad, how late
#   audits.csv      = from Quality: process audit score of Supplier C's coating process
#   production.csv  = from Production Planning: cars planned vs cars really built each month

import os
import random
import pandas as pd

random.seed(1)                        # same "random" numbers every run
os.makedirs("inbox", exist_ok=True)   # create the folder if it does not exist

suppliers = ["Supplier A", "Supplier B", "Supplier C"]

# ---------- deliveries ----------
rows = []
for month in range(1, 13):
    for supplier in suppliers:
        for delivery in range(4):
            checked = random.randint(3000, 5000)       # parts the inspector checked
            bad_rate = 0.001                           # normal: 1 bad part in 1000
            if supplier == "Supplier C" and month in (7, 8, 9):
                bad_rate = 0.006                       # PROBLEM 1: quality drops
            bad = round(checked * bad_rate * random.uniform(0.7, 1.3))

            late_chance = 0.10                         # normal: 1 delivery in 10 is late
            if supplier == "Supplier B":
                late_chance = 0.35                     # PROBLEM 2: Supplier B is often late
            late_days = 0
            if random.random() < late_chance:
                late_days = random.randint(1, 4)
            rows.append([month, supplier, checked, bad, late_days])
pd.DataFrame(rows, columns=["month", "supplier", "checked", "bad", "late_days"]).to_csv("inbox/deliveries.csv", index=False)

# ---------- audits (Supplier C coating process) ----------
rows = []
for month in range(1, 13):
    score = 90
    if month in (7, 8, 9):
        score = 72
    rows.append([month, score + random.randint(-3, 3)])
pd.DataFrame(rows, columns=["month", "score"]).to_csv("inbox/audits.csv", index=False)

# ---------- production plan vs real production ----------
rows = []
for month in range(1, 13):
    planned = 1000                                     # cars planned per month
    actual = planned * random.uniform(0.96, 1.00)      # normally we build 96-100% of the plan
    if month in (7, 8, 9):
        actual = planned * random.uniform(0.86, 0.91)  # parts shortage: we build less
    rows.append([month, planned, round(actual)])
pd.DataFrame(rows, columns=["month", "planned", "actual"]).to_csv("inbox/production.csv", index=False)

print("Done. Created 3 files in the inbox folder.")
