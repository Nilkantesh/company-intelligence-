"""3-post generator, each post <= LIMIT chars. Uses Claude API if ANTHROPIC_API_KEY is set, else free templates."""
import os, json, requests
LIMIT = 275
HOOK = "But why is this product mix important for future growth? 👇"

def _fit(t, n=LIMIT):
    t = t.strip()
    if len(t) <= n: return t
    return t[:n-1].rsplit(" ", 1)[0].rstrip(",;:→-") + "…"

def template_posts(co, segs, drivers):
    name, ind = co["name"].replace(" Limited", "").replace(" Ltd", ""), (co["industry"] or co["sector"] or "").lower()
    top = [f'{s["segment"]} ({s["revenue_pct"]:.0f}%)' if s.get("revenue_pct") is not None else s["segment"] for s in segs[:3]]
    head = f"{name} isn’t just a generic {ind} company."
    body = " " + (co["description"] if not segs and co["description"] and "starter record" not in co["description"] else "")
    if top: body = f" Its mix: {', '.join(top)}."
    p1 = _fit(head + body, LIMIT - len(HOOK) - 2) + "\n\n" + HOOK
    lines = [f'{s.get("emoji") or "▪️"} {s["segment"]} → {s.get("description") or ""}'.strip() for s in segs[:4]]
    stages = {k: [s["segment"] for s in segs if s["stage"] == k] for k in ("existing", "emerging", "future")}
    tail = "\n" + " | ".join(f"{lab}: {', '.join(v)}" for lab, v in
        (("Engines", stages["existing"]), ("Emerging", stages["emerging"]), ("Future", stages["future"])) if v)
    p2 = _fit("\n".join(lines) + tail) if lines else ""
    p3 = _fit("🚀 Future growth could come from:\n" + "\n".join(f"→ {d}" for d in drivers[:4])) if drivers else ""
    return [p1, p2, p3]

def claude_posts(co, segs, drivers, news):
    data = {"company": co["name"], "industry": co["industry"], "segments": segs, "drivers": drivers, "recent_news": news}
    prompt = f"""Write 3 X/Twitter posts about this company using ONLY the data below (never invent numbers).
Each post MUST be <= {LIMIT} characters. Few emojis.
Post 1: start "{co['name']} isn’t just a generic {co['industry']} company." then what it does, biggest exposures, segment revenue shares if given, why the mix matters; end with: {HOOK}
Post 2: lines like "🧠 Segment → what it does", then which are existing engines, emerging engines, future drivers.
Post 3: "🚀 Future growth could come from:" then 4 lines "→ driver".
Return JSON list of 3 strings only.
DATA: {json.dumps(data, default=str)[:6000]}"""
    r = requests.post("https://api.anthropic.com/v1/messages", timeout=60,
        headers={"x-api-key": os.environ["ANTHROPIC_API_KEY"], "anthropic-version": "2023-06-01", "content-type": "application/json"},
        json={"model": os.getenv("CLAUDE_MODEL", "claude-sonnet-5-5"), "max_tokens": 900, "messages": [{"role": "user", "content": prompt}]})
    r.raise_for_status()
    txt = r.json()["content"][0]["text"].strip().strip("`").removeprefix("json").strip()
    return [_fit(p) for p in json.loads(txt)[:3]]

def generate(co, segs, drivers, news):
    if os.getenv("ANTHROPIC_API_KEY"):
        try: return claude_posts(co, segs, drivers, news), "Claude API"
        except Exception as e: print("Claude API failed, using template:", e)
    return template_posts(co, segs, drivers), "Template (free)"
