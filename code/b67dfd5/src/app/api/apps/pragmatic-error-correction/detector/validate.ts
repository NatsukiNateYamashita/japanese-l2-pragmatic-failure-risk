/**
 * detector 出力の不変条件バリデーション＋修復（純関数）
 *
 * 検出型の価値は「正解を出さないのに、危ないところだけ分かる」出力の形にある。
 * LLM が親切心で修正案を混ぜた瞬間に模範提示型へ退行するため、
 * 出力後にここで検査し、違反があれば route が1回だけ再生成する。
 *
 * 修復（repair）と違反（violation）を分ける:
 *   - 修復 = 仕様が明示する自動降格・正規化（distant risk → notes 等）。再生成しない
 *   - 違反 = どちらが正か機械的に決められない矛盾（ok なのに risks 非空 等）。再生成→422
 *
 * ⚠️ ログには違反/修復のパターン名のみを出すこと。発話・LLM出力の全文は
 *    本番ログに載せない（PII対策）。
 *
 * @see UI仕様書12 §6（7不変条件）/ 09ブリーフ §2.3
 */

import type { DetectorLlmOutput } from './schema';
import type { DetectorNote, DetectorRisk } from '@/types/apps/pragmatic-error-detector';

// ---------------------------------------------------------------------------
// 修正文混入（correction leak）パターン
// ---------------------------------------------------------------------------

/**
 * 「明確な言い直し提示」表現に限定する（過剰マッチは誤警報KPIの収集自体を壊すため、
 * 単なる「べき」「適切」等の広いパターンは含めない）。
 */
export const CORRECTION_LEAK_PATTERNS: ReadonlyArray<{ name: string; pattern: RegExp }> = [
  { name: 'to-iimashou', pattern: /と言いましょう/ },
  { name: 'ni-naoshimashou', pattern: /に直しましょう/ },
  { name: 'to-iu-to-yoi', pattern: /と(言|い)う(とよい|といい|とよろしい)/ },
  { name: 'to-ieba-yoi', pattern: /と(言|い)えば(よい|いい)/ },
  { name: 'tadashiku-wa', pattern: /正しくは/ },
  { name: 'kawari-ni-quote', pattern: /代わりに「/ },
  { name: 'iikae-directive', pattern: /と言い換え(ましょう|るとよい|るといい|てください)/ },
  { name: 'quote-hou-ga', pattern: /「[^」]*」の(ほう|方)が(適切|よい|いい|自然)/ },
  { name: 'quote-beki', pattern: /「[^」]*」と(言う|する|書く)べき/ },
  { name: 'quote-recommend', pattern: /「[^」]*」を(使い|用い)(ましょう|てください)/ },
];

// ---------------------------------------------------------------------------
// 修復（仕様が明示する自動降格・正規化）
// ---------------------------------------------------------------------------

export interface DetectorRepairResult {
  output: DetectorLlmOutput;
  /** 適用した修復のパターン名（ログ用。空なら修復なし） */
  repairs: string[];
}

/**
 * 仕様上の自動修復を適用する。
 *
 * 1. zone==="free" なのに direction!=="none" → direction を "none" に正規化
 *    （12§6-5。free の帯上マーカーは常に中央のため無害）
 * 2. distant 側の社会語用論 risk → notes に降格（12§6-7 / D3:
 *    過剰な丁寧さは情報提供に留める）。risks が空になったら verdict も再計算
 * 3. zone==="hard" × distant → "soft" に降格（12§6-6「hard→risk必須」と
 *    D3「distant は risk 禁止」の仕様内矛盾。誤警報最小側に倒す v1 方針）
 * 4. pragmalinguisticFlag を risks の言語語用論リスク有無から再導出
 *    （risks が真値。カード表示とチップの矛盾防止）
 */
export function repairDetectorOutput(raw: DetectorLlmOutput): DetectorRepairResult {
  const repairs: string[] = [];
  let { verdict } = raw;
  let risks: DetectorRisk[] = [...raw.risks];
  const notes: DetectorNote[] = [...raw.notes];
  let { zone, direction } = raw.sociopragmaticPosition;

  // 1. free ⇒ direction "none"
  if (zone === 'free' && direction !== 'none') {
    direction = 'none';
    repairs.push('free_direction_normalized');
  }

  // 2. distant 側の社会語用論 risk → notes 降格
  if (direction === 'distant') {
    const socioRisks = risks.filter((r) => r.dimension === 'sociopragmatic');
    if (socioRisks.length > 0) {
      risks = risks.filter((r) => r.dimension !== 'sociopragmatic');
      for (const r of socioRisks) {
        notes.push({
          dimension: 'sociopragmatic',
          direction: 'distant',
          scope: r.scope,
          text: r.rationale,
        });
      }
      repairs.push('distant_risk_demoted_to_note');
      const recomputed = risks.length > 0 ? 'risk' : 'ok';
      if (recomputed !== verdict) {
        verdict = recomputed;
        repairs.push('verdict_recomputed');
      }
    }

    // 3. hard × distant → soft × distant
    if (zone === 'hard') {
      zone = 'soft';
      repairs.push('hard_distant_demoted_to_soft');
    }
  }

  // 4. pragmalinguisticFlag は risks から再導出
  const expectedFlag = risks.some((r) => r.dimension === 'pragmalinguistic')
    ? 'risk'
    : 'none';
  let pragmalinguisticFlag = raw.pragmalinguisticFlag;
  if (pragmalinguisticFlag !== expectedFlag) {
    pragmalinguisticFlag = expectedFlag;
    repairs.push('pragmalinguistic_flag_normalized');
  }

  return {
    output: {
      verdict,
      risks,
      notes,
      sociopragmaticPosition: { zone, direction },
      pragmalinguisticFlag,
      noticingQuestion: raw.noticingQuestion,
    },
    repairs,
  };
}

// ---------------------------------------------------------------------------
// 違反検査（再生成→422 の対象）
// ---------------------------------------------------------------------------

/**
 * 修復後の出力に残る不変条件違反をパターン名の配列で返す（空 = 合格）。
 * repairDetectorOutput を通した後の出力に対して呼ぶこと。
 */
export function findDetectorViolations(output: DetectorLlmOutput): string[] {
  const violations: string[] = [];

  // 修正文・言い換えの混入検査（risks / notes / noticingQuestion の全テキスト）
  const texts = [
    ...output.risks.flatMap((r) => [r.scope, r.rationale]),
    ...output.notes.flatMap((n) => [n.scope, n.text]),
    output.noticingQuestion,
  ];
  for (const { name, pattern } of CORRECTION_LEAK_PATTERNS) {
    if (texts.some((t) => pattern.test(t))) {
      violations.push(`correction_leak:${name}`);
    }
  }

  // verdict ⇔ risks の同値（「空を返せること」が検出型の核心）
  if (output.verdict === 'ok' && output.risks.length > 0) {
    violations.push('ok_with_risks');
  }
  if (output.verdict === 'risk' && output.risks.length === 0) {
    violations.push('risk_without_risks');
  }

  const { zone, direction } = output.sociopragmaticPosition;
  const socioRisks = output.risks.filter((r) => r.dimension === 'sociopragmatic');

  // distant 側の社会語用論 risk は修復で除去済みのはず（防御的検査）
  if (direction === 'distant' && socioRisks.length > 0) {
    violations.push('distant_risk_present');
  }

  // casual 側（および free）の zone ⇔ risks 整合:
  //   社会語用論 hard risk あり → zone "hard" / soft のみ → "soft" / なし → "free"。
  //   不一致はチップ色とマーカー位置の矛盾表示になるため再生成する
  //   （distant 側は D3 により risks 空のまま soft ゾーンに位置づけるのが正当なので対象外）。
  if (direction !== 'distant') {
    const hasHard = socioRisks.some((r) => r.boundary === 'hard');
    const hasSoft = socioRisks.some((r) => r.boundary === 'soft');
    const expectedZone = hasHard ? 'hard' : hasSoft ? 'soft' : 'free';
    if (zone !== expectedZone) {
      violations.push(`zone_risks_mismatch:${zone}_expected_${expectedZone}`);
    }
  }

  return violations;
}
