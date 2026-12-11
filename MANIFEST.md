# MANIFEST

このファイルは `scripts/import_from_research.py` の出力である。手で直していない。

- 元のパスは、研究フォルダ（`査読フィードバックと改善計画_Fable版/`）からの相対パスである。
- 「製品リポジトリ <コミット>:<パス>」は、製品リポジトリ（非公開）から `git show` で取り出したファイルである。
- md5 とサイズ（バイト）は、このリポジトリに置いたファイルの値である。
- 「付録Eとの一致」は、`tables/付録E_生データの所在とmd5.md` の表E-1（results.jsonl）・表E-2 の md5 と同じかを示す。付録E に載っていないファイルは「対象外」である。
- 「変換」は、パスの対応表だけを直した集計スクリプトである。元の md5 を併記する。変換の中身は節3にある。

## 1. 実行のフォルダ（27個）

| このリポジトリのフォルダ | 元のフォルダ | 付録E の論文1での使い方 | 行の数（付録E） | ファイルの数 |
|---|---|---|---|---|
| `runs/exp1_main/gemini_2026-07-16` | `評価結果_20260716_v1ベースライン/gemini_full3条件` | 実験1（主） | 93 | 3 |
| `runs/exp1_main/claude_2026-07-16` | `評価結果_20260716_v1ベースライン/claude-sonnet_full3条件` | 実験1（主） | 93 | 3 |
| `runs/exp1_main/gemini_2026-07-17_h` | `評価結果_20260717_追加検証/results/2026-07-17T09-04-55-660Z` | 実験1（主） | 27 | 3 |
| `runs/exp1_main/claude_2026-07-17_h` | `評価結果_20260717_追加検証/results/2026-07-17T10-23-58-248Z` | 実験1（主） | 27 | 3 |
| `runs/exp1_reference/gemini_2026-07-17_rerun` | `評価結果_20260717_追加検証/results/2026-07-17T09-06-04-841Z` | 実験1（参考） | 31 | 3 |
| `runs/exp1_reference/claude_2026-07-17_rerun` | `評価結果_20260717_追加検証/results/2026-07-17T10-40-43-542Z` | 実験1（参考） | 31 | 3 |
| `runs/supp_ablation/gemini` | `評価結果_20260717_追加検証/results/ablation-2026-07-17T09-32-28-840Z` | 追加の実験。基準条件は実験1（参考） | 175 | 3 |
| `runs/supp_ablation/claude_merged` | `評価結果_20260717_追加検証/merged/ablation-claude-merged` | 追加の実験。基準条件は実験1（参考） | 175 | 2 |
| `runs/supp_ablation/claude_pre-merge/1` | `評価結果_20260717_追加検証/results/ablation-2026-07-17T13-01-55-475Z` | 追加の実験（まとめる前の実行） | 175 | 3 |
| `runs/supp_ablation/claude_pre-merge/2` | `評価結果_20260717_追加検証/results/ablation-2026-07-17T14-50-11-632Z` | 追加の実験（まとめる前の実行） | 17 | 3 |
| `runs/supp_ablation/claude_pre-merge/3` | `評価結果_20260717_追加検証/results/ablation-2026-07-17T15-05-21-706Z` | 追加の実験（まとめる前の実行） | 105 | 3 |
| `runs/exp2_scene/gemini_g01` | `評価結果_20260717_追加検証/results/probe2-2026-07-17T10-20-18-211Z` | 実験2 | 20 | 3 |
| `runs/exp2_scene/gemini_g02` | `評価結果_20260717_追加検証/results/probe2-2026-07-17T10-20-44-508Z` | 実験2 | 20 | 3 |
| `runs/exp2_scene/gemini_g03` | `評価結果_20260717_追加検証/results/probe2-2026-07-17T10-21-12-974Z` | 実験2 | 20 | 3 |
| `runs/exp2_scene/gemini_g04` | `評価結果_20260717_追加検証/results/probe2-2026-07-17T10-21-40-913Z` | 実験2 | 20 | 3 |
| `runs/exp2_scene/gemini_g05` | `評価結果_20260717_追加検証/results/probe2-2026-07-17T10-22-07-191Z` | 実験2 | 20 | 3 |
| `runs/exp2_scene/gemini_g06` | `評価結果_20260717_追加検証/results/probe2-2026-07-17T10-22-32-678Z` | 実験2 | 20 | 3 |
| `runs/exp2_scene/gemini_g07` | `評価結果_20260717_追加検証/results/probe2-2026-07-17T10-22-59-865Z` | 実験2 | 20 | 3 |
| `runs/exp2_scene/gemini_g08` | `評価結果_20260717_追加検証/results/probe2-2026-07-17T10-23-27-522Z` | 実験2 | 20 | 3 |
| `runs/exp2_scene/claude_g01` | `評価結果_20260717_追加検証/results/probe2-2026-07-17T12-09-48-804Z` | 実験2 | 20 | 3 |
| `runs/exp2_scene/claude_g02` | `評価結果_20260717_追加検証/results/probe2-2026-07-17T12-13-18-964Z` | 実験2 | 20 | 3 |
| `runs/exp2_scene/claude_g03` | `評価結果_20260717_追加検証/results/probe2-2026-07-17T12-17-55-235Z` | 実験2 | 20 | 3 |
| `runs/exp2_scene/claude_g04` | `評価結果_20260717_追加検証/results/probe2-2026-07-17T12-20-26-195Z` | 実験2 | 20 | 3 |
| `runs/exp2_scene/claude_g05` | `評価結果_20260717_追加検証/results/probe2-2026-07-17T12-24-48-531Z` | 実験2 | 20 | 3 |
| `runs/exp2_scene/claude_g06` | `評価結果_20260717_追加検証/results/probe2-2026-07-17T12-30-05-138Z` | 実験2 | 20 | 3 |
| `runs/exp2_scene/claude_g07` | `評価結果_20260717_追加検証/results/probe2-2026-07-17T12-35-26-431Z` | 実験2 | 20 | 3 |
| `runs/exp2_scene/claude_g08` | `評価結果_20260717_追加検証/results/probe2-2026-07-17T12-37-59-537Z` | 実験2 | 20 | 3 |

## 2. ファイルの一覧（121個・合計 2,716,618 バイト）

| このリポジトリのパス | 元のパス | 取り込み方 | サイズ | md5 | 付録Eとの一致 |
|---|---|---|---|---|---|
| `code/9755a1d/scripts/detector-eval/ablation.test.ts` | `製品リポジトリ 9755a1d:scripts/detector-eval/ablation.test.ts` | 取り出し | 7,276 | `77ebabf13ca48441f9ae3d82d37898fb` | 対象外 |
| `code/9755a1d/scripts/detector-eval/ablation.ts` | `製品リポジトリ 9755a1d:scripts/detector-eval/ablation.ts` | 取り出し | 12,889 | `aa11f2e690073e5f96fe57cfc87fd742` | 対象外 |
| `code/9755a1d/scripts/detector-eval/aggregate.test.ts` | `製品リポジトリ 9755a1d:scripts/detector-eval/aggregate.test.ts` | 取り出し | 5,208 | `e5dc0b92a1ea1abd92e863890c14aeb0` | 対象外 |
| `code/9755a1d/scripts/detector-eval/aggregate.ts` | `製品リポジトリ 9755a1d:scripts/detector-eval/aggregate.ts` | 取り出し | 8,268 | `549f6c22185c92e852fd226d1eab3350` | 対象外 |
| `code/9755a1d/scripts/detector-eval/common.ts` | `製品リポジトリ 9755a1d:scripts/detector-eval/common.ts` | 取り出し | 7,042 | `dee99d00e263597732d880668ad8fa3c` | 対象外 |
| `code/9755a1d/scripts/detector-eval/probe2.ts` | `製品リポジトリ 9755a1d:scripts/detector-eval/probe2.ts` | 取り出し | 13,802 | `4d55a946437438fa5da68f1a1f75a8b9` | 対象外 |
| `code/9755a1d/scripts/detector-eval/prompts.ts` | `製品リポジトリ 9755a1d:scripts/detector-eval/prompts.ts` | 取り出し | 5,133 | `88255415d3d51b6c382dddcbb0ca33c8` | 対象外 |
| `code/9755a1d/scripts/detector-eval/providers/claude-cli.ts` | `製品リポジトリ 9755a1d:scripts/detector-eval/providers/claude-cli.ts` | 取り出し | 9,728 | `a30dbfa87bdd3f8ba4ed825e02466b94` | 対象外 |
| `code/9755a1d/scripts/detector-eval/providers/gemini.ts` | `製品リポジトリ 9755a1d:scripts/detector-eval/providers/gemini.ts` | 取り出し | 5,758 | `b1e5d1f3af82bf0ea2f44e7824771f95` | 対象外 |
| `code/9755a1d/scripts/detector-eval/samples.json` | `製品リポジトリ 9755a1d:scripts/detector-eval/samples.json` | 取り出し | 63,819 | `2c35e133481ea9ab17591346204195a3` | 対象外 |
| `code/9755a1d/scripts/detector-eval/samples.test.ts` | `製品リポジトリ 9755a1d:scripts/detector-eval/samples.test.ts` | 取り出し | 5,281 | `ee2b706152ffa9e5d37fd0bf86254f2f` | 対象外 |
| `code/9755a1d/scripts/detector-eval/types.ts` | `製品リポジトリ 9755a1d:scripts/detector-eval/types.ts` | 取り出し | 6,947 | `080e7a8c6fe2bb6c886b9c5a65e99a6a` | 対象外 |
| `code/b67dfd5/scripts/detector-eval/aggregate.test.ts` | `評価結果_20260716_v1ベースライン/コードスナップショット_b67dfd5/scripts/detector-eval/aggregate.test.ts` | 複写 | 2,898 | `544cac3f68e6fd3ce375492f11323d83` | 対象外 |
| `code/b67dfd5/scripts/detector-eval/aggregate.ts` | `評価結果_20260716_v1ベースライン/コードスナップショット_b67dfd5/scripts/detector-eval/aggregate.ts` | 複写 | 5,354 | `aa19372bc40e97134c269df34257aa83` | 対象外 |
| `code/b67dfd5/scripts/detector-eval/prompts.ts` | `評価結果_20260716_v1ベースライン/コードスナップショット_b67dfd5/scripts/detector-eval/prompts.ts` | 複写 | 4,371 | `db57403663d629a188f861589f807476` | 対象外 |
| `code/b67dfd5/scripts/detector-eval/providers/claude-cli.ts` | `評価結果_20260716_v1ベースライン/コードスナップショット_b67dfd5/scripts/detector-eval/providers/claude-cli.ts` | 複写 | 8,286 | `913ff18733fe0d531e5a43ede3cc943d` | 対象外 |
| `code/b67dfd5/scripts/detector-eval/providers/gemini.ts` | `評価結果_20260716_v1ベースライン/コードスナップショット_b67dfd5/scripts/detector-eval/providers/gemini.ts` | 複写 | 3,598 | `91cf076992a724452a971ca940cf605f` | 対象外 |
| `code/b67dfd5/scripts/detector-eval/run-eval.ts` | `評価結果_20260716_v1ベースライン/コードスナップショット_b67dfd5/scripts/detector-eval/run-eval.ts` | 複写 | 15,287 | `49d9ca4ce8ee3edf07c480e2139caee5` | 対象外 |
| `code/b67dfd5/scripts/detector-eval/samples.json` | `評価結果_20260716_v1ベースライン/コードスナップショット_b67dfd5/scripts/detector-eval/samples.json` | 複写 | 31,887 | `e205662d447213ba6bcc19002135aebf` | 対象外 |
| `code/b67dfd5/scripts/detector-eval/types.ts` | `評価結果_20260716_v1ベースライン/コードスナップショット_b67dfd5/scripts/detector-eval/types.ts` | 複写 | 4,829 | `468dede817de5c6b2c64cee8c415926b` | 対象外 |
| `code/b67dfd5/src/app/api/apps/pragmatic-error-correction/config.ts` | `評価結果_20260716_v1ベースライン/コードスナップショット_b67dfd5/src/app/api/apps/pragmatic-error-correction/config.ts` | 複写 | 4,694 | `0145c101e9069c19807461f768dfbada` | 対象外 |
| `code/b67dfd5/src/app/api/apps/pragmatic-error-correction/detector/schema.ts` | `評価結果_20260716_v1ベースライン/コードスナップショット_b67dfd5/src/app/api/apps/pragmatic-error-correction/detector/schema.ts` | 複写 | 3,153 | `485590fa285d77ba3e15c9086a005d00` | 対象外 |
| `code/b67dfd5/src/app/api/apps/pragmatic-error-correction/detector/validate.ts` | `評価結果_20260716_v1ベースライン/コードスナップショット_b67dfd5/src/app/api/apps/pragmatic-error-correction/detector/validate.ts` | 複写 | 7,820 | `f1063ba4adf0c9ff8e933beb40898293` | 対象外 |
| `code/b67dfd5/src/lib/ai/generate-structured.ts` | `評価結果_20260716_v1ベースライン/コードスナップショット_b67dfd5/src/lib/ai/generate-structured.ts` | 複写 | 2,321 | `47013ee6c745b05d12493658200fb0e8` | 対象外 |
| `code/b67dfd5/src/lib/ai/prompt-guard.ts` | `評価結果_20260716_v1ベースライン/コードスナップショット_b67dfd5/src/lib/ai/prompt-guard.ts` | 複写 | 2,518 | `b9ddb6e9266544d4e9c739c90ef8a618` | 対象外 |
| `code/b67dfd5/src/prompts/pragmatic-error-correction.ts` | `評価結果_20260716_v1ベースライン/コードスナップショット_b67dfd5/src/prompts/pragmatic-error-correction.ts` | 複写 | 7,730 | `b73166420ed6af1091539f56e2e06356` | 対象外 |
| `code/b67dfd5/src/prompts/pragmatic-error-detector.ts` | `評価結果_20260716_v1ベースライン/コードスナップショット_b67dfd5/src/prompts/pragmatic-error-detector.ts` | 複写 | 7,705 | `e86d89a6a8219d552c96959e9695e80d` | 対象外 |
| `dataset/JPFR-Base_v1.0.json` | `検証データセット/語用論失敗リスク検証_基本版_JPFR-Base/JPFR-Base_v1.0.json` | 複写 | 46,997 | `7ce0618fcec0eb20dd8c3f59526c8173` | 一致（表E-2） |
| `dataset/samples_v2.1.json` | `評価結果_20260716_v1ベースライン/samples_v2.1.json` | 複写 | 31,887 | `e205662d447213ba6bcc19002135aebf` | 一致（表E-2） |
| `dataset/samples_v3.2.0.json` | `評価結果_20260717_追加検証/samples_v3.2.0.json` | 複写 | 63,819 | `2c35e133481ea9ab17591346204195a3` | 一致（表E-2） |
| `prompts/プロンプト全文_v01_c01.md` | `評価結果_20260716_v1ベースライン/プロンプト全文_v01_c01.md` | 複写 | 17,483 | `85d189a45a5bc9b48faa7680b6bbff75` | 一致（表E-2） |
| `prompts/付録B_プロンプト全文.md` | `論文1_用論学会/実験記録/付録B_プロンプト全文.md` | 複写 | 33,079 | `e48294172e7d24ddb88c6611e73777b6` | 対象外 |
| `runs/exp1_main/claude_2026-07-16/results.csv` | `評価結果_20260716_v1ベースライン/claude-sonnet_full3条件/results.csv` | 複写 | 17,024 | `ff35eb96d9d39aa4141689fd29c53d06` | 対象外 |
| `runs/exp1_main/claude_2026-07-16/results.jsonl` | `評価結果_20260716_v1ベースライン/claude-sonnet_full3条件/results.jsonl` | 複写 | 200,885 | `5589f0343710982f452d002295d6c915` | 一致（表E-1） |
| `runs/exp1_main/claude_2026-07-16/summary.json` | `評価結果_20260716_v1ベースライン/claude-sonnet_full3条件/summary.json` | 複写 | 1,127 | `5c90b753511be9dc4fad011ad40abaf5` | 対象外 |
| `runs/exp1_main/claude_2026-07-17_h/results.csv` | `評価結果_20260717_追加検証/results/2026-07-17T10-23-58-248Z/results.csv` | 複写 | 5,331 | `d18b53a739f4fb2bb4a4a6524437aaaf` | 対象外 |
| `runs/exp1_main/claude_2026-07-17_h/results.jsonl` | `評価結果_20260717_追加検証/results/2026-07-17T10-23-58-248Z/results.jsonl` | 複写 | 69,476 | `a40f4def4fe318aef7773c95eea43024` | 一致（表E-1） |
| `runs/exp1_main/claude_2026-07-17_h/summary.json` | `評価結果_20260717_追加検証/results/2026-07-17T10-23-58-248Z/summary.json` | 複写 | 2,329 | `b55dcf7c3f0dacfe8ecf27d510dfe385` | 対象外 |
| `runs/exp1_main/gemini_2026-07-16/results.csv` | `評価結果_20260716_v1ベースライン/gemini_full3条件/results.csv` | 複写 | 16,507 | `121639b96433c3cd2a887fe136453aef` | 対象外 |
| `runs/exp1_main/gemini_2026-07-16/results.jsonl` | `評価結果_20260716_v1ベースライン/gemini_full3条件/results.jsonl` | 複写 | 138,504 | `a667973f0de78a7dcc92839558e4eeb9` | 一致（表E-1） |
| `runs/exp1_main/gemini_2026-07-16/summary.json` | `評価結果_20260716_v1ベースライン/gemini_full3条件/summary.json` | 複写 | 1,112 | `2038c2160526b9e69a3d4597e729716e` | 対象外 |
| `runs/exp1_main/gemini_2026-07-17_h/results.csv` | `評価結果_20260717_追加検証/results/2026-07-17T09-04-55-660Z/results.csv` | 複写 | 5,199 | `5722c1116d1f430cf05316c6132cc01a` | 対象外 |
| `runs/exp1_main/gemini_2026-07-17_h/results.jsonl` | `評価結果_20260717_追加検証/results/2026-07-17T09-04-55-660Z/results.jsonl` | 複写 | 43,793 | `0b4416a55ba51aa80bebcc149ec9ccff` | 一致（表E-1） |
| `runs/exp1_main/gemini_2026-07-17_h/summary.json` | `評価結果_20260717_追加検証/results/2026-07-17T09-04-55-660Z/summary.json` | 複写 | 2,317 | `a30dab06c4866e6246109b8c892b3960` | 対象外 |
| `runs/exp1_reference/claude_2026-07-17_rerun/results.csv` | `評価結果_20260717_追加検証/results/2026-07-17T10-40-43-542Z/results.csv` | 複写 | 6,443 | `e4d7d3d5f02a6d058ac3d38da9db72e0` | 対象外 |
| `runs/exp1_reference/claude_2026-07-17_rerun/results.jsonl` | `評価結果_20260717_追加検証/results/2026-07-17T10-40-43-542Z/results.jsonl` | 複写 | 55,972 | `aaed860f33b9403e4ca1dca9e0b01396` | 一致（表E-1） |
| `runs/exp1_reference/claude_2026-07-17_rerun/summary.json` | `評価結果_20260717_追加検証/results/2026-07-17T10-40-43-542Z/summary.json` | 複写 | 1,582 | `528c62e6f17b245fdedaf0d3268ddca0` | 対象外 |
| `runs/exp1_reference/gemini_2026-07-17_rerun/results.csv` | `評価結果_20260717_追加検証/results/2026-07-17T09-06-04-841Z/results.csv` | 複写 | 6,205 | `5b42796cfc98b65159be94bd235ea5c6` | 対象外 |
| `runs/exp1_reference/gemini_2026-07-17_rerun/results.jsonl` | `評価結果_20260717_追加検証/results/2026-07-17T09-06-04-841Z/results.jsonl` | 複写 | 36,828 | `ee313ee78326b1f59507204a857e3f1f` | 一致（表E-1） |
| `runs/exp1_reference/gemini_2026-07-17_rerun/summary.json` | `評価結果_20260717_追加検証/results/2026-07-17T09-06-04-841Z/summary.json` | 複写 | 1,578 | `be0fcc1298d54e544d82c70e38823d2e` | 対象外 |
| `runs/exp2_scene/claude_g01/results.csv` | `評価結果_20260717_追加検証/results/probe2-2026-07-17T12-09-48-804Z/results.csv` | 複写 | 3,161 | `b284c3184e12a44ec8f544a1d3670ea1` | 対象外 |
| `runs/exp2_scene/claude_g01/results.jsonl` | `評価結果_20260717_追加検証/results/probe2-2026-07-17T12-09-48-804Z/results.jsonl` | 複写 | 22,949 | `71647ef76866400c2099f0ec3b63d05c` | 一致（表E-1） |
| `runs/exp2_scene/claude_g01/summary.json` | `評価結果_20260717_追加検証/results/probe2-2026-07-17T12-09-48-804Z/summary.json` | 複写 | 1,933 | `6b49d73233b698d3572a5ce2abbc95f3` | 対象外 |
| `runs/exp2_scene/claude_g02/results.csv` | `評価結果_20260717_追加検証/results/probe2-2026-07-17T12-13-18-964Z/results.csv` | 複写 | 3,161 | `8fa7de22f6636afa798c95e6fa59ccda` | 対象外 |
| `runs/exp2_scene/claude_g02/results.jsonl` | `評価結果_20260717_追加検証/results/probe2-2026-07-17T12-13-18-964Z/results.jsonl` | 複写 | 23,782 | `a6fd8399550398769eca6b1f4b086236` | 一致（表E-1） |
| `runs/exp2_scene/claude_g02/summary.json` | `評価結果_20260717_追加検証/results/probe2-2026-07-17T12-13-18-964Z/summary.json` | 複写 | 1,931 | `c723c68bb1d0d3cedd38ce4e37d0e095` | 対象外 |
| `runs/exp2_scene/claude_g03/results.csv` | `評価結果_20260717_追加検証/results/probe2-2026-07-17T12-17-55-235Z/results.csv` | 複写 | 3,161 | `bacab592932aae659b52f361e6ce9fae` | 対象外 |
| `runs/exp2_scene/claude_g03/results.jsonl` | `評価結果_20260717_追加検証/results/probe2-2026-07-17T12-17-55-235Z/results.jsonl` | 複写 | 25,304 | `5f1872c94749ac43095528dafe39d8d6` | 一致（表E-1） |
| `runs/exp2_scene/claude_g03/summary.json` | `評価結果_20260717_追加検証/results/probe2-2026-07-17T12-17-55-235Z/summary.json` | 複写 | 1,969 | `4dd54eab8bec847c84af522f15584d0d` | 対象外 |
| `runs/exp2_scene/claude_g04/results.csv` | `評価結果_20260717_追加検証/results/probe2-2026-07-17T12-20-26-195Z/results.csv` | 複写 | 3,161 | `ac382fe1164434866cabbf8f7a243d5c` | 対象外 |
| `runs/exp2_scene/claude_g04/results.jsonl` | `評価結果_20260717_追加検証/results/probe2-2026-07-17T12-20-26-195Z/results.jsonl` | 複写 | 22,800 | `cf8d225356a87b39f4be67d4bd1cb9d8` | 一致（表E-1） |
| `runs/exp2_scene/claude_g04/summary.json` | `評価結果_20260717_追加検証/results/probe2-2026-07-17T12-20-26-195Z/summary.json` | 複写 | 1,933 | `9ab8dff2081efa5481a5741bb11be18c` | 対象外 |
| `runs/exp2_scene/claude_g05/results.csv` | `評価結果_20260717_追加検証/results/probe2-2026-07-17T12-24-48-531Z/results.csv` | 複写 | 3,221 | `e3db3e63801cb5f4440e40cea9aa1a85` | 対象外 |
| `runs/exp2_scene/claude_g05/results.jsonl` | `評価結果_20260717_追加検証/results/probe2-2026-07-17T12-24-48-531Z/results.jsonl` | 複写 | 24,414 | `d2fc4cc3491edbec59a42da6ed68a6b1` | 一致（表E-1） |
| `runs/exp2_scene/claude_g05/summary.json` | `評価結果_20260717_追加検証/results/probe2-2026-07-17T12-24-48-531Z/summary.json` | 複写 | 1,968 | `26c68f9cd6ff12c9020327a514892254` | 対象外 |
| `runs/exp2_scene/claude_g06/results.csv` | `評価結果_20260717_追加検証/results/probe2-2026-07-17T12-30-05-138Z/results.csv` | 複写 | 3,221 | `26dc4c71a310703fd2328a891104db84` | 対象外 |
| `runs/exp2_scene/claude_g06/results.jsonl` | `評価結果_20260717_追加検証/results/probe2-2026-07-17T12-30-05-138Z/results.jsonl` | 複写 | 24,345 | `3ef03cfb7fb80bd5a70dd48615c6873f` | 一致（表E-1） |
| `runs/exp2_scene/claude_g06/summary.json` | `評価結果_20260717_追加検証/results/probe2-2026-07-17T12-30-05-138Z/summary.json` | 複写 | 1,875 | `468a62766cf5b54761f79aaae4de0c80` | 対象外 |
| `runs/exp2_scene/claude_g07/results.csv` | `評価結果_20260717_追加検証/results/probe2-2026-07-17T12-35-26-431Z/results.csv` | 複写 | 3,221 | `f09341fdaa111a8970c39767a0cdbb1f` | 対象外 |
| `runs/exp2_scene/claude_g07/results.jsonl` | `評価結果_20260717_追加検証/results/probe2-2026-07-17T12-35-26-431Z/results.jsonl` | 複写 | 25,201 | `9a47c5d36d204e2d257dc383f217d9c1` | 一致（表E-1） |
| `runs/exp2_scene/claude_g07/summary.json` | `評価結果_20260717_追加検証/results/probe2-2026-07-17T12-35-26-431Z/summary.json` | 複写 | 1,933 | `5bcc84111511db45c608738f86da989b` | 対象外 |
| `runs/exp2_scene/claude_g08/results.csv` | `評価結果_20260717_追加検証/results/probe2-2026-07-17T12-37-59-537Z/results.csv` | 複写 | 3,221 | `73224f7bc07aa8d12396d0cf6f46a182` | 対象外 |
| `runs/exp2_scene/claude_g08/results.jsonl` | `評価結果_20260717_追加検証/results/probe2-2026-07-17T12-37-59-537Z/results.jsonl` | 複写 | 23,065 | `69fbc12b8542af1d357a98903e258a27` | 一致（表E-1） |
| `runs/exp2_scene/claude_g08/summary.json` | `評価結果_20260717_追加検証/results/probe2-2026-07-17T12-37-59-537Z/summary.json` | 複写 | 1,931 | `c98ef5da64eb5709facfca214bc8ce52` | 対象外 |
| `runs/exp2_scene/gemini_g01/results.csv` | `評価結果_20260717_追加検証/results/probe2-2026-07-17T10-20-18-211Z/results.csv` | 複写 | 3,061 | `35958b96a7730f6619d8ead05150edbe` | 対象外 |
| `runs/exp2_scene/gemini_g01/results.jsonl` | `評価結果_20260717_追加検証/results/probe2-2026-07-17T10-20-18-211Z/results.jsonl` | 複写 | 14,228 | `83352f26f3e66ab93b882d977a4072c9` | 一致（表E-1） |
| `runs/exp2_scene/gemini_g01/summary.json` | `評価結果_20260717_追加検証/results/probe2-2026-07-17T10-20-18-211Z/summary.json` | 複写 | 1,859 | `caf4b8f03f93de197e5d21c56798bd08` | 対象外 |
| `runs/exp2_scene/gemini_g02/results.csv` | `評価結果_20260717_追加検証/results/probe2-2026-07-17T10-20-44-508Z/results.csv` | 複写 | 3,061 | `a6418d0c50c1d57235a1c44901889b01` | 対象外 |
| `runs/exp2_scene/gemini_g02/results.jsonl` | `評価結果_20260717_追加検証/results/probe2-2026-07-17T10-20-44-508Z/results.jsonl` | 複写 | 14,408 | `22fe8deb4a515241adb9d961d6e29abc` | 一致（表E-1） |
| `runs/exp2_scene/gemini_g02/summary.json` | `評価結果_20260717_追加検証/results/probe2-2026-07-17T10-20-44-508Z/summary.json` | 複写 | 1,859 | `3c1669b11d22802b0c6a35234f377a20` | 対象外 |
| `runs/exp2_scene/gemini_g03/results.csv` | `評価結果_20260717_追加検証/results/probe2-2026-07-17T10-21-12-974Z/results.csv` | 複写 | 3,061 | `8b00190276e08094e2880cc5653c2a57` | 対象外 |
| `runs/exp2_scene/gemini_g03/results.jsonl` | `評価結果_20260717_追加検証/results/probe2-2026-07-17T10-21-12-974Z/results.jsonl` | 複写 | 16,448 | `302a87e17c91a5d581965ad0cf19ae71` | 一致（表E-1） |
| `runs/exp2_scene/gemini_g03/summary.json` | `評価結果_20260717_追加検証/results/probe2-2026-07-17T10-21-12-974Z/summary.json` | 複写 | 1,859 | `ecb88bbc2dbbf295dc7516ea9d95e38e` | 対象外 |
| `runs/exp2_scene/gemini_g04/results.csv` | `評価結果_20260717_追加検証/results/probe2-2026-07-17T10-21-40-913Z/results.csv` | 複写 | 3,061 | `aa477b901b8592550d59619929b5858b` | 対象外 |
| `runs/exp2_scene/gemini_g04/results.jsonl` | `評価結果_20260717_追加検証/results/probe2-2026-07-17T10-21-40-913Z/results.jsonl` | 複写 | 14,858 | `0889ae7240f0a2b9f74ae6e5c1707339` | 一致（表E-1） |
| `runs/exp2_scene/gemini_g04/summary.json` | `評価結果_20260717_追加検証/results/probe2-2026-07-17T10-21-40-913Z/summary.json` | 複写 | 1,917 | `bafe6c0f19c5eef9919b88759cececa5` | 対象外 |
| `runs/exp2_scene/gemini_g05/results.csv` | `評価結果_20260717_追加検証/results/probe2-2026-07-17T10-22-07-191Z/results.csv` | 複写 | 3,121 | `553dfd55d258b011791b84ac144b714c` | 対象外 |
| `runs/exp2_scene/gemini_g05/results.jsonl` | `評価結果_20260717_追加検証/results/probe2-2026-07-17T10-22-07-191Z/results.jsonl` | 複写 | 14,396 | `b8f08f74d34bd8758c87abefd4acc8fa` | 一致（表E-1） |
| `runs/exp2_scene/gemini_g05/summary.json` | `評価結果_20260717_追加検証/results/probe2-2026-07-17T10-22-07-191Z/summary.json` | 複写 | 1,859 | `d6b8f36907193353e922db0e9e915c23` | 対象外 |
| `runs/exp2_scene/gemini_g06/results.csv` | `評価結果_20260717_追加検証/results/probe2-2026-07-17T10-22-32-678Z/results.csv` | 複写 | 3,121 | `948594f49f712a209a83c0b6813fbfe7` | 対象外 |
| `runs/exp2_scene/gemini_g06/results.jsonl` | `評価結果_20260717_追加検証/results/probe2-2026-07-17T10-22-32-678Z/results.jsonl` | 複写 | 14,162 | `a0b50cbf324a9feb6c184798dd669e4d` | 一致（表E-1） |
| `runs/exp2_scene/gemini_g06/summary.json` | `評価結果_20260717_追加検証/results/probe2-2026-07-17T10-22-32-678Z/summary.json` | 複写 | 1,859 | `a35d1dc14e453cd63251dfd08bfb543f` | 対象外 |
| `runs/exp2_scene/gemini_g07/results.csv` | `評価結果_20260717_追加検証/results/probe2-2026-07-17T10-22-59-865Z/results.csv` | 複写 | 3,121 | `f9175a157752d5688b66d4ef7b97378d` | 対象外 |
| `runs/exp2_scene/gemini_g07/results.jsonl` | `評価結果_20260717_追加検証/results/probe2-2026-07-17T10-22-59-865Z/results.jsonl` | 複写 | 14,708 | `51e1a4caf26bb58074724ab8c609da45` | 一致（表E-1） |
| `runs/exp2_scene/gemini_g07/summary.json` | `評価結果_20260717_追加検証/results/probe2-2026-07-17T10-22-59-865Z/summary.json` | 複写 | 1,859 | `47c27f0a12e6e6c50f81585a3ecf2a40` | 対象外 |
| `runs/exp2_scene/gemini_g08/results.csv` | `評価結果_20260717_追加検証/results/probe2-2026-07-17T10-23-27-522Z/results.csv` | 複写 | 3,121 | `a8ca973fd23fab8e5c7d97188e98e6ce` | 対象外 |
| `runs/exp2_scene/gemini_g08/results.jsonl` | `評価結果_20260717_追加検証/results/probe2-2026-07-17T10-23-27-522Z/results.jsonl` | 複写 | 16,088 | `aac654a77701a499e5481b421766c725` | 一致（表E-1） |
| `runs/exp2_scene/gemini_g08/summary.json` | `評価結果_20260717_追加検証/results/probe2-2026-07-17T10-23-27-522Z/summary.json` | 複写 | 1,859 | `fb9d203d9b057fdbbb525d940c0fe89f` | 対象外 |
| `runs/supp_ablation/claude_merged/results.jsonl` | `評価結果_20260717_追加検証/merged/ablation-claude-merged/results.jsonl` | 複写 | 305,325 | `9aa07d8c62fd2b29547d7dcea900e628` | 一致（表E-1） |
| `runs/supp_ablation/claude_merged/summary.json` | `評価結果_20260717_追加検証/merged/ablation-claude-merged/summary.json` | 複写 | 8,238 | `d952ac984f44d49fc276975fe57f3241` | 対象外 |
| `runs/supp_ablation/claude_pre-merge/1/results.csv` | `評価結果_20260717_追加検証/results/ablation-2026-07-17T13-01-55-475Z/results.csv` | 複写 | 32,033 | `823224adb8ac37be8b349438feaf82f9` | 対象外 |
| `runs/supp_ablation/claude_pre-merge/1/results.jsonl` | `評価結果_20260717_追加検証/results/ablation-2026-07-17T13-01-55-475Z/results.jsonl` | 複写 | 162,361 | `23c9cb0d0ecb4b9018813c6d595bda85` | 一致（表E-1） |
| `runs/supp_ablation/claude_pre-merge/1/summary.json` | `評価結果_20260717_追加検証/results/ablation-2026-07-17T13-01-55-475Z/summary.json` | 複写 | 7,873 | `1e63bcab0f3a425cfb7d37a4cfe6e3a3` | 対象外 |
| `runs/supp_ablation/claude_pre-merge/2/results.csv` | `評価結果_20260717_追加検証/results/ablation-2026-07-17T14-50-11-632Z/results.csv` | 複写 | 3,658 | `e566bfe22f81caff535de7a31cf79423` | 対象外 |
| `runs/supp_ablation/claude_pre-merge/2/results.jsonl` | `評価結果_20260717_追加検証/results/ablation-2026-07-17T14-50-11-632Z/results.jsonl` | 複写 | 37,526 | `f9a39439da18bf31ece1faa3d6b005fe` | 一致（表E-1） |
| `runs/supp_ablation/claude_pre-merge/2/summary.json` | `評価結果_20260717_追加検証/results/ablation-2026-07-17T14-50-11-632Z/summary.json` | 複写 | 1,717 | `45605f559ca985ab9b30f818e7cc472a` | 対象外 |
| `runs/supp_ablation/claude_pre-merge/3/results.csv` | `評価結果_20260717_追加検証/results/ablation-2026-07-17T15-05-21-706Z/results.csv` | 複写 | 20,969 | `d90332b81af4609a8e21b9d14c1eb072` | 対象外 |
| `runs/supp_ablation/claude_pre-merge/3/results.jsonl` | `評価結果_20260717_追加検証/results/ablation-2026-07-17T15-05-21-706Z/results.jsonl` | 複写 | 178,273 | `7a6e5efb5d4d277072181c6c9b564020` | 一致（表E-1） |
| `runs/supp_ablation/claude_pre-merge/3/summary.json` | `評価結果_20260717_追加検証/results/ablation-2026-07-17T15-05-21-706Z/summary.json` | 複写 | 5,855 | `3cdb230f172be9886b1526b5ce485eb7` | 対象外 |
| `runs/supp_ablation/gemini/results.csv` | `評価結果_20260717_追加検証/results/ablation-2026-07-17T09-32-28-840Z/results.csv` | 複写 | 33,903 | `36bfc7f7581fee3f518466047731b961` | 対象外 |
| `runs/supp_ablation/gemini/results.jsonl` | `評価結果_20260717_追加検証/results/ablation-2026-07-17T09-32-28-840Z/results.jsonl` | 複写 | 205,400 | `9b9cd6117d8bc077b77218807638bebc` | 一致（表E-1） |
| `runs/supp_ablation/gemini/summary.json` | `評価結果_20260717_追加検証/results/ablation-2026-07-17T09-32-28-840Z/summary.json` | 複写 | 9,347 | `080cdd324451fb0a7eb43a1659529adf` | 対象外 |
| `scripts/43_追加集計.py` | `論文1_用論学会/43_追加集計.py` | 変換 | 20,302 | `e1fa263f436f4c2e28d0776dd238e932` | 対象外（変換。元の md5 `4a9dede8f08aaf0d8ccf6e919919b7b6`） |
| `scripts/47_実例候補_抽出.py` | `論文1_用論学会/47_実例候補_抽出.py` | 変換 | 14,748 | `97fe344d1543760969e4dd0f92593b3a` | 対象外（変換。元の md5 `31206345e30cddecf67fc96e3145e575`） |
| `scripts/60_数え直し.py` | `論文1_用論学会/60_数え直し.py` | 変換 | 25,420 | `0f4b916079fc90177990f14b72abd794` | 対象外（変換。元の md5 `dd58d82851ee8b57c9aa259130ee9e25`） |
| `scripts/集計.py` | `論文1_用論学会/実験記録/scripts/集計.py` | 変換 | 42,298 | `b02357d24267a8429aed4c1e3364049b` | 対象外（変換。元の md5 `822cf85d7585fc286884219c220169e2`） |
| `tables/00_一覧.md` | `論文1_用論学会/実験記録/00_一覧.md` | 複写 | 23,720 | `07c26f00f9b8cfd0a2ccddb5192ca114` | 対象外 |
| `tables/付録A_データと区分.md` | `論文1_用論学会/実験記録/付録A_データと区分.md` | 複写 | 41,705 | `0898843bdb0a86d2e580a0522e90d575` | 対象外 |
| `tables/付録C_結果の表.md` | `論文1_用論学会/実験記録/付録C_結果の表.md` | 複写 | 53,269 | `ca221f867e227274fcb3d44fa28786ae` | 対象外 |
| `tables/付録D_用語と内部名の対応.md` | `論文1_用論学会/実験記録/付録D_用語と内部名の対応.md` | 複写 | 9,222 | `664e6f81a2cff883d8dab0fce87f6284` | 対象外 |
| `tables/付録E_生データの所在とmd5.md` | `論文1_用論学会/実験記録/付録E_生データの所在とmd5.md` | 複写 | 12,562 | `c7da37dd58a0b4e6f6165acf4b8ea720` | 対象外 |

## 3. 変換（集計スクリプトのパスの対応表）

- 集計の論理は変えていない。直したのは、生データを読む場所と、表に書くパスの名前と、付録E の扱いだけである。

| ファイル | 番号 | 何を直したか | どこを直したか | 元の md5 | 変換後の md5 |
|---|---|---|---|---|---|
| `scripts/43_追加集計.py` | 1 | パスの対応表：研究フォルダの場所を、このリポジトリの場所に置き換える。表に書く名前は元のまま | 17行目からの 3行を 42行に置き換えた | `4a9dede8f08aaf0d8ccf6e919919b7b6` | `e1fa263f436f4c2e28d0776dd238e932` |
| `scripts/43_追加集計.py` | 2 | パスの対応表：7/16 の実行 | 正規表現 `\bB / "([^"]+)"` を 2か所置き換えた | `4a9dede8f08aaf0d8ccf6e919919b7b6` | `e1fa263f436f4c2e28d0776dd238e932` |
| `scripts/43_追加集計.py` | 3 | パスの対応表：7/17 の実行 | 正規表現 `\bA / "(results|merged)" / "([^"]+)"` を 6か所置き換えた | `4a9dede8f08aaf0d8ccf6e919919b7b6` | `e1fa263f436f4c2e28d0776dd238e932` |
| `scripts/43_追加集計.py` | 4 | パスの対応表：検証セット | 正規表現 `\bA / "(samples_v3\.2\.0\.json)"` を 1か所置き換えた | `4a9dede8f08aaf0d8ccf6e919919b7b6` | `e1fa263f436f4c2e28d0776dd238e932` |
| `scripts/43_追加集計.py` | 5 | 表に書くパス：元の名前を返す | 87行目からの 1行を 1行に置き換えた | `4a9dede8f08aaf0d8ccf6e919919b7b6` | `e1fa263f436f4c2e28d0776dd238e932` |
| `scripts/43_追加集計.py` | 6 | 場面の説明を変えた比較の16実行を、対応表から読む | 370行目からの 1行を 1行に置き換えた | `4a9dede8f08aaf0d8ccf6e919919b7b6` | `e1fa263f436f4c2e28d0776dd238e932` |
| `scripts/43_追加集計.py` | 7 | 出典の行：元の名前で書く | 420行目からの 1行を 1行に置き換えた | `4a9dede8f08aaf0d8ccf6e919919b7b6` | `e1fa263f436f4c2e28d0776dd238e932` |
| `scripts/47_実例候補_抽出.py` | 1 | パスの対応表：研究フォルダの場所を、このリポジトリの場所に置き換える。表に書く名前は元のまま | 16行目からの 3行を 21行に置き換えた | `31206345e30cddecf67fc96e3145e575` | `97fe344d1543760969e4dd0f92593b3a` |
| `scripts/47_実例候補_抽出.py` | 2 | パスの対応表：7/16 の実行 | 正規表現 `\bB / "([^"]+)"` を 2か所置き換えた | `31206345e30cddecf67fc96e3145e575` | `97fe344d1543760969e4dd0f92593b3a` |
| `scripts/47_実例候補_抽出.py` | 3 | パスの対応表：7/17 の実行 | 正規表現 `\bA / "(results|merged)" / "([^"]+)"` を 6か所置き換えた | `31206345e30cddecf67fc96e3145e575` | `97fe344d1543760969e4dd0f92593b3a` |
| `scripts/47_実例候補_抽出.py` | 4 | パスの対応表：検証セット | 正規表現 `\bA / "(samples_v3\.2\.0\.json)"` を 1か所置き換えた | `31206345e30cddecf67fc96e3145e575` | `97fe344d1543760969e4dd0f92593b3a` |
| `scripts/47_実例候補_抽出.py` | 5 | 表に書くパス：元の名前を返す | 62行目からの 1行を 1行に置き換えた | `31206345e30cddecf67fc96e3145e575` | `97fe344d1543760969e4dd0f92593b3a` |
| `scripts/60_数え直し.py` | 1 | 場面の説明を変えた比較の16実行を、43_ の対応表から読む | 200行目からの 1行を 1行に置き換えた | `dd58d82851ee8b57c9aa259130ee9e25` | `0f4b916079fc90177990f14b72abd794` |
| `scripts/集計.py` | 1 | 説明文：公開用の変更を書く | 4行目からの 3行を 7行に置き換えた | `822cf85d7585fc286884219c220169e2` | `b02357d24267a8429aed4c1e3364049b` |
| `scripts/集計.py` | 2 | パスの対応表：このリポジトリの構成に合わせる | 27行目からの 7行を 4行に置き換えた | `822cf85d7585fc286884219c220169e2` | `b02357d24267a8429aed4c1e3364049b` |
| `scripts/集計.py` | 3 | パスの対応表：検証セットは 43_ の対応表から読む | 42行目からの 1行を 2行に置き換えた | `822cf85d7585fc286884219c220169e2` | `b02357d24267a8429aed4c1e3364049b` |
| `scripts/集計.py` | 4 | 表に書くパス：元の名前を返す（43_ の対応表を引く） | 79行目からの 1行を 1行に置き換えた | `822cf85d7585fc286884219c220169e2` | `b02357d24267a8429aed4c1e3364049b` |
| `scripts/集計.py` | 5 | 場面の説明を変えた比較の16実行を、対応表から読む | 580行目からの 1行を 1行に置き換えた | `822cf85d7585fc286884219c220169e2` | `b02357d24267a8429aed4c1e3364049b` |
| `scripts/集計.py` | 6 | 付録E：作り直さず、md5 の照合に置き換える | 644行目〜720行目の 77行を 13行に置き換えた | `822cf85d7585fc286884219c220169e2` | `b02357d24267a8429aed4c1e3364049b` |
| `scripts/集計.py` | 7 | 出力：付録A・C を作り直し、付録E は照合の結果を出す | 658行目からの 9行を 13行に置き換えた | `822cf85d7585fc286884219c220169e2` | `b02357d24267a8429aed4c1e3364049b` |
