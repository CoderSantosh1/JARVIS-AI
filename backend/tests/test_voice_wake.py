from app.agent.planner import rule_based_fallback_plan
from app.database.database import SessionLocal
from app.voice.listener import format_wake_greeting, matches_wake_phrase
from app.voice.text_to_speech import TextToSpeechService


def test_hey_raj_wake_phrase_matching():
    matched, trailing = matches_wake_phrase("Hey Raj", "hey raj")
    assert matched is True
    assert trailing == ""

    matched2, trailing2 = matches_wake_phrase("Hey Raj Chrome kholo", "hey raj")
    assert matched2 is True
    assert trailing2 == "chrome kholo"

    matched3, _ = matches_wake_phrase("Open calculator", "hey raj")
    assert matched3 is False

    assert format_wake_greeting("hey raj", user_name="Santosh") == "Hey Santosh"


def test_planner_wake_greeting_raj_for_santosh():
    db = SessionLocal()
    try:
        plan = rule_based_fallback_plan(db, "Hey Raj")
        assert plan.intent == "wake_greeting"
        assert "Hey Santosh" in plan.reply
        assert "Raj" in plan.reply
        assert plan.requires_tools is False
    finally:
        db.close()


def test_tts_windows_sapi_fallback_queues_cleanly(monkeypatch):
    tts = TextToSpeechService()
    monkeypatch.setattr(tts, "is_voice_downloaded", lambda _vid: False)
    monkeypatch.setattr(tts, "_ensure_worker", lambda: None)
    res = tts.speak("Hey Santosh", language="en")
    assert res["ok"] is True
    assert res["engine"] == "windows_sapi"
