"""Chirp 3 client, with the HTTP layer and the token mocked (no network, no credentials)."""
import base64
import io
import json
import wave

import numpy as np
import pytest

from animate_studio.tts import chirp


def wav_bytes(seconds=0.4, sr=24000):
    buf = io.BytesIO()
    t = np.arange(int(sr * seconds)) / sr
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes((np.sin(2 * np.pi * 220 * t) * 8000).astype(np.int16).tobytes())
    return buf.getvalue()


class Response:
    def __init__(self, status, payload):
        self.status_code = status
        self._payload = payload
        self.text = json.dumps(payload)

    def json(self):
        return self._payload


def ok():
    return Response(200, {"audioContent": base64.b64encode(wav_bytes()).decode()})


@pytest.fixture
def api(monkeypatch):
    """Replaces requests.post with a scripted fake; returns the list of sent requests."""
    sent, script = [], []

    def post(url, headers, json, timeout):
        sent.append({"url": url, "headers": headers, "body": json})
        reply = script.pop(0) if script else ok()
        if isinstance(reply, Exception):
            raise reply
        return reply

    monkeypatch.setattr("requests.post", post)
    monkeypatch.setattr(chirp, "access_token", lambda: "test-token")
    monkeypatch.setattr(chirp.time, "sleep", lambda s: None)
    return sent, script


def test_request_body(api, tmp_path):
    sent, _ = api
    out = tmp_path / "a.wav"
    chirp.synthesize("Merhaba dünya.", str(out), {"voice": "tr-TR-Chirp3-HD-Kore", "rate": 1.1})
    req = sent[0]
    assert req["url"] == chirp.ENDPOINT
    assert req["headers"] == {"Authorization": "Bearer test-token"}
    assert req["body"]["input"] == {"text": "Merhaba dünya."}
    assert req["body"]["voice"] == {"languageCode": "tr-TR", "name": "tr-TR-Chirp3-HD-Kore"}
    assert req["body"]["audioConfig"] == {"audioEncoding": "LINEAR16", "speakingRate": 1.1}
    assert out.exists() and not list(tmp_path.glob("*.part*"))


def test_default_voice_and_rate(api, tmp_path):
    sent, _ = api
    chirp.synthesize("Bir.", str(tmp_path / "a.wav"), {})
    assert sent[0]["body"]["voice"]["name"] == chirp.DEFAULT_VOICE
    assert "speakingRate" not in sent[0]["body"]["audioConfig"]


def test_transient_errors_are_retried(api, tmp_path):
    import requests
    sent, script = api
    script += [Response(503, {}), requests.ConnectionError(), Response(429, {}), ok()]
    chirp.synthesize("Bir.", str(tmp_path / "a.wav"), {})
    assert len(sent) == 4


def test_gives_up_after_repeated_failures(api, tmp_path):
    sent, script = api
    script += [Response(500, {})] * chirp.ATTEMPTS
    with pytest.raises(chirp.ChirpError, match="gave up"):
        chirp.synthesize("Bir.", str(tmp_path / "a.wav"), {})
    assert len(sent) == chirp.ATTEMPTS


def test_client_error_is_not_retried_and_explained(api, tmp_path):
    sent, script = api
    script.append(Response(403, {"error": {"message": "API keys are not supported by this API."}}))
    with pytest.raises(chirp.ChirpError, match="service account"):
        chirp.synthesize("Bir.", str(tmp_path / "a.wav"), {})
    assert len(sent) == 1


def test_long_text_is_split_and_joined(api, tmp_path, monkeypatch):
    sent, _ = api
    monkeypatch.setattr(chirp, "MAX_REQUEST_BYTES", 60)
    text = " ".join(f"Bu {i}. cümle kısa ama çok sayıda." for i in range(6))
    chirp.synthesize(text, str(tmp_path / "a.wav"), {})
    assert len(sent) > 1
    assert all(len(r["body"]["input"]["text"].encode("utf-8")) <= 60 for r in sent)
    assert " ".join(r["body"]["input"]["text"] for r in sent).split() == text.split()


def test_split_keeps_multibyte_characters():
    text = "ğüşıöç" * 40
    parts = chirp.split_for_api(text, budget=50)
    assert "".join(parts) == text
    assert all(len(p.encode("utf-8")) <= 50 for p in parts)


def test_missing_credentials(monkeypatch):
    monkeypatch.delenv(chirp.CREDENTIALS_ENV, raising=False)
    with pytest.raises(chirp.ChirpError, match=chirp.CREDENTIALS_ENV):
        chirp.credentials_path()


def test_wrong_kind_of_credentials(monkeypatch, tmp_path):
    key = tmp_path / "key.json"
    key.write_text(json.dumps({"type": "authorized_user"}), encoding="utf-8")
    monkeypatch.setenv(chirp.CREDENTIALS_ENV, str(key))
    with pytest.raises(chirp.ChirpError, match="not a service account"):
        chirp.credentials_path()
