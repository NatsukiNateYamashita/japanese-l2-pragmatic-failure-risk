#!/usr/bin/env python3
"""研究フォルダと製品リポジトリから、公開するデータとコードを、このリポジトリに取り込む。

設定は scripts/sources.json だけに書く（元の場所、元→先の対応表、入れないもの、公開前の検査の規則）。
sources.json と import_log.md は、未発表の論文のフォルダ名を含むので公開しない（.gitignore）。
このスクリプトは研究フォルダのある管理者の手元でだけ動く。
研究フォルダと製品リポジトリは読むだけで、書き換えない。製品リポジトリは `git show <コミット>:<パス>` でだけ読む。

実行:
  python3 scripts/import_from_research.py            … 取り込む。MANIFEST.md・import_log.md・scripts/付録E_対応表.json を書く
  python3 scripts/import_from_research.py --check    … 取り込まずに、このリポジトリの中身と元が一致するかだけを確かめる
  python3 scripts/import_from_research.py --dry-run  … 何をするかを表示するだけ。何も書かない

終了コード: 0＝成功・一致。1＝止めた・不一致。2＝取り込んだが、公開前の検査で除いたファイルがある（判断が要る）。
何度実行しても同じ結果になる（import_log.md の日時の行だけが変わる）。
"""
import argparse
import fnmatch
import hashlib
import importlib.util
import json
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
CONFIG = REPO / "scripts" / "sources.json"
MANAGED = ("runs", "dataset", "prompts", "tables", "code")  # 取り込みで中身を管理するフォルダ
GENERATED = ("MANIFEST.md", "import_log.md", "scripts/付録E_対応表.json")
PUBLIC_MAP = REPO / "scripts" / "付録E_対応表.json"  # 付録E_照合.py が読む。sources.json は公開しないため
SKIP_NAMES = {".git", "__pycache__", ".DS_Store"}
JST = timezone(timedelta(hours=9))


class Stop(Exception):
    """続けられない問題。理由を表示して止める。"""


class Item:
    """このリポジトリに置く1つのファイル。"""

    def __init__(self, dest, origin, kind, data, src_rel=None, git_path=None, src_md5=None, patch_log=()):
        self.dest = dest              # このリポジトリでのパス
        self.origin = origin          # 表示用の元の場所
        self.kind = kind              # 複写・取り出し・変換
        self.data = data              # 置く中身（bytes）
        self.src_rel = src_rel        # 研究フォルダからの相対パス
        self.git_path = git_path      # 製品リポジトリの中のパス
        self.src_md5 = src_md5 or md5b(data)
        self.patch_log = list(patch_log)


def md5b(data):
    return hashlib.md5(data).hexdigest()


def load_e_check():
    spec = importlib.util.spec_from_file_location("e_check", REPO / "scripts" / "付録E_照合.py")
    mod = importlib.util.module_from_spec(spec)
    sys.dont_write_bytecode = True
    spec.loader.exec_module(mod)
    return mod


def seg_match(path, pattern):
    """path か、その上のフォルダのどれかが pattern に一致するか。* は / をまたがない。"""
    parts, pats = path.split("/"), pattern.split("/")
    return len(parts) >= len(pats) and all(fnmatch.fnmatchcase(a, b) for a, b in zip(parts, pats))


def git(webapp, *args):
    r = subprocess.run(["git", "-C", str(webapp), *args], capture_output=True)
    if r.returncode != 0:
        raise Stop(f"git {' '.join(args)} が失敗した: {r.stderr.decode(errors='replace').strip()}")
    return r.stdout


# ---------------------------------------------------------------------------
# 変換（集計スクリプトのパスの対応表）
# ---------------------------------------------------------------------------

def apply_patches(text, patches, name):
    log = []
    for i, p in enumerate(patches, 1):
        if "regex" in p:
            text, n = re.subn(p["regex"], p["repl"], text)
            if n != p["count"]:
                raise Stop(f"{name} の変換{i}（{p['note']}）：置き換えの数が {n}。設定では {p['count']}")
            how = f"正規表現 `{p['regex']}` を {n}か所置き換えた"
        elif "range_start" in p:
            lines = text.split("\n")
            s = [k for k, line in enumerate(lines) if line == p["range_start"]]
            e = [k for k, line in enumerate(lines) if line == p["range_end"]]
            if len(s) != 1 or len(e) != 1 or s[0] >= e[0]:
                raise Stop(f"{name} の変換{i}（{p['note']}）：範囲の始まりか終わりの行が1つに決まらない")
            how = f"{s[0] + 1}行目〜{e[0]}行目の {e[0] - s[0]}行を {len(p['new'])}行に置き換えた"
            text = "\n".join(lines[:s[0]] + p["new"] + lines[e[0]:])
        else:
            old, new = "\n".join(p["old"]), "\n".join(p["new"])
            n = text.count(old)
            if n != 1:
                raise Stop(f"{name} の変換{i}（{p['note']}）：元の文が {n}か所ある。1か所でなければならない")
            line_no = text[:text.index(old)].count("\n") + 1
            how = f"{line_no}行目からの {len(p['old'])}行を {len(p['new'])}行に置き換えた"
            text = text.replace(old, new)
        log.append((i, p["note"], how))
    return text, log


# ---------------------------------------------------------------------------
# 取り込む中身を作る（まだ書かない）
# ---------------------------------------------------------------------------

def build(cfg, research, webapp):
    # 手順1：設定の元のパスが全部あるか
    missing = []
    for run in cfg["runs"]:
        if not (research / run["src"]).is_dir():
            missing.append(run["src"])
    for f in cfg["files"] + cfg["scripts"] + cfg["appendix_e_not_imported"]:
        if not (research / f["src"]).is_file():
            missing.append(f["src"])
    for d in cfg["dirs"]:
        if not (research / d["src"]).is_dir():
            missing.append(d["src"])
    g = cfg["git_files"]
    for name in g["files"]:
        r = subprocess.run(["git", "-C", str(webapp), "cat-file", "-e", f"{g['commit']}:{g['src_dir']}/{name}"], capture_output=True)
        if r.returncode != 0:
            missing.append(f"製品リポジトリ {g['commit']}:{g['src_dir']}/{name}")
    if missing:
        raise Stop("元のパスがない:\n  " + "\n  ".join(missing))

    items = []
    # 手順2：対応表のとおりに中身を読む
    for f in cfg["files"]:
        items.append(Item(f["dest"], f["src"], "複写", (research / f["src"]).read_bytes(), src_rel=f["src"]))
    for run in cfg["runs"]:
        src = research / run["src"]
        for p in sorted(x for x in src.rglob("*") if x.is_file() and x.name not in SKIP_NAMES):
            rel = p.relative_to(src).as_posix()
            items.append(Item(f"{run['dest']}/{rel}", f"{run['src']}/{rel}", "複写", p.read_bytes(), src_rel=f"{run['src']}/{rel}"))
        for key, want in run.get("expect_summary", {}).items():
            got = json.loads((src / "summary.json").read_text(encoding="utf-8")).get(key)
            if got != want:
                raise Stop(f"{run['src']}/summary.json の {key} が {got!r}。設定では {want!r}")
    for d in cfg["dirs"]:
        src = research / d["src"]
        files = sorted(x for x in src.rglob("*") if x.is_file() and x.name not in SKIP_NAMES)
        if len(files) != d["expect_files"]:
            raise Stop(f"{d['src']} のファイルが {len(files)}個。設定では {d['expect_files']}個")
        for p in files:
            rel = p.relative_to(src).as_posix()
            items.append(Item(f"{d['dest']}/{rel}", f"{d['src']}/{rel}", "複写", p.read_bytes(), src_rel=f"{d['src']}/{rel}"))
    for name in g["files"]:
        path = f"{g['src_dir']}/{name}"
        items.append(Item(f"{g['dest_dir']}/{name}", f"製品リポジトリ {g['commit']}:{path}", "取り出し",
                          git(webapp, "show", f"{g['commit']}:{path}"), git_path=path))
    for s in cfg["scripts"]:
        raw = (research / s["src"]).read_bytes()
        text, log = apply_patches(raw.decode("utf-8"), s["patches"], s["dest"])
        items.append(Item(s["dest"], s["src"], "変換", text.encode("utf-8"), src_rel=s["src"], src_md5=md5b(raw), patch_log=log))
    dests = [it.dest for it in items]
    dup = sorted({d for d in dests if dests.count(d) > 1})
    if dup:
        raise Stop("先のパスが重なる: " + "・".join(dup))
    return items


def check_excluded(cfg, items):
    """「入れないもの」に当たるものが計画に無いかを確かめる。"""
    errors = []
    for it in items:
        for ex in cfg["exclude"]:
            hit = ((ex["where"] == "research" and it.src_rel and seg_match(it.src_rel, ex["pattern"]))
                   or (ex["where"] == "webapp" and it.git_path and seg_match(it.git_path, ex["pattern"]))
                   or (ex["where"] == "dest" and fnmatch.fnmatchcase(it.dest, ex["pattern"])))
            if hit:
                errors.append(f"{it.dest}（元 {it.origin}）が「入れないもの」の `{ex['pattern']}` に当たる：{ex['reason']}")
    if errors:
        raise Stop("入れないものが入ろうとしている:\n  " + "\n  ".join(errors))


# ---------------------------------------------------------------------------
# 公開前の検査
# ---------------------------------------------------------------------------

def compile_rules(cfg):
    sc = cfg["scan"]
    rules = [(r["id"], re.compile(r["pattern"]), [re.compile(a) for a in r.get("allow", [])], r.get("allow_reason", "")) for r in sc["rules"]]
    internal = (sc["internal_name"]["id"], re.compile(sc["internal_name"]["pattern"]))
    paper = (re.compile(sc["paper2to4"]["pattern"]), sc["paper2to4"]["where"], tuple(sc["paper2to4"].get("skip_suffix", [])))
    return rules, internal, paper


def scan_text(dest, text, rules, internal, paper):
    """戻り値は (除外せずに記録する行, 除く理由になる行, 内部名の行, 論文2〜4 の語の行)。"""
    allowed, blocked, names, papers = [], [], [], []
    for ln, line in enumerate(text.splitlines(), 1):
        for rid, rx, allow, reason in rules:
            for m in rx.finditer(line):
                s = m.group(0)
                if any(a.fullmatch(s) for a in allow):
                    allowed.append((dest, ln, rid, s, reason))
                else:
                    blocked.append((dest, ln, rid, s))
        if internal[1].search(line):
            names.append((dest, ln, line.strip()[:200]))
        if dest.startswith(paper[1]) and not dest.endswith(paper[2]) and paper[0].search(line):
            papers.append((dest, ln, line.strip()[:160]))
    return allowed, blocked, names, papers


def scan(cfg, items):
    rules, internal, paper = compile_rules(cfg)
    result = {"allowed": [], "blocked": [], "names": [], "papers": []}
    keep, dropped = [], []
    for it in items:
        allowed, blocked, names, papers = scan_text(it.dest, it.data.decode("utf-8", errors="replace"), rules, internal, paper)
        result["allowed"] += allowed
        result["papers"] += papers
        result["names"] += names
        name_block = [n for n in names if it.dest not in cfg["scan"]["internal_name_allow"]]
        if blocked or name_block:
            result["blocked"] += blocked + [(d, ln, internal[0], text) for d, ln, text in name_block]
            dropped.append(it)
        else:
            keep.append(it)
    return keep, dropped, result


def scan_authored(cfg):
    """このリポジトリで書いたファイルの検査（参考。除外はしない）。"""
    rules, internal, paper = compile_rules(cfg)
    hits = []
    for name in cfg["authored"]:
        p = REPO / name
        if name in GENERATED or not p.is_file():
            continue
        text = p.read_text(encoding="utf-8", errors="replace")
        allowed, blocked, names, _ = scan_text(name, text, [] if name in ("scripts/sources.json", "scripts/import_from_research.py") else rules, internal, paper)
        hits += [(d, ln, rid, s) for d, ln, rid, s in blocked] + [(d, ln, internal[0], t) for d, ln, t in names]
    return hits


# ---------------------------------------------------------------------------
# 付録E との照合
# ---------------------------------------------------------------------------

def verify_appendix_e(cfg, items, research):
    by_dest = {it.dest: it for it in items}
    if cfg["appendix_e"] not in by_dest:
        raise Stop(f"{cfg['appendix_e']} が取り込みの対象にない（検査で除かれた可能性がある）")
    tables = load_e_check().parse(by_dest[cfg["appendix_e"]].data.decode("utf-8"))
    e1, e2 = tables["E-1"], tables["E-2"]
    rows, errors = [], []
    for run in cfg["runs"]:
        it = by_dest.get(f"{run['dest']}/results.jsonl")
        want = e1[run["src"]][-1].strip("`") if run["src"] in e1 else None
        got = md5b(it.data) if it else None
        rows.append(("E-1", run["dest"] + "/results.jsonl", run["src"], got, want))
        if not want or got != want:
            errors.append(f"{run['src']}: md5 {got}。付録E では {want}")
    for f in cfg["files"]:
        if f.get("appendix_e"):
            want = e2[f["src"]][-1].strip("`") if f["src"] in e2 else None
            got = md5b(by_dest[f["dest"]].data) if f["dest"] in by_dest else None
            rows.append(("E-2", f["dest"], f["src"], got, want))
            if not want or got != want:
                errors.append(f"{f['src']}: md5 {got}。付録E では {want}")
    for f in cfg["appendix_e_not_imported"]:
        want = e2[f["src"]][-1].strip("`")
        got = md5b((research / f["src"]).read_bytes())
        rows.append(("E-2", "入れていない", f["src"], got, want))
        if got != want:
            errors.append(f"{f['src']}（原本）: md5 {got}。付録E では {want}")
    # 入れないもの：付録E で「使わない」実行の results.jsonl と同じ中身が無いこと
    unused = {cells[-1].strip("`"): path for path, cells in e1.items() if cells[7].startswith("使わない")}
    for it in items:
        if md5b(it.data) in unused:
            errors.append(f"{it.dest} の中身が、使わない実行 {unused[md5b(it.data)]} の results.jsonl と同じ")
    if errors:
        raise Stop("付録E の md5 と合わない:\n  " + "\n  ".join(errors))
    return rows, e1


# ---------------------------------------------------------------------------
# MANIFEST.md と import_log.md
# ---------------------------------------------------------------------------

def manifest(cfg, items, e_rows, e1):
    match = {r[1]: f"一致（表{r[0]}）" for r in e_rows if r[1] != "入れていない"}
    out = ["# MANIFEST", "",
           "このファイルは `scripts/import_from_research.py` の出力である。手で直していない。", "",
           "- 元のパスは、研究フォルダ（`査読フィードバックと改善計画_Fable版/`）からの相対パスである。",
           "- 「製品リポジトリ <コミット>:<パス>」は、製品リポジトリ（非公開）から `git show` で取り出したファイルである。",
           "- md5 とサイズ（バイト）は、このリポジトリに置いたファイルの値である。",
           "- 「付録Eとの一致」は、`tables/付録E_生データの所在とmd5.md` の表E-1（results.jsonl）・表E-2 の md5 と同じかを示す。付録E に載っていないファイルは「対象外」である。",
           "- 「変換」は、パスの対応表だけを直した集計スクリプトである。元の md5 を併記する。変換の中身は節3にある。", "",
           f"## 1. 実行のフォルダ（{len(cfg['runs'])}個）", "",
           "| このリポジトリのフォルダ | 元のフォルダ | 付録E の論文1での使い方 | 行の数（付録E） | ファイルの数 |",
           "|---|---|---|---|---|"]
    for run in cfg["runs"]:
        n = sum(1 for it in items if it.dest.startswith(run["dest"] + "/"))
        cells = e1[run["src"]]
        out.append(f"| `{run['dest']}` | `{run['src']}` | {cells[7]} | {cells[3]} | {n} |")
    total = sum(len(it.data) for it in items)
    out += ["", f"## 2. ファイルの一覧（{len(items)}個・合計 {total:,} バイト）", "",
            "| このリポジトリのパス | 元のパス | 取り込み方 | サイズ | md5 | 付録Eとの一致 |",
            "|---|---|---|---|---|---|"]
    for it in sorted(items, key=lambda x: x.dest):
        note = match.get(it.dest, "対象外")
        if it.kind == "変換":
            note = f"対象外（変換。元の md5 `{it.src_md5}`）"
        out.append(f"| `{it.dest}` | `{it.origin}` | {it.kind} | {len(it.data):,} | `{md5b(it.data)}` | {note} |")
    out += ["", "## 3. 変換（集計スクリプトのパスの対応表）", "",
            "- 集計の論理は変えていない。直したのは、生データを読む場所と、表に書くパスの名前と、付録E の扱いだけである。", "",
            "| ファイル | 番号 | 何を直したか | どこを直したか | 元の md5 | 変換後の md5 |", "|---|---|---|---|---|---|"]
    for it in sorted(items, key=lambda x: x.dest):
        for i, note, how in it.patch_log:
            out.append(f"| `{it.dest}` | {i} | {note} | {how} | `{it.src_md5}` | `{md5b(it.data)}` |")
    return "\n".join(out) + "\n"


def public_map(cfg):
    """付録E_照合.py が読む対応表。付録E と MANIFEST.md にある名前だけを書く。"""
    data = {"$comment": "scripts/import_from_research.py の出力である。手で直していない。scripts/付録E_照合.py が読む。",
            "appendix_e": cfg["appendix_e"],
            "runs": [{"dest": r["dest"], "src": r["src"]} for r in cfg["runs"]],
            "files": [{"dest": f["dest"], "src": f["src"]} for f in cfg["files"] if f.get("appendix_e")],
            "appendix_e_not_imported": cfg["appendix_e_not_imported"]}
    return json.dumps(data, ensure_ascii=False, indent=2) + "\n"


def import_log(cfg, items, dropped, result, e_rows, e1, research, webapp, removed, authored_hits, now):
    g = cfg["git_files"]
    out = ["# 取り込みのログ", "",
           "このファイルは `scripts/import_from_research.py` の出力である。手で直していない。", "",
           f"- 実行した日時（日本時間）：{now}",
           "- 設定：`scripts/sources.json`",
           "- 研究フォルダと製品リポジトリは読むだけで、書き換えていない。製品リポジトリは `git show` でだけ読んだ。", ""]
    # 1. 複写
    kinds = {k: sum(1 for it in items if it.kind == k) for k in ("複写", "取り出し", "変換")}
    out += [f"## 1. 複写と取り出し（{kinds['複写'] + kinds['取り出し']}件）", "",
            f"- 研究フォルダから複写：{kinds['複写']}件。製品リポジトリのコミット {g['commit']} から取り出し：{kinds['取り出し']}件。変換：{kinds['変換']}件（節3）。",
            "- サイズと md5 は `MANIFEST.md` の節2にある。", "",
            "| このリポジトリのパス | 元のパス | 取り込み方 |", "|---|---|---|"]
    out += [f"| `{it.dest}` | `{it.origin}` | {it.kind} |" for it in sorted(items, key=lambda x: x.dest) if it.kind != "変換"]
    # 2. 付録E との照合
    out += ["", f"## 2. 付録E の md5 との照合（{len(e_rows)}件。すべて一致）", "",
            "| 表 | このリポジトリのパス | 元のパス | md5 |", "|---|---|---|---|"]
    out += [f"| 表{t} | `{d}` | `{s}` | `{got}` |" for t, d, s, got, want in e_rows]
    out += ["", "- 「入れていない」2件は、研究フォルダの原本の md5 を付録E と照合した。"]
    # 3. 変換
    out += ["", "## 3. 変換（集計スクリプトのパスの対応表）", "",
            "- 集計の論理は変えていない。直したのは、生データを読む場所と、表に書くパスの名前と、付録E の扱いだけである。", "",
            "| ファイル | 番号 | 何を直したか | どこを直したか | 元の md5 | 変換後の md5 |", "|---|---|---|---|---|---|"]
    for it in items:
        for i, note, how in it.patch_log:
            out.append(f"| `{it.dest}` | {i} | {note} | {how} | `{it.src_md5}` | `{md5b(it.data)}` |")
    # 4. 除外
    out += ["", "## 4. 除外", "", "### 4-1. 設定で入れないもの（`sources.json` の exclude）", "",
            "| 入れないもの | どこ | 理由 | 元にあったもの |", "|---|---|---|---|"]
    tree = git(webapp, "ls-tree", "-r", "--name-only", g["commit"], g["src_dir"]).decode().split()
    for ex in cfg["exclude"]:
        if ex["where"] == "research":
            found = sorted(p.relative_to(research).as_posix() for p in research.glob(ex["pattern"]))
            where = "研究フォルダ"
        elif ex["where"] == "webapp":
            found = [p for p in tree if seg_match(p, ex["pattern"])]
            where = f"製品リポジトリ {g['commit']}"
        else:
            found = []
            where = "このリポジトリ（先のパス）"
        shown = "・".join(f"`{x}`" for x in found) if found else ("先のパスの検査（当たるものは無かった）" if ex["where"] == "dest" else "なし")
        out.append(f"| `{ex['pattern']}` | {where} | {ex['reason']} | {shown} |")
    imported = {r["src"] for r in cfg["runs"]}
    out += ["", f"### 4-2. 付録E 表E-1 にあり、入れていない実行のフォルダ（{sum(1 for p in e1 if p not in imported)}個）", "",
            "| フォルダ | 付録E の論文1での使い方 | 付録E の補足 |", "|---|---|---|"]
    out += [f"| `{p}` | {c[7]} | {c[8]} |" for p, c in e1.items() if p not in imported]
    untaken = [p for p in tree if p not in {f"{g['src_dir']}/{n}" for n in g["files"]}]
    out += ["", f"### 4-3. 製品リポジトリ {g['commit']} の `{g['src_dir']}/` にあり、取り出していないファイル（{len(untaken)}個）", ""]
    out += [f"- `{p}`" for p in untaken]
    out += ["", f"### 4-4. 公開前の検査で除いたファイル（{len(dropped)}個）", ""]
    if dropped:
        out += ["| ファイル | 行 | 規則 | 当たった文字列 |", "|---|---|---|---|"]
        out += [f"| `{d}` | {ln} | {rid} | `{s[:80]}` |" for d, ln, rid, s in result["blocked"]]
        out += ["", "- 判断が要る。除くか戻すかを決めて、`sources.json` の規則か internal_name_allow を直す。"]
    else:
        out.append("- なし。")
    if removed:
        out += ["", "### 4-5. 対応表から外れたので、このリポジトリから消したファイル", ""] + [f"- `{p}`" for p in removed]
    # 5. 検査の記録
    out += ["", f"## 5. 公開前の検査で当たったが、除外しなかった文字列（{len(result['allowed'])}件）", "",
            "- 規則と、除外しない型は `sources.json` の scan にある。", "",
            "| ファイル | 行 | 規則 | 当たった文字列 | 除外しない理由 |", "|---|---|---|---|---|"]
    out += [f"| `{d}` | {ln} | {rid} | `{s}` | {reason} |" for d, ln, rid, s, reason in result["allowed"]]
    out += ["", f"## 6. 製品の内部名（`{cfg['scan']['internal_name']['pattern']}`）を含む行（{len(result['names'])}件）", ""]
    out += [f"- `{d}` {ln}行目：{t}" for d, ln, t in result["names"]] or ["- 取り込んだファイルには、なし。"]
    out += ["", "### このリポジトリで書いたファイルの検査（参考。除外しない）", "",
            "- `scripts/sources.json` と `scripts/import_from_research.py` は、検査の規則そのものを含むので、製品の内部名だけを調べた。`MANIFEST.md` と `import_log.md` は調べない。", ""]
    out += [f"- `{d}` {ln}行目：{rid}：`{s[:120]}`" for d, ln, rid, s in authored_hits] or ["- なし。"]
    out += ["", f"## 7. 参考：code/ の中で、論文2〜4 の実験に関わる語を含む行（{len(result['papers'])}件。除外しない）", "",
            f"- 語：`{cfg['scan']['paper2to4']['pattern']}`。`.json` のファイルは数えない（検証セットの欄の名前 l1 などが当たるため）。", ""]
    out += [f"- `{d}` {ln}行目：{t.replace('|', '／')}" for d, ln, t in result["papers"]] or ["- なし。"]
    return "\n".join(out) + "\n"


# ---------------------------------------------------------------------------
# 本体
# ---------------------------------------------------------------------------

def repo_files():
    out = set()
    for p in REPO.rglob("*"):
        if p.is_file() and not any(part in SKIP_NAMES for part in p.relative_to(REPO).parts):
            out.add(p.relative_to(REPO).as_posix())
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true", help="取り込まずに、このリポジトリの中身と元が一致するかだけを確かめる")
    ap.add_argument("--dry-run", action="store_true", help="何をするかを表示するだけ")
    args = ap.parse_args()

    cfg = json.loads(CONFIG.read_text(encoding="utf-8"))
    research = (REPO / cfg["research_root"]).resolve()
    webapp = (REPO / cfg["webapp_root"]).resolve()
    try:
        items = build(cfg, research, webapp)
        check_excluded(cfg, items)
        items, dropped, result = scan(cfg, items)
        e_rows, e1 = verify_appendix_e(cfg, items, research)
    except Stop as e:
        print(f"止めた：{e}", file=sys.stderr)
        return 1

    planned = {it.dest for it in items}
    authored = set(cfg["authored"])
    stale = sorted(p for p in repo_files() if p.split("/")[0] in MANAGED and p not in planned and p not in authored)
    text_manifest = manifest(cfg, items, e_rows, e1)
    text_map = public_map(cfg)

    if args.dry_run:
        for it in sorted(items, key=lambda x: x.dest):
            print(f"{it.kind}  {it.origin}  →  {it.dest}  ({len(it.data):,} バイト)")
            for i, note, how in it.patch_log:
                print(f"    変換{i}：{note}。{how}")
        for p in stale:
            print(f"消す  {p}（対応表にない）")
        for it in dropped:
            print(f"除く  {it.dest}（公開前の検査に当たった）")
        print(f"\n予定：{len(items)}ファイル。付録E との照合 {len(e_rows)}件はすべて一致。検査で除くもの {len(dropped)}件。"
              f"検査で当たったが除外しない文字列 {len(result['allowed'])}件。MANIFEST.md・import_log.md・scripts/付録E_対応表.json を書く。何も書いていない。")
        return 0

    if args.check:
        problems = []
        for it in items:
            p = REPO / it.dest
            if not p.is_file():
                problems.append(f"ない：{it.dest}")
            elif p.read_bytes() != it.data:
                problems.append(f"中身が元と違う：{it.dest}")
        for p in sorted(repo_files() - planned - authored):
            problems.append(f"対応表にないファイルがある：{p}")
        for name in authored:
            if not (REPO / name).is_file():
                problems.append(f"ない：{name}")
        if (REPO / "MANIFEST.md").is_file() and (REPO / "MANIFEST.md").read_text(encoding="utf-8") != text_manifest:
            problems.append("MANIFEST.md が今の中身と合わない（取り込みをやり直す）")
        if PUBLIC_MAP.is_file() and PUBLIC_MAP.read_text(encoding="utf-8") != text_map:
            problems.append("scripts/付録E_対応表.json が今の中身と合わない（取り込みをやり直す）")
        if dropped:
            problems.append(f"公開前の検査に当たるファイルがある：{len(dropped)}件")
        hits = scan_authored(cfg)
        for d, ln, rid, s in hits:
            print(f"参考（このリポジトリで書いたファイル）：{d} {ln}行目 {rid} `{s[:80]}`")
        if problems:
            print("不一致:\n  " + "\n  ".join(problems))
            return 1
        print(f"一致：{len(items)}ファイルが元と同じ。付録E との照合 {len(e_rows)}件が一致。対応表にないファイルは無い。")
        return 0

    removed = []
    for p in stale:
        (REPO / p).unlink()
        removed.append(p)
    written = 0
    for it in items:
        p = REPO / it.dest
        if not p.is_file() or p.read_bytes() != it.data:
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(it.data)
            written += 1
    for d in sorted({(REPO / p).parent for p in removed}, reverse=True):
        while d != REPO and d.is_dir() and not any(d.iterdir()):
            d.rmdir()
            d = d.parent
    (REPO / "MANIFEST.md").write_text(text_manifest, encoding="utf-8")
    PUBLIC_MAP.write_text(text_map, encoding="utf-8")
    now = datetime.now(JST).strftime("%Y-%m-%d %H:%M:%S")
    hits = scan_authored(cfg)
    (REPO / "import_log.md").write_text(import_log(cfg, items, dropped, result, e_rows, e1, research, webapp, removed, hits, now), encoding="utf-8")
    print(f"取り込んだ：{len(items)}ファイル（書き換えたもの {written}件、消したもの {len(removed)}件）。付録E との照合 {len(e_rows)}件が一致。")
    print(f"公開前の検査：除いたファイル {len(dropped)}件。当たったが除外しない文字列 {len(result['allowed'])}件。製品の内部名の行 {len(result['names'])}件。")
    if dropped:
        print("判断が要る：import_log.md の節4-4 を見てください。")
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
