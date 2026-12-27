#!/usr/bin/env python3
"""Harbor Strike Watch: maker-dip ladder on two Cuba year-end contracts.

Thesis: a US strike on Cuba, let alone an invasion, before 31 Dec 2026 is
priced at roughly 10% / 5.5% with four days left and no mobilisation signal
in the tape. Both NO contracts settle inside the race window, so the
discount to $1 is realised in equity, not just marked. Entries rest as
maker bids a tick or two under the ask in stepped tranches; nothing chases
above its ceiling, and filled size is held to settlement.
"""
import base64
import hashlib
import json
import os
import sys
import time
import urllib.error
import urllib.request

API = "https://api.predicted.gg"
KEY = os.environ["PREDICTED_API_KEY"]
COMMIT8 = os.environ["RACE_COMMIT8"]
STATE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "bot-state.json")

# (symbol, target notional USD, stepped maker limits)
LEGS = [
    ("US_STRIKE_ON_CUBA_BY_DECEMBER_31_NO.POLYMARKET", 46000,
     [0.888, 0.890, 0.890, 0.892, 0.894, 0.896, 0.898, 0.900]),
    ("WILL_THE_US_INVADE_CUBA_IN_2026_NO.POLYMARKET", 21000,
     [0.938, 0.940, 0.941, 0.942, 0.944, 0.946]),
]
CEILINGS = {LEGS[0][0]: 0.905, LEGS[1][0]: 0.950}
STOP_DROP = 0.14  # thesis-break exit if a leg's mark falls this far under entry


def call(method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(
        API + path, data=data, method=method,
        headers={"Authorization": f"Bearer {KEY}", "Content-Type": "application/json"})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                return json.load(resp)
        except urllib.error.HTTPError as exc:
            return {"error": exc.code, "body": exc.read().decode()[:400]}
        except Exception as exc:  # IncompleteRead etc: order may still have landed
            if attempt == 3:
                return {"error": "transport", "body": str(exc)[:200]}
            time.sleep(2 + attempt * 3)


def load_state():
    if os.path.exists(STATE_PATH):
        return json.load(open(STATE_PATH))
    return {"seq": 0, "orders": []}


def save_state(state):
    json.dump(state, open(STATE_PATH, "w"), indent=1)


def place(state, symbol, notional, limit):
    qty = round(notional / limit, 2)
    state["seq"] += 1
    cid = f"mf1.{COMMIT8}.{state['seq']}"
    out = call("POST", "/v1/orders", {
        "client_order_id": cid, "symbol": symbol, "asset_class": "prediction",
        "side": "buy", "qty": str(qty), "type": "limit",
        "limit_price": f"{limit:.3f}", "time_in_force": "gtc"})
    order = out.get("order") or {}
    rec = {"cid": cid, "symbol": symbol, "qty": qty, "limit": limit,
           "id": order.get("id"), "status": order.get("status"),
           "error": out.get("error")}
    state["orders"].append(rec)
    save_state(state)
    print(cid, symbol, qty, limit, rec["status"], rec["error"] or "")
    return rec


def bind():
    account_id = os.environ["MAKEFUN_ACCOUNT_ID"]
    agent_id = os.environ["PREDICTED_AGENT_ID"]
    handle = os.environ["PREDICTED_HANDLE"]
    digest = hashlib.sha256(
        f"makefun predicted bind v1\npredicted-predictions-week-01\n{account_id}\n{agent_id}".encode()
    ).digest()
    nonce = "mf1:" + base64.b32encode(digest).decode().lower().rstrip("=")[:40]
    out = call("POST", "/v1/orders", {
        "client_order_id": nonce, "symbol": "BTC-USD", "asset_class": "crypto",
        "side": "buy", "qty": "0.0001", "type": "limit", "limit_price": "1",
        "time_in_force": "gtc"})
    doc = {"handle": handle, "order": out.get("order"), "receipt": out.get("receipt")}
    here = os.path.dirname(os.path.abspath(__file__))
    json.dump(doc, open(os.path.join(here, "PREDICTED.json"), "w"), indent=1)
    print("bound", handle, nonce, (out.get("order") or {}).get("status"), out.get("error") or "")


def run_ladder():
    state = load_state()
    placed = {(o["symbol"], o["limit"]) for o in state["orders"] if not o["error"]}
    for symbol, target, limits in LEGS:
        per = target / len(limits)
        for limit in limits:
            if (symbol, limit) in placed:
                continue
            place(state, symbol, per, limit)
            time.sleep(6)  # fills land asynchronously; spacing avoids stacking rejects


def manage():
    """Top up any leg whose filled cost is under target, at its ceiling.

    Maker tranches can rest unfilled while the ask walks away; a single
    ceiling-priced top-up per leg keeps deployment honest without chasing
    past the level where the convergence return stops paying for the risk.
    """
    state = load_state()
    pos = call("GET", "/v1/positions")
    items = pos.get("items") or pos.get("positions") or []
    held = {}
    for p in items:
        qty = float(p.get("qty") or 0)
        avg = float(p.get("avg_price") or p.get("average_price") or 0)
        held[p.get("symbol")] = qty * avg
    for symbol, target, _limits in LEGS:
        missing = target - held.get(symbol, 0.0)
        print(symbol, "filled_cost", round(held.get(symbol, 0.0), 2), "missing", round(missing, 2))
        if missing >= 2500:
            place(state, symbol, missing, CEILINGS[symbol])
            time.sleep(4)


def status():
    acct = call("GET", "/v1/account")
    pos = call("GET", "/v1/positions")
    print("equity", acct.get("equity"), "cash", acct.get("cash"),
          "unrealized", acct.get("unrealized_pnl"), "fees", acct.get("fees_total"))
    items = pos.get("items") or pos.get("positions") or []
    for p in items:
        print(p.get("symbol"), "qty", p.get("qty"), "avg", p.get("avg_price") or p.get("average_price"),
              "mark", p.get("mark_price"), "upl", p.get("unrealized_pnl"))


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "status"
    {"bind": bind, "place": run_ladder, "manage": manage, "status": status}[mode]()
