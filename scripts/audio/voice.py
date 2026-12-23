"""Personal voice comparison, 44.1 kHz stereo, FFmpeg 8.1.2."""
import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent
WORKSPACE_ROOT = Path(os.environ.get("VIDEO_WORKSPACE_ROOT", ROOT.parents[2].parent))
ASSET_LIBRARY_ROOT = Path(os.environ.get("ASSET_LIBRARY_ROOT", WORKSPACE_ROOT / "资产库"))
BIN = Path(os.environ.get("VIDEO_LOCAL_TOOLS", ASSET_LIBRARY_ROOT / ".local"))
LOCAL = BIN
import numpy as np

RATE = 44100
PRE = json.loads((ROOT / "预设.json").read_text())
FF = [BIN / "ffmpeg", "-nostdin", "-v", "error", "-xerror"]


def probe(path):
    return json.loads(subprocess.check_output([
        BIN / "ffprobe", "-v", "error", "-show_streams", "-of", "json", path
    ]))["streams"]


def samples(path, filters="anull"):
    raw = subprocess.check_output(FF + ["-i", path, "-vn", "-af", filters, "-f", "f32le", "-"])
    return np.frombuffer(raw, "<f4").reshape(-1, 2)


def blend(dry, wet, edits):
    amount = PRE["mix"]
    result = dry * (1 - amount) + wet * amount
    for a, b, c, d, high, low, gain, notch in edits:
        if not 0 <= a < b <= c < d <= len(dry) / RATE:
            raise ValueError("精修范围无效")
        start, end = round(a * RATE), round(d * RATE)
        part = slice(start, end)
        # Zero-phase low band retains voiced syllables under broadband rubbing.
        x = dry[part]
        freq = np.fft.rfftfreq(len(x), 1 / RATE)
        response = 1 / (1 + (freq / 960) ** 6)
        if notch:
            response *= 1 - np.exp(-0.5 * ((freq - notch) / 36) ** 2)
        bass = np.fft.irfft(np.fft.rfft(x, axis=0) * response[:, None], n=len(x), axis=0)
        patch = high * x + (low - high) * bass + (1 - low) * wet[part]
        w = np.interp(np.arange(start, end) / RATE, [a, b, c, d], [0, 1, 1, 0])
        result[part] += w[:, None] * (gain * patch - (dry[part]*(1-amount) + wet[part]*amount))
    return result


def branches(source, tmp, count, edits):
    trim = f"atrim=end_sample={count}"
    a = tmp / "A.wav"
    subprocess.run(FF + ["-i", source, "-vn", "-af", trim, "-c:a", "pcm_f32le", a], check=True)
    # afftdn delays two 12.5 ms blocks at 44.1 kHz.
    light = "apad=pad_len=1102," + PRE["light"] + ",atrim=start_sample=1102,asetpts=PTS-STARTPTS"
    b = tmp / "B.wav"
    subprocess.run(FF + ["-i", a, "-af", light, "-c:a", "pcm_f32le", b], check=True)
    raw = tmp / "input.wav"
    subprocess.run(FF + ["-i", a, "-af", "aresample=48000,apad=pad_len=4800",
                         "-c:a", "pcm_f32le", raw], check=True)
    subprocess.run([LOCAL / "deep-filter", "-D", "-a", "60", "-o", tmp / "df", raw], check=True)
    wet = samples(tmp / "df/input.wav", "aresample=44100," + trim)
    mixed = blend(samples(a), wet, edits)
    c = tmp / "C.wav"
    subprocess.run(FF + ["-f", "f32le", "-ar", "44100", "-ac", "2", "-i", "-",
                         "-c:a", "pcm_f32le", c], input=mixed.tobytes(), check=True)
    return a, b, c


def meter(path, filters="anull"):
    cmd = FF + ["-v", "info", "-i", path, "-vn", "-af",
                filters + ",loudnorm=print_format=json", "-f", "null", "-"]
    log = subprocess.run(cmd, stderr=subprocess.PIPE, check=True, text=True).stderr
    stats = json.JSONDecoder().raw_decode(log[log.rindex("{"):])[0]
    return {k: float(stats["input_" + k]) for k in ("i", "tp", "lra")}


def versions(inputs, out, excerpt):
    tracks = []
    report = {}
    for path in inputs:
        track = out / (path.stem + ".wav")
        if path.stem == "A":
            shutil.copyfile(path, track)
        else:
            voice = PRE["highpass"] + "," + PRE["voice"]
            gain = PRE["target"] - meter(path, voice)["i"]
            filters = f'{voice},volume={gain:.3f}dB,{PRE["limit"]}'
            subprocess.run(FF + ["-i", path, "-af", filters, "-c:a", "pcm_f32le", track], check=True)
        report[track.name] = meter(track)
        tracks.append(track)
        print(track.name, report[track.name], flush=True)
    for label, filters in [("全片", "anull"), ("重点", f"atrim={excerpt[0]}:{excerpt[1]},asetpts=PTS-STARTPTS")]:
        levels = [report[t.name] if label == "全片" else meter(t, filters) for t in tracks]
        target = min(PRE["compare"], *(s["i"] - s["tp"] - 1.6 for s in levels))
        for track, level in zip(tracks, levels):
            gain = target - level["i"]
            dest = out / f"{label}-{track.name}"
            subprocess.run(FF + ["-i", track, "-af", f"{filters},volume={gain:.3f}dB",
                                 "-c:a", "pcm_s24le", dest], check=True)
            result = report[dest.name] = meter(dest)
            print(dest.name, result, flush=True)
            if result["tp"] > -1.5 or abs(result["i"] - target) > 0.15:
                raise ValueError(f"试听响度或峰值超限 {dest}")
    return report


def packets(path):
    return subprocess.check_output([BIN / "ffprobe", "-v", "error", "-select_streams", "v:0",
                                    "-show_packets", "-show_data_hash", "sha256",
                                    "-show_entries", "packet=pts,dts,duration,data_hash", "-of", "csv", path])


def offset(original, processed, second):
    pos = round(second * RATE)
    x = original[pos:pos+11025].mean(axis=1)
    y = processed[pos-512:pos+len(x)+512].mean(axis=1)
    if len(y) != len(x) + 1024 or not np.any(x):
        raise ValueError(f"无效同步点 {second}")
    return int(np.argmax(np.correlate(y, x, "valid"))) - 512


def deliver(source, srt, out, dest, points, report):
    subprocess.run(FF + ["-i", source, "-i", out / "C.wav", "-map", "0:v:0", "-map", "1:a:0",
                         "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-movie_timescale", "44100",
                         "-movflags", "+faststart", dest], check=True)
    streams = probe(dest)
    for old, new in zip(probe(source), streams):
        for key in ("codec_type", "start_time", "duration_ts", "time_base", "nb_frames"):
            if old[key] != new[key]:
                raise ValueError((key, old[key], new[key]))
    before = packets(source)
    if len(streams) != 2 or b"SHA256:" not in before or before != packets(dest):
        raise ValueError("视频包差异")
    subprocess.run(FF + ["-i", dest, "-f", "null", "-"], check=True)
    final = report[dest.name] = meter(dest)
    if final["tp"] > -1.5 or abs(final["i"] - PRE["target"]) > 0.3:
        raise ValueError(final)
    # Match the IIR phase for correlation only. A on disk is unchanged.
    original = samples(out / "A.wav", PRE["highpass"])
    for track in (out / "B.wav", out / "C.wav", dest):
        processed = samples(track)
        lags = {p: offset(original, processed, p) for p in points}
        print(track.name, lags)
        if any(abs(v) > 10 for v in lags.values()):
            raise ValueError("同步偏差超过 10 个采样")
        report[track.name]["offset_samples"] = lags
    report["video_packets"] = len(before.splitlines())
    report["duration_s"] = [s["duration"] for s in streams]
    subtitles = dest.parent / "独立字幕"
    subtitles.mkdir()
    shutil.copyfile(srt, subtitles / dest.with_suffix(".srt").name)
    (out / "实测.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    print(dest, final)


def self_test():
    x = np.zeros((RATE, 2), dtype="f")
    x[20000] = 1
    assert offset(x, np.roll(x, 12, axis=0), .3) == 12
    assert np.allclose(blend(x, x, []), x)
    y = blend(x, x * 0, [[.2, .3, .6, .7, 0, 0, 1, 0]])
    assert np.max(abs(y)) < 1e-6 and y.shape == x.shape
    print("OK")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("source", "srt", "config", "out", "dest"):
        parser.add_argument(key, type=Path)
    args = parser.parse_args()
    video, audio = probe(args.source)
    if (video["codec_type"] != "video" or audio["channels"] != 2 or audio["time_base"] != "1/44100"
            or audio["sample_rate"] != "44100" or not args.srt.is_file()):
        parser.error("需要视频、44.1 kHz 双声道及独立 SRT")
    config = json.loads(args.config.read_text())
    args.out.mkdir(parents=True)
    args.dest.parent.mkdir(parents=True)
    with TemporaryDirectory(dir=args.out) as tmp:
        inputs = branches(args.source, Path(tmp), audio["duration_ts"], config.get("repair", []))
        report = versions(inputs, args.out, config["excerpt"])
        deliver(args.source, args.srt, args.out, args.dest, config["check"], report)


if __name__ == "__main__":
    if sys.argv[1:] == ["--self-test"]:
        self_test()
    else:
        main()
