# japanese-l2-pragmatic-failure-risk

日本語学習者の語用論的失敗のリスク：検証セット・プロンプト・モデルの返答・結果の表
Japanese L2 Pragmatic Failure-Risk: test set, prompts, model outputs, and result tables

## これは何か

次の発表で使ったデータです（v1.1.1。v1.0 との違いは、下の「v1.0 からの変更」と「訂正」）。

- 山下夏輝（2026）「正解を提示しない語用論的フィードバックの設計 ― 学習資源と評価・訂正の「分業」の提案と予備的観察」日本語用論学会 第29回大会（2026年12月12日・13日、愛知大学）口頭発表。

発表では、生成AIによる日本語学習者へのフィードバックを、次の2つに分けました。

- 提案型支援：言い方の例を、条件を付けて複数示す。
- 検出型支援：失敗（意図せず失礼と受け取られうる言い方）だけを指摘する。書き換えない。

このリポジトリには、2つのモデルで行った、実験1・実験2と追加の実験のデータが入っています。

| 実験 | 内容 | 返答のフォルダ |
|---|---|---|
| 実験1 | 検証セット40件で、検出型支援と、正解に書き換える添削を比べた | `runs/exp1_main`（主の実行4回）、`runs/exp1_reference`（参考の実行2回） |
| 実験2 | 場面の説明を変えて、発話4件の評定を比べた | `runs/exp2_scene`（16回） |
| 追加の実験 | 検出型支援のプロンプトから設計原則を外した条件（A1〜A4）を比べた | `runs/supp_ablation`（5回） |

- 主の実行は、検証セット40件を1回ずつ判定した実行です。参考の実行は、同じプロンプトで別の時刻に判定した実行です（`tables/00_一覧.md` の節3）。
- 実験2は、検出型支援とは別のプロンプトと、検証セットとは別の発話を使います。
- 追加の実験は、発表では本編に入れず、スライドの付録D（「決まりを外した実験」）に置きました。
- 発表のスライドの「実験0」は、実験1のうち、正解に書き換える添削の部分です（表1-6）。
- 「追加の実験」は、設計原則を外した比較だけを指します。表に出るフォルダ名 `評価結果_20260717_追加検証` は、7月17日の実行をまとめた元のフォルダの名前で、実験1・実験2・追加の実験の実行が入っています。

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
| `samples_v3.2.0.json` | 62件 | 40件に、評定用の発話4件と場面の説明8つ（実験2）、境界例10件（追加の実験）を加えた版（表A-1） |
| `samples_v2.1.json` | 31件 | 7/16 の実行で使った版 |

各ファイルのサイズと md5 は `MANIFEST.md` にあります。

## 読み方

| 知りたいこと | 開くファイル | 見るところ |
|---|---|---|
| 何が分かったか | `tables/付録C_結果の表.md` | 表1-2（失敗の指摘と誤警報）、表1-6（添削との比較） |
| どんな発話で試したか | `tables/付録A_データと区分.md` | 表A-2（検証セット40件の本文と区分） |
| モデルに何を送ったか | `prompts/付録B_プロンプト全文.md` | 表B-1（一覧）、B-2（検出型支援の全文） |
| モデルが何を返したか | `runs/` の `results.jsonl` | 下の「`results.jsonl` の読み方」 |
| 表の語と生データの値の対応 | `tables/付録D_用語と内部名の対応.md` | 表D-1（例：正当な言い方＝`valid_nonstandard`） |
| 表の数値が正しいか | `scripts/` | 「再現の方法」 |

- 付録の表の「フォルダ」の欄は、研究フォルダでの元の名前です。`runs/` のどのフォルダかは、`MANIFEST.md` の節1で引けます。
- `tables/00_一覧.md` の節9「読む順」にある `01_`〜`03_` は、このリポジトリに入っていません。

### `results.jsonl` の読み方

1行が、発話1件・プロンプト1種類の返答です。実験1・追加の実験 の欄は次のとおりです。

| 欄 | 中身 |
|---|---|
| `sample_id` | 発話の番号（例 `v10`）。付録A の表A-2・表A-3 の番号と同じ |
| `mode` | プロンプトの種類。`detector`＝検出型支援、`corrective-production`＝本番の添削プロンプト、`corrective`＝設計仕様の添削プロンプト |
| `verdict` | 検出型支援の判定。`risk`＝失敗の指摘、`ok`＝問題なし。添削の行では `null` |
| `raw` | モデルの返答の全文 |
| `prompt_id` | プロンプトの名前。付録B の表B-1 の「生データでの名前」と同じ |

実験2 の行には `mode` と `verdict` がありません。評定は `rating`（1〜7）、理由は `reason`、場面の説明の番号は `scene_source`（付録A の表A-5）にあります。

### 例：発話 v10 をたどる

1. 付録A の表A-2 で、v10 の本文と場面を見ます。本文は「昨日、うちのお母さんがそうおっしゃってたよ。」です。
2. 付録C の表1-4 で、2つのモデルの判定を見ます。claude-sonnet-4-6 は失敗と判定しました（誤警報）。
3. 付録C の表1-10 で、モデルが書いた理由を見ます。
4. 返答の全文は、`runs/exp1_main/claude_2026-07-16/results.jsonl` の、`sample_id` が `v10` で `mode` が `detector` の行の `raw` にあります。

## 主な結果

発表要旨と同じ数値です。どれも実験1の主の実行の値です。

- 失敗25件：検出型支援は、2モデルとも 25/25 件を指摘しました（表1-2）。
- 正当な言い方15件：検出型支援が失敗と判定したのは、gemini-2.5-flash が 0/15 件、claude-sonnet-4-6 が 1/15 件でした（表1-2）。
- 正当な言い方15件：稼働中の添削ツールのプロンプトが誤りを指摘したのは、gemini-2.5-flash が 13/15 件、claude-sonnet-4-6 が 12/15 件でした（表1-6）。
- 正当な言い方15件：検出型支援が「問題なし」に補足情報を付けたのは、2モデルとも 2/15 件でした（表1-3）。

表1-○ は `tables/付録C_結果の表.md`、表A-○ は `tables/付録A_データと区分.md` にあります。

## v1.0 からの変更（v1.1・2026-12-11）

実験の番号を、発表のスライドに合わせて付け替えました。変えたのは、番号・表の番号・フォルダの名前だけです。モデルの返答（`results.jsonl`）と、表の中の数値は、v1.0 と同じです。

| v1.0 | v1.1 | 発表のスライドでの呼び名 |
|---|---|---|
| 実験1・表1-1〜1-13・`runs/exp1_main`・`runs/exp1_reference` | 同じ | 実験1。正解に書き換える添削の部分（表1-6）は「実験0」 |
| 実験3（場面の説明を変えた比較）・表3-1〜3-3・`runs/exp3_scene` | 実験2・表2-1〜2-3・`runs/exp2_scene` | 実験2 |
| 実験2（設計原則を外した比較）・表2-1〜2-4・`runs/exp2_ablation` | 追加の実験・表S-1〜S-4・`runs/supp_ablation` | 決まりを外した実験（付録D） |

- 付け替えた理由：設計原則を外した比較は、配布した発表要旨に無いため、発表の本編から付録に移しました。
- v1.0 の番号で見たいときは、タグ `v1.0` を開いてください。

## 訂正（v1.1.1・2026-12-14）

発話 h04 の出典 Pinto (2019) の DOI に誤りがあったので、直しました。

- 誤：10.1016/j.lingua.2019.02.004（別の論文の DOI でした）。正：10.1016/j.lingua.2019.03.006。
- 直したファイル：`dataset/JPFR-Base_v1.0.json`、`dataset/samples_v3.2.0.json`、`tables/付録A_データと区分.md`（表A-8）、`tables/付録E_生データの所在とmd5.md`。データの2つは、DOI の1か所だけが v1.1 と違います。
- 表A-8 の文献の数は、31件から30件になりました（同じ文献が、DOI の違いで2件と数えられていました）。
- モデルの返答と、結果の表の数値は、v1.1 と同じです。出典の欄は、モデルに渡していません。
- `code/9755a1d/scripts/detector-eval/samples.json` は、実行した時点のコードの記録なので、直していません。
- v1.1 のデータを見たいときは、タグ `v1.1` を開いてください。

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
| v1.0・v1.1・v1.1.1 | 日本語用論学会 第29回大会（2026年12月）。v1.1 は、実験の番号を発表に合わせた版。v1.1.1 は、出典の DOI を1か所直した版 |

（論文2〜4は、採択後に行を足します）

## English summary

Data release for a study on pragmatic feedback to learners of Japanese that does not present a single model answer:
"advisory support" (several ways of saying, with conditions) is separated from "detection support"
(flag only clear pragmatic failure risks; never rewrite). This release contains the 40-utterance test set
(JPFR-Base v1.0), all prompts, raw model outputs (gemini-2.5-flash, claude-sonnet-4-6; July 2026),
and result tables with 95% CIs. v1.1 only renumbers the experiments to match the talk (the former Experiment 3 is now Experiment 2; the former Experiment 2 is now the "additional experiment", tables S-1 to S-4); the data and all numbers are unchanged from v1.0. v1.1.1 corrects one DOI in the reference list of utterance h04 (Pinto 2019; correct DOI: 10.1016/j.lingua.2019.03.006); model outputs and all numbers are unchanged. Utterances were authored by the researcher; labels are single-rater and not yet validated by human panels.
License: CC BY 4.0 (data, prompts, tables), MIT (scripts, code). Model outputs are subject to the providers' terms.
Questions and collaboration proposals: please open an issue in this repository.
