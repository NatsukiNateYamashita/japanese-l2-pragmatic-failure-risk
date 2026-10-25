/**
 * アブレーション変種の検証（V2-3）
 *
 * 保証したいこと:
 *   1. A0 は SSOT の buildPragmaticErrorDetectorPrompt と byte 一致（基準条件の同一性）
 *   2. 各変種は build が throw しない ＝ 除去/置換対象の文言が v1 に厳密一致で存在する
 *      （v1 が変更されたらここが落ちる = ドリフト検知。removeExact/replaceExact の設計）
 *   3. 各変種で除去対象の概念語が実際に消えている（残存 = 除去の不徹底）
 *   4. 派生スキーマが変種の出力形（A3=boundary なし / A4=dimension・flag なし）を受理する
 */

import { describe, expect, it } from 'vitest';
import {
  buildPragmaticErrorDetectorPrompt,
  DETECTOR_PROMPT_ID,
  type DetectorPromptInput,
} from '@/prompts/pragmatic-error-detector';
import { ABLATION_VARIANTS, resolveAblations } from './ablation';

/** 固定入力（sceneNote あり/なしの両形で byte 一致を確認する） */
const INPUT_PLAIN: DetectorPromptInput = {
  inputText: '今日はちょっと無理っす。',
  sceneParams: { hierarchy: 'equal', distance: 'close', formality: 'private' },
};

const INPUT_WITH_NOTE: DetectorPromptInput = {
  inputText: '了解しました。',
  sceneParams: {
    hierarchy: 'superior',
    distance: 'middle',
    formality: 'work',
    sceneNote: '取引先とのオンライン会議',
  },
};

const variant = (key: string) => {
  const v = ABLATION_VARIANTS.find((x) => x.key === key);
  if (!v) throw new Error(`variant not found: ${key}`);
  return v;
};

describe('ablation variants', () => {
  it('A0 は v1 プロンプトと byte 一致（sceneNote あり/なし）', () => {
    const a0 = variant('a0');
    expect(a0.build(INPUT_PLAIN)).toBe(buildPragmaticErrorDetectorPrompt(INPUT_PLAIN));
    expect(a0.build(INPUT_WITH_NOTE)).toBe(buildPragmaticErrorDetectorPrompt(INPUT_WITH_NOTE));
    expect(a0.prompt_id).toBe(DETECTOR_PROMPT_ID);
  });

  it('全変種が build 可能（= 除去/置換対象が v1 に厳密一致で存在 — ドリフト検知）', () => {
    for (const v of ABLATION_VARIANTS) {
      // removeExact/replaceExact は不一致で throw するため、成功自体が存在証明
      expect(() => v.build(INPUT_PLAIN)).not.toThrow();
      expect(() => v.build(INPUT_WITH_NOTE)).not.toThrow();
    }
  });

  it('A1-A4 は v1 と異なり、prompt_id が変種別', () => {
    const v1Text = buildPragmaticErrorDetectorPrompt(INPUT_PLAIN);
    for (const v of ABLATION_VARIANTS.filter((x) => x.key !== 'a0')) {
      expect(v.build(INPUT_PLAIN)).not.toBe(v1Text);
      expect(v.prompt_id).toBe(`pragmatic-error-detector-v1-abl-${v.key}`);
    }
  });

  it('A1: 原則4「迷ったら問題なし」が消えている（他原則は残る）', () => {
    const text = variant('a1').build(INPUT_PLAIN);
    expect(text).not.toContain('判断に迷うときは「問題なし」に倒す');
    // 除去は原則4のみ（原則2前半の「問題なし」は別の原則なので残る）
    expect(text).toContain('失敗リスクが明確でなければ「問題なし」と答え');
    expect(text).toContain('過剰検出の禁止');
  });

  it('A2: 原則2後半「くだけ・非標準の保護」だけが消えている（前半は残る）', () => {
    const text = variant('a2').build(INPUT_PLAIN);
    expect(text).not.toContain('単に「くだけている／非標準である」だけの言い方を失敗としない');
    expect(text).toContain('失敗リスクが明確でなければ「問題なし」と答え');
    expect(text).toContain('判断に迷うときは「問題なし」に倒す');
  });

  it('A3: 境界二層（boundary）が本文・出力フォーマットから消えている', () => {
    const text = variant('a3').build(INPUT_PLAIN);
    expect(text).not.toContain('boundary');
    expect(text).not.toContain('硬い境界');
    expect(text).not.toContain('柔らかい境界');
    // zone 整合指示は boundary 非参照の書き換え版に置換されている
    expect(text).toContain('zone を "soft"／"hard" から選び');
    // dimension（A4 の対象）は無傷
    expect(text).toContain('dimension');
  });

  it('A4: 次元分解（dimension / pragmalinguisticFlag）が消えている', () => {
    const text = variant('a4').build(INPUT_PLAIN);
    expect(text).not.toContain('dimension');
    expect(text).not.toContain('pragmalinguisticFlag');
    expect(text).not.toContain('言語語用論的（手段・形式の誤り）');
    expect(text).not.toContain('明確なリスクの有無（none／risk）のみ判定する');
    // zone 整合指示は次元非参照の書き換え版に置換されている
    expect(text).toContain('hard リスクを挙げたときのみ zone="hard"');
    expect(text).not.toContain('社会語用論の hard リスク');
    // boundary（A3 の対象）と zone マップ自体（原則6）は無傷
    expect(text).toContain('boundary');
    expect(text).toContain('sociopragmaticPosition');
  });

  it('除去は最小編集（原則番号は詰め直さない = 欠番が残る）', () => {
    const a1 = variant('a1').build(INPUT_PLAIN);
    expect(a1).toContain('3. リスクを指摘するときは');
    expect(a1).toContain('5. 出力は下記フォーマットに従う');
    expect(a1).not.toContain('4. ');
  });
});

describe('ablation schemas', () => {
  const base = {
    verdict: 'risk',
    notes: [],
    sociopragmaticPosition: { zone: 'soft', direction: 'casual' },
    noticingQuestion: '',
  };

  it('A3 スキーマは boundary なしの risk を受理する', () => {
    const payload = {
      ...base,
      risks: [
        { dimension: 'sociopragmatic', scope: '職場全般', rationale: '理由', confidence: 'mid' },
      ],
      pragmalinguisticFlag: 'none',
    };
    expect(() => variant('a3').schema.parse(payload)).not.toThrow();
  });

  it('A4 スキーマは dimension・pragmalinguisticFlag なしの出力を受理する', () => {
    const payload = {
      ...base,
      risks: [{ boundary: 'soft', scope: '職場全般', rationale: '理由', confidence: 'mid' }],
    };
    expect(() => variant('a4').schema.parse(payload)).not.toThrow();
  });

  it('toRowFields は存在しないフィールドを null で写像する（A4 に boundary/flag なし）', () => {
    const a4 = variant('a4');
    const fields = a4.toRowFields(
      a4.schema.parse({
        ...base,
        risks: [{ boundary: 'soft', scope: 's', rationale: 'r', confidence: 'low' }],
      }),
    );
    // A4 の出力に pragmalinguisticFlag は存在しない → null
    expect(fields.pragmalinguistic_flag).toBeNull();
    expect(fields.risk_count).toBe(1);
    expect(fields.boundaries).toBe('soft');
  });
});

describe('resolveAblations', () => {
  it("'all' は A0-A4 の5変種を順に返す", () => {
    expect(resolveAblations('all').map((v) => v.key)).toEqual(['a0', 'a1', 'a2', 'a3', 'a4']);
  });

  it('CSV 指定は指定順で返す', () => {
    expect(resolveAblations('a1,a3').map((v) => v.key)).toEqual(['a1', 'a3']);
  });

  it('不明な条件はエラー', () => {
    expect(() => resolveAblations('a9')).toThrow(/不明な条件/);
  });
});
