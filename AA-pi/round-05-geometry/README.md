# 第5回　同じ辺数で円周率をどこまで絞れるか

[AA-π の中心課題に戻る](../README.md)

この補助研究では、π を含む区間の幅と、その区間から確定できる桁を調べます。有限回の計算後も上下限には差が残ります。

直径1の円では円周がそのまま π です。第4回と同じ正多角形の周長から、内接と外接の関係を使って円周の上下限を絞りました。**正96角形では、小数2桁の 3.14 から小数6桁の 3.141592 まで確定範囲が伸びました。** 表示は切り捨てです。

| 内部の小数桁数 | 辺数の倍増回数 | 周長を直接使う | 両周長を組み合わせる |
| ---: | ---: | ---: | ---: |
| 100 | 0（正六角形） | 0桁 | 1桁 |
| 100 | 4（正96角形） | 2桁 | 6桁 |
| 100 | 100 | 60桁 | **97桁** |
| 160 | 100 | 60桁 | **122桁** |

両精度とも、初めて小数60桁が確定したのは直接法で100回、組み合わせた場合で49回です。比較したのは辺数の倍増回数です。組み合わせには追加の演算が必要です。

## なぜ絞れるのか

辺数を $n=6\cdot 2^k$、半中心角を $t=\pi/n$ とします。内接周長 $x=n\sin t$ と外接周長 $y=n\tan t$ は $x<\pi<y$ を満たします。次の不等式を使います。

$$
x < L=\frac{3xy}{x+2y} < \pi < U=\frac{2x+y}{3} < y
$$

証明のため、$f(t)=t-3\sin t/(2+\cos t)$、$g(t)=(2\sin t+\tan t)/3-t$ と置きます。両方とも原点で0です。$c=\cos t$ と書くと、

$$
f'(t)=\frac{(1-c)^2}{(2+c)^2},\qquad
g'(t)=\frac{(1-c)^2(2c+1)}{3c^2}.
$$

$0<t\le\pi/6$ でどちらも正なので、$nf(t)=\pi-L>0$、$ng(t)=U-\pi>0$ です。外側の二つの不等号は $0<x<y$ から従います。

丸める前の幅は次の通りです。

$$
U-L=\frac{2(y-x)^2}{3(x+2y)}.
$$

元の周長差が半分になれば、分母がほぼ同じとき新しい幅は約4分の1になります。有限の辺数では幅が正のまま残ります。上下限が近づいても、円周と直径の比は同じ π です。

## 計算と検算

1. [生成コード](experiment.py) は正六角形の周長 $3$ と $\sqrt{12}$ から始めます。既知の π の桁や三角関数を入力に使いません。倍増時は先に外接周長を $y'=2xy/(x+y)$、次に内接周長を $x'=\sqrt{xy'}$ とします。
2. 内部精度を $p$ 桁とし、各周長の下端を切り下げ、上端を切り上げます。$L,U$ は両周長について単調増加なので、下端同士で $L$ を、上端同士で $U$ を計算し、再び外向きに丸めます。
3. 開区間 $(a,b)$ で $\lfloor 10^j a\rfloor=\lceil 10^j b\rceil-1$ を満たす最大の $j$ を確定小数桁数とします。[全202行](trace.csv) の raw と paired が各桁数、幅と lo・hi は $10^p$ 倍した整数です。lo・hi は組み合わせ後の上下端です。
4. [検算コード](crosscheck.py) はマチンの公式 $\pi=16\arctan(1/5)-4\arctan(1/239)$ の交代級数を各140項まで足し、次項で誤差を囲みます。全202行で包含関係、確定桁とその次の桁を照合しました。内部100桁の全101段階で[第4回](../round-04/trace.csv)の内外周長の上下端と十進確定桁数が一致しました。

リポジトリ直下で `python3 AA-pi/verify.py` を実行すると、保存した出力を変更せずに再現と検算ができます。

[集計と確定した桁](results.json) · [標準出力](run.log) · [SHA-256](SHA256SUMS) · [AA-π](../README.md)

### English summary

For a circle of diameter one, combining the inscribed and circumscribed perimeters certified 97 decimal places of π after 100 side doublings, compared with 60 using the same perimeters directly. Increasing internal precision from 100 to 160 fractional places raised the combined result to 122. Both runs first certified 60 places at doubling 49 with the combined bounds. Machin's identity independently checked all 202 intervals.
