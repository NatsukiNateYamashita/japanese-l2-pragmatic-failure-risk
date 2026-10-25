/**
 * detector（検出型）モード — Zod スキーマ
 *
 * 入力: 構造化3パラメータ（上下・親疎・公私）＋任意の自由文補足。
 *   corrective の situation 系スキーマとは独立（detector の【場面】は
 *   composeSceneContext のテンプレート合成で作るため自由文 context を受けない）。
 *
 * LLM 出力: 離散値のみ（帯上の数値位置・チップ色は返させない — UI仕様書12 §2）。
 *   noAnswerProvided / meta はサーバー側で強制付与するためここには含めない。
 *
 * ⚠️ src/types/apps/pragmatic-error-detector.ts の型と対応関係にある。
 *    フィールド追加・削除は両方を同時に変更すること。
 */

import { z } from 'zod';
import {
  DETECTOR_BOUNDARIES,
  DETECTOR_CONFIDENCE_LEVELS,
  DETECTOR_CONTEXT_VARIANTS,
  DETECTOR_DIMENSIONS,
  DETECTOR_DIRECTIONS,
  DETECTOR_FORMALITIES,
  DETECTOR_HIERARCHIES,
  DETECTOR_NOTE_DIRECTIONS,
  DETECTOR_PRAGMALINGUISTIC_FLAGS,
  DETECTOR_VERDICTS,
  DETECTOR_ZONES,
} from '@/types/apps/pragmatic-error-detector';

/** 発話の上限は corrective（config.ts の 300）と揃える（A/B 比較の公平性） */
export const DETECTOR_INPUT_TEXT_MAX = 300;

/** 自由文補足の上限（12 §3 の任意欄。placeholder 例程度の短文を想定） */
export const DETECTOR_SCENE_NOTE_MAX = 200;

export const detectorInputSchema = z.object({
  inputText: z
    .string()
    .min(1, '入力テキストは1文字以上必要です')
    .max(DETECTOR_INPUT_TEXT_MAX, `入力テキストは${DETECTOR_INPUT_TEXT_MAX}文字以内で入力してください`),
  hierarchy: z.enum(DETECTOR_HIERARCHIES),
  distance: z.enum(DETECTOR_CONTEXT_VARIANTS),
  formality: z.enum(DETECTOR_FORMALITIES),
  sceneNote: z.string().max(DETECTOR_SCENE_NOTE_MAX).optional(),
  /**
   * 取得するコンテキストバリアント（既定: 3件全部）。
   * 部分失敗したバリアントの単独再試行時に ['far'] のように絞って渡す。
   */
  variants: z.array(z.enum(DETECTOR_CONTEXT_VARIANTS)).min(1).max(3).optional(),
});

export type DetectorInput = z.infer<typeof detectorInputSchema>;

const detectorRiskSchema = z.object({
  dimension: z.enum(DETECTOR_DIMENSIONS),
  boundary: z.enum(DETECTOR_BOUNDARIES),
  scope: z.string(),
  rationale: z.string(),
  confidence: z.enum(DETECTOR_CONFIDENCE_LEVELS),
});

const detectorNoteSchema = z.object({
  dimension: z.enum(DETECTOR_DIMENSIONS),
  direction: z.enum(DETECTOR_NOTE_DIRECTIONS),
  scope: z.string(),
  text: z.string(),
});

/** LLM に強制する構造化出力スキーマ（1バリアント分） */
export const detectorLlmOutputSchema = z.object({
  verdict: z.enum(DETECTOR_VERDICTS),
  risks: z.array(detectorRiskSchema).max(5),
  notes: z.array(detectorNoteSchema).max(5),
  sociopragmaticPosition: z.object({
    zone: z.enum(DETECTOR_ZONES),
    direction: z.enum(DETECTOR_DIRECTIONS),
  }),
  pragmalinguisticFlag: z.enum(DETECTOR_PRAGMALINGUISTIC_FLAGS),
  noticingQuestion: z.string(),
});

export type DetectorLlmOutput = z.infer<typeof detectorLlmOutputSchema>;
