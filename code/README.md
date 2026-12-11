# code/：実行に使った評価スクリプトの記録

このフォルダは記録である。単体では動かない。

- ファイルは、製品リポジトリ（稼働中の日本語学習プラットフォームのリポジトリ。非公開）から切り出した。
- 中身は書き換えていない。
- 各ファイルのサイズと md5 は、`MANIFEST.md` にある。
- 「論文1」は、v1.0・v1.1 の発表（`README.md` の「これは何か」）を指す。

## 切り出し元

| フォルダ | 切り出し元のコミット | ファイルの数 | 使った実行 |
|---|---|---|---|
| `b67dfd5/` | b67dfd5 | 15 | 7/16 の実行（実験1の主の実行4回のうち2回） |
| `9755a1d/scripts/detector-eval/` | 9755a1d | 12 | 7/17・18 の claude-sonnet-4-6 の実行すべてと、7/17 の gemini-2.5-flash の実験2 |

- `b67dfd5/` は、研究フォルダに保存したスナップショットから入れた。15ファイルとも、コミット b67dfd5 の同じパスのファイルと md5 が同じである（2026-10-25 に確かめた）。
- `9755a1d/` は、`git show 9755a1d:scripts/detector-eval/<ファイル>` で取り出した。
- 7/17 の gemini-2.5-flash の実験1・追加の実験 は、コミット 618e6a3 で実行した。618e6a3 のコードは入れていない。検出型支援のプロンプトの文は、3つのコミットで同じである（下の表の 10b）。

`9755a1d/scripts/detector-eval/` の12ファイルは、次のとおりである。

`ablation.ts`、`ablation.test.ts`、`probe2.ts`、`common.ts`、`aggregate.ts`、`aggregate.test.ts`、`prompts.ts`、`types.ts`、`samples.json`、`samples.test.ts`、`providers/claude-cli.ts`、`providers/gemini.ts`

## 入れていないファイル

| ファイル | 理由 |
|---|---|
| 9755a1d の `run-eval.ts`・`stats.ts`・`stats-cli.ts`・`stats.test.ts` | 論文1で使っていない機能の記述を含むため |
| 9755a1d の `probe4.ts`・`probe6.ts` | 論文1で使っていないため |

- 実験1の実行のコード（`run-eval.ts`）は、7/16 の版だけが入っている（`b67dfd5/scripts/detector-eval/run-eval.ts`）。
- `9755a1d/scripts/detector-eval/aggregate.ts` の12行目は、入れていない `stats.ts` から `wilson`（95%信頼区間の計算）を読み込んでいる。

## 入れたファイルにある、論文1で使っていない機能の記述

実験1の実行のコードを残すため、次のファイルも書き換えずに入れた。

| ファイル | 記述 |
|---|---|
| `b67dfd5/scripts/detector-eval/run-eval.ts` | `--stability` の実行（同じ発話を繰り返し送り、判定の一致率を見る）。12行目に合格の基準（一致率90%以上）がある。論文1では、この実行をしていない |
| `b67dfd5/scripts/detector-eval/types.ts`、`9755a1d/scripts/detector-eval/types.ts` | `l1`（発話に想定した母語）と `stability` の欄の説明。`types.ts` の説明によれば、`l1` はモデルに渡していない |
| `9755a1d/scripts/detector-eval/prompts.ts` | 81〜86行目の `probe4` の説明 |

## 動かすために必要なもの

次のものが無いので、このリポジトリだけでは動かない。

- 製品のソース：`@/prompts/pragmatic-error-detector`、`@/prompts/pragmatic-error-correction`、`@/types/apps/…`、`@/app/api/apps/pragmatic-error-correction/…`、`@/lib/ai/…`、`@/lib/validators`、`@/config/locales`。このうち `b67dfd5/src/` に入れたのは7ファイルだけである。
- ライブラリ：`ai`（Vercel AI SDK）6.0.140、`@ai-sdk/google` 3.0.53、`zod` 4.3.6、`vitest`、`tsx` 4.21.0。版は、7/16 の実行の記録による。
- 実行環境：Node v22.15.0、claude CLI 2.1.169（`tables/00_一覧.md` の節5）。
- gemini-2.5-flash：Google の API の鍵が要る。
- claude-sonnet-4-6：claude CLI へのログインが要る。`providers/claude-cli.ts` は、API の鍵を環境から消してから claude CLI を起動する。使う人の設定の影響を受けないようにするためである。

## プロンプトの文字列

このフォルダのコードが組み立てるプロンプトの文字列は、`prompts/付録B_プロンプト全文.md` の全文と同じである。
研究フォルダの付録F（検査の記録。このリポジトリには入れていない）で、2026-10-03〜04 に次のとおり照合した。

| 付録F の番号 | 照合したこと | 結果 |
|---|---|---|
| 10a | 設計原則を外した条件（A1〜A4）で除く対象11個が、検出型支援のプロンプトに1回ずつある。写した定数15個が、コミット 9755a1d のコードと同じ | 一致 |
| 10b | 検出型支援のプロンプトの文が、コミット b67dfd5・618e6a3・9755a1d のコードにある | 3つとも40行が一致（場面と発話の3行を除く） |
| 10c | 評定のプロンプトの型が、コミット 9755a1d のコードと同じ | 全文が一致 |
| 10d | claude-sonnet-4-6 用のシステムプロンプトと設計仕様の添削プロンプトが、コミット b67dfd5 のコードにある | 一致 |
| 10e | 本番の添削プロンプトの文が、コミット b67dfd5 のコードにある | 41行のうち39行が一致。残りの2行は、発話と場面を入れて組み立てる行 |

## 発話のファイル

| ファイル | md5 が同じファイル |
|---|---|
| `b67dfd5/scripts/detector-eval/samples.json` | `dataset/samples_v2.1.json` |
| `9755a1d/scripts/detector-eval/samples.json` | `dataset/samples_v3.2.0.json` |
