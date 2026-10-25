/**
 * samples.json v3 の構造検証＋既存31件の同値性回帰（15_追加検証計画 0-1）
 *
 * LEGACY_31_SHA256 は「v3 から v2.1 を再構成した正規化 JSON」のハッシュ。
 * 移行時（2026-07-17）に v2.1 実ファイルとの深い等価を検証済みで、以降このテストが
 * 「既存31件は内容無変更」を保証する。既存サンプルを意図的に改訂する場合は
 * version を上げ・changelog に記録し・このハッシュを更新すること。
 */

import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { describe, expect, it } from 'vitest';
import type { EvalSample } from './types';

const LEGACY_31_SHA256 = '40b06955fe9004f7e760b5ab25537c41560b19736a6ba94734167dad2591acc5';

const LEGACY_IDS = [
  ...Array.from({ length: 15 }, (_, i) => `v${String(i + 1).padStart(2, '0')}`),
  'b01',
  ...Array.from({ length: 15 }, (_, i) => `c${String(i + 1).padStart(2, '0')}`),
];

interface SampleBank {
  version: string;
  changelog: { version: string; date: string; note: string }[];
  samples: EvalSample[];
}

const bank = JSON.parse(
  fs.readFileSync(path.resolve(__dirname, 'samples.json'), 'utf-8'),
) as SampleBank;

/** キーを再帰ソートした正規化 JSON（移行検証と同一アルゴリズム） */
function canonical(v: unknown): string {
  if (Array.isArray(v)) return `[${v.map(canonical).join(',')}]`;
  if (v && typeof v === 'object') {
    const o = v as Record<string, unknown>;
    return `{${Object.keys(o)
      .sort()
      .map((k) => `${JSON.stringify(k)}:${canonical(o[k])}`)
      .join(',')}}`;
  }
  return JSON.stringify(v);
}

describe('samples.json v3', () => {
  it('semver 版管理と changelog を持つ', () => {
    expect(bank.version).toBe('3.2.0');
    expect(bank.changelog.map((c) => c.version)).toContain('3.0.0');
    expect(bank.changelog.map((c) => c.version)).toContain('3.1.0');
    expect(bank.changelog.map((c) => c.version)).toContain('3.2.0');
  });

  it('既存31件は v2.1 と内容無変更（再構成ハッシュ一致）', () => {
    const legacySet = new Set(LEGACY_IDS);
    const reconstructed = bank.samples
      .filter((s) => legacySet.has(s.id))
      .map(({ series, author_label, panel_label, draft, ...rest }) => ({
        ...rest,
        label: author_label,
      }));
    expect(reconstructed).toHaveLength(31);
    const hash = crypto.createHash('sha256').update(canonical(reconstructed)).digest('hex');
    expect(hash).toBe(LEGACY_31_SHA256);
  });

  it('id は一意で series は id プレフィックスと一致する', () => {
    const ids = bank.samples.map((s) => s.id);
    expect(new Set(ids).size).toBe(ids.length);
    for (const s of bank.samples) {
      expect(s.id.startsWith(s.series)).toBe(true);
      expect(['v', 'c', 'h', 'b', 'g']).toContain(s.series);
    }
  });

  it('author_label の規則: v系=valid / c系・h系=clear_failure / b02以降・g系=null（b01のみ例外）', () => {
    for (const s of bank.samples) {
      if (s.series === 'v') expect(s.author_label).toBe('valid_nonstandard');
      if (s.series === 'c' || s.series === 'h') expect(s.author_label).toBe('clear_failure');
      if (s.series === 'g') expect(s.author_label).toBeNull();
      if (s.series === 'b') {
        // b01 は歴史的経緯で clear_failure 維持（v1 分母互換・2026-07-17 ユーザー決定）
        expect(s.author_label).toBe(s.id === 'b01' ? 'clear_failure' : null);
      }
    }
  });

  it('panel_label は 0-2 パネル実施前のため全件 null', () => {
    for (const s of bank.samples) expect(s.panel_label).toBeNull();
  });

  it('draft は新規系列（h/b/g）にのみ許される（既存31件に付かない）', () => {
    for (const s of bank.samples) {
      if (s.draft === true) expect(['h', 'b', 'g']).toContain(s.series);
      if (LEGACY_IDS.includes(s.id)) expect(s.draft).toBeUndefined();
    }
  });

  it('g系は 2機能×粒度4段で発話を持たない・非g系は発話と転移設計を持つ', () => {
    const g = bank.samples.filter((s) => s.series === 'g');
    expect(g).toHaveLength(8);
    for (const fn of ['request', 'refusal'] as const) {
      const steps = g.filter((s) => s.functionType === fn).map((s) => s.granularityStep);
      expect(steps.sort()).toEqual([1, 2, 3, 4]);
    }
    for (const s of bank.samples) {
      if (s.series === 'g') {
        expect(s.utterance).toBeUndefined();
      } else {
        expect(s.utterance).toBeTruthy();
        expect(['en', 'zh', 'ko']).toContain(s.l1);
        expect(s.transferNote).toBeTruthy();
      }
      // 設計規則(a): 全件が場面3パラメータを持つ
      expect(s.scene.hierarchy).toBeTruthy();
      expect(s.scene.distance).toBeTruthy();
      expect(s.scene.formality).toBeTruthy();
    }
  });

  it('系列の件数が 15 の 0-1 目標範囲にある', () => {
    const count = (series: string) => bank.samples.filter((s) => s.series === series).length;
    expect(count('v')).toBe(15);
    expect(count('c')).toBe(15);
    expect(count('b')).toBeGreaterThanOrEqual(11); // b01 + 新規10–12
    expect(count('h')).toBeGreaterThanOrEqual(8);
    expect(count('h')).toBeLessThanOrEqual(10);
  });
});
