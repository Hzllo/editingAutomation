"""本地资产检索、分镜锁定和节目验收。"""
import argparse
from fractions import Fraction
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import sys
import tempfile

AUTOMATION_ROOT = Path(__file__).resolve().parents[1]
WORKSPACE_ROOT = Path(os.environ.get("VIDEO_WORKSPACE_ROOT", AUTOMATION_ROOT.parent)).expanduser().resolve()
ROOT = Path(os.environ.get("ASSET_LIBRARY_ROOT", WORKSPACE_ROOT / "资产库")).expanduser().resolve()
LOCAL = "本地审片"
DB_PATH = ROOT / ".local" / "catalog.sqlite3"
INDEX_PATH = ROOT / "索引.md"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def checked_file(name, root):
    root = Path(root).resolve()
    path = (root / name).resolve()
    if Path(name).is_absolute() or not path.is_relative_to(root):
        raise ValueError(f"文件路径越界 {name}")
    if not path.is_file() or not path.stat().st_size:
        raise ValueError(f"缺文件或空文件 {name}")
    return path


def digest(name, root=ROOT, *, local=False):
    path = checked_file(name, root)
    if not local and "原片" in path.relative_to(Path(root).resolve()).parts:
        raise ValueError(f"非库内文件 {name}")
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1048576), b""):
            h.update(block)
    return h.hexdigest()


def _sqlite(db_path):
    try:
        connection = sqlite3.connect(db_path)
        connection.execute("CREATE VIRTUAL TABLE IF NOT EXISTS __fts5_probe USING fts5(value)")
        connection.execute("DROP TABLE __fts5_probe")
        return connection
    except sqlite3.OperationalError as exc:
        raise RuntimeError("当前 Python SQLite 不支持 FTS5，无法建立本地资产索引") from exc


def _manifest_signature(rows, root=ROOT):
    digest_map = {}
    for row in rows.values():
        for name in paths(row):
            if name not in digest_map:
                digest_map[name] = digest(name, root)
    payload = json.dumps({"rows": rows, "files": digest_map}, ensure_ascii=False,
                         sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def _description(row):
    return " ".join(str(row.get(key, "")) for key in ("origin", "scope", "link"))


def build_database(rows, db_path=DB_PATH, root=ROOT):
    """Build a disposable SQLite/FTS5 index from validated manifest rows."""
    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    signature = _manifest_signature(rows, root)
    fd, temporary = tempfile.mkstemp(prefix="catalog-", suffix=".sqlite3", dir=db_path.parent)
    os.close(fd)
    try:
        connection = _sqlite(temporary)
        with connection:
            connection.executescript("""
                DROP TABLE IF EXISTS assets_fts;
                DROP TABLE IF EXISTS asset_tags;
                DROP TABLE IF EXISTS asset_aspects;
                DROP TABLE IF EXISTS assets;
                DROP TABLE IF EXISTS metadata;
                CREATE TABLE assets (
                    ref TEXT PRIMARY KEY, use_name TEXT NOT NULL, rights TEXT NOT NULL,
                    version TEXT NOT NULL, source TEXT NOT NULL, preview TEXT,
                    metadata_json TEXT NOT NULL
                );
                CREATE TABLE asset_tags (ref TEXT NOT NULL, tag TEXT NOT NULL,
                                         PRIMARY KEY (ref, tag));
                CREATE TABLE asset_aspects (ref TEXT NOT NULL, aspect TEXT NOT NULL,
                                            PRIMARY KEY (ref, aspect));
                CREATE TABLE metadata (key TEXT PRIMARY KEY, value TEXT NOT NULL);
                CREATE VIRTUAL TABLE assets_fts USING fts5(
                    ref UNINDEXED, use_name, tags, aspect, rights, version,
                    description, source, preview, origin, scope, link
                );
            """)
            connection.execute("INSERT INTO metadata VALUES (?, ?)", ("signature", signature))
            for ref, row in rows.items():
                version = ref.rsplit("@", 1)[-1]
                description = _description(row)
                connection.execute(
                    "INSERT INTO assets VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (ref, row["use"], row["rights"], version, row["source"],
                     row.get("preview"), json.dumps(row, ensure_ascii=False)),
                )
                connection.executemany("INSERT INTO asset_tags VALUES (?, ?)",
                                      ((ref, tag) for tag in row["tags"]))
                connection.executemany("INSERT INTO asset_aspects VALUES (?, ?)",
                                      ((ref, aspect) for aspect in row["aspect"]))
                connection.execute(
                    "INSERT INTO assets_fts VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (ref, row["use"], " ".join(row["tags"]), " ".join(row["aspect"]),
                     row["rights"], version, description, row["source"],
                     row.get("preview") or "", row.get("origin", ""),
                     row.get("scope", ""), row.get("link", "")),
                )
        connection.close()
        os.replace(temporary, db_path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)
    return db_path


def _database_current(rows, db_path=DB_PATH, root=ROOT):
    if not Path(db_path).is_file():
        return False
    try:
        connection = _sqlite(db_path)
        stored = connection.execute("SELECT value FROM metadata WHERE key = 'signature'").fetchone()
        current = _manifest_signature(rows, root)
        connection.close()
    except (sqlite3.DatabaseError, RuntimeError, ValueError, OSError):
        return False
    return bool(stored and stored[0] == current)


def ensure_database(rows, db_path=DB_PATH, root=ROOT):
    if not _database_current(rows, db_path, root):
        build_database(rows, db_path, root)
    return Path(db_path)


def _fts_query(query):
    query = (query or "").strip()
    if not query:
        return None
    return '"' + query.replace('"', '""') + '"'


def find_index(rows, query=None, use=None, tags=(), aspect=None, rights=LOCAL,
               db_path=DB_PATH, root=ROOT):
    ensure_database(rows, db_path, root)
    connection = sqlite3.connect(db_path)
    sql = ["SELECT a.metadata_json FROM assets a JOIN assets_fts f ON f.ref = a.ref"]
    params_ = []
    where = []
    fts_query = _fts_query(query)
    if fts_query:
        where.append("assets_fts MATCH ?")
        params_.append(fts_query)
    if use:
        where.append("a.use_name = ?")
        params_.append(use)
    if rights:
        where.append("a.rights = ?")
        params_.append(rights)
    if aspect:
        where.append("EXISTS (SELECT 1 FROM asset_aspects aa WHERE aa.ref = a.ref AND (aa.aspect = ? OR aa.aspect = '通用'))")
        params_.append(aspect)
    for tag in tags:
        where.append("EXISTS (SELECT 1 FROM asset_tags at WHERE at.ref = a.ref AND at.tag = ?)")
        params_.append(tag)
    sql.append("WHERE " + " AND ".join(where))
    sql.append("ORDER BY a.ref")
    try:
        matches = [json.loads(row[0]) for row in connection.execute(" ".join(sql), params_)]
    except sqlite3.OperationalError as exc:
        raise RuntimeError("当前 Python SQLite 不支持 FTS5，无法检索本地资产索引") from exc
    finally:
        connection.close()
    return matches


def params(row, edits):
    defaults = row.get("params", {})
    p = {**defaults, **edits}
    for key, value in p.items():
        limit = row.get("limits", {}).get(key)
        if key not in defaults:
            raise ValueError(f"未知参数 {key}")
        if isinstance(limit, list):
            ok = type(value) in (float, int) and limit[0] <= value <= limit[1]
        elif isinstance(limit, int):
            ok = isinstance(value, str) and value.isprintable() and value.strip() and len(value) <= limit
        elif isinstance(defaults[key], bool):
            ok = isinstance(value, bool)
        else:
            ok = isinstance(value, str) and re.fullmatch("#[0-9a-fA-F]{6}", value)
        if not ok:
            raise ValueError(f"参数无效 {key}={value}")
    if row.get("entry") == "inset":
        for center, size, edge in [(p["x"], p["width"], 720), (p["y"], p["width"]*16/9, 1280)]:
            if min(center, edge-center) < size/2+4:
                raise ValueError("小窗越界")
    return p


def load():
    rows = {}
    for row in read(ROOT / "清单.json"):
        ref = row["ref"]
        if not re.fullmatch(r"[A-Z]+[0-9]{3,}@v[0-9]{2,}", ref) or ref in rows:
            raise ValueError(f"编号版本非法或重复 {ref}")
        if not all(isinstance(row.get(k), str) and row[k].strip()
                   for k in ("use", "origin", "scope", "source", "link")):
            raise ValueError(f"登记不完整 {ref}")
        for key in ("tags", "aspect"):
            values = row.get(key)
            if not isinstance(values, list) or not values or not all(isinstance(v, str) and v.strip() for v in values):
                raise ValueError(f"登记不完整 {ref} {key}")
        if row["rights"] not in (LOCAL, "仅参考"):
            raise ValueError(f"未知授权 {ref}")
        if row["use"] == "参考" or row["source"].startswith("参考/") or ref.startswith("REF"):
            if row["rights"] != "仅参考":
                raise ValueError(f"参考资料授权错误 {ref}")
        elif not row.get("preview"):
            raise ValueError(f"缺预览 {ref}")
        params(row, {})
        rows[ref] = row
    return rows


def paths(row):
    return [row["source"], *row.get("deps", []), *([row["preview"]] if row.get("preview") else [])]


def check(rows):
    seen, hashes = {}, {}
    for ref, row in rows.items():
        for name in paths(row):
            if name not in hashes:
                hashes[name] = digest(name)
        key = hashes[row["source"]]
        if key in seen:
            raise ValueError(f"重复源文件 {seen[key]} {ref}")
        seen[key] = ref
    for folder in ("品牌", "生成素材", "模板"):
        for path in (ROOT / folder).rglob("*"):
            name = path.relative_to(ROOT)
            if path.is_file() and not any(p.startswith(".") for p in name.parts) and str(name) not in hashes:
                raise ValueError(f"可复用文件未登记 {name}，请登记源文件、依赖或预览")


def find(rows, use=None, tags=(), aspect=None, rights=LOCAL):
    return [r for r in rows.values() if (not use or use == r["use"])
            and set(tags).issubset(r["tags"]) and rights == r["rights"]
            and (not aspect or aspect in r["aspect"] or "通用" in r["aspect"])]


def resolve(rows, job, show=None, *, legacy=False):
    if job.get("rights", LOCAL) != LOCAL:
        raise ValueError("授权受限，仅可锁定本地审片用途")
    if not job["program"] or not job["aspect"] or not job["shots"]:
        raise ValueError("缺少节目、画幅或镜头")
    if not re.fullmatch(r"[1-9]\d*:[1-9]\d*", job["aspect"]):
        raise ValueError("节目画幅须为宽高比，例如 16:9")
    if "resolution" in job:
        if not re.fullmatch(r"[1-9]\d*x[1-9]\d*", job["resolution"]):
            raise ValueError("resolution 须为宽x高，例如 2560x1440")
        width, height = map(int, job["resolution"].split("x"))
        if Fraction(width, height) != Fraction(job["aspect"].replace(":", "/")):
            raise ValueError("分辨率与分镜画幅不符")
    if "fps" in job and Fraction(str(job["fps"])) <= 0:
        raise ValueError("fps 须大于零")
    files, local_files, shots, refs = {}, {}, {}, set()
    for shot, slots in job["shots"].items():
        if not slots:
            raise ValueError(f"{shot} 缺少资产请求")
        shots[shot] = {}
        for slot, request in slots.items():
            if "local" in request:
                if set(request) != {"local", "reason"} or not request["reason"].strip():
                    raise ValueError(f"{shot}/{slot} 仅限本期须说明 reason，不能混用库内引用")
                name = request["local"]
                if name not in local_files:
                    local_files[name] = digest(name, show, local=True)
                shots[shot][slot] = dict(mode="仅限本期", local=name, reason=request["reason"],
                                         sha256=local_files[name])
                continue
            ref = request["ref"]
            if ref not in rows:
                raise ValueError(f"{shot}/{slot} 缺项 {ref}，请核对编号和版本")
            row = rows[ref]
            refs.add(ref)
            if row["rights"] != LOCAL:
                raise ValueError(f"{shot}/{slot} 授权受限 {ref}")
            if job["aspect"] not in row["aspect"] and "通用" not in row["aspect"]:
                raise ValueError(f"{shot}/{slot} 画幅不适配 {ref}")
            if set(request) - {"ref", "params"}:
                raise ValueError(f"未知请求字段 {shot}/{slot}")
            p = params(row, request.get("params", {}))
            for name in paths(row):
                if name not in files:
                    files[name] = digest(name)
            shots[shot][slot] = dict(ref=ref, mode="直接复用" if p == row.get("params", {}) else "改参",
                                     source=row["source"], deps=row.get("deps", []), entry=row.get("entry"),
                                     params=p, rights=LOCAL, scope=row["scope"])
    result = dict(program=job["program"], aspect=job["aspect"], shots=shots, sha256=files)
    for key in ("resolution", "fps"):
        if key in job:
            result[key] = job[key]
    if not refs:
        reason = job.get("noLibraryReason", "")
        if not reason.strip() or job.get("brand") or job.get("newRefs"):
            raise ValueError("未用库内资产须填写 noLibraryReason，品牌与新增资产须入库引用")
        result["noLibraryReason"] = reason
    elif "noLibraryReason" in job:
        raise ValueError("已引用库内资产，不能同时声明 noLibraryReason")
    elif (show is not None and not legacy) or local_files or {"search", "brand", "newRefs"}.intersection(job):
        tags = job.get("search")
        if not isinstance(tags, list) or not tags or not all(isinstance(t, str) and t.strip() for t in tags):
            raise ValueError("search 应列出非空检索标签")
        # 只锁定所选结果。后续增加同标签资产不影响旧节目。
        matched = {r["ref"] for tag in tags for r in find(rows, tags=[tag], aspect=job["aspect"])}
        if refs - matched:
            raise ValueError(f"检索标签未命中所用资产 {sorted(refs - matched)}")
        added = job.get("newRefs", [])
        if not isinstance(added, list) or len(set(added)) != len(added) or set(added) - refs:
            raise ValueError("newRefs 中的新增资产须已入库并被本期镜头引用")
        brand = job.get("brand")
        branded = [r for r in sorted(refs) if rows[r]["use"] == "品牌"
                   or rows[r]["source"].startswith("品牌/")]
        if "brand" in job or branded:
            if not isinstance(brand, str) or not branded or any(brand not in rows[r]["tags"] for r in branded):
                raise ValueError("品牌须匹配已引用的品牌资产标签，请核对 brand 和官方来源")
        result.update(search=tags, newRefs=added, brand=brand,
                      origins={r: rows[r]["origin"] for r in sorted(refs)})
    return result


def lock(job_path):
    job = read(job_path)
    out = job_path.with_suffix(".lock.json")
    result = resolve(load(), job, job_path.resolve().parent.parent, legacy=out.exists())
    if out.exists():
        if read(out) != result:
            raise ValueError(f"{out} 与当前引用不一致，请新建版本")
    else:
        with out.open("x", encoding="utf-8") as f:
            print(json.dumps(result, ensure_ascii=False, indent=2), file=f)
    return result


def audit(show, version):
    """只读核对，不能在验收阶段补写缺失的锁。"""
    note = checked_file("制作单.md", show).read_text(encoding="utf-8")
    if version is None:
        current = re.findall(r"^本期版本\s+(v\d{2,})\b", note, re.M)
        if len(current) != 1:
            raise ValueError("请在制作单标明本期版本 vNN，或指定 --version vNN")
        version = current[0]
    if not re.fullmatch(r"v\d{2,}", version):
        raise ValueError("版本应为 v01、v02 等")
    job = read(checked_file(f"工程/分镜-{version}.json", show))
    saved = read(checked_file(f"工程/分镜-{version}.lock.json", show))
    rows = load()
    result = resolve(rows, job, show)
    if result != saved:
        raise ValueError(f"{version} 与锁文件不一致，请核对引用、参数、来源及文件内容")
    if result["sha256"]:
        check_index(rows)
    used = read(checked_file(f"工程/资产使用-{version}.json", show))
    expected = {}
    local_count = 0
    for shot, slots in result["shots"].items():
        for slot, item in slots.items():
            expected[shot, slot] = item.get("source", item.get("local"))
            local_count += "local" in item
    actual = {(n, slot): source for n, slots in used["shots"].items() for slot, source in slots.items()}
    for key in sorted(expected.keys() | actual.keys()):
        if key not in expected or expected[key] != actual.get(key):
            raise ValueError(f"{key[0]}/{key[1]} 使用记录不符，锁定 {expected.get(key)}，实际 {actual.get(key)}")
    print(f"{result['program']} {version} 资产检查通过，{len(expected)} 项引用，"
          f"新增 {len(result.get('newRefs', []))} 项，仅限本期 {local_count} 项")
    return version, result, used


def markdown(rows):
    intro = "由 [清单.json](清单.json) 生成，路径相对本目录。"
    lines = ["# 资产索引", "", intro,
             "仅用于本地审片。参考片只限风格研究。私人原片、声音和节目切片不默认入库。", "",
             "| 编号与版本 | 用途和标签 | 画幅 | 文件 | 来源 | 授权与范围 | 关联 |",
             "|---|---|---|---|---|---|---|"]
    for r in rows.values():
        links = f"[源]({r['source']})"
        if r.get("preview"):
            links += f" · [预览或用法]({r['preview']})"
        lines.append("| " + " | ".join([r["ref"], r["use"]+" · "+"、".join(r["tags"]),
                     "、".join(r["aspect"]), links, r["origin"], r["rights"]+" · "+r["scope"], r["link"]])+" |")
    return "\n".join(lines)+"\n"


def check_index(rows):
    check(rows)
    # 旧库的索引正文可能附有本地说明，只核对登记表。
    def table(text):
        return [line for line in text.splitlines() if line.startswith("|")]

    if table(INDEX_PATH.read_text(encoding="utf-8")) != table(markdown(rows)):
        raise ValueError("索引过期，运行 index 更新")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(required=True, dest="action")
    for action in ("init", "check", "index"):
        sub.add_parser(action)
    search = sub.add_parser("find")
    search.add_argument("--query", "--text", default="", help="全文检索用途、标签、描述和路径")
    search.add_argument("--use")
    search.add_argument("--tag", action="append", default=[])
    search.add_argument("--aspect")
    search.add_argument("--rights", default=LOCAL)
    sub.add_parser("lock").add_argument("job", type=Path)
    review = sub.add_parser("audit", help="只读核对本期检索、版本锁和渲染用料")
    review.add_argument("show", type=Path)
    review.add_argument("--version", help="复核指定历史版本，例如 v01")
    review.add_argument("--media", action="store_true", help="同时探测并完整解码本版审片文件")
    a = cli.parse_args()
    if a.action == "init":
        for path in (WORKSPACE_ROOT, ROOT, Path(os.environ.get("VIDEO_SHOWS_ROOT", WORKSPACE_ROOT / "节目")),
                     Path(os.environ.get("VIDEO_LOCAL_TOOLS", ROOT / ".local"))):
            if path.resolve().is_relative_to(AUTOMATION_ROOT):
                raise ValueError(f"外部工作区不能位于自动化仓库内: {path}")
        manifest = ROOT / "清单.json"
        if manifest.is_file() and INDEX_PATH.is_file() and DB_PATH.is_file():
            return
        if not manifest.exists():
            if INDEX_PATH.exists() or DB_PATH.exists():
                raise ValueError("已有索引但缺少清单.json，请恢复原清单以保留登记")
            ROOT.mkdir(parents=True, exist_ok=True)
            with manifest.open("x", encoding="utf-8") as f:
                f.write("[]\n")
    if a.action == "audit":
        show = a.show.resolve()
        version, result, used = audit(show, a.version)
        if a.media:
            from check_media import verify
            tools = Path(os.environ.get("VIDEO_LOCAL_TOOLS", ROOT / ".local"))
            if not used.get("movie"):
                raise ValueError(f"资产使用-{version}.json 缺少审片文件路径 movie")
            verify(checked_file(used["movie"], show), show, version, result, used.get("silentReason"), tools)
        return
    if a.action == "lock":
        result = lock(a.job)
        print(f"{result['program']} 已核对 {len(result['shots'])} 镜头，{len(result['sha256'])} 文件")
        return
    rows = load()
    if a.action == "find":
        matches = find_index(rows, a.query, a.use, a.tag, a.aspect, a.rights)
        if not matches:
            raise ValueError(f"缺项，无符合条件的资产 {a.query or ''} {a.use or ''} {' '.join(a.tag)} {a.aspect or ''} {a.rights}")
        print(json.dumps(matches, ensure_ascii=False, indent=2))
        return
    if a.action in ("init", "index"):
        check(rows)
        build_database(rows)
        if a.action == "index" or not INDEX_PATH.exists():
            INDEX_PATH.write_text(markdown(rows), encoding="utf-8")
    else:
        check_index(rows)
    print(f"校验通过，{len(rows)} 条")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, TypeError, AttributeError, ZeroDivisionError, OSError, RuntimeError, sqlite3.DatabaseError) as exc:
        sys.exit(f"资产库错误：{exc}")
