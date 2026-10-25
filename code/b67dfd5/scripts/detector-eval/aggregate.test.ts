/**
 * 集計（純関数）の回帰テスト — corrective-production の「指摘あり率」導入分
 *
 * 論文の3条件比較で false_alarm_rate の定義が揺れると比較不能になるため、
 * mode ごとの算出可否と分母（欠損行の除外）を固定する。
 */

import { describe, expect, it } from 'vitest';
import { summarizeCondition } from './aggregate';
import type { EvalMode, EvalRow, SampleLabel } from './types';

function row(overrides: Partial<EvalRow> & { mode: EvalMode; label: SampleLabel }): EvalRow {
  return {
    sample_id: 'x',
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
    expect(s.over_correction_rate).toBe(1);
  });
});
