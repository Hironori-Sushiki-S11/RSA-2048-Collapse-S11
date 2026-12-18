# AAの有限集合識別を検証する追試 2026-12-19

## 1. 公開例の再実行
Hironori-Sushiki-S11/RSA-2048-Collapse-S11 の aa_review/aa_100m_digits_sparse_20261213/pureaa_100m_digits_adaptive_v2.py（Git blob 36063ba15f376e807d535afd7083964be7c6c04d）を再実行した結果が baseline.json。決定論的コアは指定値 931fdb6e328e3c84b9dca036805e4c8ac0cc6b244f054398e0bc8be5dbd3eb4b と一致。公開コードの取得は下記の比較試験には不要。

## 2. 全個体間の識別比較
bench.py は別実装。指定12組だけを検査する公開版を拡張し、同一住所の全グループで未分離の組数を集計。初期8軸と候補素数50個は共通。asc は小さい順、desc は大きい順、adaptive は残る組数を最小化して同点なら小さい軸を採用。既存の座標を残して全個体に軸を追加。毎回、最終住所の種類数と初期8軸保存、全軸の再計算を確認。各方式で再利用のための追加キャッシュなし。比較の範囲はこの3方式。

コードをハッシュ化してから乱数種を生成。24、240、2400個を各5組。sparse は指数＋差分、dense は1000桁の十進文字列。paired は初期衝突が起こるよう生成し順序をシャッフル。通常入力30組のうち29組は初期8軸だけで分離できた。全60組×3方式で全個体を区別し、再計算不一致0。衝突ありの2400個で追加軸中央値は疎で昇順7、降順3、適応2。密では3、2、2。適応方式の候補評価費用が大きく、時間優位は得られなかった。

summary.txt 列は入力、件数、方式、初期住所種類数、追加軸数、剰余計算回数、総時間ms、Python追跡ピークbytesの順。各入力で実行順を交代し3回の時間中央値を取り、さらに5組の中央値を表示。total_msに十進変換、候補準備、軸選択、再計算を含む。生成は共通で別記 gen_ms。peak_bytesは別走行でtracemallocを使用し、入力生成と元入力領域を除く。単一マシンでの観測。外部事前登録・第三者入力・第三者検証は未実施。

## 3. 十進実ファイルの補足試験
dense.cpp は別の固定軸試験。100,000,001桁×24ファイル。各ペアの先頭部分は共通、末尾9桁を初期8法の積の1〜4倍だけ変えたため29で分離可能な設計。初期8法と29の積でまとめて読み、8桁単位と1桁単位の2通りで9座標を照合。12種類から24種類、全座標一致。生成と書込9.0324秒、読込計算2.01145秒、再読込照合11.1435秒。RSSはOSのファイルキャッシュやディスク使用量を含まない。軸の自律選択、全桁復元、任意入力の保証を検証する実験ではない。

## 再現
Linux、Python標準ライブラリ、C++17。空きディスク3GB以上。元ログの保持のためコピー先で実行。

```sh
sha256sum -c SHA256SUMS.txt
python3 replay.py
python3 bench.py $(cat seed.txt) > new.json
python3 summary.py
g++ -std=c++17 -O3 dense.cpp -o dense
python3 run_dense.py
```

summary.py は同梱 results.json を読む。再走行の集計はコピー先で new.json を results.json に差し替える。新規乱数種は bench.py に十進整数で渡す。dense.cpp は一時フォルダ dense_tmp を作り、正常終了時に入力を削除。dense.log の先頭3行以降に24行の座標を保存。
初回はPython 3.12.16、replay.log は同一マシンのPython 3.13.5。入力ハッシュ、追加軸列、住所種類数、計算回数、不一致数などが180条件で一致。

## 4. 同じ十進ファイルを使った処理時間の比較 / Dense decimal timing

1億1桁 × 24ファイル（計2,400,000,024 bytes）。同じ9軸、同じ最終判定、同じC++プログラムで、剰余を更新する単位だけを変更した。初期12種類、最終24種類。全8回の24×9座標が元の dense.log と一致した。

| 更新単位 / block | 経過時間中央値 / wall | CPU時間中央値 / CPU |
|---|---:|---:|
| 1 digit (pass 1) | 10.390 s | 10.3756 s |
| 8 digits (pass 0) | 1.784 s | 1.7809 s |

読み込みと計算で5.82倍、経過時間82.8%減。共通の生成・書込は別に6.346秒。実行順は0,1,1,0,1,0,0,1。各4回、キャッシュ消去なし、単一ホスト、Intel Xeon Platinum 8370C、g++ 14 -O3。生成とコンパイルを除く。CPU時間は消費電力量を示さない。既存の高速実装に対する優位性、自律選択の加速、電力量の削減は未確認。

Run `python3 compare.py > new_compare.log` in a copy with at least 3 GB free. The script derives timed.cpp from dense.cpp, builds it, regenerates the 24 files, runs both fixed-axis methods and checks all rows against dense.log. Run `python3 stats.py` for archived compare.log medians (8-digit, 1-digit, ratio, percent saved, wall then CPU). Replace compare.log in the copy to calculate new medians. The 5.82× result measures decimal batching only. For the separate 2,400-item sparse collision test, adaptive selection used fewer additional axes but took longer (283.699 ms vs 94.950 ms ascending and 63.731 ms descending).
