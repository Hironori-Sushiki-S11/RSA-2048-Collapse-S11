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

対話中に報告された500件および1500件の独立実行については実行証跡が確認できないため、実測成果として登録しない。直径1〜1000のうち円周1000件、面積500件が有限表記可能という件数は上記の必要十分条件から導かれる理論値である。

## English summary
Decimal truncation of π necessarily introduces nonzero error under finite numerical precision. The exact Gaussian-integral axis combined with decimal place weights permits finite numeral strings for π and integer multiples of π without decimal truncation during exact coefficient arithmetic. This preserves the same circle constant; it does not change its irrationality. Exact symbolic decimal-coefficient arithmetic is also possible. Physical measurement and numerical evaluation remain subject to finite precision.


## 独立再実行（2026-12-29）
上記の過去報告とは別に、Python で実際に以下のコードを実行した。PR #81 の全コードの再実行ではなく、分数演算と混合位取りの独立実装である。

標準出力:
```text
3 0.0023082596701365647
5 2.1129296468322765e-08
7 8.995744344506644e-16
[1000, 500] 0 0.011204514999917592
```
円周1000件、面積500件、計1500件の係数復号で不一致0件。総実行時間約0.0112秒（環境依存）。奇数直径の面積500件は現行有限表記の対象外。区間幅の表示のみ浮動小数点に変換し、内部演算は厳密な分数。β²=π の数学的等式を前提とする。

再現コード:
```python
from fractions import Fraction as F
from math import factorial
from time import perf_counter
s=perf_counter()
for r in (3,5,7):
    n=4*r*r+1
    a=[F(2*r*(-r*r)**k,factorial(k)*(2*k+1)) for k in range(n+1)]
    lo=sum(a)
    hi=sum(a[:-1])+F(1,r*2**(r*r))
    print(r,float(hi*hi-lo*lo))
c=[0,0]
errors=0
for d in range(1,1001):
    for i,q in enumerate((F(d),F(d*d,4))):
        if q.denominator!=1:
            continue
        w=str(q.numerator)+'00'
        decoded=sum(int(x)*10**j for j,x in enumerate(reversed(w[:-2])))
        errors+=decoded!=q
        c[i]+=1
print(c,errors,perf_counter()-s)
```
