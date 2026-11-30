"""
Google Cloud Text-to-Speech with the Chirp 3 HD voices.

Facts that shape this client (verified in production by the newsTTS_Sol pipeline):
- Chirp 3 accepts no SSML and returns no word timestamps; text goes in as plain text,
- API keys are rejected: it needs a service account (OAuth bearer token, scope cloud-platform),
- a request is limited to 5000 bytes (we stay under 4500) and a single sentence over roughly 880
  characters is rejected (the Turkish text preparation splits long sentences first),
- LINEAR16 comes back as 24 kHz mono WAV, speakingRate is supported, billing is per character.

Credentials come from GOOGLE_APPLICATION_CREDENTIALS, the path of the service account JSON file.
The file is never copied, and neither it nor the token is ever logged.
"""
import base64
import json
import logging
import os
import re
import time

import numpy as np

ENDPOINT = "https://texttospeech.googleapis.com/v1/text:synthesize"
SCOPE = "https://www.googleapis.com/auth/cloud-platform"
LANGUAGE = "tr-TR"
DEFAULT_VOICE = "tr-TR-Chirp3-HD-Charon"
VOICES = ("tr-TR-Chirp3-HD-Charon", "tr-TR-Chirp3-HD-Kore")
MAX_REQUEST_BYTES = 4500
ATTEMPTS = 4
CHUNK_GAP = 0.15          # seconds of silence between the parts of a text that had to be split
CREDENTIALS_ENV = "GOOGLE_APPLICATION_CREDENTIALS"

SERVICE_ACCOUNT_HELP = (
    "Cloud Text-to-Speech does not accept API keys; it needs a service account: "
    "Console > IAM & Admin > Service Accounts > create one with the role 'Cloud Text-to-Speech User', "
    "Keys > Add key > JSON, then set GOOGLE_APPLICATION_CREDENTIALS to the path of that file "
    "(and enable the Text-to-Speech API on the project).")

log = logging.getLogger(__name__)
_credentials = {}


class ChirpError(RuntimeError):
    """Chirp cannot be used. The run must stop: there is no fallback voice for a published video."""


def credentials_path():
    path = os.environ.get(CREDENTIALS_ENV, "").strip()
    if not path:
        raise ChirpError(f"{CREDENTIALS_ENV} is not set. {SERVICE_ACCOUNT_HELP}")
    if not os.path.isfile(path):
        raise ChirpError(f"{CREDENTIALS_ENV} points to a file that does not exist.")
    try:
        with open(path, encoding="utf-8") as f:
            kind = json.load(f).get("type")
    except (OSError, ValueError, AttributeError):
        raise ChirpError(f"{CREDENTIALS_ENV} does not point to a readable JSON key file.") from None
    if kind != "service_account":
        raise ChirpError(f"{CREDENTIALS_ENV} is not a service account key. {SERVICE_ACCOUNT_HELP}")
    return path


def access_token():
    """Bearer token from the service account, refreshed when it expires."""
    path = credentials_path()
    creds = _credentials.get(path)
    if creds is None:
        from google.oauth2 import service_account
        creds = service_account.Credentials.from_service_account_file(path, scopes=[SCOPE])
        _credentials[path] = creds
    if not creds.valid:
        from google.auth.transport.requests import Request
        try:
            creds.refresh(Request())
        except Exception as e:
            raise ChirpError(f"Could not get a Google access token ({e.__class__.__name__}).") from None
    return creds.token


def check():
    """Fails with ChirpError unless credentials are present and a token can be obtained."""
    access_token()
    return True


def split_for_api(text, budget=None):
    """Splits text into pieces under the request byte budget: at sentence ends first, then between
    words; a cut inside a word only happens for an unbroken run longer than the budget."""
    budget = budget or MAX_REQUEST_BYTES

    def size(s):
        return len(s.encode("utf-8"))

    if size(text) <= budget:
        return [text]

    def pack(pieces):
        out, cur = [], ""
        for piece in pieces:
            candidate = piece if not cur else cur + " " + piece
            if size(candidate) <= budget:
                cur = candidate
            else:
                if cur:
                    out.append(cur)
                cur = piece
        if cur:
            out.append(cur)
        return out

    chunks = []
    sentences = re.findall(r"[^.!?…]+[.!?…]+[\"»”’)\]]*\s*|[^.!?…]+$", text)
    for part in pack([s.strip() for s in sentences if s.strip()]):
        if size(part) <= budget:
            chunks.append(part)
            continue
        for piece in pack(part.split(" ")):
            chunks.extend([piece] if size(piece) <= budget else _hard_split(piece, budget))
    return chunks


def _hard_split(s, budget):
    raw, out = s.encode("utf-8"), []
    while raw:
        piece, raw = raw[:budget], raw[budget:]
        while piece and raw and (raw[0] & 0xC0) == 0x80:   # never cut a multi-byte character
            raw = piece[-1:] + raw
            piece = piece[:-1]
        out.append(piece.decode("utf-8"))
    return out


def _explain(response):
    try:
        detail = response.json().get("error", {}).get("message", "")
    except ValueError:
        detail = ""
    detail = detail or response.text[:300]
    message = f"Chirp request failed with HTTP {response.status_code}: {detail}"
    if response.status_code in (401, 403) and "API keys are not supported" in response.text:
        message += " " + SERVICE_ACCOUNT_HELP
    return message


def _request(text, voice, rate):
    """One synthesize call; returns the WAV bytes. Retries network errors, 429 and 5xx."""
    import requests
    body = {"input": {"text": text}, "voice": {"languageCode": LANGUAGE, "name": voice},
            "audioConfig": {"audioEncoding": "LINEAR16"}}
    if float(rate) != 1.0:
        body["audioConfig"]["speakingRate"] = float(rate)
    for attempt in range(1, ATTEMPTS + 1):
        headers = {"Authorization": f"Bearer {access_token()}"}
        try:
            response = requests.post(ENDPOINT, headers=headers, json=body, timeout=120)
        except requests.RequestException as e:
            log.warning("Chirp network error (%s), attempt %d of %d", e.__class__.__name__, attempt, ATTEMPTS)
        else:
            if response.status_code == 200:
                return base64.b64decode(response.json()["audioContent"])
            if response.status_code != 429 and response.status_code < 500:
                raise ChirpError(_explain(response))
            log.warning("Chirp HTTP %d, attempt %d of %d", response.status_code, attempt, ATTEMPTS)
        if attempt < ATTEMPTS:
            time.sleep(2 ** attempt)
    raise ChirpError("Chirp gave up after repeated transient failures.")


def synthesize(text, path, settings):
    """Engine entry point: writes the narration of `text` to the WAV file `path`."""
    from animate_studio.tts import audio as A
    voice = settings.get("voice") or DEFAULT_VOICE
    rate = settings.get("rate", 1.0)
    parts = []
    for i, piece in enumerate(split_for_api(text)):
        part_path = f"{path}.part{i}.wav"
        with open(part_path, "wb") as f:
            f.write(_request(piece, voice, rate))
        if parts:
            parts.append(A.silence(CHUNK_GAP))
        parts.append(A.read(part_path))
        os.remove(part_path)
    A.write(path, np.concatenate(parts) if parts else A.silence(0.1))
