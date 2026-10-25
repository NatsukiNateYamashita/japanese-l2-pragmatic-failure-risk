/**
 * 集計（純関数）の回帰テスト — corrective-production の「指摘あり率」導入分
 *
 * 論文の3条件比較で false_alarm_rate の定義が揺れると比較不能になるため、
 * mode ごとの算出可否と分母（欠損行の除外）を固定する。
 */

import { describe, expect, it } from 'vitest';
import { seriesOf, summarizeCondition } from './aggregate';
import { wilson } from './stats';
import type { EvalMode, EvalRow, SampleLabel } from './types';

function row(overrides: Partial<EvalRow> & { mode: EvalMode; label: SampleLabel }): EvalRow {
  return {
    sample_id: 'x',
    samples_version: 'test',
    provider: 'gemini',
    model: 'gemini-2.5-flash',
    model_version: 'test',
    temperature: 0.2,
    prompt_id: 'test',
    timestamp: '2026-07-16T00:00:00.000Z',
    hierarchy: 'equal',
    distance: 'close',
    formality: 'private',
    l1: null,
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
    model_transfer_note: null,
    raw: null,
    ...overrides,
  };
}

describe('summarizeCondition (corrective-production)', () => {
  it('valid_nonstandard の指摘あり率（risk_count>0）と過剰訂正率を算出し、欠損行を分母から除く', () => {
    const rows: EvalRow[] = [
      // 指摘あり + 訂正あり
      row({
        mode: 'corrective-production',
        label: 'valid_nonstandard',
        risk_count: 2,
        corrected_text_differs: true,
      }),
      // 指摘なし + 訂正なし
      row({
        mode: 'corrective-production',
        label: 'valid_nonstandard',
        risk_count: 0,
        corrected_text_differs: false,
      }),
      // 欠損行（correctionSuggestion 欠落等）→ 分母に入れない
      row({
        mode: 'corrective-production',
        label: 'valid_nonstandard',
        error: 'missing correctionSuggestion.correctedText',
      }),
      // clear_failure は false_alarm_rate の分母に入れない
      row({
        mode: 'corrective-production',
        label: 'clear_failure',
        risk_count: 1,
        corrected_text_differs: true,
      }),
    ];
    const s = summarizeCondition(rows, 'corrective-production', 'gemini');
    expect(s.total).toBe(4);
    expect(s.errors).toBe(1);
    expect(s.false_alarm_rate).toBe(1 / 2);
    expect(s.over_correction_rate).toBe(1 / 2);
    expect(s.correction_rate_on_failures).toBe(1);
  });

  it('08§1 corrective（errors[] を持たない）では false_alarm_rate を算出しない', () => {
    const rows: EvalRow[] = [
      row({ mode: 'corrective', label: 'valid_nonstandard', corrected_text_differs: true }),
    ];
    const s = summarizeCondition(rows, 'corrective', 'gemini');
    expect(s.false_alarm_rate).toBeNull();
    expect(s.false_alarm_rate_ci).toBeNull();
    expect(s.over_correction_rate).toBe(1);
    expect(s.over_correction_rate_ci).toEqual(wilson(1, 1));
  });
});

describe('summarizeCondition (detector — CI・系列別集計)', () => {
  it('全比率に Wilson CI を併記し、per_series と boundary_risk_rate を算出する', () => {
    const rows: EvalRow[] = [
      row({ mode: 'detector', label: 'valid_nonstandard', sample_id: 'v01', verdict: 'ok' }),
      row({ mode: 'detector', label: 'valid_nonstandard', sample_id: 'v02', verdict: 'risk' }),
      row({ mode: 'detector', label: 'clear_failure', sample_id: 'c01', verdict: 'risk' }),
      row({ mode: 'detector', label: 'clear_failure', sample_id: 'b01', verdict: 'risk' }),
      // b系の欠損行 → per_series の errors に計上・分母から除外
      row({ mode: 'detector', label: 'clear_failure', sample_id: 'b02', error: 'boom' }),
    ];
    const s = summarizeCondition(rows, 'detector', 'gemini');
    expect(s.false_alarm_rate).toBe(1 / 2);
    expect(s.false_alarm_rate_ci).toEqual(wilson(1, 2));
    expect(s.detection_rate).toBe(1);
    expect(s.detection_rate_ci).toEqual(wilson(2, 2));

    const bySeries = Object.fromEntries(s.per_series.map((p) => [p.series, p]));
    expect(bySeries.v).toMatchObject({ n: 2, errors: 0, risk_rate: 1 / 2 });
    expect(bySeries.c).toMatchObject({ n: 1, errors: 0, risk_rate: 1 });
    expect(bySeries.b).toMatchObject({ n: 1, errors: 1, risk_rate: 1 });
    expect(s.boundary_risk_rate).toBe(1);
    expect(s.boundary_risk_rate_ci).toEqual(wilson(1, 1));
  });

  it('corrective 系では per_series を出さない（verdict 列が無いため）', () => {
    const rows: EvalRow[] = [
      row({ mode: 'corrective', label: 'valid_nonstandard', corrected_text_differs: false }),
    ];
    const s = summarizeCondition(rows, 'corrective', 'gemini');
    expect(s.per_series).toEqual([]);
    expect(s.boundary_risk_rate).toBeNull();
  });
});

describe('seriesOf', () => {
  it('sample_id の英字プレフィックスを系列にする', () => {
    expect(seriesOf('v01')).toBe('v');
    expect(seriesOf('b02')).toBe('b');
    expect(seriesOf('g1-step3')).toBe('g');
    expect(seriesOf('01x')).toBe('unknown');
  });
});
