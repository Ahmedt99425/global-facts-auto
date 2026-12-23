"""usage: python film/render_part.py plan.json PART OUTDIR   - draws one part of the film and stores it as small video files"""
import importlib, json, subprocess, sys, tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
plan, part, out = json.loads(Path(sys.argv[1]).read_text()), int(sys.argv[2]), Path(sys.argv[3])
film = importlib.import_module(plan.get("module", "antikythera"))

film.OPT.update(samples=plan["samples"], scale=plan["scale"])
out.mkdir(parents=True, exist_ok=True)
for scene, first, last in plan["parts"][part]:
    with tempfile.TemporaryDirectory() as tmp:
        film.render(scene, plan["length"][scene], range(first, last), tmp, plan["fps"])
        target = out / f"{scene}_{first:05}.mp4"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(plan["fps"]), "-start_number", str(first),
                        "-i", f"{tmp}/{scene}_%05d.png", "-c:v", "libx264", "-preset", "medium", "-crf", "8", "-pix_fmt", "yuv444p",
                        str(target)], check=True)
        print("PART DONE", target.name, flush=True)
