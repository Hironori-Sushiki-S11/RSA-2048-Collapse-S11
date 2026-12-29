# 第21回補足　全条件を合計するとどうなるか

[元の比較](README.md) · [計時データ](times.csv) · [実装](verify.py)

各方式につき5条件×31試行の ns を合計した。元の報告の条件別・試行内時間比の中央値と区別する。以下は各試行が空の表で始まる計測の合算で、全条件を通して表を保持する連続運転ではない。

| 方式 | 全条件合計 | 並べ替えを除く | 既存3,191件の元順だけ |
|---|---:|---:|---:|
| full 保存済みπ＋平方根・答え保持 | 803.203 ms | 502.415 ms | 310.117 ms |
| AA110 110からπを準備＋倍率再利用・選択 | 641.421 ms | 420.793 ms | 213.964 ms |
| select 保存済みπ＋同じ倍率再利用・選択 | 534.403 ms | 334.456 ms | 188.443 ms |
| AAfull 110からπを準備＋平方根・答え保持 | 852.004 ms | 543.105 ms | 288.925 ms |

全条件で AA110 は full より20.1%短時間、select より20.0%長時間。110を共通とした AAfull から AA110 への変更で24.7%短縮した。select は今回の選択ロジックを保存済みπに組み合わせた対照で、市販ライブラリそのものの測定ではない。110から準備した区間を保存すれば、以後は同じ数値で処理できる。

全条件には同じ3,191件の元順と並べ替えの両方がある。並べ替えを除くと AA110 は full より16.2%短時間。両方を除き、各1,024件の合成3条件だけなら AA110 は206.829 ms、full は192.298 msで7.6%長時間となる。実用時の入力の構成比によって結論は変わる。

再集計はこのディレクトリで以下を実行する。

```python
import csv
with open("times.csv") as f:
    rows = list(csv.DictReader(f))
for mode in ("full", "AA110", "select", "AAfull"):
    group = [r for r in rows if r["mode"] == mode]
    assert len(group) == 155
    for tasks in ({"prior","shuffled","scale","unique","repeat"},
                  {"prior","scale","unique","repeat"},{"prior"},
                  {"scale","unique","repeat"}):
        print(mode, sorted(tasks), sum(int(r["ns"]) for r in group if r["task"] in tasks)/1e6)
```
