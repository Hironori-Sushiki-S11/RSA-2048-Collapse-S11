# AA-π 第6回補記：観測軸と有限精度（2026-12-29）

## 研究の中心
十進法だけを唯一の正しい観測軸とする理由はない。同じ円周率を保ったまま、観測軸の組み合わせで表記と演算の性質を変える。別の率を作る研究ではない。

[第6回](README.md)・[PR #81](https://github.com/Hironori-Sushiki-S11/RSA-2048-Collapse-S11/pull/81) のガウス積分 β = ∫ exp(−x²) dx（全実数上）について β²=π。混合位取り M の重みは右から 1, β, β², 10β², 100β², …。π=100_M、直径14の円周=1400_M、面積=4900_M。いずれも厳密な等式である。

## 有限資源と打ち切り
十進小数を有限桁で数値保持する場合、πの未取得部分が残り、近似誤差はゼロにならない。n桁で切り捨てた値 t_n について 0 < π−t_n < 10^(−n)。直径 D>0 の円周誤差は D(π−t_n)、面積誤差は D²(π−t_n)/4。

| 表記 | 円周率との差 |
|---|---|
| 3.14 | 約0.00159265 |
| 3.14159 | 約0.00000265 |
| 100_M | 0（厳密な軸の定義の下で） |

有限の数字列と軸の厳密な定義を保持すれば、整数係数の演算ではπの十進桁を展開する必要がなく、打ち切り誤差を導入しない。これは情報の切り捨てではなく保持場所の変更である。十進法でも記号πを保持する厳密演算は可能であり、混合位取りの利点はその関係を数字列の位取りに組み込む点にある。

M の現行規則で円周と面積がともに有限桁となる正の有理数直径は偶数に限る。有理数係数を別途保持する拡張表現は可能だが、現行 M の数字列と区別する。πの無理性は基数に依存しない。有限表記と有理数化は別である。物理測定や数値への変換、β自体の数値近似には有限精度の制約が残る。

## 証跡
PR #81 はマージ済み（f64024b1052c0a97650c1184838ee1972f370be9）。確認した GitHub Actions: [AA-pi reproduction](https://github.com/Hironori-Sushiki-S11/RSA-2048-Collapse-S11/actions/runs/52487637538)、[Verify AA Independent Reproduction](https://github.com/Hironori-Sushiki-S11/RSA-2048-Collapse-S11/actions/runs/52487637500) は成功。

[訂正と集計基準](../CHATGPT_CORRECTION_AND_HANDOVER_20261229.md)に従い、[旧版](https://github.com/Hironori-Sushiki-S11/RSA-2048-Collapse-S11/blob/d78632b7d7c857c07cadd52518a603938e3a59ab/AA-pi/round-06/FINITE_PRECISION.md)の除外集計と上位桁だけの照合を以下の全件検査に置き換えた。旧版の時間は性能評価に使わない。

## 全件検査（2026年12月31日）

直径1〜1,000の各整数について円周 C と面積 S を1件ずつ記録した。現行 M で表せない奇数直径の面積も分母に含む。

| 対象 | 全件 | 成立・復号一致 | 表記非成立 | 復号不一致 | 成立率 |
|---|---:|---:|---:|---:|---:|
| 円周 | 1,000 | 1,000 | 0 | 0 | 100% |
| 面積 | 1,000 | 500 | 500 | 0 | 50% |
| 全出力 | 2,000 | 1,500 | 500 | 0 | 75% |

円周と面積がともに成立した円は **500 / 1,000個（50%）**。直径1では円周は 100_M、面積は π/4 で、面積の係数 1/4 を表記非成立として残す。

第6回の条件に従い、β²=π を前提に、π の係数 q が整数なら M の数字列を作る。復号では右から順に全桁を読み、重み (1, β, β²) に対応する係数を (0, 0, q) と比較する。各出力は rows に係数・表記・復号値・判定を保持する。表記非成立の場合、表記と復号値は None とする。

成立した各数字列の下位2桁を一つずつ 0 から 1 に変更した。1 の位と β の位で各1,500件、計3,000件すべての変化を検出した。この追加検査は全出力の分母に含めない。冒頭の3行は従来の積分区間幅の参考計算で、表示時のみ浮動小数点に変換する。

## English summary
Decimal truncation of π necessarily introduces nonzero error under finite numerical precision. The exact Gaussian-integral axis combined with decimal place weights permits finite numeral strings for π and integer multiples of π without decimal truncation during exact coefficient arithmetic. This preserves the same circle constant; it does not change its irrationality. Exact symbolic decimal-coefficient arithmetic is also possible. Physical measurement and numerical evaluation remain subject to finite precision.

The revised check includes all 2,000 outputs for integer diameters 1 through 1,000. All 1,000 circumferences and 500 areas matched after decoding every digit. The remaining 500 areas were unrepresentable under M. Coverage was 75% of outputs and 50% of circles for both quantities together. Separate tests detected all 3,000 single-digit changes in the two lowest positions.

## 標準出力（Python 3.12.16、アサーション有効）

集計の順序は（成立・復号一致、表記非成立、復号不一致）。

```text
3 0.0023082596701365647
5 2.1129296468322765e-08
7 8.995744344506644e-16
C (1000, 0, 0)
S (500, 500, 0)
total (1500, 500, 0)
both 500 / 1000
detected changes (1, beta) [1500, 1500]
```

## 再現コード

```python
from fractions import Fraction as F
from math import factorial

# ガウス積分の区間幅の参考計算。全件集計とは独立。
for r in (3, 5, 7):
    n = 4*r*r + 1
    a = [F(2*r*(-r*r)**k, factorial(k)*(2*k+1)) for k in range(n+1)]
    lo = sum(a)
    hi = sum(a[:-1]) + F(1, r*2**(r*r))
    print(r, float(hi*hi - lo*lo))

def decode(word):
    # 1, β, β² の係数を返す。今回の対象は小数点なしの M。
    if len(word) < 3 or any(x not in "0123456789" for x in word):
        raise ValueError(word)
    coeff = [0, 0, 0]
    for j, x in enumerate(reversed(word)):
        if j < 2:
            if x not in "01":
                raise ValueError(word)
            coeff[j] = int(x)
        else:
            coeff[2] += int(x) * 10**(j-2)
    return tuple(coeff)

assert decode("100") == (0, 0, 1)
assert decode("101") == (1, 0, 1)
assert decode("110") == (0, 1, 1)

rows = {}
detected = [0, 0]
for d in range(1, 1001):
    for kind, q in (("C", F(d)), ("S", F(d*d, 4))):
        target = (0, 0, q)
        word = str(q.numerator) + "00" if q.denominator == 1 else None
        value = None if word is None else decode(word)
        if word is None:
            status = "unrepresentable"
        else:
            status = "match" if value == target else "mismatch"
            for j in (0, 1):
                changed = list(word)
                changed[-1-j] = "1"
                detected[j] += decode("".join(changed)) != target
        rows[d, kind] = (q, word, value, status)

def counts(records):
    return tuple(sum(row[-1] == s for row in records)
                 for s in ("match", "unrepresentable", "mismatch"))

assert len(rows) == 2000
for kind in ("C", "S"):
    group = [rows[d, kind] for d in range(1, 1001)]
    print(kind, counts(group))
    for d, row in enumerate(group, 1):
        expected = "match" if kind == "C" or d % 2 == 0 else "unrepresentable"
        assert row[-1] == expected, (d, kind, row)

both = sum(all(rows[d, k][-1] == "match" for k in ("C", "S"))
           for d in range(1, 1001))
print("total", counts(rows.values()))
print("both", both, "/", len(rows)//2)
print("detected changes (1, beta)", detected)
assert counts(rows.values()) == (1500, 500, 0)
assert both == 500 and detected == [1500, 1500]
```
