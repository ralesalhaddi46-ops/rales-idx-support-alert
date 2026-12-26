import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

import requests
import yfinance as yf

from indicators import enrich_indicators

WIB = timezone(timedelta(hours=7))
BASE_DIR = Path(__file__).resolve().parent.parent
WATCHLIST_PATH = BASE_DIR / "data" / "watchlist.json"
ALERTS_LOG_PATH = BASE_DIR / "data" / "alerts_log.json"


def load_json(path: Path) -> Dict[str, Any]:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def save_json(path: Path, data: Dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write("\n")


def evaluate_signal(
    close_price: float,
    support_low: float,
    support_high: float,
    status: str,
    candle_dir: str,
    rsi14: float,
    vol_ratio: float,
    prev_state: Optional[Dict[str, Any]],
    bar_date: str,
    cooldown_days: int = 3,
    weekly_reset: bool = True,
) -> Dict[str, Any]:
    if status.upper() == "PAUSED":
        return {"action": "SKIP_PAUSED", "state": prev_state or {"status": "PAUSED"}}

    support_sig = f"{support_low}-{support_high}"
    prev_state = prev_state or {}

    # Reset jika level support diubah manual
    level_changed = prev_state.get("support_sig") != support_sig
    last_bar = prev_state.get("last_bar_date")
    last_trigger_date = prev_state.get("last_trigger_date")

    if not level_changed and last_bar == bar_date:
        return {"action": "SKIP_SAME_BAR", "state": prev_state}

    # Tentukan sinyal dasar berbasis area support
    if close_price < support_low:
        signal = "BREAKDOWN"
    elif support_low <= close_price <= support_high:
        signal = "AT_SUPPORT"
    elif close_price <= support_high * 1.02:
        signal = "WATCH_NEAR_SUPPORT"
    else:
        signal = "ABOVE_SUPPORT"

    # Cek cooldown & reset mingguan
    in_cooldown = False
    if not level_changed and last_trigger_date and signal == prev_state.get("last_signal"):
        d_now = datetime.strptime(bar_date, "%Y-%m-%d").date()
        d_prev = datetime.strptime(last_trigger_date, "%Y-%m-%d").date()
        same_week = d_now.isocalendar()[:2] == d_prev.isocalendar()[:2]
        if (d_now - d_prev).days < cooldown_days and (not weekly_reset or same_week):
            in_cooldown = True

    should_notify = signal in {"BREAKDOWN", "AT_SUPPORT", "WATCH_NEAR_SUPPORT"} and not in_cooldown
    new_state = {
        "status": "TRIGGERED" if should_notify else prev_state.get("status", "IDLE"),
        "support_sig": support_sig,
        "last_bar_date": bar_date,
        "last_signal": signal,
        "last_trigger_date": bar_date if should_notify else last_trigger_date,
        "last_close": round(close_price, 2),
        "candle_dir": candle_dir,
        "rsi14": round(rsi14, 2),
        "vol_ratio": round(vol_ratio, 2),
    }

    return {
        "action": "NOTIFY" if should_notify else "NO_NOTIFY",
        "signal": signal,
        "state": new_state,
    }


def send_telegram(text: str) -> None:
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    chat_id = os.getenv("TELEGRAM_CHAT_ID")
    if not token or not chat_id:
        return
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    requests.post(url, json={"chat_id": chat_id, "text": text}, timeout=15)


def send_ntfy(text: str) -> None:
    topic = os.getenv("NTFY_TOPIC")
    if not topic:
        return
    requests.post(
        f"https://ntfy.sh/{topic}",
        data=text.encode("utf-8"),
        headers={"Title": "RALES IDX Support Alert"},
        timeout=15,
    )


def run() -> None:
    watchlist = load_json(WATCHLIST_PATH)
    log = load_json(ALERTS_LOG_PATH)
    states = log.setdefault("states", {})

    rules = watchlist.get("default_rules", {})
    cooldown_days = int(rules.get("cooldown_days", 3))
    weekly_reset = bool(rules.get("weekly_reset", True))

    messages: List[str] = []
    latest_bar_date: Optional[str] = None

    for item in watchlist.get("items", []):
        ticker = item["ticker"]
        status = item.get("status", "ACTIVE")
        support_low = float(item["support_low"])
        support_high = float(item["support_high"])

        if status.upper() == "PAUSED":
            continue

        hist = yf.download(ticker, period="6mo", interval="1d", progress=False, auto_adjust=False)
        if hist is None or hist.empty:
            continue

        if hasattr(hist.columns, "levels") and len(hist.columns.levels) > 1:
            hist.columns = hist.columns.get_level_values(0)

        enriched = enrich_indicators(hist)
        last = enriched.iloc[-1]
        bar_date = enriched.index[-1].strftime("%Y-%m-%d")
        latest_bar_date = max(latest_bar_date or bar_date, bar_date)

        res = evaluate_signal(
            close_price=float(last["Close"]),
            support_low=support_low,
            support_high=support_high,
            status=status,
            candle_dir=str(last["candle_dir"]),
            rsi14=float(last["rsi14"]),
            vol_ratio=float(last["vol_ratio"]),
            prev_state=states.get(ticker),
            bar_date=bar_date,
            cooldown_days=cooldown_days,
            weekly_reset=weekly_reset,
        )

        states[ticker] = res["state"]
        if res["action"] == "NOTIFY":
            messages.append(
                f"[{res['signal']}] {ticker} Close: {float(last['Close']):,.0f} "
                f"| Support: {support_low:,.0f}-{support_high:,.0f} "
                f"| {last['candle_dir']} | RSI14: {float(last['rsi14']):.1f} "
                f"| Vol: {float(last['vol_ratio']):.2f}x ({bar_date})"
            )

    log["last_run_wib"] = datetime.now(WIB).strftime("%Y-%m-%d %H:%M:%S WIB")
    if latest_bar_date:
        log["last_bar_date"] = latest_bar_date

    save_json(ALERTS_LOG_PATH, log)

    if messages:
        body = "RALES IDX Support Alert\n" + "\n".join(messages)
        print(body)
        send_telegram(body)
        send_ntfy(body)
    else:
        print("Tidak ada alert baru pada bar terakhir.")


if __name__ == "__main__":
    run()
