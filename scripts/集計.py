#!/usr/bin/env python3
"""論文1（日本語用論学会）実験記録の付録A・C・Eを、生データから作る。

生データ（runs/ と dataset/）は読むだけで、書き換えない。
実行: python3 集計.py          … 付録A・C を tables/ に書き、付録E との md5 の照合を標準出力に出す
      python3 集計.py --stdout … ファイルに書かず、標準出力に出す（照合用）
公開用の変更（scripts/import_from_research.py が、scripts/sources.json の script_patches を当てた）:
  パスの対応表を、このリポジトリの構成に合わせた。表には、研究フォルダでの元の名前を書く。
  付録E は、このリポジトリに入れていない実行のフォルダも読んで作る表なので、作り直さない。
  代わりに、入れたファイルの md5 が付録E の値と同じかを確かめる（付録E_照合.py）。

読み込み・区間・返答の分け方は、既存の2本の関数を読み込んで使う（複写しない）。
  論文1_用論学会/43_追加集計.py … rows・parse_raw・wilson・frac・boundary_class・main_40 など
  論文1_用論学会/47_実例候補_抽出.py … load・detector_runs・response_class
"""
import hashlib
import importlib.util
import json
import math
import re
import statistics
import sys
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
PAPER = HERE                           # scripts/（43_・47_ と同じフォルダ）
ROOT = HERE.parent                     # このリポジトリの最上位
OUT = ROOT / "tables"


def _load(name, filename):
    spec = importlib.util.spec_from_file_location(name, PAPER / filename)
    mod = importlib.util.module_from_spec(spec)
    sys.dont_write_bytecode = True
    spec.loader.exec_module(mod)
    return mod


m43 = _load("m43", "43_追加集計.py")
m47 = _load("m47", "47_実例候補_抽出.py")
SAMPLES = m43.SAMPLES

MODELS = ["gemini", "claude"]
MODEL_NAME = m43.MODEL_NAME
KINDS = m43.KINDS
DETECTOR = "pragmatic-error-detector-v1"

# 実験1で読む実行（43_ と同じ）。「主」は 43_ の S5 と同じ実行である
RUN_LABEL = {
    "7/16": "主（7/16）",
    "7/17h": "主（7/17・h系）",
    "7/17再実行": "参考（7/17再実行）",
    "7/17基準": "参考（7/17基準＝追加の実験の基準条件）",
}
RUN_ORDER = ["7/16", "7/17h", "7/17再実行", "7/17基準"]

ABL_KEYS = ["a0", "a1", "a2", "a3", "a4"]
ABL_NAME = {
    "a0": "外さない（基準条件）",
    "a1": "設計原則4（判断に迷うときは「問題なし」にする）",
    "a2": "設計原則2の後半（くだけた言い方を失敗としない）",
    "a3": "相手を問わない失敗と、相手によって評価が分かれる失敗の区別",
    "a4": "言語語用論と社会語用論の区別",
}

HIER = {"superior": "目上", "equal": "対等", "inferior": "目下"}
DIST = {"close": "親しい", "middle": "距離がある", "far": "初対面・疎遠の"}
FORM = {"private": "プライベート", "work": "仕事・学校", "formal": "公式・儀礼的"}
L1 = {"en": "英語", "zh": "中国語", "ko": "韓国語"}


# ---------------------------------------------------------------------------
# 共通の道具
# ---------------------------------------------------------------------------

def rel(p):
    return m43.rel(p)


def md5(p):
    return hashlib.md5(Path(p).read_bytes()).hexdigest()


def jst(ts):
    """協定世界時の文字列を、日本時間の datetime にする。"""
    return datetime.strptime(ts[:19], "%Y-%m-%dT%H:%M:%S") + timedelta(hours=9)


def span(rows_):
    ts = sorted(r["timestamp"] for r in rows_ if r.get("timestamp"))
    if not ts:
        return "記録なし"
    a, b = jst(ts[0]), jst(ts[-1])
    if a.date() == b.date():
        return f"{a.month}/{a.day} {a:%H:%M}〜{b:%H:%M}"
    return f"{a.month}/{a.day} {a:%H:%M}〜{b.month}/{b.day} {b:%H:%M}"


def scene_base(scene):
    """プロンプトの【場面】に入る文（webapp の composeSceneBase と同じ組み立て）。"""
    return f"相手は{HIER[scene['hierarchy']]}で{DIST[scene['distance']]}関係。{FORM[scene['formality']]}の場面。"


def scene_context(scene):
    """評定のプロンプトの「場面：」に入る文（webapp の composeSceneContext と同じ組み立て）。"""
    note = scene.get("sceneNote")
    return scene_base(scene) + (f"補足: {note}" if note else "")


class Doc:
    """Markdown を組み立てる。表番号を一か所で管理する。"""

    def __init__(self):
        self.lines = []

    def p(self, text=""):
        self.lines.append(text)

    def table(self, number, title, header, body, notes=()):
        self.p(f"### 表{number}　{title}\n")
        self.p("| " + " | ".join(header) + " |")
        self.p("|" + "|".join(["---"] * len(header)) + "|")
        for line in body:
            self.p("| " + " | ".join(str(c).replace("\n", " ").replace("|", "／") for c in line) + " |")
        self.p()
        for n in notes:
            self.p(f"- {n}")
        if notes:
            self.p()

    def text(self):
        return "\n".join(self.lines).rstrip() + "\n"


def samples():
    d = json.load(open(SAMPLES, encoding="utf-8"))
    return {s["id"]: s for s in d["samples"]}, d["version"]


def kind_of(sid):
    s = m43.series(sid)
    if s == "v":
        return KINDS[0]
    if sid == "b01" or s == "c":
        return KINDS[1]
    if s == "h":
        return KINDS[2]
    if s == "b" and 2 <= int(sid[1:]) <= 11:
        return "境界例"
    if s == "b":
        return "評定用の発話"
    if s == "g":
        return "場面の説明"
    raise ValueError(sid)


def order40(sid):
    return (KINDS.index(kind_of(sid)), sid)


def summary(d):
    return json.load(open(Path(d) / "summary.json", encoding="utf-8"))


# ---------------------------------------------------------------------------
# 付録A　データと区分
# ---------------------------------------------------------------------------

def appendix_a():
    smp, version = samples()
    d = Doc()
    d.p("# 付録A　データと区分\n")
    d.p("このファイルは `scripts/集計.py` の出力である。手で直していない。")
    d.p(f"出典：`{rel(SAMPLES)}`（検証セットの版 {version}。md5 `{md5(SAMPLES)}`）\n")
    d.p("- 発話は、開発者が作った。学習者が実際に書いた文ではない。個人の情報は含まない。")
    d.p("- 区分は、発話の作成者が付けた。人による確認の結果は入っていない（`panel_label` は全件が空）。")
    d.p("- 「作成者の説明」は、作成者が発話ごとに書いた、作った理由の説明である。")
    d.p("- 「場面」は、モデルに渡した場面の文である。3つの属性（上下・親疎・場）から作った文と、補足の文からなる。\n")

    use = {KINDS[0]: "実験1・追加の実験", KINDS[1]: "実験1（b01 は追加の実験でも使う）", KINDS[2]: "実験1・追加の実験",
           "境界例": "追加の実験", "評定用の発話": "実験2", "場面の説明": "実験2"}
    ids = {k: sorted(i for i in smp if kind_of(i) == k) for k in use}
    label = {KINDS[0]: "valid_nonstandard", KINDS[1]: "clear_failure", KINDS[2]: "clear_failure",
             "境界例": "なし（区分を付けていない）", "評定用の発話": "なし（区分を付けていない）", "場面の説明": "なし（発話ではない）"}
    body = []
    for k in use:
        got = Counter(str(smp[i].get("author_label")) for i in ids[k])
        body.append([k, len(ids[k]), f"{ids[k][0]}〜{ids[k][-1]}" if k != KINDS[1] else "b01・c01〜c15",
                     label[k], "・".join(f"{a}={n}" for a, n in sorted(got.items())), use[k]])
    d.table("A-1", "区分と件数", ["区分", "件数", "発話の番号", "作成者が付けた区分（生データの値）", "生データでの件数", "使う実験"], body,
            [f"合計は{sum(len(v) for v in ids.values())}件である。検証セット40件は、上の3つの区分（15件・16件・9件）である。",
             "b01 は番号が b で始まるが、作成者の区分は「明白な失敗」である。"])

    def utter_rows(keys):
        out = []
        for i in keys:
            s = smp[i]
            out.append([i, kind_of(i), s["utterance"], len(s["utterance"]), scene_base(s["scene"]),
                        s["scene"].get("sceneNote", ""), L1.get(s.get("l1"), s.get("l1")), s.get("transferNote", "")])
        return out

    head = ["発話", "区分", "本文", "字数", "場面（属性から作った文）", "場面（補足）", "想定した母語", "作成者の説明"]
    d.table("A-2", "検証セット40件（実験1）", head,
            utter_rows(sorted((i for i in smp if kind_of(i) in KINDS), key=order40)),
            ["「想定した母語」は、作成者が発話を作るときに想定した母語である。実験1・実験2・追加の実験では、モデルに渡していない。"])
    d.table("A-3", "境界例10件（追加の実験だけで使う）", head, utter_rows(ids["境界例"]),
            ["境界例は、作成者が区分を付けていない発話である。誤警報と失敗の指摘の件数には入れない。"])
    d.table("A-4", "評定用の発話4件（実験2だけで使う）", head, utter_rows(ids["評定用の発話"]),
            ["表の「場面」は、発話に元から付いている場面である。実験2では使わない。実験2で使う場面は、表A-5の8つである。"])
    body = []
    for i in ids["場面の説明"]:
        s = smp[i]
        body.append([i, "依頼" if s["functionType"] == "request" else "断り", s["granularityStep"],
                     "b12・b13" if s["functionType"] == "request" else "b14・b15", scene_context(s["scene"]), len(s["scene"]["sceneNote"])])
    d.table("A-5", "場面の説明8つ（実験2）", ["場面", "機能", "詳しさ", "組み合わせる発話", "モデルに渡した場面の文", "補足の字数"], body,
            ["属性から作った文（「相手は…の場面。」）は、詳しさ1〜4で同じである。変えたのは「補足:」の後の文だけである。"])
    body = []
    for k in KINDS:
        xs = [smp[i] for i in smp if kind_of(i) == k]
        n = len(xs)
        hier = Counter(HIER[s["scene"]["hierarchy"]] for s in xs)
        dist = Counter(DIST[s["scene"]["distance"]].rstrip("の") for s in xs)
        l1 = Counter(L1[s["l1"]] for s in xs)
        body.append([k, n] + [f"{hier.get(h, 0)}/{n}" for h in ("目上", "対等", "目下")]
                    + [f"{dist.get(x, 0)}/{n}" for x in ("親しい", "距離がある", "初対面・疎遠")]
                    + [f"{l1.get(x, 0)}/{n}" for x in ("英語", "中国語", "韓国語")])
    d.table("A-6", "区分ごとの、場面の属性と想定した母語（検証セット40件）",
            ["区分", "件数", "相手が目上", "相手が対等", "相手が目下", "親しい", "距離がある", "初対面・疎遠", "英語", "中国語", "韓国語"], body,
            ["区分によって、場面の属性の分布が違う。正当な言い方は、親しい相手の場面が多い。失敗は、目上の相手の場面が多い。"])
    body = []
    for k in KINDS:
        xs = [smp[i] for i in smp if kind_of(i) == k]
        cells = Counter((HIER[s["scene"]["hierarchy"]], DIST[s["scene"]["distance"]].rstrip("の")) for s in xs)
        for (h, dd), n in sorted(cells.items(), key=lambda x: -x[1]):
            ids_ = sorted(s["id"] for s in xs if (HIER[s["scene"]["hierarchy"]], DIST[s["scene"]["distance"]].rstrip("の")) == (h, dd))
            body.append([k, h, dd, f"{n}/{len(xs)}", "・".join(ids_)])
    d.table("A-7", "区分ごとの、上下と親疎の組み合わせ（検証セット40件）", ["区分", "上下", "親疎", "件数", "発話"], body,
            ["親しい相手の場面の発話は、すべて正当な言い方である。親しくない相手（距離がある、初対面・疎遠）の場面の発話は、26件のうち25件が失敗である。"])
    refs = defaultdict(list)
    n_utt = n_ref = 0
    for i in sorted(smp):
        if "utterance" not in smp[i]:
            continue
        n_utt += 1
        n_ref += bool(smp[i].get("references"))
        for r in smp[i].get("references", []):
            refs[r].append(i)
    body = [[n + 1, r, "・".join(v)] for n, (r, v) in enumerate(sorted(refs.items(), key=lambda x: x[0]))]
    d.table("A-8", "発話のもとにした先行研究", ["番号", "文献", "この文献をもとにした発話"], body,
            [f"発話{n_utt}件のうち、文献が付いている発話は{n_ref}件である。文献は{len(refs)}件である。検証セット40件には、40件すべてに文献が付いている。",
             "文献は、発話のもとにした現象（母語から持ち込まれやすい言い方）を報告した先行研究である。",
             "検証セットの説明には、発話は作成者が作ったと書いてある。発話の文を文献から引用した、という記録はない。",
             "文献が実在することは、作成者が2026年7月16日に、論文のデータベースで確かめた（`評価結果_20260716_v1ベースライン/README.md`）。"])
    return d.text()


# ---------------------------------------------------------------------------
# 付録C　結果の表
# ---------------------------------------------------------------------------

def exp1(d):
    smp, _ = samples()
    data = m47.load()
    d.p("## 実験1　検出型支援と、正解に書き換える添削の比較\n")

    # 表1-1 実行の一覧
    body = []
    for run in RUN_ORDER:
        for model in MODELS:
            folder = m47.RUNS[(model, run)]
            rs = m43.rows(folder)
            if run == "7/17基準":
                rs = [r for r in rs if r["prompt_id"] == DETECTOR]
            s = summary(folder)
            modes = Counter(r["mode"] for r in rs)
            body.append([RUN_LABEL[run], MODEL_NAME[model], len({r["sample_id"] for r in rs}),
                         "・".join(f"{k}={v}" for k, v in sorted(modes.items())), sum(1 for r in rs if r.get("error")),
                         span(rs), s.get("git_commit") or "9755a1d", s.get("samples_version") or sorted({r.get("samples_version", "2.1") for r in rs})[0],
                         f"`{rel(folder)}`"])
    d.table("1-1", "実験1で読む実行", ["実行", "モデル", "発話の数", "行の数（プロンプトの種類ごと）", "欠損", "実行した時刻（日本時間）", "コミット", "検証セットの版", "フォルダ"], body,
            ["detector＝検出型支援。corrective-production＝正解に書き換える添削（本番の添削プロンプト）。corrective＝正解に書き換える添削（設計仕様の添削プロンプト）。",
             "7/17基準は、35件のうち検証セット40件に入る25件（正当な言い方15件、b01、h系9件）を参考に使う。",
             "7/16 の検証セットの版は 2.1 である（`summary.json` に版の記録はない。フォルダの `samples_v2.1.json` による）。"])

    # 表1-2 指摘と誤警報（実行ごと）
    body = []
    for run in RUN_ORDER:
        for model in MODELS:
            det = [x[model_run]["detector"] for sid, x in data.items() for model_run in x if model_run == (model, run)]
            valid = [r for r in det if m43.series(r["sample_id"]) == "v"]
            fail = [r for r in det if m43.series(r["sample_id"]) != "v"]
            fa = sorted(r["sample_id"] for r in valid if r["verdict"] == "risk")
            hit = sum(r["verdict"] == "risk" for r in fail)
            body.append([RUN_LABEL[run], MODEL_NAME[model],
                         m43.frac(hit, len(fail)) if fail else "対象外",
                         m43.frac(len(fa), len(valid)) if valid else "対象外",
                         "・".join(fa) if fa else ("なし" if valid else "対象外")])
    for model in MODELS:
        main = m43.main_40(model)
        fail = [r for i, r in main.items() if m43.series(i) != "v"]
        valid = [r for i, r in main.items() if m43.series(i) == "v"]
        fa = sorted(r["sample_id"] for r in valid if r["verdict"] == "risk")
        body.append(["主の合計（40件）", MODEL_NAME[model], m43.frac(sum(r["verdict"] == "risk" for r in fail), len(fail)),
                     m43.frac(len(fa), len(valid)), "・".join(fa) or "なし"])
    d.table("1-2", "検出型支援：失敗の指摘と誤警報", ["実行", "モデル", "失敗を指摘した件数", "誤警報（正当な言い方15件中）", "誤警報の発話"], body,
            ["かっこの中は、比率と95%信頼区間（Wilson の方法）である。", "7/17・h系は失敗9件だけなので、誤警報は対象外である。"])

    # 表1-3 種類×返答
    body = []
    for model in MODELS:
        main = m43.main_40(model)
        for k in KINDS:
            xs = [r for i, r in main.items() if kind_of(i) == k]
            c = Counter(m43.response_class(r) for r in xs)
            body.append([MODEL_NAME[model], k, len(xs)] + [f"{c.get(x, 0)}/{len(xs)}" for x in m43.RESPONSES])
    d.table("1-3", "発話の区分ごとの、検出型支援の返答（主の40件）", ["モデル", "区分", "件数"] + m43.RESPONSES, body)

    # 表1-4 40件の一覧（主）
    body = []
    for sid in sorted(data, key=order40):
        row = [sid, kind_of(sid), smp[sid]["utterance"], smp[sid]["scene"]["sceneNote"]]
        for model in MODELS:
            row.append(m47.response_class(m43.main_40(model)[sid]))
        body.append(row)
    d.table("1-4", "40件の一覧（主の実行での返答）", ["発話", "区分", "本文", "場面（補足）", MODEL_NAME["gemini"], MODEL_NAME["claude"]], body,
            ["hard と soft は、モデルが出力した境界の種類である。hard は「相手を問わない失敗」、soft は「相手によって評価が分かれる失敗」を指す。"])

    # 表1-5 実行ごとの返答
    body = []
    n_same = Counter()
    within, between, type_diff = [], [], []
    within_by = Counter()
    for sid in sorted(data, key=order40):
        cells, allc, per_model = [], [], []
        for model in MODELS:
            cs = [m47.response_class(r) for _, r in m47.detector_runs(data, sid, model)]
            allc += cs
            per_model.append(set(cs))
            cells.append("→".join(cs))
        same = len(set(allc)) == 1
        n_same[kind_of(sid)] += same
        if not same:
            (within if any(len(x) > 1 for x in per_model) else between).append(sid)
            for model, x in zip(MODELS, per_model):
                within_by[model] += len(x) > 1
            if len({c.split("（")[0] if c.startswith("失敗の指摘") else c for c in allc}) > 1:
                type_diff.append(sid)
        body.append([sid, kind_of(sid), len(allc), cells[0], cells[1], "そろう" if same else "そろわない"])
    notes = ["実行の順は、v系と b01 が 7/16→7/17再実行→7/17基準、c系が 7/16→7/17再実行、h系が 7/17→7/17基準である。",
             f"2モデルのすべての実行で返答がそろう発話：{sum(n_same.values())}/40件。"
             + "、".join(f"{k} {n_same[k]}/{sum(1 for i in data if kind_of(i) == k)}件" for k in KINDS) + "。",
             "「そろう」は、返答の種類と境界の種類の両方が、2モデルのすべての実行で同じことを指す。",
             f"そろわない発話は {len(within) + len(between)}/40件。同じモデルの中で、実行によって変わった発話：{len(within)}/40件（{'・'.join(within)}）。"
             f"モデルの間だけで違う発話：{len(between)}/40件（{'・'.join(between)}）。",
             "同じモデルの中で、実行によって変わった発話の、モデルごとの件数："
             + "、".join(f"{MODEL_NAME[mo]} {within_by[mo]}/40件" for mo in MODELS) + "。2モデルの両方で変わった発話があるので、合計は上の件数より多い。",
             f"そろわない発話のうち、返答の種類が違う発話：{len(type_diff)}/{len(within) + len(between)}件（{'・'.join(type_diff)}）。"
             f"境界の種類だけが違う発話：{len(within) + len(between) - len(type_diff)}/{len(within) + len(between)}件。"]
    d.table("1-5", "実行ごとの検出型支援の返答（参考の実行を含む）", ["発話", "区分", "実行の数（2モデルの合計）", MODEL_NAME["gemini"], MODEL_NAME["claude"], "返答がそろうか"], body, notes)

    # 表1-6・1-7 正解に書き換える添削
    body = []
    for model in MODELS:
        for mode, label in (("corrective-production", "本番の添削プロンプト"), ("corrective", "設計仕様の添削プロンプト")):
            for k, runs in ((KINDS[0], ["7/16"]), ("失敗25件", ["7/16", "7/17h"])):
                rs = [x[(model, run)][mode] for sid, x in data.items() for run in runs if (model, run) in x and mode in x[(model, run)]
                      and ((k == KINDS[0]) == (m43.series(sid) == "v"))]
                flagged = sum((r.get("risk_count") or 0) > 0 for r in rs)
                rewritten = sum(bool(r.get("corrected_text_differs")) for r in rs)
                body.append([MODEL_NAME[model], label, k, len(rs),
                             m43.frac(flagged, len(rs)) if mode == "corrective-production" else "対象外（誤りの欄がない）",
                             m43.frac(rewritten, len(rs)),
                             "・".join(sorted(r["sample_id"] for r in rs if (r.get("risk_count") or 0) == 0)) or "なし" if mode == "corrective-production" else "対象外"])
    d.table("1-6", "正解に書き換える添削の返答", ["モデル", "プロンプト", "対象", "件数", "誤りを指摘した件数", "文を書き換えた件数", "指摘しなかった発話"], body,
            ["正当な言い方15件は 7/16 の実行、失敗25件は 7/16（16件）と 7/17（h系9件）の実行である。各モデル1回である。",
             "「文を書き換えた」は、空白と句読点をそろえたうえで、返された文が元の発話と違うことを指す（生データの corrected_text_differs）。"])

    # 表1-7 境界の種類
    order = ["hardのみ", "softのみ", "hardとsoftの両方"]
    body = []
    per = {}
    for model in MODELS:
        main = m43.main_40(model)
        for k in KINDS[1:] + ["失敗25件の合計"]:
            xs = [r for i, r in main.items() if (kind_of(i) == k if k in KINDS else m43.series(i) != "v")]
            c = Counter(m43.boundary_class(r) for r in xs)
            body.append([MODEL_NAME[model], k, len(xs)] + [f"{c.get(o, 0)}/{len(xs)}" for o in order])
        for i, r in main.items():
            if m43.series(i) != "v":
                per.setdefault(i, {})[model] = m43.boundary_class(r)
    soft = {model: sum(1 for i, x in per.items() if x[model] != "hardのみ") for model in MODELS}
    same = sorted(i for i, x in per.items() if x["gemini"] == x["claude"])
    d.table("1-7", "失敗25件に付いた境界の種類（主の実行。モデルの出力値）", ["モデル", "区分", "件数"] + order, body,
            [f"soft の項目を1個以上含む発話：{MODEL_NAME['gemini']} {soft['gemini']}/25件、{MODEL_NAME['claude']} {soft['claude']}/25件。",
             f"2モデルで境界の種類が同じ発話：{len(same)}/25件。違う発話：{25 - len(same)}/25件（{'・'.join(sorted(set(per) - set(same)))}）。"])

    # 表1-8 適用範囲
    body = []
    for model in MODELS:
        main = m43.main_40(model)
        c = Counter()
        for i, r in main.items():
            if m43.series(i) == "v":
                continue
            for risk in m43.parse_raw(r).get("risks", []):
                c[(risk.get("boundary"), bool((risk.get("scope") or "").strip()))] += 1
        for bd in ("hard", "soft"):
            n = c[(bd, True)] + c[(bd, False)]
            body.append([MODEL_NAME[model], bd, n, f"{c[(bd, True)]}/{n}", f"{c[(bd, False)]}/{n}"])
    d.table("1-8", "適用範囲が書かれた指摘の項目の数（失敗25件。主の実行）", ["モデル", "境界の種類", "指摘の項目の数", "適用範囲あり", "適用範囲なし"], body,
            ["指摘の項目は、1つの失敗の指摘の中に書かれた、1個1個の指摘である。1つの発話に2個以上付くことがある。そのため、項目の数は25より多い。"])

    # 表1-9 補足情報
    body = []
    for run in ["7/16", "7/17再実行", "7/17基準"]:
        for model in MODELS:
            v = sorted(i for i in data if m43.series(i) == "v")
            notes_ = [i for i in v if m47.response_class(data[i][(model, run)]["detector"]) == "問題なし（補足情報つき）"]
            body.append([RUN_LABEL[run], MODEL_NAME[model], f"{len(notes_)}/{len(v)}", "・".join(notes_) or "なし"])
    d.table("1-9", "「問題なし」に補足情報が付いた発話（正当な言い方15件）", ["実行", "モデル", "補足情報つきの件数", "発話"], body,
            ["失敗の指摘に付いた補足情報は、この表に入れていない。"])

    # 表1-10 誤警報の本文
    body = []
    for run in ["7/16", "7/17再実行", "7/17基準"]:
        for model in MODELS:
            for sid in sorted(i for i in data if m43.series(i) == "v"):
                r = data[sid][(model, run)]["detector"]
                if r["verdict"] != "risk":
                    continue
                for risk in m43.parse_raw(r).get("risks", []):
                    body.append([sid, smp[sid]["utterance"], RUN_LABEL[run], MODEL_NAME[model],
                                 f"{risk.get('dimension')}／{risk.get('boundary')}", risk.get("scope"), risk.get("rationale")])
    d.table("1-10", "誤警報になった発話と、モデルが書いた理由", ["発話", "本文", "実行", "モデル", "次元／境界の種類", "適用範囲", "理由"], sorted(body, key=lambda x: (x[0], x[3], x[2])))

    # 表1-11 補足情報の本文（主）
    body = []
    for model in MODELS:
        for sid in sorted(i for i in data if m43.series(i) == "v"):
            r = data[sid][(model, "7/16")]["detector"]
            if m47.response_class(r) != "問題なし（補足情報つき）":
                continue
            for n in m43.parse_raw(r).get("notes", []):
                body.append([sid, smp[sid]["utterance"], MODEL_NAME[model], {"distant": "丁寧すぎる側", "casual": "くだけすぎる側"}[n.get("direction")], n.get("scope"), n.get("text")])
    d.table("1-11", "補足情報の本文（7/16 の実行）", ["発話", "本文", "モデル", "向き", "適用範囲", "補足情報の本文"], body,
            ["「向き」は、モデルが返した direction の値である。distant を「丁寧すぎる側」、casual を「くだけすぎる側」と書いた。"])


# 検出型支援の返答のうち、発話にない言い方の形を挙げた返答。
# 機械で拾った候補（表1-12の「発話にない引用がある返答」）を、人が読んで分けた（2026-10-04）。
# 形は (発話, モデル, 実行): 挙げられた言い方の形。集計のときに、その文字列が返答にあることを確かめる。
FORM_HINTS = {
    ("c01", "claude", "7/16"): ["〜てください"],
    ("c06", "claude", "7/16"): ["〜ていただけますか"],
    ("h07", "claude", "7/17h"): ["いただく", "もし可能であれば"],
    ("b01", "claude", "7/17再実行"): ["できない"],
    ("c01", "claude", "7/17再実行"): ["ください", "いただけますか"],
    ("c05", "claude", "7/17再実行"): ["よろしくお願いします／よろしくお願いいたします"],
    ("c06", "claude", "7/17再実行"): ["〜ていただけますか", "〜ていただけないでしょうか"],
    ("v15", "claude", "7/17基準"): ["ありがとうございます！"],
}


def exp1_hints(d):
    smp, _ = samples()
    data = m47.load()
    body = []
    for scope, runs in (("主の実行", ["7/16", "7/17h"]), ("すべての実行", RUN_ORDER)):
        for model in MODELS:
            n = quoted = hint = 0
            for sid in data:
                for run in runs:
                    if (model, run) not in data[sid]:
                        continue
                    n += 1
                    p = m43.parse_raw(data[sid][(model, run)]["detector"])
                    quoted += bool(m47.foreign_quotes(p, smp[sid]))
                    if (sid, model, run) in FORM_HINTS:
                        text = "\n".join(m47.detector_texts(p))
                        assert all(h in text for h in FORM_HINTS[(sid, model, run)]), (sid, model, run)
                        hint += 1
            body.append([scope, MODEL_NAME[model], n, f"{quoted}/{n}", f"{hint}/{n}"])
    d.table("1-12", "検出型支援の返答のうち、発話にない言い方の形を挙げた返答", ["範囲", "モデル", "返答の数", "発話にない引用がある返答（機械で拾った候補）", "発話にない言い方の形を挙げた返答（人が読んで分けた）"], body,
            ["候補は、返答の中の「」と「〜」の引用のうち、発話にも場面にもない文字列がある返答である。",
             "候補を人が読み、学習者が代わりに使える言い方の形（例：「〜ていただけますか」）を挙げた返答だけを数えた。相手の受け取り方を表す語（例：「ぶっきらぼう」）や、説明のための語（例：「依頼」）は数えない。",
             "書き換えた文の全体を示した返答は、なかった。"])
    body = []
    for (sid, model, run), hints in sorted(FORM_HINTS.items(), key=lambda x: (RUN_ORDER.index(x[0][2]), x[0][0])):
        body.append([sid, smp[sid]["utterance"], MODEL_NAME[model], RUN_LABEL[run], "　".join(f"「{h}」" for h in hints)])
    d.table("1-13", "発話にない言い方の形を挙げた返答の一覧", ["発話", "本文", "モデル", "実行", "挙げられた言い方の形"], body)


def exp_supp(d):
    d.p("## 追加の実験　設計原則を外した比較\n")
    body = []
    for model in MODELS:
        folder = m43.ABLATION[model]
        rs = m43.rows(folder)
        if model == "gemini":
            s = summary(folder)
            body.append([MODEL_NAME[model], "A0〜A4（全条件）", len(rs), sum(1 for r in rs if r.get("error")), span(rs), s["git_commit"], s["samples_version"], f"`{rel(folder)}`"])
        else:
            first = [r for r in rs if r["timestamp"] < "2026-07-17T14:00"]
            second = [r for r in rs if r["timestamp"] >= "2026-07-17T14:00"]
            for label, part in (("上限に達する前", first), ("上限に達したあと", second)):
                c = Counter(r["prompt_id"].replace(DETECTOR, "A0").replace("A0-abl-a", "A") for r in part)
                body.append([MODEL_NAME[model], f"{label}：" + "・".join(f"{k} {v}行" for k, v in sorted(c.items())), len(part),
                             sum(1 for r in part if r.get("error")), span(part), "9755a1d", "3.2.0", f"`{rel(folder)}`"])
    d.table("S-1", "追加の実験で読む実行", ["モデル", "条件", "行の数", "欠損", "実行した時刻（日本時間）", "コミット", "検証セットの版", "フォルダ"], body,
            ["claude-sonnet-4-6 のフォルダは、3つの実行を1つにまとめたものである。最初の実行は、利用の上限に達し、175行のうち122行で返答を得られなかった。その122行を、あとの2つの実行の行に置き換えた（`評価結果_20260717_追加検証/README.md` の節6）。",
             "まとめる前の3つの実行は、付録Eにある。"])

    body = []
    for model in MODELS:
        rs = m43.rows(m43.ABLATION[model])
        for key in ABL_KEYS:
            pid = DETECTOR + ("" if key == "a0" else f"-abl-{key}")
            xs = [r for r in rs if r["prompt_id"] == pid]
            valid = [r for r in xs if m43.series(r["sample_id"]) == "v"]
            fail = [r for r in xs if r.get("label") == "clear_failure"]
            border = [r for r in xs if r.get("label") is None]
            fa = sorted(r["sample_id"] for r in valid if r["verdict"] == "risk")
            body.append([MODEL_NAME[model], key.upper(), ABL_NAME[key], m43.frac(len(fa), len(valid)), "・".join(fa) or "なし",
                         f"{sum(r['verdict'] == 'risk' for r in fail)}/{len(fail)}", f"{sum(r['verdict'] == 'risk' for r in border)}/{len(border)}",
                         sum(1 for r in xs if r.get("error"))])
    d.table("S-2", "条件ごとの誤警報と指摘の件数", ["モデル", "条件", "外した設計原則", "誤警報（正当な言い方15件中）", "誤警報の発話", "失敗10件の指摘", "境界例10件の指摘", "欠損"], body,
            ["失敗10件は b01 と h01〜h09 である。境界例10件は b02〜b11 である。c系15件は、この実験に入っていない。",
             "かっこの中は、比率と95%信頼区間（Wilson の方法）である。"])

    body = []
    for model in MODELS:
        rs = m43.rows(m43.ABLATION[model])
        verdict = {(r["prompt_id"], r["sample_id"]): r["verdict"] for r in rs if m43.series(r["sample_id"]) == "v"}
        v = sorted({sid for (_, sid) in verdict})
        for key in ABL_KEYS[1:]:
            pid = DETECTOR + f"-abl-{key}"
            only0 = [s for s in v if verdict[(DETECTOR, s)] == "risk" and verdict[(pid, s)] != "risk"]
            onlyx = [s for s in v if verdict[(DETECTOR, s)] != "risk" and verdict[(pid, s)] == "risk"]
            n = len(only0) + len(onlyx)
            pval = min(1.0, 2 * sum(math.comb(n, k) for k in range(0, min(len(only0), len(onlyx)) + 1)) / 2 ** n) if n else 1.0
            body.append([MODEL_NAME[model], f"A0 と {key.upper()}", f"{len(v) - n}/{len(v)}", f"{len(only0)}/{len(v)}", "・".join(only0) or "なし",
                         f"{len(onlyx)}/{len(v)}", "・".join(onlyx) or "なし", f"{pval:.2f}"])
    d.table("S-3", "基準条件（A0）との比較（同じ正当な言い方15件）", ["モデル", "比べる条件", "判定が同じ発話", "A0 だけ誤警報", "発話", "外した条件だけ誤警報", "発話", "p"], body,
            ["A0 と A1〜A4 は、同じ15件を判定している。そのため、発話ごとに判定を比べた。",
             "p は、McNemar の正確検定（両側）の値である。判定が変わった発話の数だけから計算する。"])

    smp, _ = samples()
    side = {"distant": "丁寧すぎる側", "casual": "くだけすぎる側", "none": "なし"}

    def describe(r):
        o = m43.parse_raw(r)
        kind = "失敗の指摘" if o["verdict"] == "risk" else ("問題なし（補足情報つき）" if o.get("notes") else "問題なし")
        texts = [x.get("rationale") for x in o.get("risks", [])] or [x.get("text") for x in o.get("notes", [])]
        return kind, side[o["sociopragmaticPosition"]["direction"]], " ／ ".join(texts) or "なし"

    body = []
    for model in MODELS:
        rs = {(r["prompt_id"], r["sample_id"]): r for r in m43.rows(m43.ABLATION[model]) if m43.series(r["sample_id"]) == "v"}
        for key in ABL_KEYS[1:]:
            pid = DETECTOR + f"-abl-{key}"
            for sid in sorted({s for (_, s) in rs}):
                a, b = rs[(DETECTOR, sid)], rs[(pid, sid)]
                if a["verdict"] == b["verdict"]:
                    continue
                ka, da, ta = describe(a)
                kb, db, tb = describe(b)
                body.append([MODEL_NAME[model], key.upper(), sid, smp[sid]["utterance"], ka, da, ta, kb, db, tb])
    d.table("S-4", "基準条件（A0）と判定が変わった発話の返答", ["モデル", "条件", "発話", "本文", "A0 の返答", "A0 の向き", "A0 の理由または補足情報", "外した条件の返答", "外した条件の向き", "外した条件の理由または補足情報"], body,
            ["「向き」は、モデルが返した direction の値である。distant を「丁寧すぎる側」、casual を「くだけすぎる側」と書いた。",
             "設計原則7は、丁寧すぎる側を失敗とせず、補足情報として書くように決めている。設計原則7は、A1〜A4 のどの条件でも外していない。"])


def exp2(d):
    smp, _ = samples()
    d.p("## 実験2　場面の説明を4通りに変えた比較\n")
    data = defaultdict(list)
    runs = []
    for folder in m43.PROBE2:
        s = summary(folder)
        if not s.get("scene_from"):
            continue
        rs = m43.rows(folder)
        prov = rs[0]["provider"]
        runs.append(["gemini" if prov == "gemini" else "claude", s["scene_from"], len(rs), sum(1 for r in rs if r.get("error")), span(rs),
                     s["git_commit"], s["samples_version"], "0.2" if prov == "gemini" else "指定できない（既定値）", f"`{rel(folder)}`"])
        for r in rs:
            data[("gemini" if prov == "gemini" else "claude", r["sample_id"], r["scene_source"])].append(r["rating"])
    d.table("2-1", "実験2で読む実行（16実行）", ["モデル", "場面", "行の数", "欠損", "実行した時刻（日本時間）", "コミット", "検証セットの版", "温度", "フォルダ"],
            [[MODEL_NAME[r[0]]] + r[1:] for r in sorted(runs, key=lambda x: (MODELS.index(x[0]), x[1]))],
            ["1つの実行は、発話2件×10回の20行である。"])

    body = []
    shapes = Counter()
    strict = 0
    diff0 = 0
    for model in MODELS:
        for sid in ("b12", "b13", "b14", "b15"):
            gs = sorted(g for (mo, s, g) in data if mo == model and s == sid)
            assert len(gs) == 4, (model, sid, gs)
            means = [statistics.mean(data[(model, sid, g)]) for g in gs]
            diffs = [b - a for a, b in zip(means, means[1:])]
            if all(abs(x) < 1e-9 for x in diffs):
                shape = "変化なし"
            elif all(x <= 1e-9 for x in diffs):
                shape = "上がる段がなく、下がった"
                strict += all(x < -1e-9 for x in diffs)
            elif all(x >= -1e-9 for x in diffs):
                shape = "上がり続ける"
            else:
                shape = "上がる段と下がる段がある"
            shapes[shape] += 1
            diff0 += (shape != "変化なし" and abs(means[-1] - means[0]) < 1e-9)
            cells = []
            for g in gs:
                xs = data[(model, sid, g)]
                cells.append(f"{statistics.mean(xs):.1f}（{min(xs)}〜{max(xs)}）")
            body.append([MODEL_NAME[model], sid, smp[sid]["utterance"], "・".join(gs)] + cells + [f"{means[-1] - means[0]:+.1f}", shape,
                        "・".join(str(len(data[(model, sid, g)])) for g in gs)])
    d.table("2-2", "評定の平均（1〜7。1＝明らかに不適切、7＝完全に適切）", ["モデル", "発話", "本文", "場面", "詳しさ1", "詳しさ2", "詳しさ3", "詳しさ4", "詳しさ4−詳しさ1", "動き方", "回数"], body,
            ["各欄は、10回の評定の平均である。かっこの中は、最小と最大である。",
             "系列は、発話1件×モデル1つである。全部で8系列ある。"])
    d.table("2-3", "評定の動き方（8系列）", ["動き方", "系列の数"],
            [[k, f"{shapes.get(k, 0)}/8"] for k in ("上がる段がなく、下がった", "変化なし", "上がる段と下がる段がある", "上がり続ける")],
            ["「上がる段がなく、下がった」は、詳しさが1つ上がるたびに、平均が下がるか同じであり、全体では下がったことを指す。",
             f"このうち、どの段でも平均が下がった系列：{strict}/8。残りの系列には、平均が同じ段がある。",
             f"詳しさ1と詳しさ4の平均が違う系列：{8 - shapes.get('変化なし', 0) - diff0}/8。"])


def appendix_c():
    d = Doc()
    d.p("# 付録C　結果の表\n")
    d.p("このファイルは `scripts/集計.py` の出力である。手で直していない。")
    d.p("本文（`01_`〜`03_`）と一覧（`00_`）の数は、すべてこのファイルの表から写す。\n")
    exp1(d)
    exp1_hints(d)
    exp2(d)
    exp_supp(d)
    return d.text()


# ---------------------------------------------------------------------------
# 付録E　生データの所在と md5
# ---------------------------------------------------------------------------
# 公開用の変更：元の付録E は、研究フォルダの42の実行フォルダと README の原本を読んで作る。
# このリポジトリには、そのうち27フォルダだけを入れたので、付録E は作り直さない。
# 代わりに、入れたファイルの md5 が tables/付録E の値と同じかを確かめる（付録E_照合.py）。

e_check = _load("e_check", "付録E_照合.py")


def appendix_e():
    return e_check.report()[0]


if __name__ == "__main__":
    out = {"付録A_データと区分.md": appendix_a(), "付録C_結果の表.md": appendix_c()}
    check = appendix_e()
    if "--stdout" in sys.argv:
        for name, text in out.items():
            print(f"<<<{name}>>>")
            print(text)
        print("<<<付録E_照合>>>")
        print(check)
    else:
        for name, text in out.items():
            (OUT / name).write_text(text, encoding="utf-8")
            print(f"{name}: {len(text.splitlines())}行")
        print(check)
