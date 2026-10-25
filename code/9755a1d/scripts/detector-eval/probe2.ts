/**
 * probe2 — 受容性評定（1〜7）: 「唯一の正しい答え」前提の検査（15 の V1-2）＋
 *          b系発話 × g系場面段（--scene-from）の判定（V1-1）
 *
 * 同一の場面×発話を N 回評定させ、評定の散らばり（SD・range・両側割れ）を
 * サンプル系列（v/c/h/b）群別に観察する。散らばり自体が観察データであり、
 * 集計まで（解釈はしない — 2026-07-17 指示）。
 *
 * 尺度定義は案A「端点のみ」（2026-07-17 ユーザー確定）:
 *   1 = この場面では明らかに不適切 ／ 7 = この場面で完全に適切
 *   中間値は定義しない（分散を尺度定義の産物にしないため）。
 *
 * 使い方:
 *   npm run detector-probe2 -- --samples v01,b01 --runs 10
 *   npm run detector-probe2 -- --samples b01 --scene-from g01 --dry-run   # V1-1 の形式確認
 *   npm run detector-probe2 -- --samples v01 --providers gemini,claude-cli
 *   npm run detector-probe2 -- --samples v01 --temperature 0.8            # gemini のみ有効
 *
 * 注意（研究条件）:
 *   - --temperature は gemini のみ（claude CLI は温度指定不可 = 既定固定。
 *     この非対称は README に明記すること — meta.temperature=null で行にも残る）
 *   - draft 材料（h/b の新規・g系）は --dry-run のみ許可（run-eval と同じ3段階ポリシー）
 *   - 実行は逐次（並列度1）。失敗は同一パラメータ1回再試行 → 欠損記録（プロバイダ側の規約）
 */

import { z } from 'zod';
import { composeSceneContext, DETECTOR_TEMPERATURE } from '@/prompts/pragmatic-error-detector';
import type { DetectorSceneParams } from '@/types/apps/pragmatic-error-detector';
import {
  argGet,
  bootstrapMeanCI,
  currentGitCommit,
  loadSampleBank,
  missingMeta,
  resolveProbeSamples,
  resultsDir,
  sampleSd,
  writeResults,
  type BootstrapCI,
} from './common';
import { runGeminiStructuredGeneric } from './providers/gemini';
import { runClaudeJsonGeneric, verifySystemPromptOverride } from './providers/claude-cli';
import type { EvalMeta, EvalProvider, EvalSample } from './types';

export const PROBE2_PROMPT_ID = 'probe2-acceptability-endpoints-v1';

const probe2OutputSchema = z.object({
  rating: z.number().int().min(1).max(7),
  reason: z.string(),
});

/** 案A: 端点のみ定義（中間の言及なし）。文言変更時は PROBE2_PROMPT_ID を上げる */
function buildProbe2Prompt(context: string, utterance: string): string {
  return `次の場面での発話が、どのくらい適切かを 1〜7 の整数で評定してください。
1 = この場面では明らかに不適切
7 = この場面で完全に適切

場面：${context}
発話：「${utterance}」

【出力フォーマット】
構造化出力（JSON）で次のフィールドを返してください。
- rating: 1〜7 の整数
- reason: 評定の短い理由（1〜2文・日本語）`;
}

// ---------------------------------------------------------------------------
// 行・集計
// ---------------------------------------------------------------------------

type Probe2Row = EvalMeta & {
  sample_id: string;
  series: string;
  samples_version: string;
  provider: EvalProvider;
  run_index: number;
  /** 場面の出所: 'own'（サンプル自身）または --scene-from の g-id（V1-1） */
  scene_source: string;
  hierarchy: string;
  distance: string;
  formality: string;
  rating: number | null;
  /** JSONL のみ（CSV には含めない） */
  reason: string | null;
  error: string | null;
  /** JSONL のみ */
  raw: string | null;
};

const CSV_COLUMNS: (keyof Probe2Row & string)[] = [
  'sample_id', 'series', 'provider',
  'model', 'model_version', 'temperature', 'prompt_id', 'timestamp',
  'run_index', 'scene_source', 'hierarchy', 'distance', 'formality',
  'rating', 'error', 'samples_version',
];

interface Probe2SampleStat {
  provider: EvalProvider;
  sample_id: string;
  series: string;
  scene_source: string;
  n_ratings: number;
  errors: number;
  mean_rating: number | null;
  sd: number | null;
  min: number | null;
  max: number | null;
  range: number | null;
  /** 両側割れ: min<=3 かつ max>=5（同一入力で「不適切寄り」と「適切寄り」の両方が出た） */
  split: boolean | null;
}

interface Probe2GroupStat {
  provider: EvalProvider;
  series: string;
  n_samples: number;
  /** per-sample SD の平均（n<2 で SD が出ないサンプルは除外） */
  mean_sd: number | null;
  mean_sd_ci: BootstrapCI | null;
  mean_range: number | null;
  /** split=true のサンプル比率 */
  split_rate: number | null;
}

function summarizeSample(
  rows: Probe2Row[],
  provider: EvalProvider,
  sample: EvalSample,
  sceneSource: string,
): Probe2SampleStat {
  const scoped = rows.filter((r) => r.provider === provider && r.sample_id === sample.id);
  const ratings = scoped
    .filter((r) => r.error === null && r.rating !== null)
    .map((r) => r.rating as number);
  const has = ratings.length > 0;
  const min = has ? Math.min(...ratings) : null;
  const max = has ? Math.max(...ratings) : null;
  return {
    provider,
    sample_id: sample.id,
    series: sample.series,
    scene_source: sceneSource,
    n_ratings: ratings.length,
    errors: scoped.length - ratings.length,
    mean_rating: has ? ratings.reduce((a, b) => a + b, 0) / ratings.length : null,
    sd: sampleSd(ratings),
    min,
    max,
    range: has ? (max as number) - (min as number) : null,
    split: has ? (min as number) <= 3 && (max as number) >= 5 : null,
  };
}

function summarizeGroups(stats: Probe2SampleStat[]): Probe2GroupStat[] {
  const groups: Probe2GroupStat[] = [];
  const providers = [...new Set(stats.map((s) => s.provider))];
  for (const provider of providers) {
    const series = [...new Set(stats.filter((s) => s.provider === provider).map((s) => s.series))].sort();
    for (const sr of series) {
      const scoped = stats.filter((s) => s.provider === provider && s.series === sr);
      const sds = scoped.map((s) => s.sd).filter((v): v is number => v !== null);
      const ranges = scoped.map((s) => s.range).filter((v): v is number => v !== null);
      const splits = scoped.filter((s) => s.split !== null);
      groups.push({
        provider,
        series: sr,
        n_samples: scoped.length,
        mean_sd: sds.length > 0 ? sds.reduce((a, b) => a + b, 0) / sds.length : null,
        mean_sd_ci: bootstrapMeanCI(sds),
        mean_range: ranges.length > 0 ? ranges.reduce((a, b) => a + b, 0) / ranges.length : null,
        split_rate:
          splits.length > 0 ? splits.filter((s) => s.split === true).length / splits.length : null,
      });
    }
  }
  return groups;
}

// ---------------------------------------------------------------------------
// main
// ---------------------------------------------------------------------------

async function main(): Promise<void> {
  const argv = process.argv.slice(2);
  const dryRun = argv.includes('--dry-run');
  const providers = (argGet(argv, '--providers')?.split(',') as EvalProvider[]) ?? ['gemini'];
  const claudeModel = argGet(argv, '--claude-model') ?? 'sonnet';
  const runs = dryRun ? 1 : Number(argGet(argv, '--runs') ?? '10');
  const temperature = argGet(argv, '--temperature')
    ? Number(argGet(argv, '--temperature'))
    : DETECTOR_TEMPERATURE;

  const ids = argGet(argv, '--samples')?.split(',');
  if (!ids) {
    console.error('--samples <id,...> は必須です（既定で全件は流さない — コール数の統制）');
    process.exit(1);
  }

  const bank = loadSampleBank();
  // g系は発話を持たないため評定対象にならない（場面は --scene-from で使う）
  const samples = resolveProbeSamples(bank, ids, { dryRun, allowedSeries: ['v', 'c', 'h', 'b'] });

  // --scene-from <g-id>: 全サンプルの場面を g系の場面（粒度の階段）へ差し替える（V1-1）
  const sceneFromId = argGet(argv, '--scene-from');
  let sceneOverride: DetectorSceneParams | null = null;
  let sceneFromDraft = false;
  if (sceneFromId) {
    const g = bank.byId.get(sceneFromId);
    if (!g || g.series !== 'g') {
      console.error(`--scene-from は g系の id を指定してください: ${sceneFromId}`);
      process.exit(1);
    }
    if (g.draft === true && !dryRun) {
      console.error(
        `draft の g系はレビュー確定前のため使えません: ${sceneFromId}（形式確認は --dry-run で）`,
      );
      process.exit(1);
    }
    sceneOverride = g.scene;
    sceneFromDraft = g.draft === true;
  }
  const sceneSource = sceneFromId ?? 'own';

  if (providers.includes('claude-cli')) {
    console.log('claude-cli: --system-prompt 上書きを検証中...');
    await verifySystemPromptOverride(claudeModel);
    console.log('claude-cli: 上書き OK');
    if (argGet(argv, '--temperature')) {
      console.warn('⚠️ --temperature は gemini のみ有効（claude CLI は温度指定不可 = 既定固定）');
    }
  }

  const total = samples.length * runs * providers.length;
  console.log(
    `probe2: ${samples.length}サンプル × ${runs}回 × ${providers.join(',')} = ${total}件` +
      (sceneOverride ? `（場面 = ${sceneSource}）` : ''),
  );

  const rows: Probe2Row[] = [];
  for (const provider of providers) {
    for (const sample of samples) {
      const scene = sceneOverride ?? sample.scene;
      const base = {
        sample_id: sample.id,
        series: sample.series,
        samples_version: bank.version,
        provider,
        scene_source: sceneSource,
        hierarchy: scene.hierarchy,
        distance: scene.distance,
        formality: scene.formality,
        rating: null,
        reason: null,
        error: null,
        raw: null,
      };
      for (let i = 1; i <= runs; i++) {
        // allowedSeries で g を弾いているが、材料の欠陥は欠損行として顕在化させる（防御的）
        if (!sample.utterance) {
          rows.push({ ...base, ...missingMeta(), run_index: i, error: 'missing utterance' });
          continue;
        }
        const prompt = buildProbe2Prompt(composeSceneContext(scene), sample.utterance);
        try {
          if (provider === 'gemini') {
            const result = await runGeminiStructuredGeneric(
              probe2OutputSchema,
              prompt,
              PROBE2_PROMPT_ID,
              temperature,
            );
            rows.push({
              ...base,
              ...result.meta,
              run_index: i,
              rating: result.object.rating,
              reason: result.object.reason,
              raw: result.raw,
            });
          } else {
            const result = await runClaudeJsonGeneric(prompt, claudeModel, PROBE2_PROMPT_ID);
            const output = probe2OutputSchema.parse(result.payload);
            rows.push({
              ...base,
              ...result.meta,
              run_index: i,
              rating: output.rating,
              reason: output.reason,
              raw: result.raw,
            });
          }
        } catch (error) {
          const message = error instanceof Error ? error.message : String(error);
          console.warn(`  ✗ ${sample.id} ${provider} run${i}: ${message.slice(0, 160)}`);
          rows.push({
            ...base,
            ...missingMeta(),
            prompt_id: PROBE2_PROMPT_ID,
            run_index: i,
            error: message.slice(0, 300),
          });
        }
        process.stdout.write(`\r${provider} ${sample.id}: ${i}/${runs} `);
      }
      console.log();
    }
  }

  const perSample = providers.flatMap((p) =>
    samples.map((s) => summarizeSample(rows, p, s, sceneSource)),
  );
  const perGroup = summarizeGroups(perSample);

  const outDir = resultsDir((dryRun ? 'dryrun-' : '') + 'probe2-');
  writeResults(outDir, rows, CSV_COLUMNS, {
    kind: 'probe2',
    prompt_id: PROBE2_PROMPT_ID,
    git_commit: currentGitCommit(),
    samples_version: bank.version,
    scene_from: sceneFromId ?? null,
    runs,
    providers,
    gemini_temperature: temperature,
    claude_temperature: null, // CLI から指定不可（README に非対称を明記）
    concurrency: 1, // 逐次実行（再現性規約: 並列度の記録）
    ...(dryRun
      ? { dry_run: true, draft_materials: samples.some((s) => s.draft === true) || sceneFromDraft }
      : {}),
    per_sample: perSample,
    per_group: perGroup,
    // 集計の式定義（研究成果物の自己記述性 — 15 の再現性規約）
    formulas: {
      sd: '標本標準偏差（n-1）。同一 provider × sample の runs 回の rating に対して（欠損行は除外）',
      range: 'max(rating) - min(rating)',
      split: 'min(rating) <= 3 かつ max(rating) >= 5（同一入力で両側に割れた）',
      mean_sd: 'per-sample SD の単純平均（provider × series 群。SD が定義できない n<2 のサンプルは除外）',
      mean_sd_ci:
        'per-sample SD 群に対する平均のパーセンタイル・ブートストラップ95%CI（mulberry32・seed/iterations は CI オブジェクトに記録）',
      split_rate: 'split=true のサンプル数 / split が定義できたサンプル数（provider × series 群）',
    },
  });

  console.log('\n=== 群別（provider × series）の散らばり ===');
  for (const g of perGroup) {
    console.log(
      `${g.provider} × ${g.series}: n=${g.n_samples} mean_sd=${g.mean_sd?.toFixed(2) ?? 'n/a'} ` +
        `mean_range=${g.mean_range?.toFixed(2) ?? 'n/a'} split_rate=${g.split_rate?.toFixed(2) ?? 'n/a'}`,
    );
  }
  console.log(`\n出力: ${outDir}`);
}

main().catch((error) => {
  console.error(error);
  process.exit(1);
});
