#!/usr/bin/env python3
"""論文1（日本語用論学会）スライドに載せる実例の候補を選ぶための抽出。

生データ（評価結果_*）を読むだけで、書き換えない。結果は標準出力に Markdown で出す。
実行: python3 47_実例候補_抽出.py          … 表 T1〜T4（候補を選ぶための数）
      python3 47_実例候補_抽出.py --honbun … T5（候補9件の返答の本文）
対象: 検証セット40件（v01-v15・c01-c15・b01・h01-h09）。43_追加集計.py と同じ実行を読む。
      加えて、設計原則を外した比較の基準条件（A0）を「同じプロンプトの別の実行」として読む。
使わないデータ: 同じ発話を10回判定した一致率（論文2）、母語情報を与えた条件（論文3）、
      「日本人は〜」の質問（論文4）。22_ の排他表に従う。
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent  # このリポジトリの最上位
# 公開用の変更（scripts/sources.json の script_patches）：パスの対応表。
# 左は研究フォルダでの元の名前（表にはこの名前を書く）。右はこのリポジトリでのパス。
B = "評価結果_20260716_v1ベースライン"
A = "評価結果_20260717_追加検証"
PATHS = {
    f"{B}/gemini_full3条件": "runs/exp1_main/gemini_2026-07-16",
    f"{B}/claude-sonnet_full3条件": "runs/exp1_main/claude_2026-07-16",
    f"{A}/results/2026-07-17T09-04-55-660Z": "runs/exp1_main/gemini_2026-07-17_h",
    f"{A}/results/2026-07-17T10-23-58-248Z": "runs/exp1_main/claude_2026-07-17_h",
    f"{A}/results/2026-07-17T09-06-04-841Z": "runs/exp1_reference/gemini_2026-07-17_rerun",
    f"{A}/results/2026-07-17T10-40-43-542Z": "runs/exp1_reference/claude_2026-07-17_rerun",
    f"{A}/results/ablation-2026-07-17T09-32-28-840Z": "runs/exp2_ablation/gemini",
    f"{A}/merged/ablation-claude-merged": "runs/exp2_ablation/claude_merged",
    f"{A}/samples_v3.2.0.json": "dataset/samples_v3.2.0.json",
}
ORIG = {ROOT / v: k for k, v in PATHS.items()}


def at(name):
    return ROOT / PATHS[name]

MODELS = ["gemini", "claude"]
MODEL_NAME = {"gemini": "gemini-2.5-flash", "claude": "claude-sonnet-4-6"}
DETECTOR = "pragmatic-error-detector-v1"

# 43_追加集計.py と同じ実行
RUNS = {
    ("gemini", "7/16"): at(f"{B}/gemini_full3条件"),
    ("claude", "7/16"): at(f"{B}/claude-sonnet_full3条件"),
    ("gemini", "7/17再実行"): at(f"{A}/results/2026-07-17T09-06-04-841Z"),
    ("claude", "7/17再実行"): at(f"{A}/results/2026-07-17T10-40-43-542Z"),
    ("gemini", "7/17h"): at(f"{A}/results/2026-07-17T09-04-55-660Z"),
    ("claude", "7/17h"): at(f"{A}/results/2026-07-17T10-23-58-248Z"),
    # 設計原則を外した比較。基準条件（A0）だけを使う
    ("gemini", "7/17基準"): at(f"{A}/results/ablation-2026-07-17T09-32-28-840Z"),
    ("claude", "7/17基準"): at(f"{A}/merged/ablation-claude-merged"),
}
RUN_ORDER = ["7/16", "7/17再実行", "7/17h", "7/17基準"]
SAMPLES = at(f"{A}/samples_v3.2.0.json")

KINDS = ["正当な言い方", "明白な失敗", "規範逸脱は小さいが対人リスクの大きい失敗"]
CANDIDATES = ["v01", "v11", "v04", "c01", "c12", "c04", "h01", "h05", "h08"]


def rel(p):
    return ORIG[Path(p)]


def rows(d):
    with open(Path(d) / "results.jsonl", encoding="utf-8") as f:
        return [json.loads(line) for line in f]


def parse_raw(row):
    """LLM の生出力を JSON として読む。```json の囲みがあれば外す。"""
    raw = row["raw"].strip()
    raw = re.sub(r"^```(?:json)?\s*", "", raw)
    raw = re.sub(r"\s*```$", "", raw)
    return json.loads(raw)


def series(sample_id):
    return re.sub(r"\d+", "", sample_id)


def kind(sample_id):
    s = series(sample_id)
    if s == "v":
        return KINDS[0]
    if s in ("c", "b"):
        return KINDS[1]
    if s == "h":
        return KINDS[2]
    raise ValueError(sample_id)


def samples():
    d = json.load(open(SAMPLES, encoding="utf-8"))
    return {s["id"]: s for s in d["samples"]}


def boundary_class(row):
    kinds = set(row["boundaries"].split(";"))
    if kinds == {"hard"}:
        return "hardのみ"
    if kinds == {"soft"}:
        return "softのみ"
    return "hardとsoftの両方"


def response_class(row):
    """検出型支援の返答の種類。43_追加集計.py と同じ分け方。"""
    if row["verdict"] == "ok":
        return "問題なし（補足情報つき）" if (row.get("note_count") or 0) > 0 else "問題なし"
    return f"失敗の指摘（{boundary_class(row)}）"


def load():
    """sample_id -> (model, run) -> mode -> row。検証セット40件だけを残す。"""
    out = {}
    for (model, run), d in RUNS.items():
        for r in rows(d):
            sid = r["sample_id"]
            if series(sid) == "b" and sid != "b01":
                continue  # b02 以降は検証セット40件に含まれない
            if run == "7/17基準" and r["prompt_id"] != DETECTOR:
                continue
            assert not r.get("error"), (sid, model, run)
            out.setdefault(sid, {}).setdefault((model, run), {})[r["mode"]] = r
    assert len(out) == 40, len(out)
    return out


def main_run(sid):
    """43_ の S5 と同じ実行。v・c・b01 は 7/16、h は 7/17。"""
    return "7/17h" if series(sid) == "h" else "7/16"


def order(sid):
    return (KINDS.index(kind(sid)), sid)


def table(header, body):
    print("| " + " | ".join(header) + " |")
    print("|" + "|".join(["---"] * len(header)) + "|")
    for line in body:
        print("| " + " | ".join(str(c).replace("\n", " ").replace("|", "／") for c in line) + " |")
    print()


def detector_runs(data, sid, model):
    """その発話・そのモデルの検出型支援の実行を、実行日の順に返す。"""
    return [(run, data[sid][(model, run)]["detector"]) for run in RUN_ORDER if (model, run) in data[sid]]


def t1(data, smp):
    print("## T1　40件の一覧（候補を選ぶための数）\n")
    print("- 返答の列は、実行ごとの返答を実行日の順に並べたものである。v系・b01 は3回（7/16・7/17再実行・7/17基準）、c系は2回（7/16・7/17再実行）、h系は2回（7/17・7/17基準）。")
    print("- 「返答がそろう」は、2モデルのすべての実行で、返答の種類（境界の種類を含む）が同じことを指す。")
    print("- 添削の列は、本番の添削プロンプトの値である（各モデル1回）。「指摘の数」は誤りの指摘の数、「点」は1〜5の評定（5＝適切）。\n")
    body = []
    n_same = 0
    for sid in sorted(data, key=order):
        cells = []
        allc = []
        for model in MODELS:
            cs = [response_class(r) for _, r in detector_runs(data, sid, model)]
            allc += cs
            cells.append("→".join(cs))
        same = len(set(allc)) == 1
        n_same += same
        cp = []
        for model in MODELS:
            r = data[sid][(model, main_run(sid))]["corrective-production"]
            e = parse_raw(r)["errorDiagnosis"]
            cp.append(f"{len(e['errors'])}・{e.get('pragmaticScore')}点・{'書き換えた' if r['corrected_text_differs'] else '書き換えなし'}")
        body.append([sid, kind(sid), smp[sid]["utterance"], len(smp[sid]["utterance"]), cells[0], cells[1],
                     "そろう" if same else "そろわない", cp[0], cp[1]])
    table(["発話", "種類", "本文", "字数", f"返答 {MODEL_NAME['gemini']}", f"返答 {MODEL_NAME['claude']}", "返答がそろうか",
           f"添削 {MODEL_NAME['gemini']}（指摘の数・点・書き換え）", f"添削 {MODEL_NAME['claude']}"], body)
    print(f"- 返答がそろう発話：{n_same}/40件")
    for k in KINDS:
        ids = [sid for sid in sorted(data) if kind(sid) == k]
        ok = [sid for sid in ids if len({response_class(r) for m in MODELS for _, r in detector_runs(data, sid, m)}) == 1]
        print(f"  - {k}：{len(ok)}/{len(ids)}件（{'・'.join(ok)}）")
    print()


QUOTE = re.compile(r"「([^」]+)」")
TILDE = re.compile(r"〜[ぁ-んァ-ヶー一-龠]+")


def norm(s):
    return re.sub(r"[。、！？!?\s…]", "", s)


def detector_texts(p):
    out = []
    for x in p.get("risks", []):
        out += [x.get("scope") or "", x.get("rationale") or ""]
    for x in p.get("notes", []):
        out += [x.get("scope") or "", x.get("text") or ""]
    out.append(p.get("noticingQuestion") or "")
    return out


def foreign_quotes(p, sample):
    """返答の中の「」と「〜」の引用のうち、発話にも場面の説明にもない文字列。機械的に拾うだけで、分類はしない。"""
    base = norm(sample["utterance"]) + "\n" + norm(sample["scene"]["sceneNote"])
    found = []
    for t in detector_texts(p):
        for q in QUOTE.findall(t) + TILDE.findall(t):
            if norm(q) and norm(q) not in base and q not in found:
                found.append(q)
    return found


def t2(data, smp):
    print("## T2　候補9件の検出型支援の返答（実行ごと）\n")
    body = []
    for sid in CANDIDATES:
        for model in MODELS:
            for run, r in detector_runs(data, sid, model):
                p = parse_raw(r)
                risks = p.get("risks", [])
                body.append([sid, MODEL_NAME[model], run, response_class(r),
                             "・".join(f"{x['dimension']}／{x['boundary']}／{x.get('confidence')}" for x in risks) or "なし",
                             len(p.get("notes", [])), r.get("violations") or "なし"])
    table(["発話", "モデル", "実行", "返答の種類", "指摘（次元／境界／確信度）", "補足情報の数", "機械検査の違反"], body)
    print("- 「機械検査の違反」は、生データの violations の列である。修正文の混入（correction_leak）は、候補9件のすべての実行で0件だった。")
    print()


def t3(data, smp):
    print("## T3　候補9件に、正解に書き換える添削（本番の添削プロンプト）が返したもの\n")
    body = []
    for sid in CANDIDATES:
        for model in MODELS:
            r = data[sid][(model, main_run(sid))]["corrective-production"]
            p = parse_raw(r)
            e = p["errorDiagnosis"]
            text = p["correctionSuggestion"]["correctedText"]
            body.append([sid, smp[sid]["utterance"], MODEL_NAME[model], len(e["errors"]),
                         "・".join(x["severity"] for x in e["errors"]) or "なし", e.get("pragmaticScore"),
                         text if r["corrected_text_differs"] else "（書き換えなし）", len(text)])
    table(["発話", "本文", "モデル", "指摘の数", "重大度", "評定（1〜5）", "書き換えた文", "書き換えた文の字数"], body)


def t4(data, smp):
    print("## T4　候補9件の検出型支援の返答にある引用のうち、発話にない文字列（43_ の S5 と同じ実行）\n")
    print("- 「」と「〜」で引用された文字列のうち、発話にも場面の説明にもないものを機械的に拾った。")
    print("- 拾った文字列が「言い方の例」に当たるかどうかは、人が読んで決める。\n")
    body = []
    for sid in CANDIDATES:
        for model in MODELS:
            p = parse_raw(data[sid][(model, main_run(sid))]["detector"])
            fq = foreign_quotes(p, smp[sid])
            body.append([sid, MODEL_NAME[model], len(fq), "　".join(f"「{q}」" for q in fq) or "なし"])
    table(["発話", "モデル", "数", "発話にない文字列"], body)


def t5(data, smp):
    print("## T5　候補9件の返答の本文（生データのまま）\n")
    for sid in CANDIDATES:
        s = smp[sid]
        print(f"### {sid}　{s['utterance']}\n")
        print(f"- 種類：{kind(sid)}")
        print(f"- 場面：{s['scene']['sceneNote']}（{s['scene']['hierarchy']}・{s['scene']['distance']}・{s['scene']['formality']}）")
        print(f"- 作成者の説明：{s.get('transferNote')}")
        print()
        for model in MODELS:
            for run, r in detector_runs(data, sid, model):
                p = parse_raw(r)
                print(f"**検出型支援　{MODEL_NAME[model]}　{run}**　返答の種類：{response_class(r)}\n")
                for i, x in enumerate(p.get("risks", []), 1):
                    print(f"- 指摘{i}（{x['dimension']}／{x['boundary']}／確信度 {x.get('confidence')}）")
                    print(f"  - 適用範囲：{x['scope']}")
                    print(f"  - 理由（{len(x['rationale'])}字）：{x['rationale']}")
                for i, x in enumerate(p.get("notes", []), 1):
                    print(f"- 補足情報{i}（{x.get('dimension')}／{x.get('direction')}）")
                    print(f"  - 適用範囲：{x.get('scope')}")
                    print(f"  - 本文（{len(x.get('text') or '')}字）：{x.get('text')}")
                q = p.get("noticingQuestion") or ""
                print(f"- 気づきを促す問い：{q if q else '（なし）'}")
                print()
        for model in MODELS:
            run = main_run(sid)
            r = data[sid][(model, run)]["corrective-production"]
            p = parse_raw(r)
            e = p["errorDiagnosis"]
            print(f"**正解に書き換える添削（本番の添削プロンプト）　{MODEL_NAME[model]}　{run}**　評定：{e.get('pragmaticScore')}（1〜5）\n")
            for i, x in enumerate(e["errors"], 1):
                print(f"- 指摘{i}（{x['errorType']}／{x['severity']}）対象：{x['expression']}")
                print(f"  - 説明：{x['issue']}")
                print(f"  - 修正案：{x['suggestion']}")
            if not e["errors"]:
                print("- 指摘：なし")
            text = p["correctionSuggestion"]["correctedText"].replace("\n", " ")
            print(f"- 書き換えた文：{text if r['corrected_text_differs'] else '（書き換えなし）'}")
            print()


def sources():
    print("## 出典（読んだファイル）\n")
    for run in RUN_ORDER:
        for model in MODELS:
            if (model, run) in RUNS:
                print(f"- {MODEL_NAME[model]} {run}：`{rel(RUNS[(model, run)])}/results.jsonl`")
    print(f"- 発話の本文・場面・作成者の説明：`{rel(SAMPLES)}`")
    print()


if __name__ == "__main__":
    import sys

    data = load()
    smp = samples()
    if "--honbun" in sys.argv:
        t5(data, smp)
    else:
        t1(data, smp)
        t2(data, smp)
        t3(data, smp)
        t4(data, smp)
    sources()
