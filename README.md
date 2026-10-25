# japanese-l2-pragmatic-failure-risk

日本語学習者の語用論的失敗のリスク：検証セット・プロンプト・モデルの返答・結果の表
Japanese L2 Pragmatic Failure-Risk: test set, prompts, model outputs, and result tables

## これは何か

次の発表で使ったデータです（v1.0）。

- 山下夏輝（2026）「正解を提示しない語用論的フィードバックの設計 ― 学習資源と評価・訂正の「分業」の提案と予備的観察」日本語用論学会 第29回大会（2026年12月12日・13日、愛知大学）口頭発表。

発表では、生成AIによる日本語学習者へのフィードバックを、次の2つに分けました。

- 提案型支援：言い方の例を、条件を付けて複数示す。
- 検出型支援：失敗（意図せず失礼と受け取られうる言い方）だけを指摘する。書き換えない。

このリポジトリには、2つのモデルで行った3つの実験のデータが入っています。

| 実験 | 内容 | 返答のフォルダ |
|---|---|---|
| 実験1 | 検証セット40件で、検出型支援と、正解に書き換える添削を比べた | `runs/exp1_main`（主の実行4回）、`runs/exp1_reference`（参考の実行2回） |
| 実験2 | 検出型支援のプロンプトから設計原則を外した条件（A1〜A4）を比べた | `runs/exp2_ablation`（5回） |
| 実験3 | 場面の説明を変えて、発話4件の評定を比べた | `runs/exp3_scene`（16回） |

- 主の実行は、検証セット40件を1回ずつ判定した実行です。参考の実行は、同じプロンプトで別の時刻に判定した実行です（`tables/00_一覧.md` の節3）。
- 実験3は、検出型支援とは別のプロンプトと、検証セットとは別の発話を使います。

## 入っているもの

| フォルダ | 中身 |
|---|---|
| `dataset/` | 発話のファイル3つ（下の表） |
| `prompts/` | プロンプト8種類と、claude-sonnet-4-6 用のシステムプロンプトの全文（`付録B_プロンプト全文.md`）。7/16 の実行で送った文字列の記録（`プロンプト全文_v01_c01.md`） |
| `runs/` | モデルの返答（生データ）。27回の実行の分 |
| `tables/` | 結果の表（`付録C`）、データと区分（`付録A`）、用語の対応（`付録D`）、生データの所在と md5（`付録E`）、作業フォルダの一覧（`00_一覧`） |
| `scripts/` | 生データから表を作り直すスクリプト（`scripts/README.md`） |
| `code/` | 実行に使った評価スクリプトの記録。単体では動きません（`code/README.md`） |

| `dataset/` のファイル | 件数 | 中身 |
|---|---|---|
| `JPFR-Base_v1.0.json` | 40件 | 実験1の検証セット。`samples_v3.2.0.json` から抜き出した |
| `samples_v3.2.0.json` | 62件 | 40件に、境界例10件（実験2）、評定用の発話4件と場面の説明8つ（実験3）を加えた版（表A-1） |
| `samples_v2.1.json` | 31件 | 7/16 の実行で使った版 |

各ファイルのサイズと md5 は `MANIFEST.md` にあります。

## 主な結果

発表要旨と同じ数値です。どれも実験1の主の実行の値です。

- 失敗25件：検出型支援は、2モデルとも 25/25 件を指摘しました（表1-2）。
- 正当な言い方15件：検出型支援が失敗と判定したのは、gemini-2.5-flash が 0/15 件、claude-sonnet-4-6 が 1/15 件でした（表1-2）。
- 正当な言い方15件：稼働中の添削ツールのプロンプトが誤りを指摘したのは、gemini-2.5-flash が 13/15 件、claude-sonnet-4-6 が 12/15 件でした（表1-6）。
- 正当な言い方15件：検出型支援が「問題なし」に補足情報を付けたのは、2モデルとも 2/15 件でした（表1-3）。

表1-○ は `tables/付録C_結果の表.md`、表A-○ は `tables/付録A_データと区分.md` にあります。

## モデルと実行の条件

- gemini-2.5-flash：API で呼び出しました。温度は 0.2 です。
- claude-sonnet-4-6：claude CLI 2.1.169 で呼び出しました。温度は指定できません。
- 実行の日：2026年7月16日〜18日（日本時間）。
- 詳しい条件は `tables/00_一覧.md` の節5にあります。

## 再現の方法

スクリプトは、Python 3 の標準ライブラリだけで動きます。

1. `python3 scripts/集計.py --stdout` を実行します。付録A と付録C を生データから作り、`tables/` のファイルと全行同じ中身を出します。
2. 同じコマンドで、生データの md5 を `tables/付録E` の値と照合します。
3. `python3 scripts/60_数え直し.py` を実行します。発表に載せた数値123項目と引用30件を、生データと照合します。

- 付録E は作り直しません。このリポジトリに入れていない実行（15回）も載っているためです。
- モデルに再び送ると、返答は実行ごとに変わります（表1-5）。

## 限界

- 発話は、発表者が作りました。学習者が書いた文ではありません。
- 区分は、発表者が1人で付けました。人による評価はまだしていません（`panel_label` は40件すべて null）。
- 正当な言い方15件のうち14件は、親しい相手の場面です（表A-6・表A-7）。
- 文法の誤りを含む発話は、試していません。
- `tables/00_一覧.md` には、このリポジトリに入れていないファイル（`01_`〜`03_`、付録F、`40_` など）の名前が出てきます。

## 利用条件

- `dataset/`、`prompts/`、`tables/`：CC BY 4.0（`LICENSE-DATA.md`）。
- `scripts/`、`code/`：MIT（`LICENSE-CODE.md`）。
- `runs/` のモデルの返答：Google（Gemini）と Anthropic（Claude）の各利用規約の範囲で使ってください。

## 引用

（Zenodo の DOI を発行したら、ここと `CITATION.cff` に書きます）

## 共同研究の募集

次の2つを募集しています。

- (a) 母語話者・熟達者による、許容度の評価。
- (b) 学習者を対象にした、検出型支援の効果の検証。

連絡は、このリポジトリの Issues にお書きください。

## このデータを使う発表

| 版 | 発表 |
|---|---|
| v1.0 | 日本語用論学会 第29回大会（2026年12月） |

（論文2〜4は、採択後に行を足します）

## English summary

Data release for a study on pragmatic feedback to learners of Japanese that does not present a single model answer:
"advisory support" (several ways of saying, with conditions) is separated from "detection support"
(flag only clear pragmatic failure risks; never rewrite). v1.0 contains the 40-utterance test set
(JPFR-Base v1.0), all prompts, raw model outputs (gemini-2.5-flash, claude-sonnet-4-6; July 2026),
and result tables with 95% CIs. Utterances were authored by the researcher; labels are single-rater and not yet validated by human panels.
License: CC BY 4.0 (data, prompts, tables), MIT (scripts, code). Model outputs are subject to the providers' terms.
Questions and collaboration proposals: please open an issue in this repository.
