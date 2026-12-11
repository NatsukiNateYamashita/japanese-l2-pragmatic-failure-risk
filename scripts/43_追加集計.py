#!/usr/bin/env python3
"""論文1（日本語用論学会）追加集計。査読コメント対応用。

生データ（評価結果_*）を読むだけで、書き換えない。結果は標準出力に Markdown で出す。
実行: python3 43_追加集計.py
対象: 提出済み要旨の検証セット40件（v01-v15・c01-c15・b01・h01-h09）と、
      設計原則を外した比較（ablation）、場面の説明を4通りに変えた比較（V1-1）。
使わないデータ: 同じ発話を10回判定した一致率（論文2）、母語情報を与えた条件（論文3）、
      「日本人は〜」の質問（論文4）。22_ の排他表に従う。
"""
import json
import math
import re
from collections import Counter, defaultdict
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
    f"{A}/results/ablation-2026-07-17T09-32-28-840Z": "runs/supp_ablation/gemini",
    f"{A}/merged/ablation-claude-merged": "runs/supp_ablation/claude_merged",
    f"{A}/results/probe2-2026-07-17T10-20-18-211Z": "runs/exp2_scene/gemini_g01",
    f"{A}/results/probe2-2026-07-17T10-20-44-508Z": "runs/exp2_scene/gemini_g02",
    f"{A}/results/probe2-2026-07-17T10-21-12-974Z": "runs/exp2_scene/gemini_g03",
    f"{A}/results/probe2-2026-07-17T10-21-40-913Z": "runs/exp2_scene/gemini_g04",
    f"{A}/results/probe2-2026-07-17T10-22-07-191Z": "runs/exp2_scene/gemini_g05",
    f"{A}/results/probe2-2026-07-17T10-22-32-678Z": "runs/exp2_scene/gemini_g06",
    f"{A}/results/probe2-2026-07-17T10-22-59-865Z": "runs/exp2_scene/gemini_g07",
    f"{A}/results/probe2-2026-07-17T10-23-27-522Z": "runs/exp2_scene/gemini_g08",
    f"{A}/results/probe2-2026-07-17T12-09-48-804Z": "runs/exp2_scene/claude_g01",
    f"{A}/results/probe2-2026-07-17T12-13-18-964Z": "runs/exp2_scene/claude_g02",
    f"{A}/results/probe2-2026-07-17T12-17-55-235Z": "runs/exp2_scene/claude_g03",
    f"{A}/results/probe2-2026-07-17T12-20-26-195Z": "runs/exp2_scene/claude_g04",
    f"{A}/results/probe2-2026-07-17T12-24-48-531Z": "runs/exp2_scene/claude_g05",
    f"{A}/results/probe2-2026-07-17T12-30-05-138Z": "runs/exp2_scene/claude_g06",
    f"{A}/results/probe2-2026-07-17T12-35-26-431Z": "runs/exp2_scene/claude_g07",
    f"{A}/results/probe2-2026-07-17T12-37-59-537Z": "runs/exp2_scene/claude_g08",
    f"{A}/samples_v3.2.0.json": "dataset/samples_v3.2.0.json",
}
ORIG = {ROOT / v: k for k, v in PATHS.items()}


def at(name):
    return ROOT / PATHS[name]


# 場面の説明を変えた比較の16実行。元は results/probe2-* を名前の順に読み、場面を変えない2実行を飛ばしていた。
# このリポジトリには16実行だけを入れたので、元の名前の順に並べる。
PROBE2 = [at(k) for k in sorted(PATHS) if "/probe2-" in k]

MODELS = ["gemini", "claude"]
MODEL_NAME = {"gemini": "gemini-2.5-flash", "claude": "claude-sonnet-4-6"}

# 検出型（detector）と模範提示型（corrective / corrective-production）の実行
RUNS = {
    ("gemini", "7/16"): at(f"{B}/gemini_full3条件"),
    ("claude", "7/16"): at(f"{B}/claude-sonnet_full3条件"),
    ("gemini", "7/17再実行"): at(f"{A}/results/2026-07-17T09-06-04-841Z"),
    ("claude", "7/17再実行"): at(f"{A}/results/2026-07-17T10-40-43-542Z"),
    ("gemini", "7/17h"): at(f"{A}/results/2026-07-17T09-04-55-660Z"),
    ("claude", "7/17h"): at(f"{A}/results/2026-07-17T10-23-58-248Z"),
}
ABLATION = {
    "gemini": at(f"{A}/results/ablation-2026-07-17T09-32-28-840Z"),
    "claude": at(f"{A}/merged/ablation-claude-merged"),
}
ABL_NAME = {
    "a0": "外さない（基準）",
    "a1": "「迷ったら問題なし」を外す",
    "a2": "「くだけた言い方・非標準を失敗としない」を外す",
    "a3": "硬い／柔らかい境界の区別を外す",
    "a4": "言語語用論／社会語用論の区別を外す",
}
SAMPLES = at(f"{A}/samples_v3.2.0.json")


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
    """要旨の3種類。正当15 / 明白な失敗16 / 小逸脱・高リスク9。"""
    s = series(sample_id)
    if s == "v":
        return "正当な言い方"
    if s in ("c", "b"):
        return "明白な失敗"
    if s == "h":
        return "規範逸脱は小さいが対人リスクの大きい失敗"
    raise ValueError(sample_id)


KINDS = ["正当な言い方", "明白な失敗", "規範逸脱は小さいが対人リスクの大きい失敗"]


def wilson(k, n):
    """Wilson の95%信頼区間。"""
    if n == 0:
        return (float("nan"), float("nan"))
    z = 1.959963984540054
    p = k / n
    den = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (max(0.0, centre - half), min(1.0, centre + half))


def frac(k, n):
    lo, hi = wilson(k, n)
    return f"{k}/{n}（{k / n:.2f}・95%区間 {lo:.2f}〜{hi:.2f}）"


def boundary_class(row):
    """失敗の指摘に付いた境界の種類。モデルの出力値。"""
    b = row.get("boundaries")
    if not b:
        return "境界の記載なし"
    kinds = set(b.split(";"))
    if kinds == {"hard"}:
        return "hardのみ"
    if kinds == {"soft"}:
        return "softのみ"
    return "hardとsoftの両方"


def response_class(row):
    """検出型支援の返答を3つに分ける。"""
    if row["verdict"] == "ok":
        return "問題なし（補足情報つき）" if (row.get("note_count") or 0) > 0 else "問題なし"
    return "失敗の指摘"


RESPONSES = ["問題なし", "問題なし（補足情報つき）", "失敗の指摘"]


def detector(model, run):
    return [r for r in rows(RUNS[(model, run)]) if r["mode"] == "detector"]


def main_40(model):
    """要旨の40件に対応する検出型支援の行。v・c・b01 は 7/16、h は 7/17。"""
    out = {r["sample_id"]: r for r in detector(model, "7/16")}
    out.update({r["sample_id"]: r for r in detector(model, "7/17h")})
    assert len(out) == 40, len(out)
    return out


def table(header, body):
    print("| " + " | ".join(header) + " |")
    print("|" + "|".join(["---"] * len(header)) + "|")
    for line in body:
        print("| " + " | ".join(str(c) for c in line) + " |")
    print()


def ids(xs):
    return "・".join(sorted(xs)) if xs else "なし"


def s1_s2():
    print("## S1・S2　失敗の指摘件数と誤警報（検出型支援）\n")
    body = []
    for model in MODELS:
        for run in ("7/16", "7/17再実行"):
            r = detector(model, run)
            valid = [x for x in r if series(x["sample_id"]) == "v"]
            fail = [x for x in r if series(x["sample_id"]) != "v"]
            fa = [x["sample_id"] for x in valid if x["verdict"] == "risk"]
            hit = sum(x["verdict"] == "risk" for x in fail)
            body.append([MODEL_NAME[model], run, frac(hit, len(fail)), frac(len(fa), len(valid)), ids(fa)])
        r = detector(model, "7/17h")
        hit = sum(x["verdict"] == "risk" for x in r)
        body.append([MODEL_NAME[model], "7/17（h系9件）", frac(hit, len(r)), "対象外", "対象外"])
    table(["モデル", "実行", "失敗を指摘した件数", "誤警報（正当15件中）", "誤警報の発話"], body)
    for model in MODELS:
        m = main_40(model)
        fail = [x for i, x in m.items() if series(i) != "v"]
        print(f"- {MODEL_NAME[model]}：失敗25件のうち指摘 {frac(sum(x['verdict'] == 'risk' for x in fail), len(fail))}")
    print()
    print("### 誤警報になった発話の本文\n")
    seen = {}
    for model in MODELS:
        for run in ("7/16", "7/17再実行"):
            for x in detector(model, run):
                if series(x["sample_id"]) == "v" and x["verdict"] == "risk":
                    raw = parse_raw(x)
                    for risk in raw.get("risks", []):
                        seen[(x["sample_id"], MODEL_NAME[model], run)] = (
                            risk.get("dimension"), risk.get("boundary"), risk.get("scope"), risk.get("rationale"))
    smp = samples()
    body = []
    for (sid, model, run), (dim, bd, scope, rat) in sorted(seen.items()):
        body.append([sid, smp[sid]["utterance"], smp[sid]["scene"]["sceneNote"], model, run, f"{dim}／{bd}", scope, rat])
    table(["発話", "本文", "場面", "モデル", "実行", "次元／境界", "適用範囲", "モデルが書いた理由"], body)


def samples():
    d = json.load(open(SAMPLES, encoding="utf-8"))
    return {s["id"]: s for s in d["samples"]}


def s1_corrective():
    print("## S1　模範提示型の添削が正当な言い方15件に返したもの\n")
    body = []
    for model in MODELS:
        r = rows(RUNS[(model, "7/16")])
        for mode, label in (("corrective-production", "本番の添削プロンプト"), ("corrective", "設計仕様08§1の添削プロンプト")):
            valid = [x for x in r if x["mode"] == mode and series(x["sample_id"]) == "v"]
            flagged = [x["sample_id"] for x in valid if (x.get("risk_count") or 0) > 0]
            not_flagged = [x["sample_id"] for x in valid if (x.get("risk_count") or 0) == 0]
            rewritten = [x["sample_id"] for x in valid if x.get("corrected_text_differs")]
            body.append([MODEL_NAME[model], label, frac(len(flagged), len(valid)),
                         ids(not_flagged) if mode == "corrective-production" else "（誤りの欄がないプロンプト）",
                         frac(len(rewritten), len(valid))])
    table(["モデル", "プロンプト", "誤りを指摘した件数", "指摘しなかった発話", "文を書き換えた件数"], body)


def s3():
    print("## S3　失敗25件に付いた境界の種類（モデルの出力値）\n")
    order = ["hardのみ", "softのみ", "hardとsoftの両方"]
    body = []
    per_item = {}
    for model in MODELS:
        m = main_40(model)
        for k in KINDS[1:]:
            xs = [x for i, x in m.items() if kind(i) == k]
            c = Counter(boundary_class(x) for x in xs)
            assert set(c) <= set(order), c
            body.append([MODEL_NAME[model], k, len(xs)] + [c.get(o, 0) for o in order])
        xs = [x for i, x in m.items() if series(i) != "v"]
        c = Counter(boundary_class(x) for x in xs)
        body.append([MODEL_NAME[model], "失敗25件の合計", len(xs)] + [c.get(o, 0) for o in order])
        for i, x in m.items():
            if series(i) != "v":
                per_item.setdefault(i, {})[model] = boundary_class(x)
    table(["モデル", "発話の種類", "件数"] + order, body)
    same = sorted(i for i, d in per_item.items() if d["gemini"] == d["claude"])
    diff = sorted(i for i, d in per_item.items() if d["gemini"] != d["claude"])
    print(f"- 2モデルで境界の種類が同じ発話：{len(same)}/25件")
    print(f"- 2モデルで境界の種類が違う発話：{len(diff)}/25件（{ids(diff)}）")
    print()
    print("### 適用範囲（scope）が書かれた指摘の数\n")
    body = []
    for model in MODELS:
        m = main_40(model)
        c = Counter()
        for i, x in m.items():
            if series(i) == "v":
                continue
            for risk in parse_raw(x).get("risks", []):
                has = bool((risk.get("scope") or "").strip())
                c[(risk.get("boundary"), has)] += 1
        for bd in ("hard", "soft"):
            n = c[(bd, True)] + c[(bd, False)]
            body.append([MODEL_NAME[model], bd, n, c[(bd, True)], c[(bd, False)]])
    table(["モデル", "境界", "指摘の数", "適用範囲あり", "適用範囲なし"], body)


def s3_rerun():
    print("### 参考：明白な失敗16件を7/17に再実行したときの境界の種類\n")
    order = ["hardのみ", "softのみ", "hardとsoftの両方"]
    body = []
    for model in MODELS:
        for run in ("7/16", "7/17再実行"):
            xs = [x for x in detector(model, run) if series(x["sample_id"]) != "v"]
            c = Counter(boundary_class(x) for x in xs)
            body.append([MODEL_NAME[model], run, len(xs)] + [c.get(o, 0) for o in order])
    table(["モデル", "実行", "件数"] + order, body)


def s4_s5():
    print("## S4・S5　発話の種類×検出型支援の返答（40件）\n")
    for model in MODELS:
        m = main_40(model)
        print(f"### {MODEL_NAME[model]}\n")
        body = []
        for k in KINDS:
            xs = [x for i, x in m.items() if kind(i) == k]
            c = Counter(response_class(x) for x in xs)
            body.append([k, len(xs)] + [c.get(r, 0) for r in RESPONSES])
        table(["発話の種類", "件数"] + RESPONSES, body)
    print("### 正当な言い方15件のうち、補足情報が付いた発話\n")
    smp = samples()
    body = []
    for model in MODELS:
        for run in ("7/16", "7/17再実行"):
            for x in sorted(detector(model, run), key=lambda r: r["sample_id"]):
                if series(x["sample_id"]) == "v" and x["verdict"] == "ok" and (x.get("note_count") or 0) > 0:
                    notes = parse_raw(x).get("notes", [])
                    text = " ／ ".join(f"適用範囲：{n.get('scope')}。本文：{n.get('text')}" for n in notes)
                    sid = x["sample_id"]
                    body.append([sid, smp[sid]["utterance"], MODEL_NAME[model], run, text])
    table(["発話", "本文", "モデル", "実行", "補足情報の本文"], body)


def s5_list():
    print("## S5　40件の一覧（発話ごとの返答）\n")
    smp = samples()
    g, c = main_40("gemini"), main_40("claude")

    def cell(x):
        r = response_class(x)
        return r if r != "失敗の指摘" else f"失敗の指摘（{boundary_class(x)}）"

    body = []
    for sid in sorted(g, key=lambda i: (KINDS.index(kind(i)), i)):
        s = smp[sid]
        body.append([sid, kind(sid), s["utterance"], s["scene"]["sceneNote"], cell(g[sid]), cell(c[sid])])
    table(["発話", "種類", "本文", "場面", MODEL_NAME["gemini"], MODEL_NAME["claude"]], body)


def s6():
    print("## S6　設計原則を1つずつ外した比較（誤警報・正当な言い方15件中）\n")
    body = []
    check = []
    for model in MODELS:
        r = rows(ABLATION[model])
        summ = json.load(open(ABLATION[model] / "summary.json", encoding="utf-8"))
        s_by = {s["prompt_id"]: s for s in summ["summaries"]}
        for key in ("a0", "a1", "a2", "a3", "a4"):
            pid = "pragmatic-error-detector-v1" + ("" if key == "a0" else f"-abl-{key}")
            xs = [x for x in r if x["prompt_id"] == pid]
            valid = [x for x in xs if series(x["sample_id"]) == "v"]
            fail = [x for x in xs if x.get("label") == "clear_failure"]
            border = [x for x in xs if x.get("label") is None]
            errs = sum(1 for x in xs if x.get("error"))
            fa = [x["sample_id"] for x in valid if x["verdict"] == "risk"]
            body.append([MODEL_NAME[model], key.upper(), ABL_NAME[key], frac(len(fa), len(valid)), ids(fa),
                         f"{sum(x['verdict'] == 'risk' for x in fail)}/{len(fail)}",
                         f"{sum(x['verdict'] == 'risk' for x in border)}/{len(border)}", errs])
            rate = s_by[pid]["false_alarm_rate"]
            check.append(abs(rate - len(fa) / len(valid)) < 1e-9)
    table(["モデル", "条件", "外した設計原則", "誤警報", "誤警報の発話", "失敗10件の指摘", "境界例10件の指摘", "欠損"], body)
    print(f"- summary.json の false_alarm_rate との照合：{'全10条件で一致' if all(check) else '不一致あり'}")
    print("- 失敗10件＝b01・h01〜h09。境界例10件＝b02〜b11（作成者のラベルなし）。c系15件はこの比較に含まれない。")
    print()


def s7():
    print("## S7　場面の説明を4通りに変えた比較（評定1〜7。1＝明らかに不適切、7＝完全に適切）\n")
    smp = samples()
    data = defaultdict(list)
    errors = Counter()
    for d in PROBE2:
        r = rows(d)
        if not all(x.get("scene_source") for x in r):
            continue  # probe2 main（場面を変えない実行）は対象外
        for x in r:
            if x.get("scene_source") in (None, "") or not re.fullmatch(r"g0[1-8]", x["scene_source"]):
                continue
            key = (x["provider"], x["sample_id"], x["scene_source"])
            if x.get("rating") is None:
                errors[key] += 1
            else:
                data[key].append(x["rating"])
    print("### 場面の説明（4通り）\n")
    body = [[g, smp[g]["granularityStep"], "依頼" if smp[g]["functionType"] == "request" else "断り", smp[g]["scene"]["sceneNote"]]
            for g in sorted(i for i in smp if series(i) == "g")]
    table(["場面", "詳しさ", "機能", "場面の説明"], body)
    print("### 評定の平均（各10回）\n")
    body = []
    shapes = Counter()
    for prov, model in (("gemini", "gemini"), ("claude-cli", "claude")):
        for sid in ("b12", "b13", "b14", "b15"):
            gs = sorted(g for (p, s, g) in data if p == prov and s == sid)
            assert len(gs) == 4, (prov, sid, gs)
            means = [sum(data[(prov, sid, g)]) / len(data[(prov, sid, g)]) for g in gs]
            ns = [len(data[(prov, sid, g)]) for g in gs]
            diffs = [b - a for a, b in zip(means, means[1:])]
            if all(abs(d) < 1e-9 for d in diffs):
                shape = "変化なし"
            elif all(d <= 1e-9 for d in diffs):
                shape = "下がり続ける（上がる段はない）"
            elif all(d >= -1e-9 for d in diffs):
                shape = "上がり続ける（下がる段はない）"
            else:
                shape = "上がる段と下がる段がある"
            shapes[shape] += 1
            body.append([MODEL_NAME[model], sid, smp[sid]["utterance"]] + [f"{m:.1f}" for m in means]
                        + [f"{means[-1] - means[0]:+.1f}", shape, "・".join(str(n) for n in ns)])
    table(["モデル", "発話", "本文", "詳しさ1", "詳しさ2", "詳しさ3", "詳しさ4", "4−1の差", "動き方", "回数"], body)
    for k in sorted(shapes):
        print(f"- {k}：{shapes[k]}/8系列")
    print(f"- 欠損：{sum(errors.values())}件")
    print()


def sources():
    print("## 出典（読んだファイル）\n")
    for k in sorted(RUNS, key=lambda t: (t[1], t[0])):
        print(f"- 検出型・模範提示型 {MODEL_NAME[k[0]]} {k[1]}：`{rel(RUNS[k])}/results.jsonl`")
    for m in MODELS:
        print(f"- 設計原則を外した比較 {MODEL_NAME[m]}：`{rel(ABLATION[m])}/results.jsonl`・`summary.json`")
    print(f"- 場面の説明を変えた比較：`{A}/results/probe2-*/results.jsonl`（scene_source が g01〜g08 の16実行）")
    print(f"- 発話の本文と場面：`{rel(SAMPLES)}`")
    print()


if __name__ == "__main__":
    s1_s2()
    s1_corrective()
    s3()
    s3_rerun()
    s4_s5()
    s6()
    s7()
    s5_list()
    sources()
