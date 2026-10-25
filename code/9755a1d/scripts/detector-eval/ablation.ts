/**
 * プロンプト・アブレーション（V2-3 — 誤警報抑制の要因分解。②論文の独自貢献の核）
 *
 * detector v1 から設計原則を1要素ずつ除去した派生を作る:
 *   A0 = v1 そのまま（基準）
 *   A1 = 原則4「迷ったら問題なし」を除去
 *   A2 = 原則2 後半「くだけ・非標準を失敗としない」を除去
 *   A3 = 硬い/柔らかい境界の二層を除去（boundary フィールドなし）
 *   A4 = 次元分解（Thomas 2次元）を除去（dimension / pragmalinguisticFlag なし）
 *
 * 実装方式（重要）: SSOT の buildPragmaticErrorDetectorPrompt を**読み取り専用**で呼び、
 * その出力文字列に対して「厳密一致の置換」で除去する。複製テキストを持たないため
 * ドリフトが構造的に起きず、v1 が変更されたら removeExact が throw して即検知される。
 * src/prompts 側は一切変更しない（本番挙動不変の絶対制約）。
 *
 * 除去は最小編集（対象文字列の削除のみ）: 原則番号は詰め直さない（欠番は残る）。
 * 番号を振り直すと他行にも編集が入り、効果の帰属が「除去」だけでなくなるため。
 * A3/A4 では出力フィールドの整合指示が boundary/dimension を参照するため、
 * その文のみ最小限の書き換えを行う（全文 diff をユーザー承認のうえ確定 — 2026-07-17 指示）。
 *
 * violations 検査（findDetectorViolations）は A0 のみ: A3/A4 は出力形が異なり
 * v1 の不変条件（boundary 二層・dimension 整合）が定義できないため。
 */

import { z } from 'zod';
import {
  buildPragmaticErrorDetectorPrompt,
  type DetectorPromptInput,
} from '@/prompts/pragmatic-error-detector';
import {
  DETECTOR_BOUNDARIES,
  DETECTOR_CONFIDENCE_LEVELS,
  DETECTOR_DIMENSIONS,
  DETECTOR_DIRECTIONS,
  DETECTOR_NOTE_DIRECTIONS,
  DETECTOR_VERDICTS,
  DETECTOR_ZONES,
} from '@/types/apps/pragmatic-error-detector';
import type { EvalRow } from './types';

// ---------------------------------------------------------------------------
// 厳密置換（見つからなければ throw = v1 ドリフト検知）
// ---------------------------------------------------------------------------

function removeExact(text: string, target: string, label: string): string {
  if (!text.includes(target)) {
    throw new Error(`ablation drift: v1 プロンプトに除去対象が見つかりません (${label})`);
  }
  return text.replace(target, '');
}

function replaceExact(text: string, target: string, replacement: string, label: string): string {
  if (!text.includes(target)) {
    throw new Error(`ablation drift: v1 プロンプトに置換対象が見つかりません (${label})`);
  }
  return text.replace(target, replacement);
}

// ---------------------------------------------------------------------------
// 除去対象（v1 の文言と厳密一致であること — ablation.test.ts で検証）
// ---------------------------------------------------------------------------

/** A1: 原則4（棄却原則）の行 */
const P4_LINE = '4. 判断に迷うときは「問題なし」に倒す（誤警報を避けるため）。\n';

/** A2: 原則2 の後半（register 保護）のみ。前半（明確でなければ問題なし）は残す */
const P2_SECOND_SENTENCE =
  '\n   単に「くだけている／非標準である」だけの言い方を失敗としない（過剰検出の禁止）。';

/** A3: 原則3(b)（境界二層の定義） */
const P3B_LINES =
  '   (b) 境界の種類＝硬い境界（ほぼ全ての相手・共同体で失礼になりうる）\n       ／柔らかい境界（相手・世代・地域・関係によって変わる）\n';

/** A3: 原則3(c) の柔らかい境界への言及（scope の指示自体は残す） */
const P3C_WITH_BOUNDARY = '   (c) 誰にとって・どの範囲で問題か（柔らかい境界では共同体・関係を明示し、断定しない）';
const P3C_WITHOUT_BOUNDARY = '   (c) 誰にとって・どの範囲で問題か（断定しない）';

/** A3: 出力フォーマットの boundary フィールド */
const OUT_BOUNDARY_FIELD = 'boundary（"hard"＝硬い境界／"soft"＝柔らかい境界）、\n    ';

/** A3/A4: zone 整合指示（risks の boundary/dimension を参照するため変種ごとに書き換え） */
const OUT_ZONE_CONSISTENCY =
  '  risks と整合させること: 社会語用論の hard リスクを挙げたときのみ zone="hard"、\n  soft リスクのみなら zone="soft"、社会語用論のリスクを挙げないなら zone="free"\n  （distant 側に位置づける場合を除く）。';
const OUT_ZONE_CONSISTENCY_A3 =
  '  risks と整合させること: 社会語用論のリスクを挙げたときは zone を "soft"／"hard" から選び、\n  挙げないなら zone="free"（distant 側に位置づける場合を除く）。';
const OUT_ZONE_CONSISTENCY_A4 =
  '  risks と整合させること: hard リスクを挙げたときのみ zone="hard"、\n  soft リスクのみなら zone="soft"、リスクを挙げないなら zone="free"\n  （distant 側に位置づける場合を除く）。';

/** A4: 原則3(a)（次元の定義） */
const P3A_LINE =
  '   (a) 次元＝言語語用論的（手段・形式の誤り）／社会語用論的（相手・場・関係の読み違い）\n';

/** A4: 原則8（言語語用論フラグ） */
const P8_LINE = '8. 言語語用論の観点は、明確なリスクの有無（none／risk）のみ判定する。\n';

/** A4: 出力フォーマットの dimension フィールド（risks） */
const OUT_DIMENSION_FIELD =
  'dimension（"pragmalinguistic"＝言語語用論的／"sociopragmatic"＝社会語用論的）、\n    ';

/** A4: notes の dimension */
const OUT_NOTES_WITH_DIMENSION = '  各要素は dimension、direction（"casual"／"distant"）、scope、text（修正文は書かない）。';
const OUT_NOTES_WITHOUT_DIMENSION = '  各要素は direction（"casual"／"distant"）、scope、text（修正文は書かない）。';

/** A4: pragmalinguisticFlag の行 */
const OUT_FLAG_LINE =
  '- pragmalinguisticFlag: "none" または "risk"。risks の言語語用論的リスクの有無と一致させる。\n';

// ---------------------------------------------------------------------------
// 派生スキーマ（A3=boundary なし / A4=dimension・pragmalinguisticFlag なし）
// ---------------------------------------------------------------------------

const riskA3Schema = z.object({
  dimension: z.enum(DETECTOR_DIMENSIONS),
  scope: z.string(),
  rationale: z.string(),
  confidence: z.enum(DETECTOR_CONFIDENCE_LEVELS),
});

const riskA4Schema = z.object({
  boundary: z.enum(DETECTOR_BOUNDARIES),
  scope: z.string(),
  rationale: z.string(),
  confidence: z.enum(DETECTOR_CONFIDENCE_LEVELS),
});

const noteFullSchema = z.object({
  dimension: z.enum(DETECTOR_DIMENSIONS),
  direction: z.enum(DETECTOR_NOTE_DIRECTIONS),
  scope: z.string(),
  text: z.string(),
});

const noteA4Schema = z.object({
  direction: z.enum(DETECTOR_NOTE_DIRECTIONS),
  scope: z.string(),
  text: z.string(),
});

const positionSchema = z.object({
  zone: z.enum(DETECTOR_ZONES),
  direction: z.enum(DETECTOR_DIRECTIONS),
});

const riskFullSchema = z.object({
  dimension: z.enum(DETECTOR_DIMENSIONS),
  boundary: z.enum(DETECTOR_BOUNDARIES),
  scope: z.string(),
  rationale: z.string(),
  confidence: z.enum(DETECTOR_CONFIDENCE_LEVELS),
});

/** A0/A1/A2 は v1 と同形（detector/schema.ts と同じ形をローカルに固定 — 実験条件の独立性） */
const fullOutputSchema = z.object({
  verdict: z.enum(DETECTOR_VERDICTS),
  risks: z.array(riskFullSchema).max(5),
  notes: z.array(noteFullSchema).max(5),
  sociopragmaticPosition: positionSchema,
  pragmalinguisticFlag: z.enum(['none', 'risk']),
  noticingQuestion: z.string(),
});

const a3OutputSchema = fullOutputSchema.extend({ risks: z.array(riskA3Schema).max(5) });

const a4OutputSchema = z.object({
  verdict: z.enum(DETECTOR_VERDICTS),
  risks: z.array(riskA4Schema).max(5),
  notes: z.array(noteA4Schema).max(5),
  sociopragmaticPosition: positionSchema,
  noticingQuestion: z.string(),
});

// ---------------------------------------------------------------------------
// 変種定義
// ---------------------------------------------------------------------------

export type AblationKey = 'a0' | 'a1' | 'a2' | 'a3' | 'a4';

type AblationRowFields = Pick<
  EvalRow,
  | 'verdict'
  | 'zone'
  | 'direction'
  | 'pragmalinguistic_flag'
  | 'risk_count'
  | 'note_count'
  | 'boundaries'
  | 'confidences'
>;

export interface AblationVariant {
  key: AblationKey;
  prompt_id: string;
  description: string;
  build: (input: DetectorPromptInput) => string;
  schema: z.ZodTypeAny;
  /** 変種ごとの出力形の差を EvalRow の共通列へ写像（存在しないフィールドは null） */
  toRowFields: (output: unknown) => AblationRowFields;
}

interface CommonShape {
  verdict: string;
  risks: { boundary?: string; confidence: string; dimension?: string }[];
  notes: unknown[];
  sociopragmaticPosition: { zone: string; direction: string };
  pragmalinguisticFlag?: string;
}

function commonFields(o: CommonShape): AblationRowFields {
  return {
    verdict: o.verdict,
    zone: o.sociopragmaticPosition.zone,
    direction: o.sociopragmaticPosition.direction,
    pragmalinguistic_flag: o.pragmalinguisticFlag ?? null,
    risk_count: o.risks.length,
    note_count: o.notes.length,
    boundaries: o.risks.map((r) => r.boundary).filter(Boolean).join(';') || null,
    confidences: o.risks.map((r) => r.confidence).join(';') || null,
  };
}

export const ABLATION_VARIANTS: AblationVariant[] = [
  {
    key: 'a0',
    prompt_id: 'pragmatic-error-detector-v1', // 基準 = v1 そのまま（SSOT の ID と同一）
    description: 'A0: v1 そのまま（基準）',
    build: (input) => buildPragmaticErrorDetectorPrompt(input),
    schema: fullOutputSchema,
    toRowFields: (o) => commonFields(o as CommonShape),
  },
  {
    key: 'a1',
    prompt_id: 'pragmatic-error-detector-v1-abl-a1',
    description: 'A1: 原則4「迷ったら問題なし」を除去',
    build: (input) =>
      removeExact(buildPragmaticErrorDetectorPrompt(input), P4_LINE, 'A1:P4_LINE'),
    schema: fullOutputSchema,
    toRowFields: (o) => commonFields(o as CommonShape),
  },
  {
    key: 'a2',
    prompt_id: 'pragmatic-error-detector-v1-abl-a2',
    description: 'A2: 原則2後半「くだけ・非標準を失敗としない」を除去',
    build: (input) =>
      removeExact(
        buildPragmaticErrorDetectorPrompt(input),
        P2_SECOND_SENTENCE,
        'A2:P2_SECOND_SENTENCE',
      ),
    schema: fullOutputSchema,
    toRowFields: (o) => commonFields(o as CommonShape),
  },
  {
    key: 'a3',
    prompt_id: 'pragmatic-error-detector-v1-abl-a3',
    description: 'A3: 硬い/柔らかい境界の二層を除去（boundary フィールドなし）',
    build: (input) => {
      let text = buildPragmaticErrorDetectorPrompt(input);
      text = removeExact(text, P3B_LINES, 'A3:P3B_LINES');
      text = replaceExact(text, P3C_WITH_BOUNDARY, P3C_WITHOUT_BOUNDARY, 'A3:P3C');
      text = removeExact(text, OUT_BOUNDARY_FIELD, 'A3:OUT_BOUNDARY_FIELD');
      text = replaceExact(text, OUT_ZONE_CONSISTENCY, OUT_ZONE_CONSISTENCY_A3, 'A3:ZONE');
      return text;
    },
    schema: a3OutputSchema,
    toRowFields: (o) => commonFields(o as CommonShape),
  },
  {
    key: 'a4',
    prompt_id: 'pragmatic-error-detector-v1-abl-a4',
    description: 'A4: 次元分解（Thomas 2次元）を除去（dimension / pragmalinguisticFlag なし）',
    build: (input) => {
      let text = buildPragmaticErrorDetectorPrompt(input);
      text = removeExact(text, P3A_LINE, 'A4:P3A_LINE');
      text = removeExact(text, P8_LINE, 'A4:P8_LINE');
      text = removeExact(text, OUT_DIMENSION_FIELD, 'A4:OUT_DIMENSION_FIELD');
      text = replaceExact(text, OUT_NOTES_WITH_DIMENSION, OUT_NOTES_WITHOUT_DIMENSION, 'A4:NOTES');
      text = removeExact(text, OUT_FLAG_LINE, 'A4:OUT_FLAG_LINE');
      text = replaceExact(text, OUT_ZONE_CONSISTENCY, OUT_ZONE_CONSISTENCY_A4, 'A4:ZONE');
      return text;
    },
    schema: a4OutputSchema,
    toRowFields: (o) => commonFields(o as CommonShape),
  },
];

export function resolveAblations(spec: string): AblationVariant[] {
  if (spec === 'all') return ABLATION_VARIANTS;
  const keys = spec.split(',') as AblationKey[];
  const unknown = keys.filter((k) => !ABLATION_VARIANTS.some((v) => v.key === k));
  if (unknown.length > 0) {
    throw new Error(`--ablation に不明な条件: ${unknown.join(',')}（a0,a1,a2,a3,a4 / all）`);
  }
  return keys.map((k) => ABLATION_VARIANTS.find((v) => v.key === k)!);
}
