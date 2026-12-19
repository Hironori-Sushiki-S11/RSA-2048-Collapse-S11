# 第13回　全体の未確定な関係から、次に詳しく見る点を選ぶ

Ikeru Hironori（蘇 博則）｜AA・空間媒質と数論媒質

**公開地震波形の3,969区画のうち、AAは2,731区画で5つの巻き数をすべて正しく確定した。** 均等に詳しく見る方式より1,883区画多く確定した。選択に計算時間を使い、平均の参照ビット数を抑えた。

[事前計画](PLAN.md) · [固定時点](https://github.com/Hironori-Sushiki-S11/RSA-2048-Collapse-S11/commit/5e16eb7f7879bf50f129fdda99cbcc186ddee487) · [実装](bench.py) · [初回の実行記録](https://github.com/Hironori-Sushiki-S11/RSA-2048-Collapse-S11/actions/runs/50463068801) · [先頭区画の判断履歴](first.json)

## 同じ区画での比較

[ObsPyの公開標本](https://github.com/obspy/obspy/blob/9079f60ba41869db6b497561047cf3b4530e13c1/obspy/core/data/example.npz)の3成分を各1本ずつ処理した。1区画は時間と周波数に沿った3×3点。各点の位相を最初に2ビットずつ読み、合計36ビットを上限とした。隣り合う12辺の方向を確定し、内側の4小環と外周の巻き数を元の複素係数から求めた値と照合した。

|方式|正答（全区画比）|保留|誤確定|平均参照ビット|総時間の中央値|最大RSSの中央値 KiB|
|---|---:|---:|---:|---:|---:|---:|
|固定・行順に1点ずつ6ビット追加|10 (0.25%)|3,959|0|35.974|75.5 ms|49,064|
|均等・全点に1ビット追加|848 (21.37%)|3,121|0|35.612|70.3 ms|49,064|
|AA・未確定辺の両端に1ビット追加|2,731 (68.81%)|1,238|0|31.587|103.6 ms|49,280|

初回GitHub Actionsの実測。基準不定は各方式0件。仮想メモリ上限は各512 MiB。ファイル読込から変換、判定、照合までを順番を変えて3回計測。位相の参照量と実行時間は別々に測った。

## 1本の入力で判断を追う

EHZの先頭区画では、確定した辺を保ち、格子全体を見て次に細かく読む点を絞った。番号は行順に0から8。同じ点は各段階で1回だけ読む。

|累計ビット|未確定の辺|次に読む点|
|---:|---|---|
|18|0–3、1–4、2–5、7–8|0、1、2、3、4、5、7、8|
|26|0–3、2–5、7–8|0、2、3、5、7、8|
|32|0–3|0、3|
|34|なし|終了|

小環の巻き数は 0、1、0、0。和は外周の +1 と一致した。局所の観測が全体の判断を更新し、その判断が次の局所観測を決める。この往復を相互互具・全体調律性の観点から記録した。

## 再実行と第三者入力

[AA spatial 13](https://github.com/Hironori-Sushiki-S11/RSA-2048-Collapse-S11/actions/workflows/aa-spatial-13.yml) → Run workflow → main。入力欄を空にすると同じ公開標本で再実行する。

別の提供者が計画固定後に選んだ公開可能な波形は、同じリポジトリの別ブランチに aa_inputs/wave.txt として置き、そのコミットの40桁SHAを input_commit に指定する。ASCIIで1行1数値、512〜12,000行、絶対値は1兆以下、ファイルは100万バイト以下。実行権限のある人が起動し、選定者と選定時刻を別途記録する。実行結果のSummaryとArtifactsに集計と履歴が残る（成果物は30日保存）。

[ローカル再現の全記録](local.tar.xz.b64)には3方式の全区画履歴、入力情報、時間、照合台帳を収録。下記はこのディレクトリでの展開例。再実行とは別の空の作業場所で展開する。

~~~bash
mkdir evidence
base64 -d local.tar.xz.b64 | tar -xJ -C evidence
(cd evidence/out && sha256sum -c SHA256SUMS.txt)
~~~

入力 SHA-256 は `78864eacab47b3abf156c4d9eb683d72202144b253b2ca3d239688a9be11b1c6`。JSONLの各行は結果と観測履歴の組。結果は成分、時間窓番号、周波数ビン、判定、参照ビット数、回答、照合値の順。履歴には保持値、確定辺、未確定辺、次の選択、理由がある。

## 考察

今回の比較は事前に出所を指定した公開標本と3種類の観測規則を対象とする。区画は隣と点を共有する。固定方式の結果は今回の行順と追加幅に依存する。第三者による盲検選定と独立追試は今後の検証項目。

**English.** On 3,969 time–frequency blocks from three public ObsPy traces, adaptive refinement correctly certified all five windings in 2,731 blocks, uniform refinement in 848 and fixed refinement in 10. All three used a 36-bit phase observation cap and made zero incorrect certifications. Adaptive selection took longer. The public input was specified in advance. The workflow also accepts a separate contributor-selected waveform by commit.
