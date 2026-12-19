# 第一層の追加照合と種類数比較 / Layer 1 verification

[PR #18](https://github.com/Hironori-Sushiki-S11/RSA-2048-Collapse-S11/pull/18) の作成前に[計画と実行コード](https://github.com/Hironori-Sushiki-S11/RSA-2048-Collapse-S11/commit/45fd302ff602445ce4d1b294e3e550fc7b53827a)を固定した。GitHub が返した作成時刻 `2026-12-19T00:44:01Z` を種として使用。元の PR #17 の作成順序については証明しない。

[試験計画](PLAN.md) · [初回ログ](results.jsonl) · [集計](summary.txt) · [再実行](repeat.jsonl) · [PR #17 の照合結果](audit.txt)

## 結果

3方式とも全5条件で各3回、正解の種類数と一致。AAの既存住所の破壊と再計算不一致は0件。下表は初回の読込込み時間の中央値（ミリ秒）。

| 入力 | 件数 | 種類数 | AA（監査込み） | set | ソート＋グループ化 |
|---|---:|---:|---:|---:|---:|
| 新規十進1,000桁 | 100,000 | 100,000 | 3112.76 | 276.79 | 383.53 |
| 初期8軸で衝突する組 | 2,000 | 2,000 | 53.14 | 5.88 | 5.24 |
| 公開標本 | 6,145 | 6,144 | 29.37 | 2.40 | 3.48 |
| 単独入力 | 1 | 1 | 0.55 | 0.39 | 0.46 |
| 重複あり | 5 | 2 | 0.65 | 0.39 | 0.27 |

新規10万件では初期36組の衝突を追加1軸（37）で解消。意図的な衝突1,000組は追加1軸（29）で解消。初期8軸で衝突するように設計した対なので、追加軸でも難しい入力とは限らない。公開標本では先頭を0とする32バイトブロック番号4と22の内容が等しく、残った1組は同値。重複あり条件では同値の4組が残る。単独入力は比較対象がなく、追加軸も候補評価もゼロ。

10万件の種類数を返す時間は set が最短。AAのみ住所の生成、保持、再計算監査を実行する。共通の用途は種類数の照合であり、履歴保存機能や計算機一般の優劣は比較していない。時間はLinux上の値で、電力やスマホ性能は測っていない。最大常駐メモリはプロセス全体の値で、ファイル読込とPythonの使用分を含む。起動・共通準備は時間比較から除外。公開標本は既存のJPEGファイルのバイト列を使用し、画像の意味や画素分類を評価していない。第三者の盲検と第三者による追試は未実施。

## 再実行

Linux、Python 3.12.16、scikit-learn 1.8.0。以下をこのディレクトリで実行。新規ログは保存済みの証跡に上書きしない。

```sh
sha256sum -c SHA256SUMS.txt
sha256sum -c frozen.sha256
(cd .. && python3 followup/AA_100K_audit.py)
python3 compare.py '2026-12-19T00:44:01Z' > my.jsonl
python3 summarize.py results.jsonl my.jsonl
```

最後のコマンドは時間・メモリ・実行環境を除いて比較し、最初の引数の集計を表示する。自分の時間は `python3 summarize.py my.jsonl` で確認できる。PR #17 の別実装監査は元の記録と入力を照合する。同一環境で実施した。

## English

All three methods returned the correct distinct counts in 45 trials. AA separated the 36 initial collision pairs in the new 100,000-record sample and all 1,000 constructed pairs. Two public sample blocks were byte-identical and correctly remained together. Python set was fastest on the 100,000-record count task. Only AA includes address history and replay checks. These results cover finite-set identification. Public data and same-host replay do not establish independent blind replication.

## 研究全体との関係

AAの研究では、数論媒質と空間媒質に通底する「包摂主義・全体調律性」を探究する。個々の働きと相互関係を全体に取り込み、全体の状態を再び個々の観測に生かす。IKERU TABLE、BG-Sync、第二層の自律的な Pick Up・Select も、この研究方針のもとに位置づける。

今回の第一層で追えるのは、各整数の座標から集合の衝突状況を把握し、残っている衝突をもとに候補を評価し、採用した軸を全個体の住所に加える過程である。新規10万件では37を、設計した1,000組では29を採用した。個々の座標は維持したまま、集合の状態によって次の観測が変わった。単独入力では個体間の関係が生じず、この選択は起きなかった。

この記録は数論媒質に関する一つの実験である。空間媒質での時間発展や相互作用、第二層での構造観測は測定していない。素数識別、巨大整数復元、ハッシュ関数との比較も個別の検証として扱う。
