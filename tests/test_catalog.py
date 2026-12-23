"""资产库索引的无落盘自测，运行后只在临时目录创建 SQLite 文件。"""
from pathlib import Path
import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import catalog


class CatalogIndexTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        (self.root / "source.js").write_text("物流 truck", encoding="utf-8")
        (self.root / "preview.png").write_bytes(b"preview")
        (self.root / "清单.json").write_text("[]", encoding="utf-8")
        self.rows = {
            "TRK001@v01": {
                "ref": "TRK001@v01", "use": "载具", "tags": ["货车", "物流"],
                "aspect": ["9:16"], "rights": "本地审片", "scope": "可复用",
                "source": "source.js", "preview": "preview.png", "origin": "自制",
                "link": "测试",
            },
            "REF001@v01": {
                "ref": "REF001@v01", "use": "参考", "tags": ["物流"],
                "aspect": ["16:9"], "rights": "仅参考", "scope": "研究",
                "source": "source.js", "origin": "参考", "link": "测试",
            },
        }
        self.db = self.root / ".local" / "catalog.sqlite3"

    def tearDown(self):
        self.temp.cleanup()

    def test_import_keyword_and_hard_filters(self):
        # 两行共用源文件只影响 catalog.check，索引本身应能导入清单元数据。
        catalog.build_database(self.rows, self.db, self.root)
        matches = catalog.find_index(self.rows, "货车", aspect="9:16", db_path=self.db, root=self.root)
        self.assertEqual([row["ref"] for row in matches], ["TRK001@v01"])
        self.assertEqual(matches[0]["source"], "source.js")
        self.assertEqual(catalog.find_index(self.rows, rights="仅参考", db_path=self.db, root=self.root)[0]["ref"], "REF001@v01")

    def test_source_change_rebuild_and_missing_query(self):
        catalog.build_database(self.rows, self.db, self.root)
        before = sqlite3.connect(self.db).execute("SELECT value FROM metadata WHERE key = 'signature'").fetchone()[0]
        (self.root / "source.js").write_text("仓库 changed", encoding="utf-8")
        matches = catalog.find_index(self.rows, "货车", db_path=self.db, root=self.root)
        self.assertEqual(matches[0]["ref"], "TRK001@v01")
        after = sqlite3.connect(self.db).execute("SELECT value FROM metadata WHERE key = 'signature'").fetchone()[0]
        self.assertNotEqual(before, after)
        self.assertEqual(catalog.find_index(self.rows, "不存在", db_path=self.db, root=self.root), [])

    def test_cli_missing_item_error(self):
        result = subprocess.run(
            [sys.executable, str(SCRIPTS / "catalog.py"), "find", "--query", "不存在"],
            cwd=SCRIPTS, env={**os.environ, "ASSET_LIBRARY_ROOT": str(self.root)},
            text=True, capture_output=True,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("缺项", result.stderr)


if __name__ == "__main__":
    unittest.main()
