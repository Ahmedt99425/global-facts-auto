"""Turns one script file (scripts/*.json) into a finished 9:16 Short.

usage: python make_short.py scripts/001-venus.json out
       python make_short.py scripts/003-antikythera-3d.json out plan   # voice and render plan only, for 3D films
"""
import hashlib, json, math, re, subprocess, sys, time, wave
from pathlib import Path

import cv2
import numpy as np
import requests
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent
FONT = str(ROOT / "assets" / "Anton-Regular.ttf")
W, H, FPS, SR = 1080, 1920, 30, 24000
ACCENT = (255, 176, 46)
MODEL_URL = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
MODEL_FILES = {
    "kokoro-v1.0.onnx": "7d5df8ecf7d4b1878015a32686053fd0eebe2bc377234608764cc0ef3636a6c5",
    "voices-v1.0.bin": "bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d",
}


# ---------- voice ----------
def load_voice():
    from kokoro_onnx import Kokoro
    folder = ROOT / "models"
    folder.mkdir(exist_ok=True)
    for name, digest in MODEL_FILES.items():
        path = folder / name
        if not path.exists():
            with requests.get(MODEL_URL + name, stream=True, timeout=120) as r:
                r.raise_for_status()
                with open(path, "wb") as f:
                    for chunk in r.iter_content(1 << 20):
                        f.write(chunk)
        with open(path, "rb") as f:
            if hashlib.file_digest(f, "sha256").hexdigest() != digest:
                path.unlink()
                raise SystemExit(f"{name}: download is damaged, run again")
    return Kokoro(str(folder / "kokoro-v1.0.onnx"), str(folder / "voices-v1.0.bin"))


def caption_groups(sentence, start, length):
    """Split a sentence into 1-3 word captions, timed by word length."""
    words = sentence.split()
    cost = [len(re.sub(r"\W", "", w)) + 2 + (4 if w[-1] in ",:;" else 0)
            + 6 * sum(c.isdigit() for c in w) for w in words]
    groups, cur = [], []
    for i, w in enumerate(words):
        cur.append(i)
        if len(cur) == 3 or w[-1] in ",:;.?!" or sum(len(words[j]) for j in cur) >= 12:
            groups.append(cur)
            cur = []
    if cur:
        groups.append(cur)
    for a, b in zip(groups, groups[1:]):       # no lonely last word: "a year." not "year."
        if len(b) == 1 and len(a) == 3 and words[a[-1]][-1] not in ",:;":
            b.insert(0, a.pop())
    total, t, out = sum(cost), start, []
    for g in groups:
        d = length * sum(cost[i] for i in g) / total
        out.append((t, t + d, " ".join(words[i] for i in g)))
        t += d
    return out


def narrate(data):
    kokoro = load_voice()
    audio, captions, spans, t = [], [], [], 0.0

    def add(samples):
        nonlocal t
        audio.append(samples.astype(np.float32))
        t += len(samples) / SR

    add(np.zeros(int(0.15 * SR)))
    for n, scene in enumerate(data["scenes"]):
        start = t if n else 0.0
        for sentence in scene["say"]:
            samples, rate = kokoro.create(sentence, voice=data["voice"], speed=data.get("speed", 1.0))
            assert rate == SR
            captions += caption_groups(sentence, t, len(samples) / SR)
            add(samples)
            add(np.zeros(int(0.22 * SR)))
        if n == len(data["scenes"]) - 1:
            add(np.zeros(int(0.6 * SR)))
        spans.append((start, t))
    return np.concatenate(audio), captions, spans


# ---------- music: generated here, so there is no licence to clear ----------
def make_music(seconds, seed):
    rng = np.random.default_rng(seed)
    n = int(seconds * SR)
    out = np.zeros(n + 4 * SR)
    root = 110 * 2 ** (rng.integers(-2, 3) / 12)
    chords = [(0, 7, 12, 15), (-4, 3, 8, 12), (-7, 0, 5, 8), (-2, 5, 10, 14)]
    bar = 4.0
    for b in range(math.ceil(seconds / bar)):
        chord = chords[b % 4]
        tt = np.arange(int((bar + 2) * SR)) / SR
        env = np.minimum(1, tt / 1.2) * np.minimum(1, (bar + 2 - tt) / 2)
        pad = sum(np.sin(2 * np.pi * root * 2 ** (s / 12) * d * tt)
                  for s in chord for d in (0.998, 1.002)) * env * 0.05
        i = int(b * bar * SR)
        m = min(len(pad), len(out) - i)
        out[i:i + m] += pad[:m]
        for k in range(8):
            f = root * 4 * 2 ** (chord[(k * 3) % 4] / 12)
            t2 = np.arange(int(1.2 * SR)) / SR
            note = (np.sin(2 * np.pi * f * t2) + 0.3 * np.sin(4 * np.pi * f * t2)) * np.exp(-4 * t2) * 0.07
            j = i + int(k * bar / 8 * SR)
            m = min(len(note), len(out) - j)
            if m > 0:
                out[j:j + m] += note[:m]
    out = out[:n]
    fade = np.minimum(1, np.minimum(np.arange(n) / (0.5 * SR), (n - np.arange(n)) / (1.0 * SR)))
    return (out * fade).astype(np.float32)


def write_wav(path, samples):
    with wave.open(str(path), "wb") as f:
        f.setnchannels(1); f.setsampwidth(2); f.setframerate(SR)
        f.writeframes((np.clip(samples, -1, 1) * 32767).astype("<i2").tobytes())


# ---------- pictures ----------
def nasa_image(visual, credits):
    """Fetch one picture from NASA's open image library."""
    api = "https://images-api.nasa.gov/search"
    tries = [{"nasa_id": visual["id"]}] if visual.get("id") else []
    tries.append({"q": visual["query"], "media_type": "image"})
    for params in tries:
        try:
            r = requests.get(api, params=params, timeout=30)
            r.raise_for_status()
            for item in r.json()["collection"]["items"][:5]:
                info = item["data"][0]
                if "©" in json.dumps(info, ensure_ascii=False) or "copyright" in json.dumps(info).lower():
                    continue
                files = requests.get(item["href"].replace("http:", "https:").replace(" ", "%20"), timeout=30).json()
                jpgs = [f for f in files if f.lower().endswith((".jpg", ".png"))]
                pick = next((f for tag in ("~large", "~orig", "~medium") for f in jpgs if tag in f), None)
                if not pick:
                    continue
                raw = requests.get(pick.replace("http:", "https:").replace(" ", "%20"), timeout=90).content
                img = cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_COLOR)
                if img is None or min(img.shape[:2]) < 500:
                    continue
                credits.append(f"{info['title']} ({info['nasa_id']}) - {info.get('secondary_creator') or 'NASA'}")
                print("picture:", credits[-1], img.shape)
                return cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        except (requests.RequestException, KeyError, IndexError, ValueError) as e:
            print("picture attempt failed:", params, e)
    return None


def commons_image(visual, credits):
    """Fetch a picture whose free licence was checked when the script was written."""
    for pause in (0, 5, 20):
        time.sleep(pause)
        try:
            r = requests.get(visual["url"], timeout=90, headers={
                "User-Agent": "global-facts-auto/1.0 (https://github.com/Ahmedt99425/global-facts-auto)"})
            r.raise_for_status()
            img = cv2.imdecode(np.frombuffer(r.content, np.uint8), cv2.IMREAD_COLOR)
            if img is not None:
                credits.append(visual["credit"])
                print("picture:", visual["credit"], img.shape)
                return cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        except requests.RequestException as e:
            print("picture attempt failed:", e)
    return None


def backdrop():
    y = np.linspace(0, 1, H)[:, None, None]
    img = (np.array([[[16, 20, 44]]]) * (1 - y) + np.array([[[52, 24, 46]]]) * y)
    return np.repeat(img, W, axis=1).astype(np.uint8)


class Photo:
    """Whole picture stays visible, over a soft enlarged copy of itself."""
    def __init__(self, img, n):
        h, w = img.shape[:2]
        s = max(W / w, H / h)
        small = cv2.resize(img, (max(1, round(w * s / 8)), max(1, round(h * s / 8))), interpolation=cv2.INTER_AREA)
        y, x = (small.shape[0] - H // 8) // 2, (small.shape[1] - W // 8) // 2
        small = cv2.GaussianBlur(small[y:y + H // 8, x:x + W // 8], (0, 0), 7)
        self.bg = (cv2.resize(small, (W, H), interpolation=cv2.INTER_CUBIC) * 0.45).astype(np.uint8)
        self.fill = h / w > 1.45
        fit = max(W / w, H / h) if self.fill else max(W / w, 1080 / h)
        f = min(1.0, fit * 1.15)                       # shrink big originals once
        self.img = cv2.resize(img, None, fx=f, fy=f, interpolation=cv2.INTER_AREA) if f < 1 else img
        self.scale = fit / f
        mask = np.full((H, W), 255, np.uint8)
        if not self.fill:
            half = min(H / 2, h * fit / 2)
            ramp = np.clip((half - np.abs(np.arange(H) - H * 0.44)) / 70, 0, 1)
            mask = np.repeat((ramp * 255).astype(np.uint8)[:, None], W, axis=1)
        self.mask = cv2.merge([mask] * 3)
        self.cy, self.zoom_in = (H * 0.5 if self.fill else H * 0.44), n % 2 == 0

    def frame(self, p):
        k = self.scale * (1.0 + 0.10 * (p if self.zoom_in else 1 - p))
        h, w = self.img.shape[:2]
        M = np.float32([[k, 0, W / 2 - k * w / 2], [0, k, self.cy - k * h / 2]])
        fg = cv2.warpAffine(self.img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        a = cv2.multiply(fg, self.mask, scale=1 / 255)
        b = cv2.multiply(self.bg, 255 - self.mask, scale=1 / 255)
        return cv2.add(a, b)


class Compare:
    """Two or more bars that grow to scale, with counting numbers."""
    def __init__(self, visual):
        self.v, self.bg = visual, Image.fromarray(backdrop())
        self.big, self.mid = ImageFont.truetype(FONT, 150), ImageFont.truetype(FONT, 58)

    def frame(self, p):
        img = self.bg.copy()
        d = ImageDraw.Draw(img)
        d.text((W / 2, 430), self.v["heading"], font=self.mid, fill=(214, 218, 235), anchor="mm")
        bars, top = self.v["bars"], max(b["value"] for b in self.v["bars"])
        for i, b in enumerate(bars):
            q = np.clip((p - 0.04 - i * 0.45) / 0.3, 0, 1)
            q = 1 - (1 - q) ** 3
            y = 600 + i * 330
            colour = ACCENT if b["value"] == top else (126, 164, 255)
            d.text((90, y), b["label"], font=self.mid, fill="white", anchor="ls")
            d.rounded_rectangle((90, y + 30, 990, y + 110), 18, fill=(44, 46, 74))
            if q > 0.02:
                d.rounded_rectangle((90, y + 30, 90 + max(40, 900 * b["value"] / top * q), y + 110), 18, fill=colour)
                d.text((990, y + 8), str(round(b["value"] * q)), font=self.big, fill=colour, anchor="rs")
        return np.asarray(img)


class Clip:
    """Finished moving pictures, stored as numbered parts: s1_00000.mp4, s1_00065.mp4, ..."""
    def __init__(self, folder, name):
        self.files, self.cap, self.last = sorted(folder.glob(f"{name}_*.mp4")), None, None
        if not self.files:
            raise SystemExit(f"No clip for {name}")

    def frame(self, p):
        while True:
            if self.cap is None:
                if not self.files:
                    return self.last
                self.cap = cv2.VideoCapture(str(self.files.pop(0)))
            ok, img = self.cap.read()
            if ok:
                if img.shape[:2] != (H, W):
                    img = cv2.resize(img, (W, H), interpolation=cv2.INTER_LANCZOS4)
                self.last = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
                return self.last
            self.cap = None


class Counter:
    """A running number over a scene, such as 1 to 30 gears or the passing years."""
    def __init__(self, c):
        self.c, self.font, self.small, self.cache = c, ImageFont.truetype(FONT, 150), ImageFont.truetype(FONT, 54), {}

    def draw(self, frame, p):
        c = self.c
        q = np.clip((p - c.get("start", 0.1)) / (c.get("end", 0.8) - c.get("start", 0.1)), 0, 1)
        if p < c.get("start", 0.1) * 0.6:
            return
        v = round(c["from"] + (c["to"] - c["from"]) * q)
        if c.get("years"):
            v = v - v % 10 if 0 < q < 1 else v
            big, small = str(abs(v) or 1), "BC" if v < 0 else "AD"
        else:
            big, small = str(v), c.get("label", "")
        if (big, small) not in self.cache:
            layer = Image.new("RGBA", (W, 260))
            d = ImageDraw.Draw(layer)
            for _ in range(2):                          # soft dark halo keeps the number readable on any picture
                d.text((W / 2, 95), big, font=self.font, fill=(0, 0, 0, 255), anchor="mm", stroke_width=14, stroke_fill=(0, 0, 0, 255))
                d.text((W / 2, 212), small, font=self.small, fill=(0, 0, 0, 255), anchor="mm", stroke_width=10, stroke_fill=(0, 0, 0, 255))
                layer = layer.filter(ImageFilter.GaussianBlur(9))
                d = ImageDraw.Draw(layer)
            d.text((W / 2, 95), big, font=self.font, fill=(255, 255, 255, 255), anchor="mm")
            d.text((W / 2, 212), small, font=self.small, fill=(*ACCENT, 255), anchor="mm")
            a = np.asarray(layer).astype(np.uint16)
            self.cache = {(big, small): (a[..., :3], a[..., 3:])}
        rgb, a = self.cache[(big, small)]
        y = c.get("y", 300)
        box = frame[y:y + 260]
        box[:] = ((box * (255 - a) + rgb * a) // 255).astype(np.uint8)


def header(name, handle="", avatar=None):
    """Channel picture, name and handle, drawn once as an overlay."""
    layer = Image.new("RGBA", (W, H))
    d = ImageDraw.Draw(layer)
    if not handle:
        f = ImageFont.truetype(FONT, 46)
        w = d.textlength(name, font=f)
        d.rounded_rectangle((W / 2 - w / 2 - 34, 190, W / 2 + w / 2 + 34, 270), 40, fill=(0, 0, 0, 150))
        d.text((W / 2, 230), name, font=f, fill=(*ACCENT, 255), anchor="mm")
    else:
        f, g = ImageFont.truetype(FONT, 44), ImageFont.truetype(str(ROOT / "assets" / "FiraSans-Medium.ttf"), 30)
        w = max(d.textlength(name, font=f), d.textlength(handle, font=g))
        x = W / 2 - (w + 128) / 2
        d.rounded_rectangle((x - 14, 172, x + w + 150, 284), 56, fill=(0, 0, 0, 140))
        pic = Image.open(ROOT / avatar).convert("RGB").resize((96, 96), Image.LANCZOS)
        mask = Image.new("L", (384, 384))
        ImageDraw.Draw(mask).ellipse((4, 4, 380, 380), fill=255)
        layer.paste(pic, (round(x - 6), 180), mask.resize((96, 96), Image.LANCZOS))
        d.text((x + 108, 211), name, font=f, fill=(*ACCENT, 255), anchor="lm")
        d.text((x + 108, 254), handle, font=g, fill=(255, 255, 255, 235), anchor="lm")
    a = np.asarray(layer).astype(np.uint16)
    box = np.s_[165:295, :]
    return box, a[box][..., :3], a[box][..., 3:]


def frame_range(span):
    """Output frames that show a scene: every i with start <= i / FPS < end."""
    return math.ceil(span[0] * FPS - 1e-6), math.ceil(span[1] * FPS - 1e-6)


def film_plan(data, spans, jobs=20):
    """Split the 3D scenes into parts of similar work."""
    cost = data["film"].get("cost", {})
    todo = []
    for scene, span in zip(data["scenes"], spans):
        a, b = frame_range(span)
        todo.append((scene["visual"]["file"], b - a, cost.get(scene["visual"]["file"], 1)))
    share, parts, room = sum(n * c for _, n, c in todo) / jobs + 1e-6, [[]], 0
    room = share
    for name, n, c in todo:
        at = 0
        while at < n:
            take = min(n - at, max(1, round(room / c)))
            parts[-1].append([name, at, at + take])
            at += take
            room -= take * c
            if room < c * 0.5 and len(parts) < jobs:
                parts.append([])
                room += share
    return {"fps": FPS, "samples": data["film"]["samples"], "scale": data["film"]["scale"],
            "module": data["film"].get("module", "antikythera"), "parts": [p for p in parts if p],
            "length": {sc["visual"]["file"]: sp[1] - sp[0] for sc, sp in zip(data["scenes"], spans)}}


# ---------- captions ----------
def write_ass(path, captions):
    def ts(t):
        c = round(t * 100)
        return f"{c // 360000}:{c // 6000 % 60:02}:{c // 100 % 60:02}.{c % 100:02}"
    lines = [f"Dialogue: 0,{ts(a)},{ts(b)},Cap,,0,0,0,,{{\\fscx88\\fscy88\\t(0,90,\\fscx100\\fscy100)}}{t.upper()}"
             for a, b, t in captions]
    path.write_text(f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,Anton,128,&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,0,0,0,0,100,100,1,0,1,8,3,2,90,90,480,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
""" + "\n".join(lines) + "\n", encoding="utf-8")


def main():
    src, out = Path(sys.argv[1]), Path(sys.argv[2]).resolve()
    out.mkdir(parents=True, exist_ok=True)
    data = json.loads(src.read_text(encoding="utf-8"))

    saved = out / "narration.json"
    if saved.exists():                                  # made earlier by "plan"
        keep = json.loads(saved.read_text())
        captions, spans, voice = keep["captions"], keep["spans"], None
    else:
        voice, captions, spans = narrate(data)
    total = spans[-1][1]
    if total > 59:
        raise SystemExit(f"Too long for this format: {total:.1f} s")
    if voice is not None:
        write_wav(out / "voice.wav", voice)
    if sys.argv[3:] == ["plan"]:
        saved.write_text(json.dumps({"captions": captions, "spans": spans}))
        plan = film_plan(data, spans)
        (out / "plan.json").write_text(json.dumps(plan))
        return print("PLAN", len(plan["parts"]), "parts", sum(b - a for p in plan["parts"] for _, a, b in p), "frames")
    if data.get("film"):
        sys.path.insert(0, str(ROOT / "film"))
        import importlib
        score = importlib.import_module(data["film"].get("score", "score"))
        write_wav(out / "music.wav", score.make(spans))
    else:
        write_wav(out / "music.wav", make_music(total, int(hashlib.sha256(src.stem.encode()).hexdigest()[:8], 16)))
    write_ass(out / "captions.ass", captions)

    credits, visuals = [], []
    for n, scene in enumerate(data["scenes"]):
        v = scene["visual"]
        if v["type"] == "compare":
            visuals.append(Compare(v))
        elif v["type"] == "clip":
            visuals.append(Clip(out / "clips", v["file"]))
        else:
            img = (commons_image if v["type"] == "commons" else nasa_image)(v, credits)
            if img is None:
                raise SystemExit(f"No picture found for scene {n + 1}: {v}")
            if v.get("crop"):                      # left, top, right, bottom as 0-1
                h, w = img.shape[:2]
                x0, y0, x1, y1 = v["crop"]
                img = img[int(y0 * h):int(y1 * h), int(x0 * w):int(x1 * w)].copy()
            visuals.append(Photo(img, n))

    box, head_rgb, head_a = header(data["channel"], data.get("handle", ""), data.get("avatar"))
    video = out / f"{src.stem}.mp4"
    cmd = ["ffmpeg", "-y", "-loglevel", "error",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-i", "voice.wav", "-i", "music.wav",
           "-filter_complex",
           f"[0:v]ass=captions.ass:fontsdir=fonts,format=yuv420p[v];"
           "[1:a]asplit[a][key];[2:a]volume=0.5[m];"
           "[m][key]sidechaincompress=threshold=0.03:ratio=4:attack=30:release=400[duck];"
           "[a][duck]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[au]",
           "-map", "[v]", "-map", "[au]", "-c:v", "libx264", "-preset", "medium", "-crf", "19",
           "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest", video.name]
    (out / "fonts").mkdir(exist_ok=True)
    (out / "fonts" / "Anton-Regular.ttf").write_bytes(Path(FONT).read_bytes())
    enc = subprocess.Popen(cmd, stdin=subprocess.PIPE, cwd=out)
    scene = 0
    counters = [Counter(sc["counter"]) if sc.get("counter") else None for sc in data["scenes"]]
    for i in range(frame_range(spans[-1])[1]):
        t = i / FPS
        while scene < len(spans) - 1 and i >= frame_range(spans[scene])[1]:
            scene += 1
        a, b = spans[scene]
        frame = visuals[scene].frame((t - a) / (b - a)).copy()
        if counters[scene]:
            counters[scene].draw(frame, (t - a) / (b - a))
        frame[box] = ((frame[box] * (255 - head_a) + head_rgb * head_a) // 255).astype(np.uint8)
        enc.stdin.write(frame.tobytes())
    enc.stdin.close()
    if enc.wait():
        raise SystemExit("ffmpeg failed")

    text = data["description"]
    if credits:
        text += "\n\nImages:\n" + "\n".join(dict.fromkeys(credits))
    text += "\n\nSources:\n" + "\n".join(data["sources"])
    (out / "upload.txt").write_text(f"{data['title']}\n\n{text}\n\nTags: {', '.join(data['tags'])}\n", encoding="utf-8")
    print(f"done: {video} ({total:.1f} s)")


if __name__ == "__main__":
    main()
