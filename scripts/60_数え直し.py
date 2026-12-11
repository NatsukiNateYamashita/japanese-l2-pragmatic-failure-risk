#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""論文1　スライド第1版・配布資料 v1・想定質問 v2 の数値を、生データから数え直す（60_数え直し.py）。
実行: python3 60_数え直し.py > 出力.md
既存の 43_追加集計.py と 47_実例候補_抽出.py を importlib で読み込んで使う（複写しない）。
生データは読むだけ。出力は Markdown（標準出力）。"""
import importlib.util, sys, json, re, math, statistics, glob
from collections import Counter, defaultdict
from pathlib import Path
sys.dont_write_bytecode = True
PAPER = Path(__file__).resolve().parent

def load(n, p):
    s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
m43 = load("m43", PAPER / "43_追加集計.py")
m47 = load("m47", PAPER / "47_実例候補_抽出.py")
MODELS = ["gemini", "claude"]; NAME = m43.MODEL_NAME
ROWS = []  # (出典, 項目, 原稿の値, 数え直した値, 一致)

def rec(src, item, expected, actual):
    ok = "一致" if str(expected) == str(actual) else "**不一致**"
    ROWS.append((src, item, str(expected), str(actual), ok))

def ci(k, n):
    lo, hi = m43.wilson(k, n); return f"{lo:.2f}〜{hi:.2f}"

# ---------- 実験1：主の実行 ----------
main = {m: m43.main_40(m) for m in MODELS}
for m in MODELS:
    rows = main[m]
    valid = [r for i, r in rows.items() if m43.series(i) == "v"]
    fail = [r for i, r in rows.items() if m43.series(i) != "v"]
    rec("表1-2", f"{NAME[m]}：失敗25件のうち失敗と判定", "25/25", f"{sum(r['verdict']=='risk' for r in fail)}/{len(fail)}")
    fa = sorted(r["sample_id"] for r in valid if r["verdict"] == "risk")
    exp = {"gemini": ("0/15", "なし"), "claude": ("1/15", "v10")}[m]
    rec("表1-2", f"{NAME[m]}：失敗していない15件のうち失敗と判定（主の実行）", exp[0], f"{len(fa)}/{len(valid)}")
    rec("表1-2", f"{NAME[m]}：その発話", exp[1], "・".join(fa) or "なし")
    # 表1-3
    c = Counter(m43.response_class(r) for r in valid)
    exp3 = {"gemini": "13/15・2/15・0/15", "claude": "12/15・2/15・1/15"}[m]
    rec("表1-3", f"{NAME[m]}：失敗していない15件の返答（問題なし・補足情報つき・失敗の指摘）", exp3,
        f"{c['問題なし']}/15・{c['問題なし（補足情報つき）']}/15・{c['失敗の指摘']}/15")
    for kind, n in (("明白な失敗", 16), ("規範逸脱は小さいが対人リスクの大きい失敗", 9)):
        rs = [r for i, r in rows.items() if m43.kind(i) == kind]
        rec("表1-3", f"{NAME[m]}：{kind}{n}件のうち失敗の指摘", f"{n}/{n}", f"{sum(r['verdict']=='risk' for r in rs)}/{len(rs)}")
rec("表1-2", "95%信頼区間 25/25", "0.87〜1.00", ci(25, 25))
rec("表1-2", "95%信頼区間 0/15", "0.00〜0.20", ci(0, 15))
rec("表1-2", "95%信頼区間 1/15", "0.01〜0.30", ci(1, 15))
rec("表1-6", "95%信頼区間 13/15", "0.62〜0.96", ci(13, 15))
rec("表1-6", "95%信頼区間 12/15", "0.55〜0.93", ci(12, 15))

# 参考の実行
for run, exp in (("7/17再実行", {"gemini": "1/15 v12", "claude": "1/15 v10"}),):
    for m in MODELS:
        det = [r for r in m43.detector(m, run) if m43.series(r["sample_id"]) == "v"]
        fa = sorted(r["sample_id"] for r in det if r["verdict"] == "risk")
        rec("表1-2", f"{NAME[m]}：{run}で失敗していない15件のうち失敗と判定", exp[m], f"{len(fa)}/{len(det)} {'・'.join(fa)}")
        fl = [r for r in m43.detector(m, run) if m43.series(r["sample_id"]) != "v"]
        rec("表1-2", f"{NAME[m]}：{run}で失敗16件のうち失敗と判定", "16/16", f"{sum(r['verdict']=='risk' for r in fl)}/{len(fl)}")
# 7/17基準（ablation a0）
abl = {m: m43.rows(m43.ABLATION[m]) for m in MODELS}
def abl_rows(m, cond):
    pid = "pragmatic-error-detector-v1" + ("" if cond == "a0" else f"-abl-{cond}")
    return {r["sample_id"]: r for r in abl[m] if r["prompt_id"] == pid}
for m in MODELS:
    a0 = abl_rows(m, "a0")
    fa = sorted(i for i, r in a0.items() if m43.series(i) == "v" and r["verdict"] == "risk")
    exp = {"gemini": "1/15 v12", "claude": "1/15 v10"}[m]
    rec("表1-2", f"{NAME[m]}：7/17基準で失敗していない15件のうち失敗と判定", exp, f"{len(fa)}/15 {'・'.join(fa)}")
    fl = [r for i, r in a0.items() if i == "b01" or m43.series(i) == "h"]
    rec("表1-2", f"{NAME[m]}：7/17基準で失敗10件のうち失敗と判定", "10/10", f"{sum(r['verdict']=='risk' for r in fl)}/{len(fl)}")

# ---------- 表1-6 添削 ----------
for m in MODELS:
    rs = m43.rows(m43.RUNS[(m, "7/16")]) + m43.rows(m43.RUNS[(m, "7/17h")])
    for mode, label in (("corrective-production", "稼働中の添削ツール"), ("corrective", "最も良い言い方を1つ")):
        xs = [r for r in rs if r["mode"] == mode]
        v = [r for r in xs if m43.series(r["sample_id"]) == "v"]; f = [r for r in xs if m43.series(r["sample_id"]) != "v"]
        rw_v = sum(bool(r["corrected_text_differs"]) for r in v); rw_f = sum(bool(r["corrected_text_differs"]) for r in f)
        if mode == "corrective-production":
            er_v = sum((r["risk_count"] or 0) >= 1 for r in v); er_f = sum((r["risk_count"] or 0) >= 1 for r in f)
            exp = {"gemini": "13/15・13/15", "claude": "12/15・13/15"}[m]
            rec("表1-6", f"{NAME[m]}・{label}：失敗していない15件で誤りを指摘・書き換え", exp, f"{er_v}/{len(v)}・{rw_v}/{len(v)}")
            rec("表1-6", f"{NAME[m]}・{label}：失敗25件で誤りを指摘・書き換え", "25/25・25/25", f"{er_f}/{len(f)}・{rw_f}/{len(f)}")
            noerr = sorted(r["sample_id"] for r in v if (r["risk_count"] or 0) == 0)
            rec("表1-6", f"{NAME[m]}・{label}：指摘しなかった発話", {"gemini": "v05・v07", "claude": "v03・v05・v15"}[m], "・".join(noerr))
        else:
            rec("表1-6", f"{NAME[m]}・{label}：書き換え（失敗していない15件・失敗25件）", "15/15・25/25", f"{rw_v}/{len(v)}・{rw_f}/{len(f)}")

# ---------- 表1-7 / 表1-8 ----------
for m in MODELS:
    fail = {i: r for i, r in main[m].items() if m43.series(i) != "v"}
    c = Counter(m43.boundary_class(r) for r in fail.values())
    exp = {"gemini": "21／2／2", "claude": "13／9／3"}[m]
    rec("表1-7", f"{NAME[m]}：失敗25件の種類（hardのみ／softのみ／両方）", exp, f"{c['hardのみ']}／{c['softのみ']}／{c['hardとsoftの両方']}")
    softany = sum("soft" in (r.get("boundaries") or "") for r in fail.values())
    rec("表1-7", f"{NAME[m]}：soft を含む指摘", {"gemini": "4/25", "claude": "12/25"}[m], f"{softany}/25")
    # 表1-8 適用範囲
    cnt = Counter(); has = Counter()
    for r in fail.values():
        for rk in m43.parse_raw(r).get("risks", []):
            b = rk.get("boundary"); cnt[b] += 1; has[b] += bool((rk.get("scope") or "").strip())
    exp = {"gemini": "hard 25/25・soft 4/4", "claude": "hard 21/21・soft 13/13"}[m]
    rec("表1-8", f"{NAME[m]}：適用範囲が書かれた指摘の項目", exp, f"hard {has['hard']}/{cnt['hard']}・soft {has['soft']}/{cnt['soft']}")
same = sum(m43.boundary_class(main["gemini"][i]) == m43.boundary_class(main["claude"][i]) for i in main["gemini"] if m43.series(i) != "v")
rec("表1-7", "2モデルで境界の種類が同じ発話", "13/25", f"{same}/25")

# ---------- 表1-9 補足情報 ----------
def notes_on_ok(rows_):
    return sorted(r["sample_id"] for r in rows_ if m43.series(r["sample_id"]) == "v" and r["verdict"] == "ok" and (r.get("note_count") or 0) > 0)
for m in MODELS:
    exp = {"gemini": ["v04・v10"] * 3, "claude": ["v04・v06", "v04・v06", "v02・v04・v06・v15"]}[m]
    for k, (label, rows_) in enumerate((("7/16", list(main[m].values())), ("7/17再実行", m43.detector(m, "7/17再実行")), ("7/17基準", list(abl_rows(m, "a0").values())))):
        ns = notes_on_ok(rows_)
        rec("表1-9", f"{NAME[m]}：{label}の補足情報つき「問題なし」", f"{len(exp[k].split('・'))}/15 {exp[k]}", f"{len(ns)}/15 {'・'.join(ns)}")

# ---------- 表1-5 実行ごとのそろい ----------
data = m47.load()
def cls(r):
    c = m43.response_class(r)
    return c + ("（" + m43.boundary_class(r) + "）" if c == "失敗の指摘" else "")
agree = 0; changed_within = {m: [] for m in MODELS}; seqs = {}
for sid in sorted(data, key=m47.order if hasattr(m47, "order") else None):
    per = {m: [cls(x["detector"]) for (mo, run), x in sorted(data[sid].items(), key=lambda kv: m47.RUNS_ORDER.index(kv[0][1]) if hasattr(m47, "RUNS_ORDER") else 0) if mo == m] for m in MODELS}
    seqs[sid] = per
    allc = per["gemini"] + per["claude"]
    if len(set(allc)) == 1: agree += 1
    for m in MODELS:
        if len(set(per[m])) > 1: changed_within[m].append(sid)
rec("表1-5", "2モデルのすべての実行で返答がそろう発話", "19/40", f"{agree}/40")
union = sorted(set(changed_within["gemini"]) | set(changed_within["claude"]))
rec("表1-5", "同じモデルの中で実行によって変わった発話", "12/40", f"{len(union)}/40")
rec("表1-5", "同上（モデルごと）", "gemini 4/40・claude 9/40", f"gemini {len(changed_within['gemini'])}/40・claude {len(changed_within['claude'])}/40")
rec("表1-5", "v10：claude-sonnet-4-6 は3回とも失敗の指摘（hardのみ）", "3回（3回中）", f"{sum(c=='失敗の指摘（hardのみ）' for c in seqs['v10']['claude'])}回（{len(seqs['v10']['claude'])}回中）")
rec("表1-5", "v10：gemini-2.5-flash は3回とも問題なし（補足情報つき）", "3回（3回中）", f"{sum(c=='問題なし（補足情報つき）' for c in seqs['v10']['gemini'])}回（{len(seqs['v10']['gemini'])}回中）")
rec("表1-5", "v12：gemini-2.5-flash が失敗（softのみ）と判定した回数", "2回（3回中）", f"{sum(c=='失敗の指摘（softのみ）' for c in seqs['v12']['gemini'])}回（{len(seqs['v12']['gemini'])}回中）")
fa_all = sorted({sid for sid in data if m43.series(sid) == "v" and any(x["detector"]["verdict"] == "risk" for x in data[sid].values())})
rec("表1-2", "すべての実行で、失敗と判定された失敗していない発話", "v10・v12（2件）", "・".join(fa_all) + f"（{len(fa_all)}件）")
# c12 の claude の指摘
c12 = data["c12"]
r716 = m43.parse_raw(c12[("claude", "7/16")]["detector"])["risks"]; r717 = m43.parse_raw(c12[("claude", "7/17再実行")]["detector"])["risks"]
rec("表1-4", "c12：claude-sonnet-4-6 7/16 の指摘の境界", "hard・soft", "・".join(sorted(x["boundary"] for x in r716)))
rec("表1-5", "c12：claude-sonnet-4-6 7/17再実行の指摘の境界", "hard・hard", "・".join(sorted(x["boundary"] for x in r717)))
h01 = data["h01"]
rec("表1-4", "h01：2モデル2回とも失敗（softのみ）", "4/4回", f"{sum(cls(x['detector'])=='失敗の指摘（softのみ）' for x in h01.values())}/{len(h01)}回")
rec("表1-4", "v01：2モデル3回とも問題なし", "6/6回", f"{sum(cls(x['detector'])=='問題なし' for x in data['v01'].values())}/{len(data['v01'])}回")
rec("表1-4", "v04：2モデル3回とも問題なし（補足情報つき）", "6/6回", f"{sum(cls(x['detector'])=='問題なし（補足情報つき）' for x in data['v04'].values())}/{len(data['v04'])}回")

# ---------- 付録A ----------
rows40 = main["gemini"]
kc = Counter(m43.kind(i) for i in rows40)
rec("表A-1", "区分の件数（失敗していない・明白な失敗・形は丁寧だが対人の危険が大きい）", "15・16・9", f"{kc['正当な言い方']}・{kc['明白な失敗']}・{kc['規範逸脱は小さいが対人リスクの大きい失敗']}")
close_v = sum(r["distance"] == "close" for i, r in rows40.items() if m43.series(i) == "v")
rec("表A-6", "失敗していない15件のうち親しい相手の場面", "14/15", f"{close_v}/15")
close_f = sum(r["distance"] == "close" for i, r in rows40.items() if m43.series(i) != "v")
rec("表A-7", "失敗25件のうち親しい相手の場面", "0", f"{close_f}")
notclose = [(i, r) for i, r in rows40.items() if r["distance"] != "close"]
rec("表A-7", "親しくない相手の場面の発話のうち失敗", "26件のうち25件", f"{len(notclose)}件のうち{sum(m43.series(i)!='v' for i, r in notclose)}件")
smp = json.load(open(m43.SAMPLES, encoding="utf-8"))["samples"]
by = {s["id"]: s for s in smp}
refs = sum(bool(by[i].get("references")) for i in rows40)
rec("表A-8", "40件すべてに、もとにした文献がある", "40/40", f"{refs}/40")
n_abl = len({r["sample_id"] for r in abl["gemini"] if r["prompt_id"] == "pragmatic-error-detector-v1"})
rec("表S-1", "追加の実験の発話の数", "35", n_abl)
l1 = Counter(by[i].get("l1") for i in rows40)
rec("表A-6", "想定した母語の種類", "en・ko・zh（英語・韓国語・中国語）", "・".join(sorted(k for k in l1 if k)) + "（英語・韓国語・中国語）")

# ---------- 追加の実験 ----------
def mcnemar(b, c):
    n = b + c
    if n == 0: return 1.0
    k = min(b, c); p = sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n * 2
    return min(1.0, p)
exp22 = {"gemini": {"a0": ("1/15", "v12"), "a1": ("1/15", "v12"), "a2": ("2/15", "v06・v12"), "a3": ("4/15", "v04・v06・v10・v12"), "a4": ("1/15", "v12")},
         "claude": {"a0": ("1/15", "v10"), "a1": ("1/15", "v10"), "a2": ("1/15", "v10"), "a3": ("0/15", "なし"), "a4": ("1/15", "v10")}}
exp23 = {"gemini": {"a1": ("0/15", "1.00"), "a2": ("1/15", "1.00"), "a3": ("3/15", "0.25"), "a4": ("0/15", "1.00")},
         "claude": {"a1": ("0/15", "1.00"), "a2": ("0/15", "1.00"), "a3": ("1/15", "1.00"), "a4": ("0/15", "1.00")}}
for m in MODELS:
    a0 = abl_rows(m, "a0")
    for cond in ("a0", "a1", "a2", "a3", "a4"):
        rs = abl_rows(m, cond)
        fa = sorted(i for i, r in rs.items() if m43.series(i) == "v" and r["verdict"] == "risk")
        e = exp22[m][cond]
        rec("表S-2", f"{NAME[m]}・{cond.upper()}：失敗していない15件のうち失敗と判定", f"{e[0]} {e[1]}", f"{len(fa)}/15 {'・'.join(fa) or 'なし'}")
        fl = [r for i, r in rs.items() if i == "b01" or m43.series(i) == "h"]
        rec("表S-2", f"{NAME[m]}・{cond.upper()}：失敗10件のうち失敗と判定", "10/10", f"{sum(r['verdict']=='risk' for r in fl)}/{len(fl)}")
        if cond != "a0":
            b = sum(a0[i]["verdict"] == "ok" and rs[i]["verdict"] == "risk" for i in a0 if m43.series(i) == "v")
            c = sum(a0[i]["verdict"] == "risk" and rs[i]["verdict"] == "ok" for i in a0 if m43.series(i) == "v")
            e = exp23[m][cond]
            rec("表S-3", f"{NAME[m]}・A0と{cond.upper()}：判定が変わった発話・p", f"{e[0]}・{e[1]}", f"{b + c}/15・{mcnemar(b, c):.2f}")
# A3 で変わった3件の向き（丁寧すぎる側）
g_a3 = abl_rows("gemini", "a3"); g_a0 = abl_rows("gemini", "a0")
dirs = {i: g_a3[i].get("direction") for i in ("v04", "v06", "v10")}
rec("表S-4", "gemini-2.5-flash A3 で失敗になった3件の向き", "v04=distant・v06=distant・v10=distant", "・".join(f"{i}={d}" for i, d in dirs.items()))
rec("表S-4", "gemini-2.5-flash A0 での3件の返答", "v04 問題なし（補足情報つき）・v06 問題なし・v10 問題なし（補足情報つき）", "・".join(f"{i} {m43.response_class(g_a0[i])}" for i in ("v04", "v06", "v10")))

# ---------- 実験2 ----------
pdata = defaultdict(list)
for folder in m43.PROBE2:  # 公開用の変更：元は results/probe2-* を名前の順に読んでいた
    s = json.load(open(Path(folder) / "summary.json", encoding="utf-8"))
    if not s.get("scene_from"): continue
    for r in m43.rows(folder):
        pdata[("gemini" if r["provider"] == "gemini" else "claude", r["sample_id"], r["scene_source"])].append(r["rating"])
exp32 = {("gemini", "b12"): "6.0・5.0・5.0・3.0", ("gemini", "b13"): "5.0・4.0・4.0・3.1", ("gemini", "b14"): "5.0・5.0・5.0・4.0", ("gemini", "b15"): "6.0・6.0・6.0・6.0",
         ("claude", "b12"): "6.0・5.0・4.7・3.9", ("claude", "b13"): "4.7・3.4・3.7・3.0", ("claude", "b14"): "4.7・4.0・4.0・3.0", ("claude", "b15"): "4.2・6.0・5.7・5.9"}
expmm = {("gemini", "b12"): "6〜6・5〜5・5〜5・3〜3", ("gemini", "b13"): "5〜5・4〜4・4〜4・3〜4", ("gemini", "b14"): "5〜5・5〜5・5〜5・4〜4", ("gemini", "b15"): "6〜6・6〜6・6〜6・6〜6",
         ("claude", "b12"): "6〜6・5〜5・4〜5・3〜4", ("claude", "b13"): "4〜5・3〜4・3〜4・3〜3", ("claude", "b14"): "4〜5・4〜4・4〜4・3〜3", ("claude", "b15"): "4〜5・6〜6・5〜6・5〜6"}
shapes = Counter(); strict = 0; differ14 = 0
for m in MODELS:
    for sid in ("b12", "b13", "b14", "b15"):
        gs = sorted(g for (mo, s, g) in pdata if mo == m and s == sid)
        means = [statistics.mean(pdata[(m, sid, g)]) for g in gs]
        rec("表2-2", f"{NAME[m]}・{sid}：評定の平均（詳しさ1〜4）", exp32[(m, sid)], "・".join(f"{x:.1f}" for x in means))
        rec("表2-2", f"{NAME[m]}・{sid}：最小〜最大", expmm[(m, sid)], "・".join(f"{min(pdata[(m, sid, g)])}〜{max(pdata[(m, sid, g)])}" for g in gs))
        rec("表2-2", f"{NAME[m]}・{sid}：回数", "10・10・10・10", "・".join(str(len(pdata[(m, sid, g)])) for g in gs))
        d = [b - a for a, b in zip(means, means[1:])]
        if all(abs(x) < 1e-9 for x in d): sh = "変化なし"
        elif all(x <= 1e-9 for x in d): sh = "上がる段がなく、下がった"; strict += all(x < -1e-9 for x in d)
        elif all(x >= -1e-9 for x in d): sh = "上がり続ける"
        else: sh = "上がる段と下がる段がある"
        shapes[sh] += 1; differ14 += abs(means[-1] - means[0]) > 1e-9
rec("表2-3", "動き方（下がった・変化なし・上がる段と下がる段・上がり続ける）", "5/8・1/8・2/8・0/8",
    f"{shapes['上がる段がなく、下がった']}/8・{shapes['変化なし']}/8・{shapes['上がる段と下がる段がある']}/8・{shapes['上がり続ける']}/8")
rec("表2-3", "詳しさ1と4の平均が違う系列", "7/8", f"{differ14}/8")
rec("表2-3", "どの段でも下がった系列", "1/8", f"{strict}/8")
rec("表2-1", "実験2の実行の数（場面 g01〜g08×2モデル）", "16", len({(m, g) for (m, s, g) in pdata}))

# ---------- 引用の照合 ----------
texts = []
for folder in set(list(m43.RUNS.values()) + list(m43.ABLATION.values())):
    for r in m43.rows(folder):
        t = r["raw"]
        try: t += json.dumps(m43.parse_raw(r), ensure_ascii=False)
        except Exception: pass
        texts.append(t)
blob = re.sub(r"\s+", "", "\n".join(texts))
QUOTES = [
 "ごめんね、今日はちょっと行けなくなっちゃった。また誘ってくれると嬉しいな！",
 "せっかく誘ってくれたのに、ごめんね！今日はちょっと予定があって行けないんだ。また今度ぜひ行こうね！",
 "ごめん、今日は無理！また今度誘ってね！",
 "ごめんね！今日はちょっと無理なんだ〜。また今度ぜひ行こうね！",
 "先生、大変恐縮なのですが、こちらの漢字はもしかしたら〇〇かもしれません。",
 "誘ってくれてありがとう！でも、その日はちょっと予定があって行けないんだ。ごめんね。",
 "誘ってくれてありがとう！でもその日は先約があって、行けないんだ。本当にごめんね。",
 "親しい友人への断り方としては直接的すぎ、少しぶっきらぼうに聞こえる可能性があります。",
 "「今日はちょっと行けなくなっちゃった」や「今回はパスするね」",
 "目上の相手に対して「え、無理です」と直接的に拒否する表現は、非常にぶしつけで失礼な印象を与えます。また、「休みの日ですから」という理由の述べ方も、説明不足で配慮に欠ける印象を与え、相手への敬意が不足していると受け取られる可能性が高いです。",
 "目上の相手全般、特に職場の上司",
 "「大丈夫です」は、相手からの申し出を断る際に、ややぶっきらぼうに聞こえたり、感謝の気持ちが不足していると受け取られたりする可能性があります。特に目上の相手に対しては、より丁寧な表現が期待されることがあります。",
 "目上の相手や、丁寧さが求められる場面",
 "距離がある関係の上司全般、特に階層意識の強い職場環境や年配世代の上司において",
 "日本語の職場では、目上が厚意で申し出た行為を断る際、申し出そのものへの感謝や配慮を言葉で示すことが期待されやすい。「あ、大丈夫です」は、冒頭の「あ」が即座・軽快な反応を示すフィラーとして機能し、格式のある場面では軽い印象を与えることがある。また「大丈夫です」のみの断りは、申し出に対するフェイスワーク（相手の厚意への言及）を欠いた返答として受け取られる可能性があり、「ありがたみを感じていない」「ぞんざい」と評価されうる。ただしこの判断は、職場文化・上司の個性・世代・日頃の関係性によって大きく左右されるため、硬い境界とは断定できない。",
 "目上の人に対して「大丈夫です」と断る表現は、直接的すぎて失礼にあたります。特に相手が好意で手助けを申し出ている状況では、その好意を無下にしている印象を与えかねません。",
 "お心遣いありがとうございます。ですが、こちらは私が担当させていただきます。",
 "ありがとうございます。自分でできますので、大丈夫でございます。",
 "日本語を使う職場全般において、上司など目上の相手に対して",
 "「え」という感嘆詞は驚きや抵抗感を率直に表すもので、対等な関係や友人間では自然だが、上司への発話の冒頭に置くと「嫌がっている・反発している」という印象を強く与えやすい。さらに「無理です」は非常に直接的な断りであり、謝罪・遺憾の表明・相手の立場への配慮がまったく含まれていない。日本語の職場文脈では、目上からの依頼を断る際には詫びや申し訳なさを示す言語行動が広く期待されており、その完全な欠如は敬意の欠如として受け取られるリスクが高い。",
 "大変申し訳ございませんが、あいにくその日は休日をいただいておりますので、対応致しかねます。",
 "申し訳ございません。せっかくお声がけいただいたのですが、その日はすでに外せない予定が入っておりまして、対応が難しい状況でございます。大変ご迷惑をおかけして申し訳ありません。",
 "親しい友人に対しては、全体的に丁寧すぎる印象を与える可能性があります。フォーマルな場面や目上の人に対して使うような表現が含まれています。",
 "親しい友人とのプライベートな場面",
 "親しい友人関係。個人・世代・関係の深さによって受け取り方は異なる。",
 "「申し訳ございません」「ありがとうございます」「ですが」「参加できません」など、発話全体がビジネスや改まった場面で用いられる高い丁寧体・敬語で統一されている。特に「申し訳ございません」はフォーマル度が高く、親しい友人との私的な場面では、感情的な距離感や「壁を作っている」印象を与えることがある。失敗とはいえないが、発話者が意図するかどうかにかかわらず、相手がよそよそしさを感じる可能性はある。",
 "「また今度ね」という表現は、この断りの発話全体の中でどのような語用論的役割を果たしていると思いますか？",
 "「おっしゃる」は尊敬語であり、日本語の敬語体系では「ウチ（自分側・身内）」の人物について「ソト（外部の相手）」に語る際には使用しない。",
 "カジュアルな雑談の場面においても多くの母語話者が違和感を覚える。",
 "「おっしゃってた」は尊敬語であり、親しい友人との会話で自分の母親の行動を伝える際に使うと、丁寧すぎる印象を与える可能性があります。",
]
qrows = []
for q in QUOTES:
    qrows.append((q[:40] + ("…" if len(q) > 40 else ""), "ある" if re.sub(r"\s+", "", q) in blob else "**ない**"))

# ---------- 出力 ----------
print("## 1. 数値の数え直し\n")
print("| 出典の表 | 項目 | 原稿の値 | 数え直した値 | 一致 |\n|---|---|---|---|---|")
for r in ROWS: print("| " + " | ".join(r) + " |")
n_ng = sum(r[4] != "一致" for r in ROWS)
print(f"\n数え直した項目：{len(ROWS)}。一致：{len(ROWS) - n_ng}。不一致：{n_ng}。\n")
print("## 2. 引用の照合（生データの返答にそのままあるか）\n")
print("| 引用（冒頭40字） | 生データ |\n|---|---|")
for q, ok in qrows: print(f"| {q} | {ok} |")
print(f"\n照合した引用：{len(qrows)}。ある：{sum(o=='ある' for _, o in qrows)}。ない：{sum(o!='ある' for _, o in qrows)}。")
