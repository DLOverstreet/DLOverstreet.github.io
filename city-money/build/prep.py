"""Turn the Census Bureau's 2024 city finance file into one row per city.

Usage: python3 prep.py <folder with the unzipped 2024 Individual Unit Files>
Source: https://www2.census.gov/programs-surveys/gov-finances/tables/2024/
Keeps cities of 25,000+ people whose numbers were reported by the city
(under 5% of dollars estimated by the Census Bureau) and that pass basic checks.
"""
import csv, collections, glob, math, re, statistics, sys
from pathlib import Path

SRC = Path(sys.argv[1]); OUT = Path(__file__).resolve().parent.parent / "data"
ST = dict(zip("01 02 04 05 06 08 09 10 11 12 13 15 16 17 18 19 20 21 22 23 24 25 26 27 28 29 30 31 32 33 34 35 36 37 38 39 40 41 42 44 45 46 47 48 49 50 51 53 54 55 56".split(),
 "AL AK AZ AR CA CO CT DE DC FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY".split()))

def revenue(c):
    p, f = c[0], c[1:]
    if not f.isdigit(): return None
    if c == "T01": return "property_tax"
    if c == "T09": return "sales_tax"
    if p == "T": return "other_taxes"
    if p == "C": return "state_money"
    if p == "B": return "federal_money"
    if p == "D": return "local_money"
    if p == "A": return "utility_bills" if f in ("80", "81", "91", "92", "93") else "fees"
    if p == "U": return "other_revenue"

SPEND = {"62": "police", "24": "fire", "44": "streets", "45": "streets", "61": "parks_libraries", "52": "parks_libraries",
 "80": "utilities", "81": "utilities", "91": "utilities", "92": "utilities", "93": "utilities", "94": "transit_airports", "01": "transit_airports",
 "50": "housing", "32": "health_welfare", "36": "health_welfare", "77": "health_welfare", "79": "health_welfare",
 "25": "courts_jails", "04": "courts_jails", "05": "courts_jails", "23": "administration", "29": "administration", "31": "administration",
 "12": "schools", "16": "schools", "18": "schools", "21": "schools"}
def spending(c):
    p, f = c[0], c[1:]
    if not f.isdigit(): return None
    if p == "I": return "interest"
    if p in "EFG": return SPEND.get(f, "other_spending")
    if p in "JLM": return "other_spending"

REV = "sales_tax property_tax other_taxes state_money federal_money local_money utility_bills fees other_revenue".split()
EXP = "police fire streets parks_libraries utilities transit_airports housing health_welfare courts_jails administration schools interest other_spending".split()

def clean(n):
    n = re.sub(r"\s+(CITY|TOWN|VILLAGE|BOROUGH|MUNICIPALITY)$", "", n)
    n = " ".join(w if w in ("OF",) else w.capitalize() if "-" not in w else "-".join(x.capitalize() for x in w.split("-")) for w in n.split()).replace(" OF ", " of ")
    return re.sub(r"\bMc([a-z])", lambda m: "Mc" + m.group(1).upper(), n)

pid = {}
for l in open(glob.glob(str(SRC / "Fin_PID_*.txt"))[0], encoding="latin1"):
    pid[l[:12]] = (l[12:76].strip(), l[76:111].strip(), int(l[116:125].strip() or 0), l[140:144])
rows = collections.defaultdict(lambda: collections.Counter()); imp = collections.Counter(); tot = collections.Counter()
for l in open(glob.glob(str(SRC / "*FinEstDAT*.txt"))[0], encoding="latin1"):
    i = l[:12]
    if i[2] != "2": continue
    c, a = l[12:15], int(l[15:27]) * 1000
    for k in (revenue(c), spending(c)):
        if k:
            rows[i][k] += a; tot[i] += a
            if l[31:33].strip() in ("I", "M"): imp[i] += a
keep, drop = [], collections.Counter()
for i, r in rows.items():
    name, county, pop, fy = pid[i]
    if pop < 25000: continue
    if not tot[i] or imp[i] / tot[i] >= .05: drop["mostly estimated by Census"] += 1; continue
    keep.append(dict(id=i, city=clean(name), state=ST[i[:2]], county=county, population=pop, fiscal_year_end=fy,
        total_revenue=sum(r[k] for k in REV), total_spending=sum(r[k] for k in EXP), **{k: r[k] for k in REV + EXP}))
mp = {}
for lo in (25e3, 50e3, 1e5, 2.5e5):
    v = [k["police"] / k["population"] for k in keep if k["population"] >= lo and k["population"] < lo * 2.5 and k["police"]]; mp[lo] = statistics.median(v)
def ok(k):
    m = mp[max(x for x in mp if x <= k["population"])]; pp = k["police"] / k["population"]
    if not .5 < k["total_revenue"] / max(k["total_spending"], 1) < 2: return False
    if k["police"] and not m / 2.5 < pp < m * 2.25: return False
    return True
good = [k for k in keep if ok(k)]; drop["failed a plausibility check"] = len(keep) - len(good)
good.sort(key=lambda k: -k["population"])
with open(OUT / "city-finances-2024.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(good[0])); w.writeheader(); w.writerows(good)
print(len(good), "cities kept,", dict(drop))
