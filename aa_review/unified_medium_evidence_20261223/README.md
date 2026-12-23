# 統合媒質フレームワーク 一次証跡

[docs/UNIFIED_MEDIUM_FRAMEWORK_JA.md](../../docs/UNIFIED_MEDIUM_FRAMEWORK_JA.md) §4-1 の各実測の一次証跡。各実験ディレクトリに PROTOCOL.md（事前登録）/ experiment.py（再実行コード）/ results.json（生データ）/ REPORT.md を収録。

- `scale1_131072/`: 規模実験1（131,072件・4096ビット奇数）
- `scale2_1048576/`: 規模実験2（1,048,576件・1024ビット奇数）
- `eeg_realdata/`: EEG実データ適用（PhysioNet S001、C3/Cz/C4、27,972区画。データ本体はPhysioNetから取得、experiment.py参照）

ファイルのSHA-256は manifest.json に記録。
