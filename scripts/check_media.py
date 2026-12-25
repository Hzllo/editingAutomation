"""对本期交付的审片文件做基础检查，技术规格和观感仍以本期制作单为准。"""
from fractions import Fraction
import json
import os
import re
import subprocess


def verify(movie, show, version, plan, silent_reason, tools):
    if not movie.is_relative_to(show / "交付") or not movie.name.endswith(f"-{version}.mp4"):
        raise ValueError(f"请选择本期交付目录下的 *-{version}.mp4")

    def run(tool, *args):
        exe = tools / tool
        result = subprocess.run([exe if os.access(exe, os.X_OK) else tool, "-v", "error", *args],
                                capture_output=True, text=True)
        if result.returncode:
            raise ValueError(f"{tool} 检查失败 {movie.name} {result.stderr.strip()}")
        return result.stdout

    streams = json.loads(run("ffprobe", "-show_streams", "-of", "json", movie))["streams"]
    video = next((s for s in streams if s["codec_type"] == "video"
                  and not s.get("disposition", {}).get("attached_pic")), None)
    audio = next((s for s in streams if s["codec_type"] == "audio"), None)
    if not video:
        raise ValueError("缺少视频轨")
    if not audio and not (isinstance(silent_reason, str) and silent_reason.strip()):
        raise ValueError("缺少音轨，计划静音须在使用记录注明 silentReason")
    width, height = video["width"], video["height"]
    if any(abs(d.get("rotation", 0)) % 180 == 90 for d in video.get("side_data_list", [])):
        width, height = height, width
    if Fraction(width, height) != Fraction(plan["aspect"].replace(":", "/")):
        raise ValueError(f"成片 {width}×{height} 与分镜画幅 {plan['aspect']} 不符")
    if "resolution" in plan and f"{width}x{height}" != plan["resolution"]:
        raise ValueError(f"成片分辨率 {width}×{height} 与分镜 {plan['resolution']} 不符")
    rate = video["avg_frame_rate"]
    if not re.fullmatch(r"[1-9]\d*/[1-9]\d*", rate) or float(video["duration"]) <= 0:
        raise ValueError("视频帧率或时长异常")
    if "fps" in plan and abs(Fraction(rate) - Fraction(str(plan["fps"]))) > .001:
        raise ValueError(f"成片帧率 {rate} 与分镜 {plan['fps']} 不符")
    for stream in (video, audio):
        if stream and abs(float(stream["start_time"])) > 0.05:
            raise ValueError(f"{stream['codec_type']} 轨道起点异常")
    duration = float(video["duration"])
    if audio and abs(duration - float(audio["duration"])) > max(.1, 1 / Fraction(rate)):
        raise ValueError("音视频时长不一致")
    run("ffmpeg", "-nostdin", "-xerror", "-i", movie, "-map", "0:V:0", "-map", "0:a?", "-f", "null", "-")
    print(f"{movie.name} 完整解码通过，{width}×{height}，{rate} fps，{duration:.3f} 秒，"
          f"{audio['codec_name'] if audio else '静音'}")
