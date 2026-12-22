"""口播粗剪 SCR001 v01，时间轴按 30 帧/秒计算。"""
import argparse
import csv
from datetime import date
import json
import math
import os
from pathlib import Path
import re
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
AUTOMATION_ROOT = HERE.parent
WORKSPACE_ROOT = Path(os.environ.get("VIDEO_WORKSPACE_ROOT", AUTOMATION_ROOT.parent)).expanduser().resolve()
ASSET_ROOT = Path(os.environ.get("ASSET_LIBRARY_ROOT", WORKSPACE_ROOT / "资产库")).expanduser().resolve()
LOCAL = Path(os.environ.get("VIDEO_LOCAL_TOOLS", ASSET_ROOT / "脚本" / ".local")).expanduser().resolve()
SHOWS = Path(os.environ.get("VIDEO_SHOWS_ROOT", WORKSPACE_ROOT / "节目")).expanduser().resolve()
FPS = 30
AUDIO = "aresample=48000:async=1:first_pts=0"


def timeline(frames, silences):
    src = dst = 0
    spans = []
    for start, end in silences:
        if end - start < 2 or start <= 0 or end >= (frames - 1) / FPS:
            continue
        left = math.ceil(start * FPS) + 12
        right = math.floor(end * FPS) - 12
        spans.append((src, left, dst, dst + left - src))
        dst += left - src
        src = right
    return spans + [(src, frames, dst, dst + frames - src)]


def self_test():
    assert timeline(300, [(0, 2), (3, 4.9), (7, 10)]) == [(0, 300, 0, 300)]
    assert timeline(360, [(1, 4), (6, 8)]) == [
        (0, 42, 0, 42), (108, 192, 42, 126), (228, 360, 126, 258)]
    assert timecode(3_661_005) == "01:01:01,005"
    print("时间映射自测通过")


def timecode(ms):
    seconds, ms = divmod(ms, 1000)
    minutes, seconds = divmod(seconds, 60)
    return f"{minutes // 60:02}:{minutes % 60:02}:{seconds:02},{ms:03}"


def millis(frame):
    return round(frame * 1000 / FPS)


def probe(path):
    meta = json.loads(subprocess.check_output([
        LOCAL / "ffprobe", "-v", "error", "-show_streams", "-of", "json", path]))
    streams = meta["streams"]
    video = next((s for s in streams if s["codec_type"] == "video"
                  and not s["disposition"]["attached_pic"]), None)
    audio = next((s for s in streams if s["codec_type"] == "audio"), None)
    if not video or not audio or not all("duration" in s for s in (video, audio)):
        raise ValueError("需要带时长信息的视频和原声轨，请使用本地 MP4 或 MOV。")
    ends = [float(s.get("start_time", 0)) + float(s["duration"]) for s in (video, audio)]
    if abs(float(video.get("start_time", 0))) > 0.05 or abs(ends[0] - ends[1]) > 0.1:
        raise ValueError("音画起止时间异常，请先人工核查。")
    return round(ends[0] * FPS), ends[1]


def ffmpeg(*args, level="error"):
    return subprocess.run([LOCAL / "ffmpeg", "-nostdin", "-hide_banner", "-nostats", "-n",
                           "-loglevel", level, *args], check=True, text=True,
                          stderr=subprocess.PIPE if level == "info" else None).stderr


def render(src, movie):
    frames, _ = probe(src)
    log = ffmpeg("-i", src, "-map", "0:a:0", "-af", AUDIO + ",silencedetect=n=-45dB:d=2",
                 "-f", "null", "-", level="info")
    silences = [(float(a), float(b)) for a, b in re.findall(
        r"silence_start: ([\d.]+).*?silence_end: ([\d.]+)", log, re.S)]
    spans = timeline(frames, silences)
    keep = "+".join(f"between(n,{a},{b-1})" for a, b, _, _ in spans)
    # 每帧画面对应 1600 个采样点，音画共用同一组保留区间。
    ffmpeg("-i", src, "-map", "0:V:0", "-map", "0:a:0",
           "-vf", f"fps=30:start_time=0,select='{keep}',setpts=N/(30*TB),pad=ceil(iw/2)*2:ceil(ih/2)*2",
           "-af", f"{AUDIO},asetnsamples=n=1600:p=0,aselect='{keep}',asetpts=N/SR/TB",
           "-c:v", "h264_videotoolbox", "-allow_sw", "1", "-q:v", "65", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", movie)
    actual, audio_end = probe(movie)
    if actual != spans[-1][3] or abs(audio_end - actual / FPS) > 0.1:
        raise ValueError("成片与切片时长不符，请检查原片时间戳。")
    return spans, min(millis(actual), int(audio_end * 1000))


def transcribe(movie, spans, end_ms):
    waves = []
    for i, (_, _, start, stop) in enumerate(spans):
        wav = movie.with_name(f"{i}.wav")
        ffmpeg("-ss", str(start / FPS), "-i", movie, "-t", str((stop - start) / FPS),
               "-vn", "-ar", "16000", "-ac", "1", wav)
        waves.append(wav)
    subprocess.run([LOCAL / "whisper-cli", "-m", LOCAL / "ggml-small-q5_1.bin",
                    "-l", "zh", "-ng", "-np", "-oj", "-ml", "66",
                    "--prompt", "以下是简体中文的口播。", *waves], check=True)
    cues = []
    previous = 0
    for wav, (_, _, start, stop) in zip(waves, spans):
        segments = json.loads(wav.with_suffix(".wav.json").read_text(encoding="utf-8"))["transcription"]
        for segment in segments:
            text = segment["text"].strip()
            offsets = segment["offsets"]
            a = max(previous, millis(start) + offsets["from"])
            b = min(end_ms, millis(stop), millis(start) + offsets["to"])
            if text and a < b:
                cues.append(f"{len(cues)+1}\n{timecode(a)} --> {timecode(b)}\n{text}\n\n")
                previous = b
    if not re.search(r"[\u3400-\u9fff]", "".join(cues)):
        raise ValueError("未识别到中文，请确认第一条音轨为中文口播。")
    return "".join(cues)


def edit(src):
    if not src.is_file():
        raise ValueError("请指定本地视频文件。")
    if src.parent.name == "原片" and src.parent.parent.parent == SHOWS:
        show = src.parent.parent
    else:
        show = SHOWS / f"{date.today()}-{src.stem}"
    project, delivery = show / "工程", show / "交付"
    for folder in (project, delivery):
        folder.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=project) as work:
        movie = Path(work) / "粗剪.mp4"
        spans, end_ms = render(src, movie)
        srt = movie.with_suffix(".srt")
        srt.write_text(transcribe(movie, spans, end_ms), encoding="utf-8")
        table = movie.with_suffix(".csv")
        with table.open("w", encoding="utf-8-sig", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["原片（相对本表）", "原片入", "原片出", "成片入", "成片出"])
            for span in spans:
                writer.writerow([os.path.relpath(src, project), *(timecode(millis(n)) for n in span)])
        version = 1
        while True:
            tag = f"v{version:02}"
            paths = [project / f"切片-{tag}.csv", delivery / f"粗剪-{tag}.srt",
                     delivery / f"粗剪-{tag}.mp4"]
            if not any(p.exists() for p in paths):
                break
            version += 1
        for source, dest in zip((table, srt, movie), paths):
            os.link(source, dest)
            print(dest)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", nargs="?", type=Path, help="本地中文口播 MP4 / MOV")
    parser.add_argument("--self-test", action="store_true", help="运行时间映射自测")
    args = parser.parse_args()
    if args.self_test:
        self_test()
    elif args.video:
        try:
            edit(args.video.resolve())
        except (ValueError, OSError, subprocess.CalledProcessError) as error:
            parser.exit(1, f"粗剪失败：{getattr(error, 'stderr', None) or error}\n")
    else:
        parser.error("需要输入本地口播视频。")
