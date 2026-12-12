"""NG8 Music Enhancer v1.0.7 â€” local Ollama composer for ACE-Step 1.5."""
import json
import urllib.request
import urllib.error
from functools import lru_cache

KEYS = [f"{r} {q}" for q in ("major", "minor") for r in
        "C C# Db D D# Eb E F F# Gb G G# Ab A A# Bb B".split()]
TIMES = ["2", "3", "4", "6"]
LANGS = "ar az bg bn ca cs da de el en es fa fi fr he hi hr ht hu id is it ja ko la lt ms ne nl no pa pl pt ro ru sa sk sr sv sw ta te th tl tr uk ur vi yue zh unknown".split()
FIELDS = ("tags", "lyrics", "bpm", "duration", "timesignature", "language", "keyscale")
DEFAULT_URL = "http://127.0.0.1:11434"

def request_json(url, payload=None, timeout=120):
    req = urllib.request.Request(url, data=None if payload is None else json.dumps(payload).encode(),
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as result:
            return json.load(result)
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"NG8 Music Enhancer: Ollama HTTP {e.code}: {detail}") from e
    except (OSError, ValueError) as e:
        raise RuntimeError(f"NG8 Music Enhancer: Ollama request failed at {url}: {e}") from e

@lru_cache(maxsize=1)
def installed_models():
    try:
        models = request_json(DEFAULT_URL + "/api/tags", timeout=1.0)
        return [m["name"] for m in models.get("models", []) if "name" in m]
    except RuntimeError:
        return []

def normalize(field, value):
    if field in ("tags", "lyrics"):
        if not isinstance(value, str):
            raise ValueError(f"{field} must be text")
        if field == "lyrics":
            value = value.replace("\\n", "\n")
            value = "\n".join(
                "[" + line.strip()[1:-1] + "]"
                if line.strip().startswith("(") and line.strip().endswith(")")
                else line
                for line in value.splitlines()
            )
        return value.strip()
    if field == "bpm":
        if isinstance(value, bool) or not 10 <= float(value) <= 300:
            raise ValueError("BPM must be 10â€“300")
        return round(float(value))
    if field == "duration":
        if isinstance(value, bool) or not 1 <= float(value) <= 600:
            raise ValueError("Duration must be 1â€“600 seconds")
        return float(value)
    value = str(value).strip()
    if field == "timesignature":
        value = value.split("/")[0]
    choices = {"keyscale": KEYS, "language": LANGS, "timesignature": TIMES}[field]
    for choice in choices:
        if choice.lower() == value.lower():
            return choice
    raise ValueError(f"Invalid {field}: {value!r}")

def schema_for(fields):
    props = {
        "tags": {"type":"string"}, "lyrics":{"type":"string"},
        "bpm":{"type":"integer","minimum":10,"maximum":300},
        "duration":{"type":"number","minimum":1,"maximum":600},
        "timesignature":{"type":"string","enum":TIMES},
        "language":{"type":"string","enum":LANGS},
        "keyscale":{"type":"string","enum":KEYS},
    }
    return {"type":"object","properties":{f:props[f] for f in fields},
            "required":list(fields),"additionalProperties":False}

SYSTEM = """You are a music composer preparing ACE-Step 1.5 inputs.
Return only the requested JSON object. Tags are concise, vivid global music style,
instrumentation, production, mood and rhythm. Lyrics contain original singable
lyrics with bracketed section labels, or only bracketed nonverbal arrangement cues
for instrumental music. Never put timestamps in tags. Structure cues are not
guaranteed time boundaries. Match lyric density to duration. Select an appropriate
BPM, key, time signature and ISO language from the allowed schema. Time signature
is the numerator string only. Use unknown language for instrumental tracks.
Respect every locked value. Do not rewrite lyrics when they are locked.
For instrumental music, do not include any singable words, humming or vocal samples.
Preserve all explicit musical and production requirements
from the user's description.
Retain detailed instrumentation, vocal timbre, vocal processing,
bass characteristics, dynamics and mixing preferences.
Do not reduce specific creative instructions to generic genre tags.
Use actual line breaks in lyrics and square brackets for
non-sung arrangement cues.
Match lyric density and arrangement to the requested duration.
Do not return markdown."""

class NG8MusicEnhancer:
    @classmethod
    def INPUT_TYPES(cls):
        return {"required":{
            "mode": (["Auto","Enhance","Manual","Simple"],),
            "ollama_url": ("STRING",{"default":DEFAULT_URL}),
            "ollama_model": (["(manual model name)"] + installed_models(),),
            "model_override": ("STRING",{"default":"gemma-heretic-vision"}),
            "think": ("BOOLEAN",{"default":False}),
            "max_tokens": ("INT",{"default":1024,"min":128,"max":16384,"step":128}),
            "num_ctx": ("INT",{"default":65536,"min":512,"max":131072,"step":1}),
            "keep_alive": ("STRING",{"default":"-1"}),
            "description": ("STRING",{"multiline":True,"default":""}),
            "instrumental": ("BOOLEAN",{"default":True}),
            "tags": ("STRING",{"multiline":True,"default":""}),
            "lock_tags": ("BOOLEAN",{"default":False}),
            "lyrics": ("STRING",{"multiline":True,"default":"[Instrumental]"}),
            "lock_lyrics": ("BOOLEAN",{"default":False}),
            "bpm": ("INT",{"default":138,"min":10,"max":300}),
            "lock_bpm": ("BOOLEAN",{"default":False}),
            "duration": ("FLOAT",{"default":30.0,"min":1.0,"max":600.0,"step":0.1}),
            "lock_duration": ("BOOLEAN",{"default":True}),
            "timesignature": (TIMES,{"default":"4"}),
            "lock_timesignature": ("BOOLEAN",{"default":False}),
            "language": (LANGS,{"default":"unknown"}),
            "lock_language": ("BOOLEAN",{"default":False}),
            "keyscale": (KEYS,{"default":"F minor"}),
            "lock_keyscale": ("BOOLEAN",{"default":False}),
            "seed": ("INT",{"default":0,"min":0,"max":0xffffffffffffffff,"control_after_generate":True}),
            "temperature": ("FLOAT",{"default":0.5,"min":0.0,"max":2.0,"step":0.05}),
            "timeout_seconds": ("INT",{"default":180,"min":10,"max":900}),
            "custom_system_prompt": ("STRING",{"multiline":True,"default":""}),
        }}
    RETURN_TYPES = ("STRING","STRING","INT","FLOAT","COMBO","COMBO","COMBO")
    RETURN_NAMES = FIELDS
    FUNCTION = "compose"
    CATEGORY = "NG8/Audio"
    DESCRIPTION = "Natural-language Simple mode and advanced Ollama music composition with native ACE-Step outputs."

    def compose(self, **kw):
        values = {f:normalize(f,kw[f]) for f in FIELDS}
        locked = {f for f in FIELDS if kw["lock_"+f]}
        simple = kw["mode"] == "Simple"

        if simple:
            locked = set()
        elif kw["mode"] == "Manual":
            locked = set(FIELDS)
        elif kw["mode"] == "Enhance" and values["lyrics"] not in ("","[Instrumental]"):
            locked.add("lyrics")
        if not simple and kw["instrumental"] and "language" not in locked:
            values["language"] = "unknown"
            locked.add("language")
        missing = [f for f in FIELDS if f not in locked]
        if missing:
            model = kw["ollama_model"]
            if model == "(manual model name)":
                model = kw["model_override"].strip()
            if not model:
                raise ValueError("Choose an Ollama model or enter its exact name.")
            url = kw["ollama_url"].strip().rstrip("/")
            if not url.startswith(("http://","https://")):
                raise ValueError("Ollama URL must begin with http:// or https://")
            if simple:
                if not kw["description"].strip():
                    raise ValueError("Simple mode requires a song description.")

                context = {
                    "description": kw["description"],
                    "mode": "Simple",
                    "instructions": (
                        "Act as a professional songwriter, composer and "
                        "music producer. Interpret the natural-language "
                        "description and create a complete original song. "
                        "Automatically determine all musical parameters, "
                        "genre, instrumentation, vocal style, lyrics, "
                        "language and arrangement. "
                        "Honor all explicit user requirements. "
                        "Infer whether the track is instrumental or vocal. "
                        "For instrumental music, use unknown language and "
                        "only bracketed nonverbal arrangement cues. "
                        "For vocal music, write complete original lyrics. "
                        "Default to 180 seconds if no duration is requested. "
                        "Create detailed musical tags suitable for ACE-Step. "
                        "Do not ask questions. Make creative decisions "
                        "for anything the user has not specified."
                    )
                }
            else:
                context = {
                    "description": kw["description"],
                    "instrumental": kw["instrumental"],
                    "current_values": values,
                    "locked_fields": sorted(locked),
                    "mode": kw["mode"]
                }
            payload = {"model":model,"stream":False,"think":kw["think"],"format":schema_for(missing),
                       "messages":[{"role":"system","content":SYSTEM+"\n"+kw["custom_system_prompt"]},
                                   {"role":"user","content":json.dumps(context,ensure_ascii=False)}],
                       "keep_alive":int(kw["keep_alive"]) if kw["keep_alive"].strip().lstrip("-").isdigit() else kw["keep_alive"],
                       "options":{"temperature":kw["temperature"],"seed":kw["seed"]%2147483647,"num_predict":max(4096,kw["max_tokens"]) if simple else kw["max_tokens"],"num_ctx":kw["num_ctx"]}}
            result = request_json(url+"/api/chat",payload,kw["timeout_seconds"])
            try:
                generated = json.loads(result["message"]["content"])
                updated = {f:normalize(f,generated[f]) for f in missing}
            except (KeyError,TypeError,ValueError) as e:
                raise RuntimeError(f"NG8 Music Enhancer: invalid Ollama output: {e}") from e
            values.update(updated)
            if not simple and kw["instrumental"] and "lyrics" in missing:
                lines = [line.strip() for line in values["lyrics"].splitlines() if line.strip()]
                values["lyrics"] = "\n".join(line for line in lines if line.startswith("[") and line.endswith("]")) or "[Instrumental]"
        preview = json.dumps(values,ensure_ascii=False,indent=2)
        print("[NG8 Music Enhancer] "+preview)
        return {"ui":{"text":[preview]},"result":tuple(values[f] for f in FIELDS)}

NODE_CLASS_MAPPINGS = {"NG8MusicEnhancer":NG8MusicEnhancer}
NODE_DISPLAY_NAME_MAPPINGS = {"NG8MusicEnhancer":"NG8 ACE-Step Music Enhancer"}
WEB_DIRECTORY = "./js"










