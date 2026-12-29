# AA-π ｜ 円周と直径の比を究明する

**研究対象は、ユークリッド平面の円周 C と直径 D の比 π = C / D です。** AA（Adaptive Address）を観測の道具として使い、円の幾何学からどこまでこの比を確定できるか、基数や観測条件によって何が変わるかを調べます。

## 円から π を求める

[第4回の正多角形による計算](round-04/README.md)では、直径1の円を内接・外接する正六角形で挟み、辺数を100回倍増しました。生成側に既知の π の桁を与えず、内外の周長が共通して示す小数60桁を確定しました。

```text
3.141592653589793238462643383279502884197169399375105820974944…
```

この60桁は切り捨てた値です。基数を変えても円周と直径の比は同じです。整数基数の有限桁から得る区間を有限個重ねても、上下端は有理数であり、無理数 π との間に幅が残ります。円が一周で閉じることと、π の小数展開が終わることは別の問いです。

[第5回](round-05-geometry/README.md)では、同じ内接・外接周長を組み合わせ、同じ100回の倍増と内部精度で **小数97桁** まで確定しました。内部精度を小数100桁から160桁へ上げると、**小数122桁** まで確定しました。

## 検証記録と扱う範囲

| 回 | 問い | 結果の範囲 |
| --- | --- | --- |
| [第1回](REPORT.md) | π の有限桁から巻き数を決められるか | 短い弧でつないだ12点の環について、巻き数が一つに決まる条件を調べた |
| [第2回](round-02/README.md) | 同じ位置に戻れば同じ状態か | 等速円運動に時刻を加えると軌跡は螺旋になる。離散的な観測だけでは周回数を区別できない例もある |
| [第3回](round-03/README.md) | 小数展開の進行は減速を意味するか | 桁を増やすと未確定幅が縮む。モデルの回転速度は時間の割り当て方で変わる |
| [第4回](round-04/README.md) | 幾何学と多基数の観測で π をどこまで読めるか | 正多角形の周長で上下限を計算し、4基数の表現を別の公式で検算した |
| [第5回](round-05-geometry/README.md) | 同じ辺数で π の上下限をさらに絞れるか | 小数60桁の確定に必要な辺数の倍増が100回から49回に減った |

第2・3回は、時間軸を加えたときの表現を扱うモデル実験です。π 自体に速度や減速が備わるという結論は導いていません。

### Research scope

AA-π studies the Euclidean circumference-to-diameter ratio. Adaptive Address is the observation method. [Round 4](round-04/README.md) derives 60 decimal places from polygon bounds. [Round 5](round-05-geometry/README.md) combines the same perimeters to certify 97 places, or 122 with increased internal precision. Rounds 2 and 3 examine how the choice of time and representation affects an observed trajectory.

## 全5回の自動照合

このフォルダで Python 3.12.16 を使い `python3 verify.py` を実行します。[GitHub Actions](../.github/workflows/aa-pi.yml) でも同じ照合を行う設定です。[実行履歴](https://github.com/Hironori-Sushiki-S11/RSA-2048-Collapse-S11/actions/workflows/aa-pi.yml)

各回のSHA-256を照合し、一時フォルダで再実行して出力とログを比較します。第2回では誤判定も観測条件の限界を示す結果として保存しています。第4・5回では、別の公式でも π の範囲を検算します。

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
