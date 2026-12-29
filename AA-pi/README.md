# AA-π ｜ 円周率・位相・周回の観測

- [第1回　有限桁の π と巻き数](REPORT.md) — 2,640件の入力、70条件
- [第2回　円運動と時間軸](round-02/README.md) — 240軌道、63条件、時刻付き観測の限界
- [第3回　螺旋の何が減速するのか](round-03/README.md) — 4基数×40桁、回転速度と履歴更新の比較
- [第4回　円からπを挟み、多基数の情報を照合する](round-04/README.md) — 101段階、4基数、10進小数60桁
- [第5回　次に読む基数を選ぶ](round-05/README.md) — 13候補、401段階、事前基準と固定選択の比較

## 全5回の自動照合

このフォルダで Python 3.12.16 を使い `python3 verify.py` を実行します。[GitHub Actions](../.github/workflows/aa-pi.yml) でも同じ照合を行う設定です。[実行履歴](https://github.com/Hironori-Sushiki-S11/RSA-2048-Collapse-S11/actions/workflows/aa-pi.yml)

各回のSHA-256を照合し、一時フォルダで再実行して出力とログを比較します。第2回では誤判定も観測条件の限界を示す結果として保存しています。この照合で確認するのは同じ実装での再現性です。

---

# AA-π 第1回　円周率の有限桁で巻き数はどこまで決まるか

**IKERUSIKI Theory · Adaptive Address · 2026-12-29**  
研究構想　Ikeru Hironori（蘇 博則）

円周率を何桁読んでも、その先の数字は残ります。では円の上に置いた12点を順に短い弧でつなぎ、出発点に戻ったとき、何周したかを知るには何桁必要でしょうか。

この実験では、12点の角度をラジアン単位の正確な有理数で与え、判定に使える π の小数桁だけを制限しました。**π の値に幅が残っていても、巻き数が一つに決まる場合があります。**

[検証報告](REPORT.md) · [実験コード](experiment.py) · [共同観測の例](example.json) · [入力と基準値](cases.csv) · [全70条件の結果](results.json) · [実行ログ](run.log) · [SHA-256](SHA256SUMS)

## 二つの観測が補い合う例

最初の2辺の角度差を 3.130 と 3.145 にし、残り10辺で等分して戻ります。どの辺が半回転を超えるかが判定の鍵です。

| 観測 | 分かる範囲 | 巻き数 |
| --- | --- | --- |
| 10進小数2桁 | 3.14 < π < 3.15 | 保留 |
| 7進小数1桁 | 3 < π < 22/7 | 保留 |
| 両方を保持 | 3.14 < π < 22/7 | **−1** |
| 2進小数11桁 | 6433/2048 < π < 3217/1024 | **−1** |

10進の下限から最初の辺は半回転より短く、7進の上限から2辺目だけが半回転を超えると分かります。短い弧を選ぶと2辺目が逆向きになり、合計は時計回りに1周です。この説明例は以下の集計から除いています。

## 2,640件の合成データによる検証

| π の読み取り | 無作為群で確定 | 半回転に近い群で確定 |
| --- | ---: | ---: |
| 10進2桁 | 2,350 / 2,400 | 0 / 240 |
| 10進2桁と7進1桁 | 2,381 / 2,400 | 0 / 240 |
| 2進11桁 | 2,396 / 2,400 | 112 / 240 |
| 2進12桁 | 2,400 / 2,400 | 112 / 240 |
| 2進20桁 | 2,400 / 2,400 | 240 / 240 |

全70条件で確定した判定の誤りは0件です。10進2桁に7進1桁を追加すると無作為群で31件が新たに確定しました。固定長符号で同じ11ビットをすべて2進に使うと、さらに15件多く確定しました。今回の Select は毎回2進を選び、軸を切り替える利点は確認できませんでした。

この実験は有限の観測から確定できる性質を調べたものです。π の厳密な有限桁表現、連続運動の復元、時間軸上での螺旋の減速は検証対象に含めていません。

## Reproduce / 再現手順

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

## English summary

How many digits of π are enough to determine a winding number? The experiment connects 12 exact rational angles in order along the shorter arcs, including the return to the first point. It reports a winding number only when the entire admissible interval for π gives the same answer.

With 12 binary fractional digits, all 2,400 random rings and 112 of 240 near-threshold rings were resolved. With 20 binary digits, all 2,640 were resolved. No certified answer disagreed with the reference. The adaptive rule selected base 2 throughout. The mixed-base example illustrates complementary bounds, with no demonstrated advantage over binary at equal reading cost.
