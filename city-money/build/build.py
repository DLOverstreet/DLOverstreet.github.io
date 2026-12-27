"""Build the "Where Your City's Money Goes" pages.

  python3 build.py              rebuild every published page
  python3 build.py --next 5     also publish the next 5 cities in the queue
  python3 build.py --check      stop with an error if a page looks wrong

Local context comes from data/notes.json: {"mesa-az": {"text": "...", "sources": [["City of Mesa", "https://..."]]}}
A city in the queue without a note is skipped and reported.
"""
import csv, html, json, math, re, statistics, sys, datetime
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent; DATA = ROOT / "data"
BASE = "https://dloverstreet.github.io/city-money/"
SUB = "https://polimetrics.substack.com/subscribe?utm_source=city-money"
SN = dict(zip("AL AK AZ AR CA CO CT DE DC FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY".split(),
 "Alabama,Alaska,Arizona,Arkansas,California,Colorado,Connecticut,Delaware,District of Columbia,Florida,Georgia,Hawaii,Idaho,Illinois,Indiana,Iowa,Kansas,Kentucky,Louisiana,Maine,Maryland,Massachusetts,Michigan,Minnesota,Mississippi,Missouri,Montana,Nebraska,Nevada,New Hampshire,New Jersey,New Mexico,New York,North Carolina,North Dakota,Ohio,Oklahoma,Oregon,Pennsylvania,Rhode Island,South Carolina,South Dakota,Tennessee,Texas,Utah,Vermont,Virginia,Washington,West Virginia,Wisconsin,Wyoming".split(",")))
REV = {"sales_tax": "Sales taxes", "property_tax": "Property taxes", "other_taxes": "Other taxes and licenses", "state_money": "Money from the state", "federal_money": "Money from the federal government", "local_money": "Money from other local governments", "utility_bills": "Water, sewer, trash and power bills", "fees": "Other fees and charges", "other_revenue": "Fines, interest and everything else"}
EXP = {"police": "Police", "fire": "Fire", "streets": "Streets", "parks_libraries": "Parks and libraries", "utilities": "Water, sewer, trash and power", "transit_airports": "Transit and airports", "housing": "Housing and community development", "health_welfare": "Health and social services", "courts_jails": "Courts and jails", "administration": "Running city offices", "schools": "Schools", "interest": "Interest on debt", "other_spending": "Everything else"}
CMP = {"police": "Police", "fire": "Fire", "streets": "Streets", "parks_libraries": "Parks and libraries", "administration": "Running city offices", "sales_tax": "Sales taxes collected", "property_tax": "Property taxes collected"}
OVER = {"Honolulu City And County": "Honolulu", "San Francisco City And County": "San Francisco", "Denver City And County": "Denver", "Nashville-Davidson County Metropolitan Government": "Nashville", "Washington Dc": "Washington", "Columbus Consolidated Government": "Columbus", "Augusta-Richmond County Consolidated Government": "Augusta", "Macon-Bibb County": "Macon", "Athens-Clarke County Unified Government": "Athens", "Lafayette City-Parish": "Lafayette", "Butte-Silver Bow City And County": "Butte", "Mt Juliet City": "Mt. Juliet", "West Springfield Town": "West Springfield"}
E = html.escape

def slug(r): return re.sub(r"[^a-z0-9]+", "-", f"{r['city']} {r['state']}".lower()).strip("-")
def load():
    out = []
    for r in csv.DictReader(open(DATA / "city-finances-2024.csv")):
        r = {k: int(v) if k not in ("id", "city", "state", "county", "fiscal_year_end") else v for k, v in r.items()}
        n = OVER.get(r["city"], r["city"]); r["city"] = re.sub(r"^(St|Mt|Ft) ", r"\1. ", n); r["slug"] = slug(r); out.append(r)
    return out
def big(n):
    if n >= 1e9: return f"${n/1e9:.1f} billion"
    if n >= 1e6: return f"${n/1e6:.0f} million" if n >= 1e7 else f"${n/1e6:.1f} million"
    return f"${n:,.0f}"
def pc(r, k): return r[k] / r["population"]
def pct(a, b): return 100 * a / b
def peers(r, all_):
    o = [x for x in all_ if x["id"] != r["id"]]
    return sorted(o, key=lambda x: abs(math.log(x["population"] / r["population"])))[:20]
def typical(k, ps):
    v = [pc(x, k) for x in ps if x[k] > 0]
    return statistics.median(v) if len(v) >= 8 else None
def join(xs): return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " and " + xs[-1]

CSS = """:root{color-scheme:light;--ink:#16293f;--body:#3a4757;--muted:#5d6877;--accent:#1f5f9e;--line:#e3e7ed;--bg:#f6f7f9;--surface:#fff;--track:#eef1f5;--mark:#d9480f}
*{box-sizing:border-box;margin:0;padding:0}body{font-family:Inter,-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Helvetica,Arial,sans-serif;line-height:1.6;color:var(--body);background:var(--bg);-webkit-font-smoothing:antialiased}
a{color:var(--accent)}a:focus-visible,button:focus-visible,input:focus-visible,textarea:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
header{background:var(--ink)}header div{max-width:760px;margin:auto;padding:14px 20px;display:flex;justify-content:space-between;gap:16px;align-items:center}header a{color:#fff;text-decoration:none;font-weight:600}header a+a{font-weight:500;font-size:15px;text-decoration:underline;text-underline-offset:3px}
main{max-width:760px;margin:auto;padding:32px 20px 56px;background:var(--surface)}h1{font-size:clamp(28px,6vw,38px);line-height:1.15;color:var(--ink);letter-spacing:-.02em;margin-bottom:14px}h2{font-size:22px;line-height:1.3;color:var(--ink);margin:40px 0 6px}.sub{color:var(--muted);font-size:15px;margin-bottom:16px}p{max-width:66ch}p+p{margin-top:12px}.lead{font-size:18px}
.row{display:grid;grid-template-columns:1fr auto;gap:2px 12px;padding:7px 0}.row b{font-weight:500;color:var(--ink);font-size:15px}.row span{font-variant-numeric:tabular-nums;font-size:15px;color:var(--ink)}.bar{grid-column:1/-1;height:12px;background:var(--track);border-radius:0 4px 4px 0;position:relative}.bar i{display:block;height:100%;background:var(--accent);border-radius:0 4px 4px 0;min-width:2px}.bar u{position:absolute;top:-4px;height:20px;width:3px;margin-left:-1px;background:var(--mark);box-shadow:0 0 0 2px var(--surface)}
.key{display:flex;gap:18px;flex-wrap:wrap;font-size:14px;color:var(--body);margin-bottom:8px}.key i{display:inline-block;width:18px;height:12px;background:var(--accent);border-radius:0 3px 3px 0;margin-right:6px;vertical-align:-1px}.key u{display:inline-block;width:3px;height:16px;background:var(--mark);margin-right:7px;vertical-align:-3px}
.cta{background:var(--ink);color:#dfe6ee;border-radius:8px;padding:22px;margin-top:40px}.cta h2{color:#fff;margin:0 0 6px}.btn{display:inline-block;margin-top:14px;background:#fff;color:var(--ink);text-decoration:none;font-weight:600;padding:11px 18px;border-radius:6px}
textarea{width:100%;font:13px/1.5 ui-monospace,Menlo,Consolas,monospace;padding:10px;border:1px solid var(--line);border-radius:6px;color:var(--body);background:var(--bg);resize:vertical}button{font:600 15px Inter,sans-serif;margin-top:8px;padding:10px 16px;border:1px solid var(--accent);color:var(--accent);background:#fff;border-radius:6px;cursor:pointer}
.note{font-size:14px;color:var(--muted)}footer{border-top:1px solid var(--line);margin-top:40px;padding-top:18px}
.cities{list-style:none;margin-top:14px}.cities a{display:flex;justify-content:space-between;gap:12px;padding:13px 0;border-bottom:1px solid var(--line);text-decoration:none;color:var(--ink);font-weight:500}.cities span{color:var(--muted);font-weight:400;font-variant-numeric:tabular-nums}input{width:100%;font:16px Inter,sans-serif;padding:11px 12px;border:1px solid #aab4c0;border-radius:6px;margin-top:6px}label{font-weight:500;color:var(--ink)}
@media print{header,.cta,button,textarea{display:none}main{padding:0}}"""
FONT = '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap">'

def head(title, desc, url, extra=""):
    return f'<!DOCTYPE html>\n<html lang="en"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{E(title)}</title><meta name="description" content="{E(desc)}"><link rel="canonical" href="{url}"><meta property="og:type" content="website"><meta property="og:title" content="{E(title)}"><meta property="og:description" content="{E(desc)}"><meta property="og:url" content="{url}"><meta name="twitter:card" content="summary">{FONT}<style>{CSS}</style>{extra}</head><body>'
def ld(o): return '<script type="application/ld+json">' + json.dumps(o).replace("</", "<\\/") + "</script>"

def bars(r, names, total):
    items = sorted(((k, r[k]) for k in names if r[k] > 0), key=lambda t: -t[1])
    small = [(k, v) for k, v in items if v / total < .01]; items = [(names[k], v) for k, v in items if v / total >= .01]
    top = max(v for _, v in items); out = ""
    for n, v in items:
        out += f'<div class="row" title="{E(n)}: {big(v)}, {pct(v,total):.0f}% of the total"><b>{E(n)}</b><span>${v/r["population"]:,.0f}</span><div class="bar"><i style="width:{100*v/top:.1f}%"></i></div></div>'
    if small: out += f'<p class="note">Not shown because each is under 1% of the total: {E(join([names[k].lower() for k, _ in small]))}.</p>'
    return out

def diff(a, b):
    d = 100 * (a / b - 1)
    if d > 100: return f"{a/b:.1f} times as much as"
    return "about the same as" if abs(d) < 5 else f"{abs(d):.0f}% {'more' if d > 0 else 'less'} than"

def page(r, all_, notes):
    c, st = r["city"], SN[r["state"]]; full = f"{c}, {st}"; url = BASE + r["slug"] + "/"; pop = r["population"]; ps = peers(r, all_)
    R, X = r["total_revenue"], r["total_spending"]
    rt = sorted(((k, r[k]) for k in REV), key=lambda t: -t[1])[:2]; et = sorted(((k, r[k]) for k in EXP if k != "other_spending"), key=lambda t: -t[1])[:2]
    comp = [(k, pc(r, k), typical(k, ps)) for k in CMP]; comp = [(k, a, t) for k, a, t in comp if a > 0 and t]
    mx = max(max(a, t) for _, a, t in comp)
    crow = "".join(f'<div class="row" title="{E(c)}: ${a:,.0f} per resident. Typical similar city: ${t:,.0f}"><b>{CMP[k]}</b><span>${a:,.0f} <span style="color:var(--muted)">vs ${t:,.0f}</span></span><div class="bar"><i style="width:{100*a/mx:.1f}%"></i><u style="left:{100*t/mx:.1f}%"></u></div></div>' for k, a, t in comp)
    sv = [(k, a, t) for k, a, t in comp if k not in ("sales_tax", "property_tax")]
    far = sorted(sv, key=lambda x: -x[1])[:2]
    ctext = ", and ".join(f"${a:,.0f} per resident on {CMP[k].lower()}, {diff(a, t)} the typical similar city" for k, a, t in far)
    tx = {k: (a, t) for k, a, t in comp}; ttext = ""
    if "sales_tax" in tx: a, t = tx["sales_tax"]; ttext += f" It collected ${a:,.0f} per resident in sales taxes, {diff(a, t)} the typical similar city that has one."
    if "property_tax" in tx: a, t = tx["property_tax"]; ttext += f" Property taxes came to ${a:,.0f} per resident, {diff(a, t)} the typical similar city."
    near = join([f"{x['city']} ({x['state']})" for x in ps[:6]])
    n = notes[r["slug"]]; src = "(" + ", ".join(f'<a href="{E(u)}">{E(l)}</a>' for l, u in n["sources"]) + ")"; zero = [CMP[k].lower() for k in ("police", "fire", "parks_libraries") if r[k] == 0]
    ztext = f' <p>The city reported no spending on {join(zero)}, which usually means a county, special district or another city provides it.</p>' if zero else ""
    yr = "the year ending June 30, 2024" if r["fiscal_year_end"] == "0630" else "the fiscal year covered by the Census Bureau's 2024 survey"
    lead = "The largest piece was" if r["other_spending"] <= et[0][1] else "Outside of a catch-all group for everything else, the largest piece was"
    desc = f"How {full} raises and spends its money: ${X/pop:,.0f} per resident, broken down by service and compared with similar cities, using Census Bureau data."
    emb = f'<iframe src="{url}embed.html" title="How {E(full)} spends its money" width="100%" height="770" style="border:0;max-width:640px"></iframe><p>Chart: <a href="https://polimetrics.substack.com/">PoliMetrics</a></p>'
    body = f"""<header><div><a href="{BASE}">Where Your City's Money Goes</a><a href="{SUB}">Subscribe</a></div></header><main>
<h1>Where {E(c)}'s money goes</h1>
<p class="lead">{E(full)} has {pop:,} residents. In {yr}, the city spent {big(X)}, or ${X/pop:,.0f} for each person who lives there. {lead} {E(EXP[et[0][0]].lower())}, followed by {E(EXP[et[1][0]].lower())}.</p>
<p>{E(n['text'])} {src}</p>
<h2>What the city spends on</h2><p class="sub">Dollars per resident, including construction</p>{bars(r, EXP, X)}{ztext}
<h2>Where the money comes from</h2><p class="sub">Dollars per resident</p>{bars(r, REV, R)}
<p style="margin-top:12px">{E(REV[rt[0][0]])} brought in {big(rt[0][1])}, or {pct(rt[0][1],R):.0f}% of what the city took in. {E(REV[rt[1][0]])} brought in another {big(rt[1][1])}, or {pct(rt[1][1],R):.0f}%.</p>
<h2>How {E(c)} compares</h2><p class="sub">Dollars per resident, against the 20 cities closest in population</p>
<div class="key"><span><i></i>{E(c)}</span><span><u></u>Typical similar city</span></div>{crow}
<p style="margin-top:12px">{E(c)} spent {ctext}.{ttext}</p>
<p>The closest cities in size are {E(near)}. Cities differ in what they're responsible for, so a gap can reflect who provides a service as much as how much is spent on it.</p>
<div class="cta"><h2>Get more like this</h2><p>PoliMetrics is a free newsletter that explains public budgets and policy with charts and plain language.</p><a class="btn" href="{SUB}&utm_content={r['slug']}">Subscribe to PoliMetrics</a></div>
<h2>Use this chart</h2><p>Reporters, teachers and anyone else can use these charts for free with credit to PoliMetrics. Paste this into your page:</p>
<textarea id="em" rows="4" readonly aria-label="Embed code">{E(emb)}</textarea><button type="button" id="cp">Copy embed code</button>
<footer class="note"><p>Source: <a href="https://www.census.gov/programs-surveys/gov-finances.html">U.S. Census Bureau, 2024 Annual Survey of State and Local Government Finances</a>, individual unit file, calculations by PoliMetrics. "Typical" is the median of similar cities that report the item, among cities whose numbers passed the same data checks. Spending leaves out payments of debt principal and into pension funds. The Census Bureau hasn't reviewed these calculations. It cautions that figures for single cities can contain reporting errors, and the totals won't match a city's own budget exactly because the Census Bureau sorts spending its own way.</p>
<p><a href="{BASE}">All cities</a> · <a href="{BASE}data/city-finances-2024.csv">Download the data</a> · <a href="https://dloverstreet.github.io/">Dallin Overstreet</a></p></footer></main>
<script>document.getElementById('cp').onclick=function(){{var t=document.getElementById('em'),b=this;t.select();(navigator.clipboard?navigator.clipboard.writeText(t.value):Promise.reject()).then(function(){{b.textContent='Copied'}},function(){{b.textContent='Press and hold the text to copy'}})}}</script></body></html>"""
    meta = ld({"@context": "https://schema.org", "@type": "WebPage", "name": f"Where {c}'s money goes", "url": url, "description": desc, "about": {"@type": "City", "name": full}, "author": {"@type": "Person", "name": "Dallin Overstreet", "url": "https://dloverstreet.github.io/"}, "isPartOf": {"@type": "WebSite", "name": "Where Your City's Money Goes", "url": BASE}})
    d = ROOT / r["slug"]; d.mkdir(exist_ok=True)
    (d / "index.html").write_text(head(f"Where {full}'s Money Goes: City Budget Breakdown", desc, url, meta) + body)
    (d / "embed.html").write_text(head(f"How {full} spends its money", desc, url, '<meta name="robots" content="noindex">') + f'<main style="padding:16px 16px 20px"><h2 style="margin-top:0">How {E(full)} spends its money</h2><p class="sub">Dollars per resident, 2024</p>{bars(r, EXP, X)}<p class="note" style="margin-top:10px">Source: U.S. Census Bureau. Chart: <a href="{url}" target="_blank" rel="noopener">PoliMetrics</a></p></main></body></html>')

def index(pub, all_):
    lis = "".join(f'<li><a href="{r["slug"]}/">{E(r["city"])}, {E(SN[r["state"]])}<span>${r["total_spending"]/r["population"]:,.0f} per resident</span></a></li>' for r in sorted(pub, key=lambda r: (SN[r["state"]], r["city"])))
    desc = "See what your city spends on police, fire, streets, parks and water, where the money comes from, and how it compares with cities the same size."
    ds = ld({"@context": "https://schema.org", "@type": "Dataset", "name": "U.S. city government finances by service and revenue source, 2024", "description": f"Revenue and spending for {len(all_)} U.S. cities with 25,000 or more residents, sorted into plain-language categories from the Census Bureau's 2024 Annual Survey of State and Local Government Finances. Leaves out cities whose figures were mostly estimated by the Census Bureau.", "url": BASE, "keywords": ["city budgets", "municipal finance", "local government spending", "property tax", "sales tax"], "isAccessibleForFree": True, "temporalCoverage": "2023-07/2024-06", "spatialCoverage": "United States", "creator": {"@type": "Person", "name": "Dallin Overstreet", "url": "https://dloverstreet.github.io/"}, "isBasedOn": "https://www.census.gov/programs-surveys/gov-finances.html", "distribution": [{"@type": "DataDownload", "encodingFormat": "text/csv", "contentUrl": BASE + "data/city-finances-2024.csv"}]})
    (ROOT / "index.html").write_text(head("Where Your City's Money Goes: City Budgets in Plain Language", desc, BASE, ds) + f"""<header><div><a href="{BASE}">Where Your City's Money Goes</a><a href="{SUB}">Subscribe</a></div></header><main><h1>Where your city's money goes</h1><p class="lead">{desc}</p>
<h2>Find a city</h2><label for="q">Search by city or state</label><input id="q" type="search" autocomplete="off"><ul class="cities" id="l">{lis}</ul><p id="none" class="note" hidden style="margin-top:12px">That city isn't here yet. New ones are added every week.</p>
<div class="cta"><h2>Get more like this</h2><p>PoliMetrics is a free newsletter that explains public budgets and policy with charts and plain language.</p><a class="btn" href="{SUB}&utm_content=index">Subscribe to PoliMetrics</a></div>
<h2>Get the data</h2><p>The full table covers {len(all_)} cities with at least 25,000 residents. <a href="data/city-finances-2024.csv">Download it as a CSV</a> and use it freely with credit to PoliMetrics and the Census Bureau.</p>
<footer class="note"><p>Source: <a href="https://www.census.gov/programs-surveys/gov-finances.html">U.S. Census Bureau, 2024 Annual Survey of State and Local Government Finances</a>, calculations by PoliMetrics. A city is left out if the Census Bureau estimated 5% or more of its dollars or if its numbers look implausible next to similar cities. The Census Bureau hasn't reviewed these calculations.</p><p><a href="https://dloverstreet.github.io/">Dallin Overstreet</a></p></footer></main>
<script>var q=document.getElementById('q'),n=document.getElementById('none'),l=[].slice.call(document.querySelectorAll('#l li'));q.oninput=function(){{var s=q.value.trim().toLowerCase(),c=0;l.forEach(function(e){{var h=e.textContent.toLowerCase().indexOf(s)<0;e.hidden=h;c+=!h}});n.hidden=c>0}}</script></body></html>""")
    today = datetime.date.today().isoformat()
    (ROOT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + "".join(f"<url><loc>{u}</loc></url>" for u in [BASE] + [BASE + r["slug"] + "/" for r in pub]) + "</urlset>\n")

def check(pub):
    bad = []
    for r in pub:
        t = (ROOT / r["slug"] / "index.html").read_text(); body = re.sub(r"<(style|script).*?</\1>", "", t, flags=re.S)
        if abs(sum(r[k] for k in EXP) - r["total_spending"]) > 1 or abs(sum(r[k] for k in REV) - r["total_revenue"]) > 1: bad.append((r["slug"], "totals don't add up"))
        for w in (r"\bnan\b", "None", "—", r"\$0 ", r"\{", r"\}"):
            if re.search(w, body): bad.append((r["slug"], f"contains {w!r}"))
        if re.search(r"(?<![&#\w]);|\w;(?=\s)", re.sub(r"&\w+;|&#\w+;", "", re.sub(r"<[^>]+>", " ", body))): bad.append((r["slug"], "contains a semicolon"))
    return bad

if __name__ == "__main__":
    all_ = load(); by = {r["slug"]: r for r in all_}; P = json.loads((DATA / "published.json").read_text()); notes = json.loads((DATA / "notes.json").read_text())
    want = int(sys.argv[sys.argv.index("--next") + 1]) if "--next" in sys.argv else 0; new = []
    for s in list(P["queue"]):
        if len(new) >= want: break
        if s not in by: print("SKIPPED, not in the data:", s); P["queue"].remove(s); continue
        if s not in notes: print("SKIPPED, needs a local note:", s); continue
        P["queue"].remove(s); P["published"].append(s); new.append(s)
    pub = [by[s] for s in P["published"]]
    for r in pub: page(r, all_, notes)
    index(pub, all_)
    bad = check(pub)
    if bad: print("PROBLEMS:", bad); sys.exit(1)
    (DATA / "published.json").write_text(json.dumps(P, indent=1) + "\n")
    print("published:", len(pub), "| new:", new, "| still queued:", len(P["queue"]))
