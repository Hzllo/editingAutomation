"""自测项目解释器和 uv 缓存都在仓库本地目录。"""
import os
from pathlib import Path
import sys
import unittest


ROOT = Path(__file__).parents[1].resolve()
LOCAL = ROOT / ".local"


class LocalEnvironmentTest(unittest.TestCase):
    def test_interpreter_and_cache_are_project_local(self):
        # uv venv may symlink its interpreter to uv's managed runtime.
        interpreter = Path(sys.executable)
        cache = Path(os.environ.get("UV_CACHE_DIR", "")).resolve()
        self.assertTrue(interpreter.is_relative_to(LOCAL / ".venv"))
        self.assertTrue(cache.is_relative_to(LOCAL))


if __name__ == "__main__":
    unittest.main()
