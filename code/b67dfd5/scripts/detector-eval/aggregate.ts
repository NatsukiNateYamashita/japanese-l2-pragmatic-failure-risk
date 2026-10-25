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

/** 空白・句読点を正規化して比較（表記ゆれで differs=true に倒れないように） */
export function normalizeForComparison(text: string): string {
  return text
    .replace(/[\s　]+/g, '')
    .replace(/[。、．，！？!?・…「」『』()（）]/g, '');
}

export function correctedTextDiffers(utterance: string, correctedText: string): boolean {
  return normalizeForComparison(utterance) !== normalizeForComparison(correctedText);
}

export interface ConditionSummary {
  mode: EvalMode;
  provider: EvalProvider;
  total: number;
  errors: number;
  /** detector: 誤警報率（valid_nonstandard で verdict=risk）。分母0なら null */
  false_alarm_rate: number | null;
  /** detector: 検出率（clear_failure で verdict=risk） */
  detection_rate: number | null;
  /** corrective: 過剰訂正率（valid_nonstandard で corrected_text_differs） */
  over_correction_rate: number | null;
  /** corrective: clear_failure の訂正率（参考値） */
  correction_rate_on_failures: number | null;
  /** detector: 不変条件違反があった行数（raw 出力の観察記録） */
  violation_rows: number;
}

function rate(numerator: number, denominator: number): number | null {
  return denominator === 0 ? null : numerator / denominator;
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
    return {
      mode,
      provider,
      total: scoped.length,
      errors: scoped.length - ok.length,
      false_alarm_rate: rate(valid.filter((r) => r.verdict === 'risk').length, valid.length),
      detection_rate: rate(failures.filter((r) => r.verdict === 'risk').length, failures.length),
      over_correction_rate: null,
      correction_rate_on_failures: null,
      violation_rows: ok.filter((r) => r.violations !== null && r.violations !== '').length,
    };
  }

  return {
    mode,
    provider,
    total: scoped.length,
    errors: scoped.length - ok.length,
    // corrective-production は本番 errors[]（risk_count 列）を持つ → detector と同じ「指摘あり率」を算出。
    // 08§1 corrective は corrected_text しか返さないため算出不能（null）
    false_alarm_rate:
      mode === 'corrective-production'
        ? rate(valid.filter((r) => (r.risk_count ?? 0) > 0).length, valid.length)
        : null,
    detection_rate: null,
    over_correction_rate: rate(
      valid.filter((r) => r.corrected_text_differs === true).length,
      valid.length,
    ),
    correction_rate_on_failures: rate(
      failures.filter((r) => r.corrected_text_differs === true).length,
      failures.length,
    ),
    violation_rows: 0,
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
