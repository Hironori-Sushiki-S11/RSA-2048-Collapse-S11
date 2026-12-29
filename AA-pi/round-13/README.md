# AA-π 第13回　別の円でも、積から生まれた軸を使えるか

[検証コード](verify.py) ｜ [154件の参照履歴](trace.csv) ｜ [第12回](../round-12/README.md)

**以前の積の結果から、別の組み合わせの積をあらかじめ導くと、今回の42件で最大公約数の再計算が不要になった。** 過去2,813件の符号は全て一致。追加70件を含む2,883件、π・円周・面積の計8,649出力で不一致0件。

## 二つの研究記録から採用した方法

- [RSA-2048-Collapse-S11 の統合媒質フレームワーク](../../docs/UNIFIED_MEDIUM_FRAMEWORK_JA.md) の非破壊更新を検査に採用した。過去の基数と符号を照合し、追加後も第12回の21関係が変更されないことを確認した。参照した文書の Git blob は `efd9f5f1bd66e92a1316d4ab06103d1e6c2dcb62`。
- [IKERUSIKI-Adaptive-Address-Huge-Integers の README](https://github.com/Hironori-Sushiki-S11/IKERUSIKI-Adaptive-Address-Huge-Integers/blob/main/README.md) の「Primary source and compatibility with the existing code」では同じ深さの同じ q の評価を共有し、最終住所を独立に計算する。今回は共有する単位を順序を除いた軸番号の組とし、面積を毎回計算する対照と照合した。参照した README の Git blob は `da0bc1dccd0c4e1410d47b6bb2deb84cb5071aec`。

両資料から検査と再利用の考え方を取り入れた。以下の数値は今回の円の実験で測ったもの。

## 一つの積から三つの関係へ

履歴の1行目では、直径 1 + √2 + √3 から √2 × √3 = √6 を得る。85行目では係数と基数が変化しても同じ積を再利用できる。86行目では直径が √2 + √6 となり、必要な組が変わる。

平方因子を持たない異なる軸番号 s,t > 1 について g = gcd(s,t)、r = st/g² とする。最初の等式の両辺に √s または √t を掛ければ、残りの二つも得られる。

$$\sqrt{s}\sqrt{t}=g\sqrt{r},\qquad
\sqrt{s}\sqrt{r}=(s/g)\sqrt{t},\qquad
\sqrt{t}\sqrt{r}=(t/g)\sqrt{s}.$$

このため、最初の積から √2 × √6 = 2√3 と √3 × √6 = 3√2 を登録できる。使い回すのは軸番号と倍率で、直径の係数は毎回掛け直す。

## 測定した範囲

第12回の入力順で空の表から開始し、次に追加70件を処理した。1との積と同じ軸の二乗は直接処理し、異なる二つの非自明な軸の積だけを計数した。今回は該当する各円に1組ずつある。

| 対象 | 円の数 | 同じ組だけを保存した場合の再利用 | 三つの関係を保存した場合の再利用 |
|---|---:|---:|---:|
| 第12回B群 | 84 | 63 | 63 |
| 同じ組で係数を変更 | 21 | 21 | 21 |
| 生まれた軸を別の組で使用 | 42 | 0 | 42 |
| 既存の組にない17を使用 | 7 | 0 | 0 |
| 合計 | 154 | 84 | 126 |

第12回B群の21組について、追加した直径は (2/3)√s + √t、√s + √r、√t + √r。対照は第12回の7種類の s で √s + √17。42件は導出関係が使えるように設計した試験で、任意の入力での再利用率を示すものではない。

| 方法 | 対象の最大公約数計算 | 最終登録数 |
|---|---:|---:|
| 毎回計算 | 154 | 0（持ち越しなし） |
| 同じ組を保存 | 70 | 70 |
| 三つの関係を保存 | 28 | 84 |

毎回計算に対し126回（81.8%）、同じ組の保存に対し42回（60%）削減した。照合用コードや分数演算内部の最大公約数は含まない。表の検索・追加・除算にも費用がかかる。実行時間とメモリの改善は未確認。

## 再現

Python 3.10 以降と SymPy で、リポジトリ直下から `python3 AA-pi/round-13/verify.py` を実行する。第11回CSVと第12回コードを一時フォルダに複製して再実行し、第12回CSVの全行を照合する。新規符号も第12回の厳密式で検算する。全円で三方式の面積係数を比較する。trace.csv の first_id と linked_first はそれぞれ同じ組だけを保存する方式と三関係を保存する方式の登録元ID。miss はその行で新規計算したことを表す。

```text
CPython 3.12.16 SymPy 1.14.0
{'past': 2519, 'extra11': 35, 'A': 175, 'B': 84}
prior identical 2554
term limit 1 new passed 0
term limit 2 new passed 175
term limit 3 new passed 175
term limit 4 new passed 259
total 2813 outputs 8439 mismatches 0
round 13
12B 84 hit 63 linked hit 63
same 21 hit 21 linked hit 21
axis 42 hit 0 linked hit 42
control 7 hit 0 linked hit 0
fresh gcd 154 retained gcd 70 lookups 154
linked gcd 28 linked entries 84
prior identical 2813 total 2883 outputs 8649 mismatches 0
```

コード `eb98c3ef91e243ab20bc2fcaf613b0acf45d12ce`  
履歴 `22cbcc6e1390d5611ac3afaa25b653bfa34f67b8`
