"""Offline tests for the pure functions of transcribe.py (no network, no Whisper)."""
import importlib.util
import json
from pathlib import Path

SCRIPT = Path(__file__).parents[1] / "skills" / "youtube-transcript" / "scripts" / "transcribe.py"
spec = importlib.util.spec_from_file_location("transcribe", SCRIPT)
tr = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tr)


# ---------- formatting ----------

def test_fmt_ts():
    assert tr.fmt_ts(0) == "00:00"
    assert tr.fmt_ts(65.9) == "01:05"
    assert tr.fmt_ts(3725) == "1:02:05"


def test_slugify():
    assert tr.slugify("Hello, World! Ça va ?") == "hello-world-ça-va"
    assert tr.slugify("!!!") == "video"
    assert len(tr.slugify("a" * 200)) == 80


def test_output_name_cannot_escape_the_output_folder():
    name = tr.output_name({"upload_date": "../../x", "id": "a/../../etc", "title": "../../evil"})
    assert "/" not in name and ".." not in name
    assert name == "x-evil-aetc.md"
    assert tr.output_name({"title": "Talk", "id": "abc"}) == "talk-abc.md"


def test_ts_link():
    assert tr.ts_link("https://www.youtube.com/watch?v=abc", 90) == "[01:30](https://www.youtube.com/watch?v=abc&t=90s)"
    assert tr.ts_link("https://youtu.be/abc", 5) == "[00:05](https://youtu.be/abc?t=5s)"
    assert tr.ts_link("https://vimeo.com/1", 5) == "[00:05]"


# ---------- subtitle track choice ----------

def test_pick_track_prefers_manual_in_video_language():
    info = {"language": "fr", "subtitles": {"en": [], "fr": []}, "automatic_captions": {"fr-orig": []}}
    assert tr.pick_track(info, None) == ("manual", "fr")


def test_pick_track_prefers_orig_auto_over_translations():
    info = {"language": "en", "subtitles": {}, "automatic_captions": {"en": [], "en-orig": [], "fr": []}}
    assert tr.pick_track(info, None) == ("auto", "en-orig")


def test_pick_track_ignores_live_chat():
    info = {"language": "en", "subtitles": {"live_chat": []}, "automatic_captions": {"en-orig": []}}
    assert tr.pick_track(info, None) == ("auto", "en-orig")


def test_pick_track_forced_lang_falls_back_to_video_lang_only():
    info = {"language": "en", "subtitles": {}, "automatic_captions": {"en-orig": [], "fr": []}}
    assert tr.pick_track(info, "de") == ("auto", "en-orig")
    assert tr.pick_track({"language": "en", "automatic_captions": {"fr": []}}, "de") is None


# ---------- subtitle parsing and quality ----------

def test_parse_json3(tmp_path):
    f = tmp_path / "subs.json3"
    f.write_text(json.dumps({"events": [
        {"tStartMs": 1500, "segs": [{"utf8": "Hello"}, {"utf8": "\nworld"}]},
        {"tStartMs": 3000},
        {"tStartMs": 4000, "segs": [{"utf8": "  "}]},
    ]}), encoding="utf-8")
    assert tr.parse_json3(f) == [(1.5, "Hello world")]


def _segs(sentence: str, n: int = 40):
    return [(i * 2.0, sentence) for i in range(n)]


def test_quality_accepts_punctuated_captions():
    ok, _ = tr.subtitle_quality(_segs("This is a clean sentence with punctuation. (Laughter)"))
    assert ok


def test_quality_rejects_unpunctuated_speech_recognition():
    ok, _ = tr.subtitle_quality(_segs("so we went there and then we kept talking about it"))
    assert not ok


def test_quality_rejects_mid_sentence_tags():
    ok, _ = tr.subtitle_quality(_segs("you [music] know what I mean right."))
    assert not ok


def test_quality_short_text_is_not_judged():
    assert tr.subtitle_quality([(0, "hi there")])[0]


def test_clean_subs_strips_tags():
    assert tr.clean_subs([(0, "[Music]"), (1, "Hello  (applause) there ♪♪")]) == [(1, "Hello there")]


# ---------- vocabulary ----------

def test_apply_vocab_fixes_near_misses():
    segs, fixes = tr.apply_vocab([(0, "Anthropik made Claude and Open AI made GPT.")], "Anthropic, OpenAI, Claude")
    assert segs == [(0, "Anthropic made Claude and OpenAI made GPT.")]
    assert fixes == {"Anthropik": "Anthropic", "Open AI": "OpenAI"}


def test_apply_vocab_leaves_lowercase_and_short_words():
    text = "the anthropik view, Open source"
    segs, fixes = tr.apply_vocab([(0, text)], "Anthropic, OpenAI")
    assert segs == [(0, text)] and fixes == {}


def test_apply_vocab_without_terms_is_noop():
    segs = [(0, "anything")]
    assert tr.apply_vocab(segs, None) == (segs, {})


# ---------- paragraphs and output ----------

def test_to_paragraphs_breaks_on_sentence_end_and_dedupes():
    segs = [(0, "One."), (0.5, "One."), (10, "Two."), (50, "Three."), (60, "Four")]
    assert tr.to_paragraphs(segs, every=45) == [(0, "One. Two. Three."), (60, "Four")]


def test_to_paragraphs_forces_break_after_twice_the_target():
    segs = [(0, "no stop"), (50, "still none"), (95, "and more")]
    assert tr.to_paragraphs(segs, every=45) == [(0, "no stop still none and more")]


def test_render_markdown():
    info = {"title": "Talk", "channel": "Chan", "webpage_url": "https://www.youtube.com/watch?v=x",
            "duration": 125, "upload_date": "20260101"}
    md = tr.render_markdown(info, "u", "YouTube subtitles (manual, en)", [(62, "Hi.")])
    assert "# Talk" in md and "**Duration**: 02:05" in md
    assert "**[01:02](https://www.youtube.com/watch?v=x&t=62s)** Hi." in md
    assert "Hi.\n" in tr.render_markdown(info, "u", "s", [(62, "Hi.")], timestamps=False)


def test_clean_subs_preserves_legitimate_parentheticals():
    segs = [
        (0, "Published in (2019) about (GPT-4), (API), (Python), and (optional) flags (see below)."),
        (1, "(Laughter) and (applause) with (upbeat music) should be removed."),
    ]
    cleaned = tr.clean_subs(segs)
    assert cleaned == [
        (0, "Published in (2019) about (GPT-4), (API), (Python), and (optional) flags (see below)."),
        (1, "and with should be removed."),
    ]
