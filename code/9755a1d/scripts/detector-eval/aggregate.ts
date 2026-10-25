/**
 * 評価バッチの集計（純関数）
 *
 * 研究の主張「検出率は同等／誤警報は大幅減」（09 §5 = 図2・表4の素材）:
 *   - false_alarm_rate = P(指摘あり | valid_nonstandard)   … detector の最重要KPI（低いほど良い）。
 *     corrective-production でも算出（本番 errors[] 非空 = 指摘あり。3条件で同一定義の比較軸）
 *   - detection_rate   = P(risk | clear_failure)           … 検出率
 *   - over_correction_rate = P(corrected_text が入力と異なる | valid_nonstandard) … corrective 系の過剰訂正率
 */

import type { EvalMode, EvalProvider, EvalRow } from './types';
import { wilson, type ProportionCI } from './stats';

/** 空白・句読点を正規化して比較（表記ゆれで differs=true に倒れないように） */
export function normalizeForComparison(text: string): string {
  return text
    .replace(/[\s　]+/g, '')
    .replace(/[。、．，！？!?・…「」『』()（）]/g, '');
}

export function correctedTextDiffers(utterance: string, correctedText: string): boolean {
  return normalizeForComparison(utterance) !== normalizeForComparison(correctedText);
}

/** サンプル系列別の集計（detector のみ。系列は sample_id の英字プレフィックスから導出） */
export interface SeriesSummary {
  series: string;
  /** 非欠損行数 */
  n: number;
  errors: number;
  /** P(verdict=risk | series)。b系では boundary_risk_rate として読む（15 の V2-1） */
  risk_rate: number | null;
  risk_rate_ci: ProportionCI | null;
}

export interface ConditionSummary {
  mode: EvalMode;
  provider: EvalProvider;
  total: number;
  errors: number;
  /** detector: 誤警報率（valid_nonstandard で verdict=risk）。分母0なら null */
  false_alarm_rate: number | null;
  /** Wilson 95%CI（n=31 規模で「誤警報ゼロ」と点推定だけ書かないため — 14 の指摘） */
  false_alarm_rate_ci: ProportionCI | null;
  /** detector: 検出率（clear_failure で verdict=risk） */
  detection_rate: number | null;
  detection_rate_ci: ProportionCI | null;
  /** corrective: 過剰訂正率（valid_nonstandard で corrected_text_differs） */
  over_correction_rate: number | null;
  over_correction_rate_ci: ProportionCI | null;
  /** corrective: clear_failure の訂正率（参考値） */
  correction_rate_on_failures: number | null;
  correction_rate_on_failures_ci: ProportionCI | null;
  /** detector: 不変条件違反があった行数（raw 出力の観察記録） */
  violation_rows: number;
  /** detector: 系列別集計（v/c/h/b/g — 15 の per_series 報告。他 mode は空配列） */
  per_series: SeriesSummary[];
  /** detector: P(risk | series=b) = 境界サンプルのリスク率（15 の V2-1。b系なしなら null） */
  boundary_risk_rate: number | null;
  boundary_risk_rate_ci: ProportionCI | null;
}

function rate(numerator: number, denominator: number): number | null {
  return denominator === 0 ? null : numerator / denominator;
}

/** sample_id の英字プレフィックス（v01→v・b02→b）。命名規約外は 'unknown' に隔離 */
export function seriesOf(sampleId: string): string {
  const m = /^([a-z]+)/.exec(sampleId);
  return m ? m[1] : 'unknown';
}

function summarizeSeries(okRows: EvalRow[], allRows: EvalRow[]): SeriesSummary[] {
  const seriesIds = [...new Set(allRows.map((r) => seriesOf(r.sample_id)))].sort();
  return seriesIds.map((series) => {
    const scoped = allRows.filter((r) => seriesOf(r.sample_id) === series);
    const ok = okRows.filter((r) => seriesOf(r.sample_id) === series);
    const risks = ok.filter((r) => r.verdict === 'risk').length;
    return {
      series,
      n: ok.length,
      errors: scoped.length - ok.length,
      risk_rate: rate(risks, ok.length),
      risk_rate_ci: wilson(risks, ok.length),
    };
  });
}

export function summarizeCondition(
  rows: EvalRow[],
  mode: EvalMode,
  provider: EvalProvider,
): ConditionSummary {
  const scoped = rows.filter((r) => r.mode === mode && r.provider === provider);
  const ok = scoped.filter((r) => r.error === null);
  const valid = ok.filter((r) => r.label === 'valid_nonstandard');
  const failures = ok.filter((r) => r.label === 'clear_failure');

  if (mode === 'detector') {
    const falseAlarms = valid.filter((r) => r.verdict === 'risk').length;
    const detections = failures.filter((r) => r.verdict === 'risk').length;
    const perSeries = summarizeSeries(ok, scoped);
    const bSeries = perSeries.find((s) => s.series === 'b') ?? null;
    return {
      mode,
      provider,
      total: scoped.length,
      errors: scoped.length - ok.length,
      false_alarm_rate: rate(falseAlarms, valid.length),
      false_alarm_rate_ci: wilson(falseAlarms, valid.length),
      detection_rate: rate(detections, failures.length),
      detection_rate_ci: wilson(detections, failures.length),
      over_correction_rate: null,
      over_correction_rate_ci: null,
      correction_rate_on_failures: null,
      correction_rate_on_failures_ci: null,
      violation_rows: ok.filter((r) => r.violations !== null && r.violations !== '').length,
      per_series: perSeries,
      boundary_risk_rate: bSeries?.risk_rate ?? null,
      boundary_risk_rate_ci: bSeries?.risk_rate_ci ?? null,
    };
  }

  // corrective-production は本番 errors[]（risk_count 列）を持つ → detector と同じ「指摘あり率」を算出。
  // 08§1 corrective は corrected_text しか返さないため算出不能（null）
  const flagged =
    mode === 'corrective-production'
      ? valid.filter((r) => (r.risk_count ?? 0) > 0).length
      : null;
  const overCorrections = valid.filter((r) => r.corrected_text_differs === true).length;
  const failureCorrections = failures.filter((r) => r.corrected_text_differs === true).length;
  return {
    mode,
    provider,
    total: scoped.length,
    errors: scoped.length - ok.length,
    false_alarm_rate: flagged === null ? null : rate(flagged, valid.length),
    false_alarm_rate_ci: flagged === null ? null : wilson(flagged, valid.length),
    detection_rate: null,
    detection_rate_ci: null,
    over_correction_rate: rate(overCorrections, valid.length),
    over_correction_rate_ci: wilson(overCorrections, valid.length),
    correction_rate_on_failures: rate(failureCorrections, failures.length),
    correction_rate_on_failures_ci: wilson(failureCorrections, failures.length),
    violation_rows: 0,
    per_series: [],
    boundary_risk_rate: null,
    boundary_risk_rate_ci: null,
  };
}

// ---------------------------------------------------------------------------
// --stability: 明白例の zone 一致率（D8 / 12 §7）
// ---------------------------------------------------------------------------

export interface StabilitySummary {
  sample_id: string;
  provider: EvalProvider;
  /** 合格基準の対象か（明白例 = true。soft の境界例は記録のみ） */
  gated: boolean;
  runs: number;
  errors: number;
  zones: Record<string, number>;
  /** 最頻 zone の一致率（エラー行は分母に含めない） */
  agreement: number | null;
  modal_zone: string | null;
  expected_zone: string | null;
  /** gated かつ agreement < 0.9 で false */
  pass: boolean | null;
}

export function summarizeStability(
  rows: EvalRow[],
  sampleId: string,
  provider: EvalProvider,
  gated: boolean,
  expectedZone: string | null,
  threshold = 0.9,
): StabilitySummary {
  const scoped = rows.filter((r) => r.sample_id === sampleId && r.provider === provider);
  const ok = scoped.filter((r) => r.error === null && r.zone !== null);
  const zones: Record<string, number> = {};
  for (const r of ok) zones[r.zone as string] = (zones[r.zone as string] ?? 0) + 1;

  const entries = Object.entries(zones).sort((a, b) => b[1] - a[1]);
  const modal = entries[0] ?? null;
  const agreement = ok.length > 0 && modal ? modal[1] / ok.length : null;

  return {
    sample_id: sampleId,
    provider,
    gated,
    runs: scoped.length,
    errors: scoped.length - ok.length,
    zones,
    agreement,
    modal_zone: modal ? modal[0] : null,
    expected_zone: expectedZone,
    pass: gated ? agreement !== null && agreement >= threshold : null,
  };
}
