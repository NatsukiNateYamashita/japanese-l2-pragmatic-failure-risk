/**
 * Gemini プロバイダ（評価バッチ）
 *
 * webapp と同じ generateStructured を直接使うが、リトライ方針が異なる:
 *   - temperature は 0.2 完全固定（length 時の 0.6 エスケープはしない）
 *   - 失敗（JSON壊れ・length 等）は同一パラメータで1回だけ再試行 → だめなら「欠損」として記録
 * 研究条件の均質性を webapp の可用性より優先する（計画の二本立て方針）。
 */

import { z } from 'zod';
import { generateStructured } from '@/lib/ai/generate-structured';
import {
  DETECTOR_MODEL,
  DETECTOR_PROMPT_ID,
  DETECTOR_TEMPERATURE,
} from '@/prompts/pragmatic-error-detector';
import { detectorLlmOutputSchema } from '@/app/api/apps/pragmatic-error-correction/detector/schema';
import { pragmaticErrorCorrectionConfig } from '@/app/api/apps/pragmatic-error-correction/config';
import { CORRECTIVE_PRODUCTION_PROMPT_ID, CORRECTIVE_SIMPLE_PROMPT_ID } from '../prompts';
import type {
  CorrectiveProductionRunResult,
  CorrectiveRunResult,
  DetectorRunResult,
  EvalMeta,
} from '../types';

/** 08 §2.2 CorrectiveOutput（研究成果物準拠の snake_case — 評価バッチ専用スキーマ） */
const correctiveOutputSchema = z.object({
  corrected_text: z.string(),
  note: z.string(),
});

function extractModelVersion(response: { modelId: string; body?: unknown }): string {
  const body = response.body;
  if (typeof body === 'object' && body !== null && 'modelVersion' in body) {
    const v = (body as Record<string, unknown>).modelVersion;
    if (typeof v === 'string' && v.length > 0) return v;
  }
  return response.modelId;
}

/** 同一パラメータで1回だけ再試行（温度エスケープなし＝条件均質） */
async function generateFixed<T>(schema: z.ZodSchema<T>, prompt: string) {
  const opts = {
    schema,
    prompt,
    model: DETECTOR_MODEL,
    temperature: DETECTOR_TEMPERATURE,
  };
  try {
    return await generateStructured(opts);
  } catch {
    return await generateStructured(opts);
  }
}

function buildMeta(promptId: string, modelVersion: string): EvalMeta {
  return {
    model: DETECTOR_MODEL,
    model_version: modelVersion,
    temperature: DETECTOR_TEMPERATURE,
    prompt_id: promptId,
    timestamp: new Date().toISOString(),
  };
}

export async function runGeminiDetector(prompt: string): Promise<DetectorRunResult> {
  const result = await generateFixed(detectorLlmOutputSchema, prompt);
  return {
    output: result.object,
    meta: buildMeta(DETECTOR_PROMPT_ID, extractModelVersion(result.response)),
    raw: JSON.stringify(result.object),
  };
}

export async function runGeminiCorrective(prompt: string): Promise<CorrectiveRunResult> {
  const result = await generateFixed(correctiveOutputSchema, prompt);
  return {
    corrected_text: result.object.corrected_text,
    note: result.object.note || null,
    meta: buildMeta(CORRECTIVE_SIMPLE_PROMPT_ID, extractModelVersion(result.response)),
    raw: JSON.stringify(result.object),
  };
}

/** 第3条件: 本番の出力スキーマ（SSOT import）で構造化生成 */
export async function runGeminiCorrectiveProduction(
  prompt: string,
): Promise<CorrectiveProductionRunResult> {
  const result = await generateFixed(pragmaticErrorCorrectionConfig.outputSchema, prompt);
  const o = result.object;
  return {
    corrected_text: o.correctionSuggestion?.correctedText ?? null,
    error_count: o.errorDiagnosis.errors.length,
    meta: buildMeta(CORRECTIVE_PRODUCTION_PROMPT_ID, extractModelVersion(result.response)),
    raw: JSON.stringify(o),
  };
}
