# 1億桁超の疎表現と非破壊的更新 / Sparse Layer-1 benchmark

**Benchmark ID**  `PureAA-100M-Digits-Sparse-Nondestructive-v1`

## Scope / 検証範囲

対象は $N=2^E+\delta$ で表した24整数（12ペア）、100,000,001〜100,061,747桁（332,192,811〜332,397,928ビット）。第一層の有限コーパスで、既存の8座標を保持しながら1座標を追加した結果を検証する。巨大な十進列は展開せず、指数と小さな差分から剰余を計算する。

The test uses sparse inputs and a fixed ninth axis. It makes no claim about dense input performance, general factorization, primality testing or RSA cryptanalysis. 汎用素因数分解やRSA暗号解読は主張しない。

## Key findings / 照合値

| 観測 | 結果 |
|---|---|
| 初期8軸 `[3, 5, 7, 11, 13, 17, 19, 23]` | 12/12ペアが衝突 |
| 固定軸 mod 29 を末尾に追加 | 11/12ペアが分離。24整数に対し異なる住所は23個 |
| 全9座標を再計算して台帳と比較 | 不一致0件 |
| 残留衝突 | `C06_A` と `C06_B` |

初期8軸の共通周期は $\lambda=\mathrm{lcm}(2,4,6,10,12,16,18,22)=7920$。各ペアの差分 $\delta$ は等しく、指数差は $7920k$（$1\le k\le12$）。したがって初期8軸では両者の住所が一致する。

$\mathrm{ord}_{29}(2)=28$ なので、追加後も一致する条件は $28\mid7920k$。$\gcd(28,7920)=4$ より $7\mid k$ となる。該当するのは C06 の $k=7$ だけで、指数差は $55440=28\times1980$ である。

全ペアの識別には、C06を区別できる追加情報が必要になる。残る衝突を見て次軸を適応的に選ぶ動機がここにある。v1では軸29を固定しており、自律選択の実行や固定方式に対する優位性は検証していない。

## Reproduction / 再現手順

Python 3.9以上、標準ライブラリのみ。リポジトリのルートから実行する。

**Deterministic Core SHA-256**

`783e7ac5360bae45a1e3c988010113a36e85fe200321c8a85d26e81440882134`

```bash
set -e
cd aa_review/aa_100m_digits_sparse_20261213/
sha256sum -c SHA256SUMS.txt
python3 - <<'PY'
import hashlib, json, subprocess, sys
from pathlib import Path

archived = json.loads(Path("pureaa_100m_digits_results.json").read_text(encoding="utf-8"))
fresh = json.loads(subprocess.check_output([sys.executable, "pureaa_100m_digits_nondestructive_bench.py"]))
expected = "783e7ac5360bae45a1e3c988010113a36e85fe200321c8a85d26e81440882134"
for result in (archived, fresh):
    data = json.dumps(result["core"], sort_keys=True, separators=(",", ":")).encode("utf-8")
    if hashlib.sha256(data).hexdigest() != expected or result["deterministic_sha256"] != expected:
        raise SystemExit("Core SHA-256 mismatch")
if archived["core"] != fresh["core"]:
    raise SystemExit("Core mismatch")
print("PASS", expected)
PY
```

`SHA256SUMS.txt` は保存した3ファイルのバイト列を照合する。再実行時には `timing_ms` が変動するため、上の手順では保存済みJSONを上書きせず、`core` の内容とハッシュを比較する。
