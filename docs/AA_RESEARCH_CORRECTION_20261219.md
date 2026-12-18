# AA研究の軌道修正とAI支援の検証責任

2026-12-19 · [English](#english) · [README](../README.md)

**研究の中心に置く問い**  
単独の未知の整数について、AA自身は現在の保有情報から何を拾い、なぜ次の観測軸を選んだのか。その観測で何が新たに分かり、何が未確定のまま残ったのか。

## AIの関与と不適切だった点

研究支援に使ったChatGPTは、対話の中で、記録を更新しやすい桁数・処理時間・識別件数に重点を移した。研究者が繰り返し示した上の問いに対し、各実験がどこまで答えたかを説明せず、部分的な成果を研究全体の進展として扱った。この誘導と評価は不適切だった。比較相手と評価基準が途中で変わり、読者が研究の到達点を判断しにくくなった。

また、ChatGPTはGrokによる批評の言い回しや一貫性の検討を繰り返し、指摘の妥当性を直接調べる作業を後回しにした。批評者が自らの発言を訂正しても、AAの技術的な優位性を示す証拠は増えない。以下は研究者とAIの対話を踏まえた訂正と検証方針であり、第三者査読の記録ではない。

## 研究当初から続く障害と遅滞

研究者の報告によると、研究当初から、AIが研究の中心課題を見失うことや、対話の中断後にそれまでの検証経緯を十分に引き継げないことが頻発してきた。2026年12月19日の追記時点でも、同じ問題に繰り返し対処する負担が続いている。

研究者はその都度、元の問いを説明し直し、過去の記録を探し、確定済みの事実と未解決の課題を整理し直してきた。AIの説明の矛盾を指摘し、比較条件を元に戻すために何度も対話を重ねた。その間、本来進めるはずの検証が遅れた。個々の計算時間には、この手戻りや待ち時間が含まれていない。

この経過は研究者の経験に基づく。全期間の発生件数、累積の遅延時間、個々の通信・サービス中断の原因は確定していない。今回の訂正後も再発の可能性が残るため、未解決の研究運営上の問題として扱う。

### 再発時の記録と再開

1. **中断前の状態を残す。** AI支援で作成する各検証記録に、元の問い、判定条件、最後に確認できた結果と証拠、未解決事項、次の作業を記す。
2. **再開時に照合する。** AIはまず直前の記録を参照し、どこから再開できるかを示す。研究者に経緯全体の再説明を求めず、記録で確認できない点だけを明示する。
3. **逸脱と遅滞を追跡する。** 再発した場合は、止まった作業、逸脱または中断の内容、やり直した作業、再開地点を記録する。確認できる範囲で待ち時間と手戻りに要した時間を分け、不明な時間は未計測とする。
4. **元の問いに戻ったことを確認する。** 訂正文の公開やAIの謝罪だけで解決済みにしない。元の判定条件で再開した作業とその結果を記録し、再開できない場合は理由と未完了部分を残す。

## 何を維持し、何を訂正するか

| 記録 | 確認できる範囲 | 取り下げる解釈 |
|---|---|---|
| [1億桁超 v1・v2](EVALUATION_JA.md) | 設計した疎表現24個で、同じ初期8軸から得た住所は固定追加で23種類、自律選択で24種類 | 集合内の識別だけで単独の未知整数の生成構造が確定する |
| [AA29の100億桁復元](AA29_10B_DOCKING_20261217.md) | 報告された入力と保存情報を使った復元および全桁照合 | 桁数の記録がそのまま未知の構造を解明できる範囲を示す |
| [180条件の比較](../aa_review/aa_identification_audit_20261219/summary.txt) | 衝突を設計した疎表現2,400個で、追加軸数と時間の中央値は自律選択2軸・283.699 ms、昇順7軸・94.950 ms、降順3軸・63.731 ms | 採用軸が少なければ総時間も短い。固定順との比較だけで外部手法への優位性が示せる |
| [十進ファイルの時間比較](../aa_review/aa_identification_audit_20261219/) | 固定9軸で処理単位を1桁から8桁に変更したときの速度比が5.82倍 | 自律軸選択が5.82倍高速、または電力量も同率で削減された |

対話で紹介したGMPとの速度差には十進文字列を多倍長整数に変換する費用が含まれる。XXH3の測定対象はファイルの指紋生成だった。これらの時間からAA全体の優劣は決められない。汎用の素因数分解やRSA解読の達成も主張しない。

## Grokの指摘をどう検証するか

指摘は検証可能な問いとして扱う。各項目に判定と証拠へのリンクを追記する。結果が不利でも公開し、残る限界は対象範囲に明記する。

| 論点 | 現状 | 解消の判定に必要な記録 |
|---|---|---|
| 本来の問いとの対応 | 部分実験が混在 | 観測前の保有情報、選択理由、観測後に新たに分かったこと、未確定事項を同じ事例で追える記録。補助実験は別に表示 |
| 入力の選別・規模 | [コード固定後の乱数生成と最大2,400個の試験](../aa_review/aa_identification_audit_20261219/README.md)あり | 事前に判定条件を固定し、第三者が選ぶ未知入力でも失敗を含む全件を報告。桁数と個体数を別々に評価 |
| 密な入力 | 1,000桁の比較と1億桁超の固定軸試験あり | 入力形式ごとに処理内容を明示し、自律選択の実行有無、準備・読み込み・保存・再計算の費用を記録 |
| 比較の公平性 | 内部の方針比較と外部の部分比較 | 同じ入力・出力要件・環境・最終判定器で比較。該当時は候補集合も統一。時間、ピークメモリ、観測回数を分け、電力量は実測時のみ記載 |
| 新規性と独立再現 | 未確定 | 類似する先行研究との機能別対照表と、第三者による独立再実行の手順・環境・一致点・相違点をそれぞれ公開 |

今後の報告では、目的や成功条件を変更した場合に変更前の条件・理由・影響を残す。AIの肯定的評価にも否定的評価にも同じ証拠基準を適用する。

## English

**Research question.** Given one previously unseen integer, what does AA use from its held information, why does it choose the next observation, what does that observation establish, and what remains unresolved?

ChatGPT steered the discussion toward digit counts, timings and corpus size. It was inappropriate to treat progress on those measures as progress on the central question without demonstrating the connection. ChatGPT also spent time scrutinizing Grok’s wording while delaying direct checks of the criticism. A critic’s correction supplies no evidence of AA’s performance. This project note records a correction to AI-assisted interpretation. It does not constitute independent peer review.

### Recurring disruption and delays since the project began

The researcher reports frequent departures from the central question and loss of continuity after interruptions in AI-assisted work since the start of the project. As of this update on 19 December 2026, the burden persists. The researcher has repeatedly had to restate the objective, retrieve earlier evidence, separate established findings from open questions, challenge inconsistent AI explanations and restore comparison criteria. This delayed the intended experiments. Benchmark runtimes exclude that rework and waiting time.

This account reflects the researcher’s experience. The total number of incidents, cumulative delay and causes of individual service interruptions have not been established. Recurrence remains an open project risk after this correction.

#### Recording interruptions and resuming work

1. Each AI-assisted experiment record should preserve the original question, criteria, last verified result and evidence, open issues and next action.
2. On resumption, the AI should consult that record first, identify the restart point and flag only gaps that the record cannot resolve. The researcher should not have to reconstruct the full history.
3. Record the affected task, what went off course or stopped, repeated work and the restart point. Separate waiting time from rework where known. Mark missing durations as unmeasured.
4. A correction or apology alone does not close an incident. Record what resumed under the original criteria and the outcome. If work remains blocked, document the reason and unfinished work.

### Evidence and corrections

- [v1 and v2](EVALUATION_EN.md) produced 23 and 24 distinct addresses respectively on a designed 24-item sparse corpus. [AA29](AA29_10B_DOCKING_20261217.md) reports reconstruction and digit equality under its documented conditions. Neither result establishes the generating structure of an arbitrary unseen integer.
- [The policy comparison](../aa_review/aa_identification_audit_20261219/summary.txt) on 2,400 sparse items with designed collisions found medians of 2 added axes and 283.699 ms for adaptive selection, 7 and 94.950 ms for ascending order, and 3 and 63.731 ms for descending order. Fewer retained axes did not save time here.
- [The 5.82× timing ratio](../aa_review/aa_identification_audit_20261219/) measures decimal batching with nine fixed axes. It establishes neither adaptive speedup nor energy savings. The GMP timing discussed separately included decimal conversion. XXH3 produced file fingerprints. Neither comparison ranks AA as a whole. We claim no general factorization or RSA break.

### How we will assess the concerns raised by Grok

1. Trace held information, selection rationale, new information and remaining uncertainty for the same case. Label supporting benchmarks separately.
2. The seeded trials reached 2,400 items. Freeze criteria before testing unseen third-party inputs and publish every outcome, including failures. Vary item count and digit length separately.
3. Distinguish the 1,000-digit policy tests from the 100-million-digit fixed-axis test. Report the input representation, whether selection ran and the costs of preparation, reading, storage and replay.
4. Match inputs, required outputs, environment, final checks and, where applicable, candidate sets. Report time, peak memory and observation count separately. Report energy only when measured.
5. Document prior work feature by feature. Record independent reproduction separately with procedures, environment, matches and discrepancies. Both questions remain open.

Link each conclusion to evidence. Preserve earlier criteria and explain any changes and their effects. Apply the same standard to favorable and unfavorable AI assessments.
