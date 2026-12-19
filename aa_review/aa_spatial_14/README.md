# 第14回　公開波形から観測対象を自動選定する

**初回は3記録すべてでAAが最も多くの区画を正しく確定した。** 第13回と同じ判定器を使い、3×3点の格子に含まれる4つの小環と外周の巻き数をまとめて判定した。AAは確定済みの関係を保ち、未確定辺の両端に次の観測を集中する。

[事前計画・出典](PLAN.md) ｜ [取得前のコード](https://github.com/Hironori-Sushiki-S11/RSA-2048-Collapse-S11/commit/ca84c8f6d6324303338f7c8eec2c930ece705108) ｜ [初回の集計と入力ハッシュ](first-run.txt) ｜ [初回Actions](https://github.com/Hironori-Sushiki-S11/RSA-2048-Collapse-S11/actions/runs/50465037764)

## 初回の成績

実行ID 50465037764 で選んだ記録104、108、102の各1,386区画。各方式とも観測上限36位相ビット、仮想メモリ上限512 MiB。保留を含む全4,158区画を集計した。

|方式|正答|保留|誤確定|平均参照ビット|時間|
|---|---:|---:|---:|---:|---:|
|固定|27|4,131|0|35.900|73.74 ms|
|均等|1,147|3,011|0|35.301|68.27 ms|
|AA|3,041|1,117|0|30.643|98.20 ms|

AAは均等方式より1,894区画多く確定し、位相の平均参照量は約13.2%少なかった。均等方式の処理時間が最短だった。時間は入力ごとの3回の中央値を合計。通信と原波形の復号は共通準備に含め、計時対象は切り出したファイルの読込から照合まで。RSSには子プロセス起動時のメモリも影響する。

## スマホから試す

1. [AA spatial 14](https://github.com/Hironori-Sushiki-S11/RSA-2048-Collapse-S11/actions/workflows/aa-spatial-14.yml) を開き、実行権限のあるアカウントで **Run workflow** → **main** を選ぶ。
2. 新しい選定は replay_id を空欄にする。初回と同じ記録と開始点を選ぶには **50465037764** と入力する。再現時は入力ハッシュと判定件数を初回記録と照合する。
3. Summary に3方式の成績、Artifacts に入力情報、切り出した波形、全区画の判断履歴、計時結果とSHA-256台帳が残る（60日）。展開した場所で sha256sum -c SHA256SUMS.txt を実行できる。各記録の adaptive-first.json で、保持値、未確定辺、選んだ点と理由を順に追える。

[ワークフロー](../../.github/workflows/aa-spatial-14.yml) は対象ファイルを変更するPRとmainへの統合時にも動く。実行IDが変わるたびに [選定規則](run.py) を適用する。記録の重複はあり得る。取得や検査に失敗した場合は同じ実行の再試行で同じ入力を使う。

## 解釈

実験者は候補10記録と採点規則を固定し、GitHubの実行IDが3記録と各開始位置を決めた。公開心電図上の位相構造を評価したもので、隣接区画は点を共有する。第三者自身が選んだ波形は[第13回の入力経路](../aa_spatial_13/)で別に扱う。

**English.** Three public MIT-BIH records and offsets are selected by GitHub run ID before download. The frozen AA13 engine certified all five windings in 3,041 of 4,158 blocks, versus 1,147 for uniform and 27 for fixed refinement. Adaptive refinement used fewer phase bits and took longer. Set replay_id to 50465037764 to reproduce the first selection. See [protocol and data attribution](PLAN.md).
