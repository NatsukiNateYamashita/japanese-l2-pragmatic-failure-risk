/**
 * 語用論的エラー添削 — App Config
 *
 * @see src/types/apps/pragmatic-error-correction.ts — TypeScript インターフェース定義
 * @see docs/platform/app-registry.md カテゴリA
 */

import { z } from 'zod';
import { createAppInputSchema, shortTextSchema, optionalTranslation } from '@/lib/validators';
import { buildPragmaticErrorCorrectionPrompt } from '@/prompts/pragmatic-error-correction';
import {
  PRAGMATIC_ERROR_TYPES,
  ERROR_SEVERITY_LEVELS,
  PRAGMATIC_ERROR_CORRECTION_OUTPUT_SECTIONS,
  type PragmaticErrorCorrectionOutput,
} from '@/types/apps/pragmatic-error-correction';
import type { AppHandlerConfig } from '@/lib/ai/app-handler';

// ---------------------------------------------------------------------------
// 入力スキーマ（標準 + A4 固有フィールド）
// ---------------------------------------------------------------------------

const pragmaticCorrectionTextSchema = z
  .string()
  .min(1, '入力テキストは1文字以上必要です')
  .max(300, '入力テキストは300文字以内で入力してください');

const pragmaticCorrectionInputSchema = createAppInputSchema(pragmaticCorrectionTextSchema).extend({
  situation: z.string().max(200).optional(),
  scenarioBriefing: z.string().max(500).optional(),
  conversationContext: z.string().max(500).optional(),
  interlocutor: shortTextSchema.optional(),
  medium: shortTextSchema.optional(),
});

type PragmaticCorrectionInput = z.infer<typeof pragmaticCorrectionInputSchema>;

// ---------------------------------------------------------------------------
// 出力 Zod スキーマ
// ---------------------------------------------------------------------------

const pragmaticErrorSchema = z.object({
  expression: z.string().describe('問題のある表現'),
  errorType: z.enum(PRAGMATIC_ERROR_TYPES).describe('エラータイプ'),
  severity: z.enum(ERROR_SEVERITY_LEVELS).describe('重大度'),
  issue: z.string().describe('何が問題か'),
  issueTranslation: optionalTranslation().describe('Translation of issue'),
  suggestion: z.string().describe('修正案'),
  suggestionTranslation: optionalTranslation().describe('Translation of suggestion'),
});

const pragmaticCorrectionResultSchema = z.object({
  errors: z.array(pragmaticErrorSchema).max(5).describe('検出されたエラー一覧（プロンプトで最大3個を指示、5はZod安全弁）'),
  overallAssessment: z.string().describe('全体の評価サマリー'),
  overallAssessmentTranslation: optionalTranslation().describe('Translation of overallAssessment'),
  pragmaticScore: z
    .number()
    .int()
    .min(1)
    .max(5)
    .describe('語用論的適切さスコア: 1=非常に不適切, 5=適切'),
});

const correctionSuggestionSchema = z.object({
  correctedText: z.string().describe('修正後の全文'),
  correctionSummary: z.string().describe('修正の要約説明'),
  correctionSummaryTranslation: optionalTranslation().describe('Translation of correctionSummary'),
});

const transferAnalysisSchema = z.object({
  patterns: z
    .array(
      z.object({
        japanese: z.string().describe('日本語での語用論的振る舞い'),
        japaneseTranslation: optionalTranslation().describe('Translation of japanese'),
        nativeLanguage: z.string().describe('母語での語用論的振る舞い'),
        nativeLanguageTranslation: optionalTranslation().describe('Translation of nativeLanguage'),
        transferRisk: z.string().describe('転移リスクの説明'),
        transferRiskTranslation: optionalTranslation().describe('Translation of transferRisk'),
      }),
    )
    .max(3)
    .describe('転移パターン一覧'),
  advice: z.string().describe('学習アドバイス'),
  adviceTranslation: optionalTranslation().describe('Translation of advice'),
});

const pragmaticCorrectionOutputSchema = z.object({
  errorDiagnosis: pragmaticCorrectionResultSchema,
  correctionSuggestion: correctionSuggestionSchema.optional(),
  transferAnalysis: transferAnalysisSchema.optional(),
});

// ---------------------------------------------------------------------------
// App Config
// ---------------------------------------------------------------------------

export const pragmaticErrorCorrectionConfig: AppHandlerConfig<
  PragmaticCorrectionInput,
  PragmaticErrorCorrectionOutput
> = {
  featureType: 'pragmatic_error_correction',
  inputSchema: pragmaticCorrectionInputSchema,
  outputSchema:
    pragmaticCorrectionOutputSchema as z.ZodSchema<PragmaticErrorCorrectionOutput>,
  outputSections: PRAGMATIC_ERROR_CORRECTION_OUTPUT_SECTIONS,
  buildPrompt: buildPragmaticErrorCorrectionPrompt,
  model: 'gemini-2.5-flash',
};
