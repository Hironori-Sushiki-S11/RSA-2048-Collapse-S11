# AA 第一層の識別試験 / Reproducing the AA finite-corpus experiment

十進1,000桁の整数10万件を含む10条件の追試資料。実験日は2026-12-19。研究構想 Ikeru Hironori（蘇 博則）。実装と同一環境での照合はChatGPT。外部の独立査読は未実施。

[事前条件](original/PLAN.md) · [実験コード](original/check.py) · [種](original/seed.txt) · [初回ログ](original/runs.jsonl) · [再実行ログ](replay.jsonl) · [集計](original/summary.txt) · [難易度の参考計算](occupancy.txt)

## 追試手順 / Run

Python 3.12.16、scikit-learn 1.8.0 の digits.csv.gz を使用。下記はこのディレクトリから実行する。標本ファイルのSHA-256は original/dataset.sha256 に記録。外部画像データの実体は再配布しない。数字列は種から再生成する。

```sh
sha256sum -c SHA256SUMS.txt
python3 reproduce.py --compare replay.jsonl
python3 occupancy.py
python3 -m venv .venv
.venv/bin/python -m pip install scikit-learn==1.8.0
.venv/bin/python reproduce.py
```

標本を既に持っている場合は標準ライブラリだけで python3 reproduce.py --dataset /path/to/digits.csv.gz を実行できる。新規実行の生ログを残す場合は次を使う。

```sh
python3 original/check.py "$(cat original/seed.txt)" /path/to/digits.csv.gz > my.jsonl
python3 reproduce.py --compare my.jsonl
```

PASS は入力ハッシュ、候補評価、採用軸、残存ペア、追跡例などの一致を示す。時間2項目のみを除く。original は当初の記録を保持した。実行前のハッシュ計算を外部時刻で認証していない。記録は全条件の集計と各条件の最初の衝突群からの1件の追跡であり、10万件の個別履歴ではない。

## 結果と限界

主試験は初期8軸。10万件で31組が衝突し、自律選択、固定昇順、固定降順がすべて追加1軸で全件を分離。自律選択は最初の候補29で残り0となり探索を終了した。初期3軸の補助試験では自律選択3軸、降順4軸、昇順6軸。自律選択の候補評価は9,786,381回、初回の処理時間は16.308秒、降順は2.049秒。単独入力では初期座標を計算した後、比較ペアがなく追加選択は0回。

事後の難易度点検では、各整数を独立に一様抽出すると仮定。固定法の積をMとすると、ほぼ一様なM個の住所に対して衝突ペアの期待値は n(n−1)/(2M)。occupancy.py は期待値に端数補正を入れ、全件が異なる確率は一様住所近似で計算した。出力列は初期軸数、追加数、M、実測衝突数、期待衝突数、衝突ゼロ確率（小数6桁丸め）。初期8軸の期待値44.824組、29を固定追加した後は1.546組、衝突ゼロは約21.32%。この値は固定昇順の参考値で、自律選択で複数の候補を試した場合の確率には使えない。

同じ乱数列の先頭部分を用いた規模比較。公開標本1,797件は64画素値を各2桁で連結したレコードであり、第三者選定の未知整数とは異なる。set は種類数照合用で、キャッシュ済みの文字列ハッシュを使用するため時間比較には使わない。単独整数の生成構造の確定、方式の一般的優位性、全入力への保証は未評価。

## English

Run the commands above with Python 3.12 and the scikit-learn 1.8.0 digits file. The offline comparison checks archived logs. Running reproduce.py without --compare regenerates inputs and checks all fields except seconds and with_replay. This is a same-environment replay. The archived code and plan hashes have no independent prior timestamp. The logs cover all runs, with one sample trace when collisions occur.

With 100,000 random 1,000-digit records, all three policies needed one additional axis from the initial eight. For fixed ascending order, a uniform occupancy model gives about a 21.32% chance of zero collisions after adding 29. With three initial axes, adaptive selection used fewer added axes but took longer. A single record has no comparison pair. These trials assess finite-set identification only. Independent blind input and matched external performance testing remain open.
