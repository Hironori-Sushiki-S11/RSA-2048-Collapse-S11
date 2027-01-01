# BG-Sync 背景構造Collision記録 — 2026-12-31

## 主目的・射程
孤独な走者予想の**任意の走者数・相対速度に対する一般証明**を主目的として保持する。数学的Address地図とAIの報告地図を接続し、報告の矛盾と証拠の射程の飛躍を検出し、履歴を非破壊的に保持する。これは**BG-Syncの初期試作**であり、BG-Sync全体、IKERU TABLE全体、第二層の自律選択、一般証明の完成を意味しない。

## 2026-12-31の実行済みローカル試作
実行ファイル `aa_bg_sync_bridge.py`、記録 `aa_bg_sync_bridge.json`、ログ `aa_bg_sync_bridge.log` をPythonコンテナで作成・実行した。GitHub本書への記録は**そのファイル本体のGitHub登録・GitHub Actions実行の証拠ではない**。

- 対象：n=6、相対速度 (1,9,10,11,12)、厳密有理数の地図170セル（有効pointセル8、有効intervalセル4）。
- 合成報告5件：一致3件、意図的数値矛盾1件（9 vs 8）、一般証明という証拠不足1件。
- 試作は意図的に混入した異常2件を検出した。
- 数値誤りの**発生原因**は確定していない。境界の開閉、重複、浮動小数点誤差は**未検証の仮説**であり、意図的に誤報を注入した試験から発生原因を推定しない。
- 疑義座標 11/72 は厳密有理数で当該速度集合の有効点ではないと確認。
- 元の報告・地図ハッシュ・判定・候補原因・未選択課題を別レコードで保持。SHA-256は整合性照合子であり真正性や不可改変性の証明ではない。

ローカル出力のSHA-256（GitHub上での再現・独立確認は未実施）：
```text
aa_bg_sync_bridge.py    d90f8cababb0edf9c51f17d55222952899574176fb53ffb4e924c2c892f1c015
aa_bg_sync_bridge.json  494e5b474893d47e0eb486787e79a918a76ee6a9290a2e52e6274846dd88a36e
aa_bg_sync_bridge.log   556cc0fc0c3080b4815ae6fc820007db21efbb635c81b002e3f19e74a48da018
```

## Collision分類の暫定スキーマ 0.2.0
各Collisionレコードに `incident_meta`（report SHA・map SHA・判定・差分）、`structural_cause`（category、established_cause=null、hypotheses、hypothesis_status=NOT_TESTED、intentional_test_injection）、`feedback_action`（action、target_state、status）を持たせる。元報告・研究状態は上書きせず履歴を追加する。

暫定category：`ARITHMETIC_OR_BOUNDARY_ERROR`、`SCOPE_OR_EVALUATION_SLIDE`、`OBSERVATION_AXIS_CONFUSION`、`PROVENANCE_GAP`、`UNCLASSIFIED`。分類そのものを固定的前提とせず、新たなBlind Spotを追加可能とする。

具体的に以下を強制する。
1. 数値差分は当該数学的Addressに照合して `RECHECK_EXACT_RATIONAL` の未処理課題を残す。原因を断定しない。
2. 有限データを根拠に `general-proof` とした模擬報告 REP-005 に対し、当時の試作は `INSUFFICIENT_EVIDENCE` と `REQUIRE_GENERAL_PROOF_BRIDGE` を記録した。
3. 実行ログやハッシュのない実行報告を根拠十分とみなさず `PROVENANCE_GAP` とする。ハッシュ文字列が存在するだけで実行の真正性は保証しない。
4. 過去に存在した誤報・未実行報告・修正履歴を消去しない。選択されなかった課題も保持する。

## 試作時に残った実装課題
- 今回のローカル実装本体・ログ・JSONをGitHubへ配置して独立再実行すること。
- 人・AIが設定した背景原因候補と、実際に観測から生じた新しい原因候補を区別し、後者を自律選択へ接続すること。
- IKERU TABLE、BG-Sync、第二層 Select、一般証明への橋渡しを、個別手法へのスライドなしで実装・検証すること。
- 既存の過大・未実行報告の訂正状況を個別証跡と照合すること。

数学的Address地図上のCollisionが背景移行でどう変化するか、またその関係が[数学的確定の宣言](../../AA-pi/runner-phase-transfer-20261231/RESEARCHER_DECLARATION_20270101_JA.md)にどうつながるかを、研究進行報告の[第3.10節](../../AA-pi/runner-phase-transfer-20261231/CHATGPT_PROOF_DETOUR_REPORT_20270101_JA.md#phase-relations)に示す。
