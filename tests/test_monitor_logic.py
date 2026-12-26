import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from monitor import evaluate_signal


def test_paused_ticker_is_skipped():
    res = evaluate_signal(
        close_price=225,
        support_low=220,
        support_high=234,
        status="PAUSED",
        candle_dir="BULLISH",
        rsi14=45,
        vol_ratio=1.2,
        prev_state=None,
        bar_date="2026-12-26",
    )
    assert res["action"] == "SKIP_PAUSED"


def test_manual_support_change_resets_cooldown():
    prev_state = {
        "status": "TRIGGERED",
        "support_sig": "3600-3650",
        "last_bar_date": "2026-12-26",
        "last_signal": "AT_SUPPORT",
        "last_trigger_date": "2026-12-26",
    }
    res = evaluate_signal(
        close_price=3670,
        support_low=3670,
        support_high=3670,
        status="ACTIVE",
        candle_dir="BULLISH",
        rsi14=42,
        vol_ratio=1.1,
        prev_state=prev_state,
        bar_date="2026-12-26",
    )
    assert res["action"] == "NOTIFY"
    assert res["signal"] == "AT_SUPPORT"
