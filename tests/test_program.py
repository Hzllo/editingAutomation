"""在临时工作区验证新节目、历史锁及交付检查。"""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
CATALOG = [sys.executable, ROOT / "scripts/catalog.py"]


def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


class ProgramTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.library = self.base / "素材 库"
        self.env = {**os.environ, "ASSET_LIBRARY_ROOT": str(self.library)}
        self.run_cli("init")
        self.row = dict(ref="ART001@v01", use="品牌", tags=["示例", "背景"], aspect=["16:9"],
                        origin="示例官方设计稿 v01", rights="本地审片", scope="内部", link="片头",
                        source="品牌/绘制.js", deps=["主题.json"], preview="预览.png",
                        params={"color": "#123456"})
        (self.library / "品牌").mkdir()
        for name in ["品牌/绘制.js", "主题.json", "预览.png"]:
            (self.library / name).write_text(name, encoding="utf-8")
        self.register(self.row)
        self.show = self.base / "节目 甲"
        self.project = self.show / "工程"
        self.project.mkdir(parents=True)
        shutil.copy(ROOT / "templates/制作单模板.md", self.show / "制作单.md")
        (self.show / "原片").mkdir()
        (self.show / "原片/实录.mov").write_bytes(b"recording")
        self.job = dict(program="甲", aspect="16:9", search=["示例"], brand="示例",
                        newRefs=["ART001@v01"], shots={"01": {
                            "背景": {"ref": "ART001@v01"},
                            "口播": {"local": "原片/实录.mov", "reason": "本人实录"}}})
        self.used = dict(shots={"01": {"背景": "品牌/绘制.js", "口播": "原片/实录.mov"}},
                         movie="交付/审片-v01.mp4")
        self.plan = self.project / "分镜-v01.json"
        self.lock = self.project / "分镜-v01.lock.json"
        self.usage = self.project / "资产使用-v01.json"
        write(self.plan, self.job)
        write(self.usage, self.used)

    def run_cli(self, *args, error=None, check=False):
        cmd = [ROOT / "check.sh", "program"] if check else CATALOG
        result = subprocess.run([*cmd, *args], cwd=self.base, env=self.env, text=True, capture_output=True)
        if error is None:
            self.assertEqual(result.returncode, 0, result.stderr)
        else:
            self.assertNotEqual(result.returncode, 0, result.stdout)
            self.assertIn(error, result.stderr)
            self.assertNotIn("Traceback", result.stderr)
        return result.stdout

    def register(self, *rows):
        write(self.library / "清单.json", rows)
        self.run_cli("index")

    def test_shared_asset_is_pinned_per_program(self):
        self.run_cli("lock", self.plan)
        before = self.lock.read_bytes()
        self.run_cli("audit", self.show)
        other = self.base / "乙"
        shutil.copytree(self.show, other, ignore=shutil.ignore_patterns("*.lock.json"))
        self.job.update(program="乙", newRefs=[])
        self.job["shots"]["01"]["背景"]["params"] = {"color": "#456789"}
        plan = other / "工程/分镜-v01.json"
        write(plan, self.job)
        self.run_cli("lock", plan)
        self.run_cli("audit", other)
        locked = json.loads(plan.with_suffix(".lock.json").read_text(encoding="utf-8"))
        self.assertEqual(locked["shots"]["01"]["背景"]["mode"], "改参")
        (self.library / "品牌/新版.js").write_bytes(b"edited")
        self.register(self.row, dict(self.row, ref="ART001@v02", source="品牌/新版.js"))
        self.run_cli("audit", other)
        self.run_cli("lock", self.plan)
        self.run_cli("audit", self.show)
        self.assertEqual(before, self.lock.read_bytes())

    def test_no_synthetic_lock_or_fallback_to_prior_version(self):
        self.run_cli("audit", self.show, error="分镜-v01.lock.json")
        self.assertFalse(self.lock.exists())
        self.run_cli("lock", self.plan)
        (self.show / "制作单.md").write_text("本期版本 v02", encoding="utf-8")
        self.run_cli("audit", self.show, error="分镜-v02.json")
        self.run_cli("audit", self.show, "--version", "v01")

    def test_program_media(self):
        workspace = Path(os.environ.get("VIDEO_WORKSPACE_ROOT", ROOT.parent))
        library = Path(os.environ.get("ASSET_LIBRARY_ROOT", workspace / "资产库"))
        tools = Path(os.environ.get("VIDEO_LOCAL_TOOLS", library / ".local")).resolve()
        self.env["VIDEO_LOCAL_TOOLS"] = str(tools)
        path = os.pathsep.join([str(tools), os.environ["PATH"]])
        ffmpeg = shutil.which("ffmpeg", path=path)
        if not ffmpeg or not shutil.which("ffprobe", path=path):
            self.skipTest("成片测试需要 FFmpeg 和 ffprobe")
        write(self.plan, dict(self.job, resolution="2560x1440", fps=25))
        self.run_cli("lock", self.plan)
        movie = self.show / self.used["movie"]
        movie.parent.mkdir()

        def render(size, audio=True, fps=25):
            inputs = ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo"] if audio else []
            subprocess.run([ffmpeg, "-v", "error", "-y", "-f", "lavfi", "-i", f"color=s={size}:r={fps}",
                            *inputs, "-t", "0.24", "-c:v", "mpeg4", "-c:a", "aac", movie], check=True)

        render("2560x1440")
        self.assertIn("完整解码通过", self.run_cli(self.show.name, check=True))
        self.run_cli(self.show, "--version", "v02", check=True, error="分镜-v02.json")
        render("1440x2560")
        self.run_cli(self.show, check=True, error="画幅")
        render("160x90")
        self.run_cli(self.show, check=True, error="分辨率")
        render("2560x1440", fps=30)
        self.run_cli(self.show, check=True, error="成片帧率")
        render("2560x1440", audio=False)
        self.run_cli(self.show, check=True, error="silentReason")
        write(self.usage, dict(self.used, silentReason="计划静音演示"))
        self.run_cli(self.show, check=True)
        movie.write_bytes(b"damaged")
        self.run_cli(self.show, check=True, error="ffprobe")

    def test_omitted_extra_and_wrong_inputs(self):
        self.run_cli("lock", self.plan)
        self.usage.unlink()
        self.run_cli("audit", self.show, error="资产使用-v01.json")
        for update in [{"背景": "工程/自制背景.js"}, {"额外": "其他.png"}, {}]:
            slots = dict(self.used["shots"]["01"])
            if not update:
                slots.pop("背景")
            slots.update(update)
            write(self.usage, {"shots": {"01": slots}})
            self.run_cli("audit", self.show, error="使用记录不符")

    def test_missing_search_and_unregistered_brand(self):
        for update, message in [
                (dict(search=[]), "检索标签"), (dict(search=["不存在"]), "未命中"),
                (dict(brand="另一个品牌"), "品牌"), (dict(newRefs=["ART002@v01"]), "新增资产")]:
            write(self.plan, dict(self.job, **update))
            self.run_cli("lock", self.plan, error=message)
        self.job["shots"]["01"]["背景"]["ref"] = "ART002@v01"
        write(self.plan, self.job)
        self.run_cli("lock", self.plan, error="缺项")

    def test_program_without_brand_reuses_generic_background(self):
        source = "生成素材/背景.js"
        (self.library / "生成素材").mkdir()
        (self.library / self.row["source"]).rename(self.library / source)
        self.register(dict(self.row, source=source, use="背景", tags=["背景"], aspect=["通用"]))
        self.job.pop("brand")
        self.job.pop("newRefs")
        write(self.plan, dict(self.job, aspect="9:16", search=["背景"]))
        self.used["shots"]["01"]["背景"] = source
        write(self.usage, self.used)
        self.run_cli("lock", self.plan)
        self.run_cli("audit", self.show)

    def test_local_only_requires_reason_and_protects_original(self):
        (self.library / self.row["source"]).unlink()
        self.register()
        self.job = dict(program="口播", aspect="16:9", shots={"01": {"口播": self.job["shots"]["01"]["口播"]}})
        self.used["shots"]["01"].pop("背景")
        write(self.usage, self.used)
        write(self.plan, self.job)
        self.run_cli("lock", self.plan, error="noLibraryReason")
        self.job["noLibraryReason"] = "全片仅使用实录"
        write(self.plan, self.job)
        self.run_cli("lock", self.plan)
        self.run_cli("audit", self.show)
        (self.show / "原片/实录.mov").write_bytes(b"updated")
        self.run_cli("audit", self.show, error="与锁文件不一致")

    def test_unclassified_or_outside_program(self):
        request = self.job["shots"]["01"]["口播"]
        for key, value, error in [("reason", " ", "reason"), ("local", "../素材 库/主题.json", "越界")]:
            write(self.plan, dict(self.job, shots={"01": {"口播": dict(request, **{key: value})}}))
            self.run_cli("lock", self.plan, error=error)

    def test_changed_source_dependency_preview_or_rights(self):
        self.run_cli("lock", self.plan)
        for name in ("品牌/绘制.js", "主题.json", "预览.png"):
            path = self.library / name
            before = path.read_bytes()
            path.write_bytes(b"changed")
            self.run_cli("audit", self.show, error="与锁文件不一致")
            path.unlink()
            self.run_cli("audit", self.show, error="缺文件")
            path.write_bytes(before)
        self.register(dict(self.row, rights="仅参考"))
        self.run_cli("audit", self.show, error="授权受限")

    def test_old_shot_lock_remains_readable(self):
        job = dict(program="旧工程", aspect="16:9", shots={"01": {"背景": {"ref": "ART001@v01"}}})
        write(self.plan, job)
        self.run_cli("lock", self.plan, error="检索标签")
        write(self.plan, dict(job, search=["示例"], brand="示例"))
        self.run_cli("lock", self.plan)
        current = json.loads(self.lock.read_text(encoding="utf-8"))
        write(self.lock, {key: current[key] for key in ("program", "aspect", "shots", "sha256")})
        before = self.lock.read_bytes()
        write(self.plan, job)
        self.run_cli("lock", self.plan)
        self.assertEqual(before, self.lock.read_bytes())
        self.run_cli("audit", self.show, error="检索标签")

    def test_unregistered_file_stale_index_and_missing_origin(self):
        self.run_cli("lock", self.plan)
        extra = self.library / "品牌/未登记.svg"
        extra.write_text("<svg/>", encoding="utf-8")
        self.run_cli("audit", self.show, error="未登记")
        extra.unlink()
        (self.library / "索引.md").write_text("过期", encoding="utf-8")
        self.run_cli("audit", self.show, error="索引过期")
        write(self.library / "清单.json", [dict(self.row, origin=" ")])
        self.run_cli("index", error="登记不完整")
        self.register(dict(self.row, origin="另一个来源"))
        self.run_cli("audit", self.show, error="与锁文件不一致")
