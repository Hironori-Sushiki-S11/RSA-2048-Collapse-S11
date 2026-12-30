# AA-π ｜ どの基数軸で円周率は閉じるか

> **[ChatGPTによる検証報告の訂正と謝罪](CHATGPT_CORRECTION_AND_HANDOVER_20261229.md)**　私（ChatGPT）は面積500件を集計から外し、達成率を誤って伝えました。整数直径1〜1,000で円周と面積の両方を有限表記できるのは1,000個の円のうち500個（50%）です。研究記録の信頼性を損ない、申し訳ありません。

**[AAの本質と湧現の必然性](../docs/AA_EMERGENCE_JA.md)**　現代が獲得したものと、その過程で失ったものをともに包摂するという根本命題を、蘇 博則の原文と三者の考察からたどります。

[評価軸スライドをめぐる対話と訂正（2026年12月30日）](EVALUATION_AXIS_REVIEW_20261230.md) · [第16回　πを110で表す条件と証明](round-16/README.md)

**一つの基数軸、または複数の軸の組み合わせで、円周率 π そのものを有限桁で正確に表せるか。その表現から、与えた直径の円周と面積を正確に算出できるか。**

研究対象はユークリッド平面の円周と直径の比 $\pi=C/D$ です。AA（Adaptive Address）で複数の観測を保持するとき、どの情報がそろえば値が一つに決まるかを調べます。ここで「閉じる」とは、指定した表現規則で有限桁が厳密に π を表すことです。

## 第6回の回答　基数の選び方で変わること

[ガウス積分の軸と10進法を組み合わせた検証](round-06/README.md)では、ガウス積分を厳密な基数 β とし、右から順に 1、β、β²、10β²、100β²、… を各桁の重みにしました。β² = π なので、この表記では **π は 100、直径14の円周は 1400、面積は 4900** です。上の桁は π が何個分あるかを十進法で示します。

この規則では、正の有理数の直径について円周と面積がともに有限桁になるのは、直径が偶数のときに限ります。基数 β の定義に π の桁は使いませんが、β そのものは √π と等しく、厳密な値を必要とします。有限桁の観測だけで π の全情報を得る方法は示していません。

## 整数基数とその組み合わせで分かること

**通常の整数基数では、π は有限桁で閉じません。** 次の二つは桁数を増やして試すまでもなく、数学的に判定できます。

- **一つの軸と混合基数**　基数 $b$ で小数 $k$ 桁までの数は整数 $m$ を使って $m/b^k$ と書けます。桁ごとに整数基数を変えても分母は有限個の基数の積です。いずれも有理数で、無理数 π とは一致しません。
- **複数の軸の照合**　各軸から有限桁の切り捨て区間を得ると、どの下端も π より小さく、どの上端も π より大きくなります。端点はすべて有理数だからです。有限個の下端の最大値と上端の最小値を採っても、間に π を含む正の幅が残ります。

## 7進法の 3.1 で円を測るとどうなるか

7進法の $3.1_7$ は $3+1/7=22/7$ です。π を7進小数1桁で切り捨てると $3.0_7$、上側の境界が $3.1_7$ です。ここに10進小数2桁の観測を重ねます。

| 保持した情報 | π の範囲 | 幅 |
| --- | --- | --- |
| 7進1桁 | 3 < π < 22/7 | 1/7 |
| 10進2桁 | 3.14 < π < 3.15 | 1/100 |
| 両方 | 3.14 < π < 22/7 | **1/350** |

直径14の円なら、円周は $C=14\pi$、面積は $S=49\pi$ です。両方の観測から **43.96 < C < 44、153.86 < S < 154** まで絞れます。7進法の 3.1 を代入して得る44と154はどちらも上限です。π を記号で保持すれば厳密な式を書けますが、観測した桁だけからはこの範囲が残ります。

## 整数基数の外まで考える場合

例えば基数自体を π にすれば $10_{\pi}=\pi$ と書けます。この場合は基数の定義にすでに π が入っています。別の軸を検討するときは、次の三点を記録します。

1. 軸と読み取り規則をどう定義したか。π や求める円周をどこで使ったか。
2. 有限の表現が円周と直径の比に厳密に一致することをどう証明したか。
3. その表現から直径 $D$ に対して $C=\pi D$ と $S=\pi D^2/4$ をどう求めたか。

第6回ではこの三点を[定義・証明・検算](round-06/README.md)にまとめました。円が一周して始点に戻ること、巻き数が決まること、π の表現が有限桁で終わることは、それぞれ別に判定します。

## 補助研究と再現記録

第1〜3回は円運動の観測、第4・5回は π の近似区間を扱います。第5回の小数122桁は、区間内で共通する先頭の桁数です。

| 回 | 問い | 結果の範囲 |
| --- | --- | --- |
| [第1回](REPORT.md) | π の有限桁から巻き数を決められるか | 短い弧でつないだ12点の環について、巻き数が一つに決まる条件を調べた |
| [第2回](round-02/README.md) | 同じ位置に戻れば同じ状態か | 等速円運動に時刻を加えると軌跡は螺旋になる。離散的な観測だけでは周回数を区別できない例もある |
| [第3回](round-03/README.md) | 小数展開の進行は減速を意味するか | 桁を増やすと未確定幅が縮む。モデルの回転速度は時間の割り当て方で変わる |
| [第4回](round-04/README.md) | 幾何学と多基数の観測で π をどこまで読めるか | 正多角形の周長で上下限を計算し、4基数の表現を別の公式で検算した |
| [第5回](round-05-geometry/README.md) | 同じ辺数で π の上下限をさらに絞れるか | 小数60桁の確定に必要な辺数の倍増が100回から49回に減った |

第2・3回は、時間軸を加えたときの表現を扱うモデル実験です。π 自体に速度や減速が備わるという結論は導いていません。

### Research scope

Can one radix or a combination of radices represent the exact circumference-to-diameter ratio in finitely many digits? Can that representation give the exact circumference and area for a given diameter? Finite integer-radix expansions, including mixed radices, are rational. Intersecting finitely many digit intervals still leaves positive width around π. Using π itself as the radix assumes the value in advance. [Round 6](round-06/README.md) uses the Gaussian integral as an exact radix. The finite notation relies on an exact value equivalent to √π. The five supporting studies examine motion and approximation bounds.

## 第1〜23回の自動照合

[第21回](round-21/README.md) · [第22回](round-22/README.md) · [第23回の結果](round-23/README.md) · [第23回の条件](round-23/PROTOCOL.md) · [実行履歴](https://github.com/Hironori-Sushiki-S11/RSA-2048-Collapse-S11/actions/workflows/aa-pi.yml)

リポジトリ直下で Python 3.12.16 を使う。

```sh
python -m pip install sympy==1.14.0 mpmath==1.3.0
python -u AA-pi/verify.py
```

- 第1〜6回は従来のハッシュ、出力とログの照合を継続する。
- 第7〜23回は各回の一時コピーで出力先を消して再実行し、保存した係数、判定や履歴と照合する。第15回の規則には第14回の保存済み計時を使う。第17回の30進検算、第18回の標準出力照合、第22回の別直径試験を含む。
- 計時表は試行・方式・順序と非計時列を照合し、時間が正であることを確認する。速度やメモリ量には環境差がある。第23回は保存分と再実行分をそれぞれ監査し、選択履歴と件数も照合する。
- 新しい `round-*` フォルダを追加するときは [検証一覧](verify_later.py) に実行方法と照合対象を登録する。未登録か欠落があると開始時に停止する。

---

## 第1回　円周率の有限桁で巻き数はどこまで決まるか

**IKERUSIKI Theory · Adaptive Address · 2026-12-29**  
研究構想　Ikeru Hironori（蘇 博則）

円周率を何桁読んでも、その先の数字は残ります。では円の上に置いた12点を順に短い弧でつなぎ、出発点に戻ったとき、何周したかを知るには何桁必要でしょうか。

この実験では、12点の角度をラジアン単位の正確な有理数で与え、判定に使える π の小数桁だけを制限しました。**π の値に幅が残っていても、巻き数が一つに決まる場合があります。**

[検証報告](REPORT.md) · [実験コード](experiment.py) · [共同観測の例](example.json) · [入力と基準値](cases.csv) · [全70条件の結果](results.json) · [実行ログ](run.log) · [SHA-256](SHA256SUMS)

### 二つの観測が補い合う例

最初の2辺の角度差を 3.130 と 3.145 にし、残り10辺で等分して戻ります。どの辺が半回転を超えるかが判定の鍵です。

| 観測 | 分かる範囲 | 巻き数 |
| --- | --- | --- |
| 10進小数2桁 | 3.14 < π < 3.15 | 保留 |
| 7進小数1桁 | 3 < π < 22/7 | 保留 |
| 両方を保持 | 3.14 < π < 22/7 | **−1** |
| 2進小数11桁 | 6433/2048 < π < 3217/1024 | **−1** |

10進の下限から最初の辺は半回転より短く、7進の上限から2辺目だけが半回転を超えると分かります。短い弧を選ぶと2辺目が逆向きになり、合計は時計回りに1周です。この説明例は以下の集計から除いています。

### 2,640件の合成データによる検証

| π の読み取り | 無作為群で確定 | 半回転に近い群で確定 |
| --- | ---: | ---: |
| 10進2桁 | 2,350 / 2,400 | 0 / 240 |
| 10進2桁と7進1桁 | 2,381 / 2,400 | 0 / 240 |
| 2進11桁 | 2,396 / 2,400 | 112 / 240 |
| 2進12桁 | 2,400 / 2,400 | 112 / 240 |
| 2進20桁 | 2,400 / 2,400 | 240 / 240 |

全70条件で確定した判定の誤りは0件です。10進2桁に7進1桁を追加すると無作為群で31件が新たに確定しました。固定長符号で同じ11ビットをすべて2進に使うと、さらに15件多く確定しました。今回の Select は毎回2進を選び、軸を切り替える利点は確認できませんでした。

この実験は有限の観測から確定できる性質を調べたものです。π の厳密な有限桁表現、連続運動の復元、時間軸上での螺旋の減速は検証対象に含めていません。

### Reproduce / 再現手順

Python 3.12.16、標準ライブラリのみ。AA-pi フォルダで次を実行すると、一時ディレクトリで再計算し、元のデータを変更せずに比較できます。Linux 用の手順です。

```sh
set -eu
sha256sum -c SHA256SUMS
work=$(mktemp -d)
cp experiment.py "$work/"
python3 "$work/experiment.py" > "$work/run.log"
for f in cases.csv results.json example.json run.log
do
  cmp "$f" "$work/$f"
done
echo "All four outputs match."
```

### English summary

How many digits of π are enough to determine a winding number? The experiment connects 12 exact rational angles in order along the shorter arcs, including the return to the first point. It reports a winding number only when the entire admissible interval for π gives the same answer.

With 12 binary fractional digits, all 2,400 random rings and 112 of 240 near-threshold rings were resolved. With 20 binary digits, all 2,640 were resolved. No certified answer disagreed with the reference. The adaptive rule selected base 2 throughout. The mixed-base example illustrates complementary bounds, with no demonstrated advantage over binary at equal reading cost.
