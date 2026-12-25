# AA実測：候補窓空間への自律軸選択（2026-12-24）

## 役割の分離
- 入力側（AAではない）：候補窓Wの定義（比率、窓幅）。
  Wは a∈[ceil(sqrt(N)), ceil(sqrt(N))+W)。
- AA本体：候補窓Wの空間に対して適用する観測軸の自律選択・
  履歴再利用・非破壊保持のみ。
  観測軸は素数m、応答は (a^2-N) mod m が平方剰余であること。
  残候補を最も多く落とす軸を毎回自律選択し、候補住所を保持・再利用する。

## 条件
- N≈10^18、比率1.1、候補窓300万、5件、seed固定
- N≈10^24、比率1.01、候補窓3000万、5件、seed固定

## 出力
results.json に各軸ごとの残候補数（remaining_transitions）、
到達軸数、pq=N検証結果を記録する（処理時間はrun.log側に記録し、results.jsonは決定論的出力とする）。

## Independent Reproduction / 外部独立再現手順

Anyone can reproduce the deterministic output and verify the SHA-256 checksum from a clean environment.

### Environment
- Python: `3.11`
- Dependencies: pinned in `requirements.txt` (numpy, sympy)
- OS: Linux (GitHub Actions `ubuntu-latest`) / Android (Pydroid 3)

### Steps
```bash
git clone https://github.com/Hironori-Sushiki-S11/RSA-2048-Collapse-S11.git
cd RSA-2048-Collapse-S11/aa_review/aa_measure_separated_20261224
pip install -r requirements.txt
python experiment.py
sha256sum -c SHA256SUMS.txt
```

Expected output:
```
results.json: OK
experiment.py: OK
```

Automated verification on a clean environment runs via GitHub Actions: `.github/workflows/verify.yml`.

## 観測範囲の指定

要請するのは人間であり、観測範囲は人間が指定する。`run_range(N, lo, hi)` は指定された範囲 `[lo, hi)` の中で、観測軸の自律選択・履歴再利用・非破壊保持により候補を絞り、`pq=N` 検証を通る復元を返す。範囲の指定自体は入力情報として会計する。
