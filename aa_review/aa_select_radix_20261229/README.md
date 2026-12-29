# AA本体の性能検証 ｜ 次に読む基数を選ぶ

2026-12-29 · IKERUSIKI Theory · 研究構想 Ikeru Hironori（蘇 博則）

この実験は、保有情報から次の基数を選ぶ AA の Select を評価します。π の桁列を共通のテストデータとして使います。評価対象は観測方式であり、π 固有の新しい性質は主張しません。

[旧PR #78](https://github.com/Hironori-Sushiki-S11/RSA-2048-Collapse-S11/pull/78) での仮称は「AA-π 第5回」です。[事前の判定基準](PROTOCOL.md)と検算ログには当時の番号を残しています。AA-π の第1〜4回とは別に再現できます。

**新しい200段階で、AAのSelectが選んだ基数と2進の共同観測が、双方の単独観測を超えたのは52回。事前に決めた固定軸では16回でした。** これを「相互補完」と定義した[実行前の判定基準](https://github.com/Hironori-Sushiki-S11/RSA-2048-Collapse-S11/blob/a0cb29954737352aac15194cbcecdc21e2626b9b/AA-pi/round-05/PROTOCOL.md)を満たしました。

[実験コード](experiment.py) · [全401段階と全候補](trace.csv) · [集計](results.json) · [別式による検算](crosscheck.py) · [実行ログ](run.log) · [SHA-256](SHA256SUMS)

## 具体例

[AA-π 第4回](../../AA-pi/round-04/README.md)の第92段階では、2進182桁と7進65桁の組み合わせに相互補完がありました。今回、同じ2進182桁だけを選択器に渡すと、13候補から7進を選びました。この例は既知範囲に含め、新範囲の採点から除外しています。

| 保持した2進の小数桁数 | 選択 | 2進だけで読める10進桁数 | 選択した軸だけ | 共同観測 |
| ---: | --- | ---: | ---: | ---: |
| 182（既知） | 7進 | 53 | 54 | **55** |
| 205（新規） | 14進 | 61 | 60 | **62** |

205ビットの例では、単独で読める桁が少ない14進の情報が、2進で判別できなかった次の桁を確定させました。このとき5進固定では61桁でした。

## 新しい200段階の比較

| 選び方 | 相互補完の回数 | 2進単独から増えた10進桁数の合計 |
| --- | ---: | ---: |
| Select | **52** | 72 |
| 5進固定（事前に選定） | 16 | 40 |
| 7進固定 | 13 | 42 |
| 6進固定（新範囲を見た後での最多） | 19 | 49 |
| 2進を1桁延長 | 対象外 | 60 |
| 読取上限をすべて2進に使用 | 対象外 | 18,229 |

全候補を事後に採点すると、補完できる候補が存在したのは64段階。Selectはうち52段階（81.25%）で補完でき、12段階を逃しました。5進固定と比較すると、両者で補完15回、Selectだけ37回、固定だけ1回、双方とも補完なし147回です。

### 選択時に使える情報

- π の整数部3と小数部の先頭 n ビットを保持します。第4回で扱った範囲 n=1〜201 で固定軸を決め、n=202〜401を主判定に使います。各段階で選択器を初期化します。
- 3〜16進から10進を除外した13候補が対象です。第2軸は基数 b について b^k ≤ 2^(n+1) となる最大の k 桁です。既知の整数部を除き、桁列をまとめて符号化する場合の上限です。
- 各候補の目盛りで保持区間を分けます。保持区間内で一様と仮定し、補完に成功する部分の長さの割合が最大の基数を選びます。同点では期待確定桁数、次いで小さい基数を優先します。
- 選択時に第2軸の実際の値と10進の答えは渡しません。選択後に実際の桁列を読み、採点用に他の候補も照合します。主実験の桁列は Machin の公式で生成し、検算は逆正接の別の和と有理数区間で行います。

### この結果で分かる範囲

第4回の多角形の倍増段階と今回の n は別の尺度です。今回は同一の π の重なり合う桁列を調べています。独立な200個の数を測定した結果とはいえません。

第2軸の先頭から読むと、既知の2進区間と大半の情報が重複します。保持済み n ビットにさらに n+1 ビットを加えて2進を延長する対照が、確定桁数の合計では優位でした。合計は各段階での増分の和で、異なる桁の総数ではありません。条件付き圧縮や選択に必要な計算時間は比較していません。

## 再現手順

このフォルダで Python 3.12.16 を使って実行します。記録5点の SHA-256 を調べ、一時フォルダでこの実験だけを再実行します。生成物3点の一致を確認し、別式で検算します。

```sh
python3 verify.py
```

## English summary

This AA Select benchmark uses π as test data. Its original protocol and logs retain the working label “AA-π 05”. Given a binary prefix of π, Select chose one of 13 other bases before seeing the second prefix. In 200 new prefix lengths, the intersection yielded more decimal places than either input alone in 52 cases. A fixed base chosen on the earlier range achieved 16. At 205 bits, the binary and base-14 prefixes resolved 61 and 60 decimal places separately, and 62 together. Extending the binary prefix with the full reading budget yielded far more digits overall. The primary finding concerns complementary intervals, not computational speed.
