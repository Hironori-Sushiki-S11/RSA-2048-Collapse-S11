# PureAA の設計評価と独立検証ガイド（v1 → v2）

[English](EVALUATION_EN.md) · [研究概要](../README.md) · [査読ガイド](../AI_REVIEW_GUIDE.md)

**保持する座標数はどちらも9個。第9軸の選び方を変えると、区別できる住所は23種類から24種類に増えました。** この結果から、選択に要した計算と、選択後に保存する情報を分けて評価できます。

本稿は公開コードと再実行結果に基づくプロジェクトの評価資料です。外部の第三者による監査完了を示すものではありません。

## 1. 同じ初期状態からの二つの実験

対象は $N=2^E+\delta$ で表した24整数（100,000,001〜100,061,747桁）。指数と差分から `(pow(2, E, q) + delta) % q` で座標を計算します。初期軸は `3, 5, 7, 11, 13, 17, 19, 23`。各ペアの差分は共通で、指数差を $7920k$（$k=1,\ldots,12$）に設定して衝突を作りました。

| 段階 | 第9軸 | 分離した指定ペア | 住所の種類 | 再計算不一致 |
|---|---|---:|---:|---:|
| 初期8軸 | なし | 0/12 | 12 | 対象外 |
| v1 · PR #13 | 固定29 | 11/12 | 23 | 0 |
| v2 · PR #14 | 自律選択47 | 12/12 | 24 | 0 |

v2は初期8軸から選び直します。v1の住所に第10軸を追加する手順ではありません。C06の2整数は mod 29 でどちらも8、mod 47 では29と41になります。

## 2. 何を選び、何を保存したか

v2は指定12ペアのうち住所が一致するものを検出し、29以上の素数50個を候補として昇順に評価します。分離数が最大の軸を選び、同点では最小の軸を採用します。今回は6候補目で全ペアが分かれ、評価を終了しました。

| q | 29 | 31 | 37 | 41 | 43 | **47** |
|---|---:|---:|---:|---:|---:|---:|
| $\mathrm{ord}_q(2)$ | 28 | 5 | 36 | 20 | 14 | 23 |
| 分離ペア数 | 11 | 0 | 0 | 0 | 11 | **12** |

表はコードの入力条件から検算できます。衝突が残るのは2の乗法位数が指数差を割り切る場合です。29と43では $k=7$ のC06だけが残ります。47では位数23がどの指数差も割り切りません。コードは各候補の剰余を計算して採点します。位数はこの結果を説明するために使っています。

**1ラウンドで追加した軸は1本、評価した軸は6本です。** 採点には $6\times12\times2=144$ 回の剰余計算を使い、採用した47の座標を24整数分再計算して追記します。初期観測と全座標の再計算監査にも費用がかかります。今回の集合で必要な追加軸数は最小の1本ですが、総計算量の最小性は未検証です。

## 3. IKERU TABLE と資源の評価

IKERU TABLE では、各要素が互いの働きをどう支えるかを見ます。既存の住所が衝突の検出に役立ち、衝突が選択の基準を与え、再計算が更新後の整合性を確かめます。

| 観点 | 実装で確認すること |
|---|---|
| 計算資源 | 疎な構成要素から座標を生成し、候補評価の費用も数える。 |
| 情報保存 | 先頭8座標を保持して末尾に追記する。 |
| 自律性 | 人が定めた候補集合と採点規則の中で、衝突状態に応じて軸を決める。 |
| 拡張性 | 指定ペアの衝突が消えると停止する。今回は1ラウンドで終了した。 |
| 正確性 | 全24住所の一意性と、同じ式による再計算の一致を別々に調べる。 |
| 持続性 | 一つの実行内で既存の座標を次の判断に使う。長期運用時の費用は未測定。 |

**すでに得た情報の関係を生かして、次の識別に必要な追加作業をどこまで減らせるか。** これを検証するには、同じ入力と最終判定条件で、固定軸と適応選択の時間・メモリ・未識別数を比較する必要があります。今回の第一層の結果から、任意の整数の一意識別、汎用因数分解、RSA解読、速度や消費電力の優位は導けません。

## 4. 再現と照合

下記の固定版で台帳を確認し、査読手順に従って両版を再実行します。記載のSHA-256は計時値を除く `core` のものです。別検算では全276通りを比較し、初期・v1・v2の衝突が順に12、1、0組となることを確認できます。

[PR #13](https://github.com/Hironori-Sushiki-S11/RSA-2048-Collapse-S11/pull/13) · [PR #14](https://github.com/Hironori-Sushiki-S11/RSA-2048-Collapse-S11/pull/14) · [SHA256SUMS.txt](https://github.com/Hironori-Sushiki-S11/RSA-2048-Collapse-S11/blob/a74ab60d45eeaff7cc71bb1b7e7c31b06a540d2a/aa_review/aa_100m_digits_sparse_20261213/SHA256SUMS.txt) · [REVIEW_TASK.md](https://github.com/Hironori-Sushiki-S11/RSA-2048-Collapse-S11/blob/a74ab60d45eeaff7cc71bb1b7e7c31b06a540d2a/aa_review/aa_100m_digits_sparse_20261213/REVIEW_TASK.md)

- v1 · [Python](https://github.com/Hironori-Sushiki-S11/RSA-2048-Collapse-S11/blob/a74ab60d45eeaff7cc71bb1b7e7c31b06a540d2a/aa_review/aa_100m_digits_sparse_20261213/pureaa_100m_digits_nondestructive_bench.py) · [JSON](https://github.com/Hironori-Sushiki-S11/RSA-2048-Collapse-S11/blob/a74ab60d45eeaff7cc71bb1b7e7c31b06a540d2a/aa_review/aa_100m_digits_sparse_20261213/pureaa_100m_digits_results.json)  
  `783e7ac5360bae45a1e3c988010113a36e85fe200321c8a85d26e81440882134`
- v2 · [Python](https://github.com/Hironori-Sushiki-S11/RSA-2048-Collapse-S11/blob/a74ab60d45eeaff7cc71bb1b7e7c31b06a540d2a/aa_review/aa_100m_digits_sparse_20261213/pureaa_100m_digits_adaptive_v2.py) · [JSON](https://github.com/Hironori-Sushiki-S11/RSA-2048-Collapse-S11/blob/a74ab60d45eeaff7cc71bb1b7e7c31b06a540d2a/aa_review/aa_100m_digits_sparse_20261213/pureaa_100m_digits_adaptive_v2_results.json)  
  `931fdb6e328e3c84b9dca036805e4c8ac0cc6b244f054398e0bc8be5dbd3eb4b`
