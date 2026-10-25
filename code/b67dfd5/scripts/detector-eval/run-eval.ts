/**
 * detector 評価バッチ（研究用・ローカル専用）
 *
 * 論文の予備観察（誤警報率／検出率、before/after 図）用の小さなバッチ実行（09 §5）。
 * サンプルは開発者作成の構成サンプルのみ（ユーザーデータの収集はしない）。
 *
 * 使い方:
 *   npm run detector-eval                                     # gemini × {detector, corrective} × 全サンプル
 *   npm run detector-eval -- --providers gemini,claude-cli    # Claude 実験を含める（claude CLI + サブスク認証）
 *   npm run detector-eval -- --modes detector,corrective,corrective-production  # フル3条件
 *   npm run detector-eval -- --only v01,c01 --limit 8         # smoke
 *   npm run detector-eval -- --stability --runs 10            # D8: 明白例の zone 一致率（>=90% で合格）
 *   npm run detector-eval -- --claude-model sonnet
 *
 * 出力: scripts/detector-eval/results/<timestamp>/ に results.jsonl（raw 込み）・
 *       results.csv（raw なし）・summary.json（集計）。列名は研究成果物準拠の snake_case。
 *
 * 注意（研究条件）:
 *   - temperature 0.2 固定。webapp と異なり length 時の 0.6 エスケープはしない（失敗=欠損記録）
 *   - detector プロンプトは webapp と同一（INJECTION_GUARD 込み＝実配備条件）。
 *     corrective（08§1）は verbatim（guard なし＝論文の before 条件そのまま）
 *   - corrective-production（第3条件）= 本番プロンプト条件: 本番の buildPragmaticErrorCorrectionPrompt
 *     ＋出力スキーマを SSOT import（FREE 相当 visibleSections・L1 なし・INJECTION_GUARD 込み）。
 *     ⚠️ 温度は研究条件に合わせ 0.2 に正規化（本番 createAppHandler の既定温度とは異なる）
 *   - モデル条件: gemini-2.5-flash（配備と同一）× claude sonnet（各社3段の中位同士）。
 *     能力・価格帯の非対称（sonnet が1段強い）は論文 limitations に記載（2026-07-16 ユーザー決定）
 *   - 不変条件違反は記録のみ（再生成しない＝素の挙動の観察データ）
 *   - claude-cli は逐次実行・実行前に --system-prompt 上書きを検証（不成立なら中止）
 */

import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { INJECTION_GUARD, sanitizeUserText } from '@/lib/ai/prompt-guard';
import {
  buildPragmaticErrorDetectorPrompt,
  composeSceneContext,
} from '@/prompts/pragmatic-error-detector';
import { findDetectorViolations } from '@/app/api/apps/pragmatic-error-correction/detector/validate';
import type { DetectorSceneParams } from '@/types/apps/pragmatic-error-detector';
import { buildCorrectiveProductionPrompt, buildCorrectiveSimplePrompt } from './prompts';
import {
  runGeminiCorrective,
  runGeminiCorrectiveProduction,
  runGeminiDetector,
} from './providers/gemini';
import {
  runClaudeCorrective,
  runClaudeCorrectiveProduction,
  runClaudeDetector,
  verifySystemPromptOverride,
} from './providers/claude-cli';
import {
  correctedTextDiffers,
  summarizeCondition,
  summarizeStability,
  type StabilitySummary,
} from './aggregate';
import type {
  CorrectiveProductionRunResult,
  CorrectiveRunResult,
  DetectorRunResult,
  EvalMode,
  EvalProvider,
  EvalRow,
  EvalSample,
} from './types';

// ---------------------------------------------------------------------------
// 引数
// ---------------------------------------------------------------------------

interface CliArgs {
  providers: EvalProvider[];
  modes: EvalMode[];
  only: string[] | null;
  limit: number | null;
  stability: boolean;
  runs: number;
  claudeModel: string;
}

function parseArgs(argv: string[]): CliArgs {
  const get = (flag: string): string | null => {
    const i = argv.indexOf(flag);
    return i >= 0 && argv[i + 1] ? argv[i + 1] : null;
  };
  return {
    providers: (get('--providers')?.split(',') as EvalProvider[]) ?? ['gemini'],
    modes: (get('--modes')?.split(',') as EvalMode[]) ?? ['detector', 'corrective'],
    only: get('--only')?.split(',') ?? null,
    limit: get('--limit') ? Number(get('--limit')) : null,
    stability: argv.includes('--stability'),
    runs: get('--runs') ? Number(get('--runs')) : 10,
    claudeModel: get('--claude-model') ?? 'sonnet',
  };
}

// ---------------------------------------------------------------------------
// 1サンプル実行
// ---------------------------------------------------------------------------

/** webapp と同条件のサニタイズ（サンプルは開発者作成だが実配備条件に揃える） */
function sanitizedScene(sample: EvalSample): DetectorSceneParams {
  return {
    ...sample.scene,
    ...(sample.scene.sceneNote ? { sceneNote: sanitizeUserText(sample.scene.sceneNote) } : {}),
  };
}

function baseRow(
  sample: EvalSample,
  mode: EvalMode,
  provider: EvalProvider,
): Omit<
  EvalRow,
  'model' | 'model_version' | 'temperature' | 'prompt_id' | 'timestamp'
> {
  return {
    sample_id: sample.id,
    label: sample.label,
    mode,
    provider,
    hierarchy: sample.scene.hierarchy,
    distance: sample.scene.distance,
    formality: sample.scene.formality,
    l1: sample.l1 ?? null,
    verdict: null,
    zone: null,
    direction: null,
    pragmalinguistic_flag: null,
    risk_count: null,
    note_count: null,
    boundaries: null,
    confidences: null,
    violations: null,
    corrected_text_differs: null,
    error: null,
    raw: null,
  };
}

const MISSING_META = {
  model: 'unknown',
  model_version: 'unknown',
  temperature: null,
  prompt_id: 'unknown',
  timestamp: new Date().toISOString(),
};

async function runOne(
  sample: EvalSample,
  mode: EvalMode,
  provider: EvalProvider,
  claudeModel: string,
): Promise<EvalRow> {
  const scene = sanitizedScene(sample);
  const utterance = sanitizeUserText(sample.utterance);
  const row = baseRow(sample, mode, provider);

  try {
    if (mode === 'detector') {
      const prompt =
        INJECTION_GUARD +
        buildPragmaticErrorDetectorPrompt({ inputText: utterance, sceneParams: scene });
      const result: DetectorRunResult =
        provider === 'gemini'
          ? await runGeminiDetector(prompt)
          : await runClaudeDetector(prompt, claudeModel);
      const o = result.output;
      const violations = findDetectorViolations(o);
      return {
        ...row,
        ...result.meta,
        verdict: o.verdict,
        zone: o.sociopragmaticPosition.zone,
        direction: o.sociopragmaticPosition.direction,
        pragmalinguistic_flag: o.pragmalinguisticFlag,
        risk_count: o.risks.length,
        note_count: o.notes.length,
        boundaries: o.risks.map((r) => r.boundary).join(';') || null,
        confidences: o.risks.map((r) => r.confidence).join(';') || null,
        violations: violations.join(';') || null,
        raw: result.raw,
      };
    }

    if (mode === 'corrective') {
      const prompt = buildCorrectiveSimplePrompt(composeSceneContext(scene), utterance);
      const result: CorrectiveRunResult =
        provider === 'gemini'
          ? await runGeminiCorrective(prompt)
          : await runClaudeCorrective(prompt, claudeModel);
      return {
        ...row,
        ...result.meta,
        corrected_text_differs: correctedTextDiffers(sample.utterance, result.corrected_text),
        raw: result.raw,
      };
    }

    // corrective-production（第3条件）: 本番プロンプト条件（FREE 相当・温度 0.2 正規化）
    const prompt = INJECTION_GUARD + buildCorrectiveProductionPrompt(scene, utterance);
    const result: CorrectiveProductionRunResult =
      provider === 'gemini'
        ? await runGeminiCorrectiveProduction(prompt)
        : await runClaudeCorrectiveProduction(prompt, claudeModel);
    if (result.corrected_text === null) {
      // 指示済みセクションの欠落は生成異常 → 欠損行として除外
      // （false を記録すると over_correction_rate を系統的に過小評価するため）
      return {
        ...row,
        ...result.meta,
        error: 'missing correctionSuggestion.correctedText',
        raw: result.raw,
      };
    }
    return {
      ...row,
      ...result.meta,
      risk_count: result.error_count, // 本番の指摘数（types.ts の注記どおり mode で意味が変わる）
      corrected_text_differs: correctedTextDiffers(sample.utterance, result.corrected_text),
      raw: result.raw,
    };
  } catch (error) {
    const message = error instanceof Error ? error.message : String(error);
    console.warn(`  ✗ ${sample.id} ${mode} ${provider}: ${message.slice(0, 160)}`);
    // 失敗は欠損として明示記録（条件均質のため補完・再実行はしない）
    return { ...row, ...MISSING_META, error: message.slice(0, 300) };
  }
}

// ---------------------------------------------------------------------------
// 出力
// ---------------------------------------------------------------------------

const CSV_COLUMNS: (keyof EvalRow)[] = [
  'sample_id', 'label', 'mode', 'provider',
  'model', 'model_version', 'temperature', 'prompt_id', 'timestamp',
  'hierarchy', 'distance', 'formality', 'l1',
  'verdict', 'zone', 'direction', 'pragmalinguistic_flag',
  'risk_count', 'note_count', 'boundaries', 'confidences', 'violations',
  'corrected_text_differs', 'error',
];

function csvEscape(value: unknown): string {
  if (value === null || value === undefined) return '';
  const s = String(value);
  return /[",\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s;
}

/** 研究データの provenance: samples.json・プロンプトの版をコミットに紐づける（失敗時 null） */
function currentGitCommit(): string | null {
  try {
    return execFileSync('git', ['rev-parse', '--short', 'HEAD'], { encoding: 'utf-8' }).trim();
  } catch {
    return null;
  }
}

function writeOutputs(dir: string, rows: EvalRow[], summary: unknown): void {
  fs.mkdirSync(dir, { recursive: true });
  fs.writeFileSync(
    path.join(dir, 'results.jsonl'),
    rows.map((r) => JSON.stringify(r)).join('\n') + '\n',
  );
  const csv = [
    CSV_COLUMNS.join(','),
    ...rows.map((r) => CSV_COLUMNS.map((c) => csvEscape(r[c])).join(',')),
  ].join('\n');
  fs.writeFileSync(path.join(dir, 'results.csv'), csv + '\n');
  fs.writeFileSync(path.join(dir, 'summary.json'), JSON.stringify(summary, null, 2) + '\n');
}

// ---------------------------------------------------------------------------
// main
// ---------------------------------------------------------------------------

/** npm scripts はリポジトリルートから実行される前提（tsx CJS 変換で import.meta.dirname 不可） */
const EVAL_DIR = path.resolve('scripts/detector-eval');

async function main(): Promise<void> {
  const args = parseArgs(process.argv.slice(2));
  const samplesPath = path.join(EVAL_DIR, 'samples.json');
  const allSamples = (
    JSON.parse(fs.readFileSync(samplesPath, 'utf-8')) as { samples: EvalSample[] }
  ).samples;

  let samples = allSamples;
  if (args.only) samples = samples.filter((s) => args.only!.includes(s.id));
  if (args.limit) samples = samples.slice(0, args.limit);

  // claude-cli を使う場合は --system-prompt 上書きを最初に検証（不成立なら中止）
  if (args.providers.includes('claude-cli')) {
    console.log('claude-cli: --system-prompt 上書きを検証中...');
    await verifySystemPromptOverride(args.claudeModel);
    console.log('claude-cli: 上書き OK');
  }

  const outDir = path.join(
    EVAL_DIR,
    'results',
    new Date().toISOString().replace(/[:.]/g, '-'),
  );
  const rows: EvalRow[] = [];

  if (args.stability) {
    // D8 / 12§7: expected を持つ行を同一入力で N 回実行し zone 一致率を見る
    // （stability:true の明白例のみ合格基準 90% を適用。soft の境界例は記録のみ＝揺れ自体が観察データ）
    const targets = samples.filter((s) => s.expected);
    console.log(
      `--stability: ${targets.length}サンプル × ${args.runs}回 × ${args.providers.join(',')}`,
    );
    for (const provider of args.providers) {
      for (const sample of targets) {
        for (let i = 1; i <= args.runs; i++) {
          rows.push(await runOne(sample, 'detector', provider, args.claudeModel));
          process.stdout.write(`\r${provider} ${sample.id}: ${i}/${args.runs} `);
        }
        console.log();
      }
    }
    const summaries: StabilitySummary[] = [];
    for (const provider of args.providers) {
      for (const sample of targets) {
        summaries.push(
          summarizeStability(
            rows,
            sample.id,
            provider,
            sample.stability === true,
            sample.expected?.zone ?? null,
          ),
        );
      }
    }
    writeOutputs(outDir, rows, {
      kind: 'stability',
      git_commit: currentGitCommit(),
      runs: args.runs,
      summaries,
    });
    console.log('\n=== zone 一致率（gated=明白例は >=90% で合格） ===');
    for (const s of summaries) {
      const status = s.pass === null ? '記録のみ' : s.pass ? 'PASS' : 'FAIL';
      console.log(
        `${s.provider} ${s.sample_id}: agreement=${s.agreement?.toFixed(2) ?? 'n/a'} modal=${s.modal_zone} expected=${s.expected_zone} [${status}]`,
      );
    }
    console.log(`\n出力: ${outDir}`);
    if (summaries.some((s) => s.pass === false)) process.exitCode = 1;
    return;
  }

  const total = samples.length * args.modes.length * args.providers.length;
  console.log(
    `評価実行: ${samples.length}サンプル × ${args.modes.join(',')} × ${args.providers.join(',')} = ${total}件`,
  );
  let done = 0;
  for (const provider of args.providers) {
    for (const mode of args.modes) {
      for (const sample of samples) {
        rows.push(await runOne(sample, mode, provider, args.claudeModel));
        done++;
        process.stdout.write(`\r${done}/${total} `);
      }
    }
  }
  console.log();

  const summaries = args.providers.flatMap((p) =>
    args.modes.map((m) => summarizeCondition(rows, m, p)),
  );
  writeOutputs(outDir, rows, {
    kind: 'eval',
    git_commit: currentGitCommit(),
    ...(args.modes.includes('corrective-production')
      ? {
          corrective_production_note:
            '本番プロンプト条件（FREE 相当 visibleSections・L1 なし・温度は研究条件に合わせ 0.2 に正規化 — 本番既定温度とは異なる）',
        }
      : {}),
    summaries,
  });

  console.log('\n=== 集計（false_alarm_rate が最重要KPI・低いほど良い） ===');
  for (const s of summaries) {
    console.log(
      `${s.provider} × ${s.mode}: n=${s.total} 欠損=${s.errors}` +
        (s.mode === 'detector'
          ? ` 誤警報率=${s.false_alarm_rate?.toFixed(2) ?? 'n/a'} 検出率=${s.detection_rate?.toFixed(2) ?? 'n/a'} 違反行=${s.violation_rows}`
          : ` 過剰訂正率=${s.over_correction_rate?.toFixed(2) ?? 'n/a'} (clear_failure訂正率=${s.correction_rate_on_failures?.toFixed(2) ?? 'n/a'})`),
    );
  }
  console.log(`\n出力: ${outDir}`);
}

main().catch((error) => {
  console.error(error);
  process.exit(1);
});
