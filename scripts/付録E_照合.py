#!/usr/bin/env python3
"""tables/付録E の md5 と、このリポジトリに入れた生データの md5 を照合する。

付録E は、研究フォルダの42の実行フォルダと README の原本を読んで作った表である。
このリポジトリには、そのうち27フォルダだけを入れた。そのため付録E は作り直さない。
代わりに、入れたフォルダの results.jsonl と、表E-2 のファイルの md5 が、付録E の値と同じかを確かめる。

実行: python3 scripts/付録E_照合.py … 照合の表を標準出力に出す。不一致があれば終了コード1
集計.py と import_from_research.py からも読み込んで使う。生データは読むだけで、書き換えない。
"""
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAP = ROOT / "scripts" / "付録E_対応表.json"  # import_from_research.py が書く


def parse(text):
    """付録E の本文から、表E-1・表E-2 の行を読む。戻り値は {表番号: {元のパス: 欄のリスト}}。"""
    tables = {}
    current = None
    for line in text.splitlines():
        m = re.match(r"### 表(E-\d)", line)
        if m:
            current = tables.setdefault(m.group(1), {})
            continue
        if current is not None and line.startswith("| `"):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            current[cells[0].strip("`")] = cells
    return tables


def md5_in_table(cells):
    """表の最後の欄（md5）を返す。"""
    return cells[-1].strip("`")


def md5(path):
    return hashlib.md5(Path(path).read_bytes()).hexdigest()


def report():
    """照合の表を Markdown で返す。戻り値は (本文, すべて一致したか)。"""
    cfg = json.loads(MAP.read_text(encoding="utf-8"))
    tables = parse((ROOT / cfg["appendix_e"]).read_text(encoding="utf-8"))
    e1, e2 = tables["E-1"], tables["E-2"]
    lines = ["# 付録E との照合\n",
             "付録E は作り直さない。このリポジトリに入れたファイルの md5 が、`tables/付録E_生データの所在とmd5.md` の値と同じかを確かめる。\n",
             "### 実行のフォルダ（表E-1。results.jsonl の md5）\n",
             "| このリポジトリのフォルダ | 付録E のフォルダ | 論文1での使い方 | md5 | 付録E の md5 | 一致 |",
             "|---|---|---|---|---|---|"]
    ok = True
    for run in cfg["runs"]:
        cells = e1.get(run["src"])
        got = md5(ROOT / run["dest"] / "results.jsonl")
        want = md5_in_table(cells) if cells else "付録E にない"
        same = got == want
        ok &= same
        lines.append(f"| `{run['dest']}` | `{run['src']}` | {cells[7] if cells else '—'} | `{got}` | `{want}` | {'一致' if same else '**不一致**'} |")
    lines += ["", "### 実行のほかに読んだファイル（表E-2）\n",
              "| このリポジトリのファイル | 付録E のファイル | md5 | 付録E の md5 | 一致 |",
              "|---|---|---|---|---|"]
    for f in cfg["files"]:
        cells = e2.get(f["src"])
        got = md5(ROOT / f["dest"])
        want = md5_in_table(cells) if cells else "付録E にない"
        same = got == want
        ok &= same
        lines.append(f"| `{f['dest']}` | `{f['src']}` | `{got}` | `{want}` | {'一致' if same else '**不一致**'} |")
    for f in cfg["appendix_e_not_imported"]:
        lines.append(f"| 入れていない | `{f['src']}` | — | `{md5_in_table(e2[f['src']])}` | 対象外（{f['reason']}） |")
    included = {r["src"] for r in cfg["runs"]}
    not_included = [p for p in e1 if p not in included]
    lines += ["",
              f"- 表E-1 の実行のフォルダ {len(e1)}個のうち、このリポジトリに入れたのは {len(e1) - len(not_included)}個である。"
              f"入れていない {len(not_included)}個は、論文1の実験1・実験2・追加の実験で使わない実行である（付録E 表E-1 の「論文1での使い方」と「補足」の欄）。",
              f"- 照合の結果：{'すべて一致' if ok else '不一致あり'}。"]
    return "\n".join(lines) + "\n", ok


if __name__ == "__main__":
    text, ok = report()
    print(text)
    sys.exit(0 if ok else 1)
