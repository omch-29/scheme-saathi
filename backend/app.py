"""Scheme Saathi backend: AWS Lambda (Python 3.12) behind API Gateway.

Routes (via CloudFront /api/*):
  POST /api/match   -> eligibility matching + Amazon Translate
  GET  /api/stats   -> anonymous usage counters (DynamoDB)
  GET  /api/health  -> liveness check

No personal data is stored. DynamoDB only holds two counters.
"""
import base64
import json
import logging
import os

try:  # boto3 ships with the Lambda runtime; optional for local tests
    import boto3
except ImportError:  # pragma: no cover
    boto3 = None

log = logging.getLogger()
log.setLevel(logging.INFO)

HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(HERE, "schemes.json"), encoding="utf-8") as _f:
    SCHEMES = json.load(_f)["schemes"]

LANGS = {"en", "hi", "mr"}
LEVELS = ["class_8", "class_9_10", "class_11_12", "diploma", "ug", "pg", "phd"]
CATEGORIES = ["General", "EWS", "OBC", "SBC", "VJNT", "SC", "ST"]
MAX_RESULTS = 10

MISSING_TEXT = {
    "state": "Tell us your state to confirm this",
    "income": "Add your family income to confirm this",
    "minority": "Tell us if you belong to a minority community to confirm this",
    "technical": "Tell us if your course is technical or professional to confirm this",
    "percentage": "Add your last exam marks to confirm this",
    "age": "Add your age to confirm this",
    "gender": "Add your gender to confirm this",
}


# ----------------------------------------------------------------- profile
def _num(v, lo, hi, as_float=False):
    try:
        n = float(v)
    except (TypeError, ValueError):
        return None
    if n != n or not (lo <= n <= hi):
        return None
    return n if as_float else int(n)


def _bool(v):
    if isinstance(v, bool):
        return v
    if isinstance(v, str):
        s = v.strip().lower()
        if s in ("yes", "true", "1", "y"):
            return True
        if s in ("no", "false", "0", "n"):
            return False
    return None


def normalize_profile(raw):
    """Validate input. Returns (profile, error_message)."""
    if not isinstance(raw, dict):
        return None, "Invalid request body"
    level = raw.get("level")
    category = raw.get("category")
    if level not in LEVELS:
        return None, "Please choose your current level of study"
    if category not in CATEGORIES:
        return None, "Please choose your category"
    gender = raw.get("gender")
    state = raw.get("state")
    profile = {
        "level": level,
        "category": category,
        "age": _num(raw.get("age"), 5, 100),
        "gender": gender if gender in ("M", "F", "O") else None,
        "state": state.strip()[:40] if isinstance(state, str) and state.strip() else None,
        "income": _num(raw.get("income"), 0, 10**9),
        "minority": _bool(raw.get("minority")),
        "technical": _bool(raw.get("technical")),
        "percentage": _num(raw.get("percentage"), 0, 100, as_float=True),
        "disability": _num(raw.get("disability"), 0, 100) or 0,
        "ex_ward": bool(_bool(raw.get("ex_ward"))),
    }
    return profile, None


# ---------------------------------------------------------------- matching
def _lakh(n):
    return f"{n / 100000:g} lakh"


def evaluate(profile, scheme):
    """Return a result dict if the person is not ruled out, else None."""
    r = scheme["rules"]
    reasons, missing = [], []

    if r.get("states"):
        if profile["state"] is None:
            missing.append("state")
        elif profile["state"] not in r["states"]:
            return None
        else:
            reasons.append(f"You live in {profile['state']}")

    if r.get("categories"):
        if profile["category"] not in r["categories"]:
            return None
        reasons.append(f"Your category ({profile['category']}) is covered")

    if r.get("gender"):
        if profile["gender"] is None:
            missing.append("gender")
        elif profile["gender"] != r["gender"]:
            return None
        else:
            reasons.append("This scheme is for women and girls")

    if r.get("min_age") or r.get("max_age"):
        age = profile["age"]
        if age is None:
            missing.append("age")
        elif age < r.get("min_age", 0) or age > r.get("max_age", 200):
            return None
        else:
            reasons.append("Your age is within the allowed range")

    if r.get("levels"):
        if profile["level"] not in r["levels"]:
            return None
        reasons.append("Your level of study is covered")

    if r.get("max_income") is not None:
        if profile["income"] is None:
            missing.append("income")
        elif profile["income"] > r["max_income"]:
            return None
        else:
            reasons.append(f"Your family income is within the Rs {_lakh(r['max_income'])} limit")

    if r.get("requires_minority"):
        if profile["minority"] is None:
            missing.append("minority")
        elif not profile["minority"]:
            return None
        else:
            reasons.append("You belong to a notified minority community")

    if r.get("disability_min"):
        if profile["disability"] < r["disability_min"]:
            return None
        reasons.append(f"Your disability is {r['disability_min']}% or more")

    if r.get("requires_technical"):
        if profile["technical"] is None:
            missing.append("technical")
        elif not profile["technical"]:
            return None
        else:
            reasons.append("Your course is technical or professional")

    if r.get("min_percentage") is not None:
        if profile["percentage"] is None:
            missing.append("percentage")
        elif profile["percentage"] < r["min_percentage"]:
            return None
        else:
            reasons.append(f"Your marks meet the {r['min_percentage']}% requirement")

    if r.get("requires_ex_serviceman_ward"):
        if not profile["ex_ward"]:
            return None
        reasons.append("Your parent is or was in the armed forces")

    return {
        "id": scheme["id"],
        "name": scheme["name"],
        "name_en": scheme["name"],
        "provider": scheme["provider"],
        "category": scheme["category"],
        "benefit": scheme["benefit"],
        "documents": list(scheme["documents"]),
        "how_to_apply": scheme["how_to_apply"],
        "apply_url": scheme["apply_url"],
        "deadline_note": scheme["deadline_note"],
        "notes": list(scheme.get("notes", [])),
        "reasons": reasons,
        "missing": [MISSING_TEXT[m] for m in dict.fromkeys(missing)],
        "status": "partial" if missing else "eligible",
        "_priority": scheme.get("priority", 9),
    }


def match(profile):
    results = [x for x in (evaluate(profile, s) for s in SCHEMES) if x]
    results.sort(key=lambda x: (x["status"] != "eligible", x["_priority"], x["name"]))
    results = results[:MAX_RESULTS]
    for x in results:
        x.pop("_priority", None)
    return results


# -------------------------------------------------------------- translation
_translate_client = None
_cache = {}
_SCALARS = ("name", "provider", "category", "benefit", "how_to_apply", "deadline_note")
_LISTS = ("documents", "notes", "reasons", "missing")


def _client():
    global _translate_client
    if _translate_client is None:
        _translate_client = boto3.client(
            "translate", region_name=os.environ.get("AWS_REGION", "ap-south-1")
        )
    return _translate_client


def _translate_one(text, lang):
    key = (lang, text)
    if key not in _cache:
        resp = _client().translate_text(
            Text=text, SourceLanguageCode="en", TargetLanguageCode=lang
        )
        _cache[key] = resp["TranslatedText"]
    return _cache[key]


def translate_texts(texts, lang):
    """Translate a list of short strings. Batches lines to save API calls."""
    todo = [t for t in dict.fromkeys(texts) if (lang, t) not in _cache]
    batch, size = [], 0
    for t in todo + [None]:
        if t is not None and size + len(t.encode()) < 8000:
            batch.append(t)
            size += len(t.encode()) + 1
            continue
        if batch:
            try:
                resp = _client().translate_text(
                    Text="\n".join(batch), SourceLanguageCode="en", TargetLanguageCode=lang
                )
                parts = resp["TranslatedText"].split("\n")
                if len(parts) == len(batch):
                    for src, dst in zip(batch, parts):
                        _cache[(lang, src)] = dst
                else:
                    for src in batch:
                        _translate_one(src, lang)
            except Exception:
                log.exception("batch translate failed; trying one by one")
                for src in batch:
                    _translate_one(src, lang)
        batch, size = ([t], len(t.encode()) + 1) if t is not None else ([], 0)
    return [_cache.get((lang, t), t) for t in texts]


def translate_results(results, lang):
    if lang == "en" or not results or boto3 is None:
        return results, None
    texts = []
    for r in results:
        texts += [r[k] for k in _SCALARS if r.get(k)]
        for k in _LISTS:
            texts += r.get(k, [])
    try:
        out = iter(translate_texts(texts, lang))
    except Exception:
        log.exception("translation failed; returning English")
        return results, "Translation is unavailable right now, showing English."
    for r in results:
        for k in _SCALARS:
            if r.get(k):
                r[k] = next(out)
        for k in _LISTS:
            r[k] = [next(out) for _ in r.get(k, [])]
    return results, None


# ------------------------------------------------------------------- stats
def record_stats(n_matches):
    table = os.environ.get("TABLE_NAME")
    if not table or boto3 is None:
        return
    try:
        boto3.client("dynamodb").update_item(
            TableName=table,
            Key={"pk": {"S": "stats"}},
            UpdateExpression="ADD #c :one, #m :n",
            ExpressionAttributeNames={"#c": "checks", "#m": "matches"},
            ExpressionAttributeValues={":one": {"N": "1"}, ":n": {"N": str(n_matches)}},
        )
    except Exception:
        log.exception("could not record stats")


def read_stats():
    table = os.environ.get("TABLE_NAME")
    if not table or boto3 is None:
        return {"checks": 0, "matches": 0}
    try:
        item = boto3.client("dynamodb").get_item(
            TableName=table, Key={"pk": {"S": "stats"}}
        ).get("Item", {})
        return {
            "checks": int(item.get("checks", {}).get("N", 0)),
            "matches": int(item.get("matches", {}).get("N", 0)),
        }
    except Exception:
        log.exception("could not read stats")
        return {"checks": 0, "matches": 0}


# ----------------------------------------------------------------- handler
def _resp(status, body):
    return {
        "statusCode": status,
        "headers": {
            "Content-Type": "application/json; charset=utf-8",
            "Cache-Control": "no-store",
            "Access-Control-Allow-Origin": "*",
        },
        "body": json.dumps(body, ensure_ascii=False),
    }


def handle_match(body_text):
    try:
        raw = json.loads(body_text or "{}")
    except json.JSONDecodeError:
        return _resp(400, {"error": "Request must be JSON"})
    profile, err = normalize_profile(raw)
    if err:
        return _resp(400, {"error": err})
    lang = raw.get("lang") if raw.get("lang") in LANGS else "en"
    results = match(profile)
    results, warning = translate_results(results, lang)
    record_stats(len(results))
    return _resp(200, {"lang": lang, "count": len(results), "results": results, "warning": warning})


def handler(event, context):
    http = event.get("requestContext", {}).get("http", {})
    method, path = http.get("method", ""), event.get("rawPath", "")
    if method == "OPTIONS":
        return _resp(204, {})
    if method == "POST" and path.endswith("/match"):
        body = event.get("body") or ""
        if event.get("isBase64Encoded"):
            body = base64.b64decode(body).decode("utf-8")
        if len(body) > 4000:
            return _resp(413, {"error": "Request too large"})
        return handle_match(body)
    if method == "GET" and path.endswith("/stats"):
        return _resp(200, read_stats())
    if method == "GET" and path.endswith("/health"):
        return _resp(200, {"ok": True, "schemes": len(SCHEMES)})
    return _resp(404, {"error": "Not found"})
