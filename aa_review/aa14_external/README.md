# AA14　外部選定・事前登録・独立実行

**[スマホで実行ノートを開く](https://colab.research.google.com/github/Hironori-Sushiki-S11/RSA-2048-Collapse-S11/blob/main/aa_review/aa14_external/independent.ipynb)** ｜ [コードを読む](independent.ipynb) ｜ [第14回の判定規則と出典](../aa_spatial_14/PLAN.md)

研究側に選んだ記録を知らせずに、参加者自身が公開心電図で3方式を比較する手順です。対象はPhysioNet MIT-BIHの100〜109、第1チャネルの各3,072点。患者情報や個人の波形は送らないでください。

## 参加者の手順

1. 自分専用のランタイムで上から1セルずつ実行します。異なる記録を3件、開始位置をそれぞれ0〜646928から選びます。入力形式は `番号:開始,番号:開始,番号:開始`。研究側への事前連絡は不要です。
2. 測定前に、ノートが作るリンクからGitHub Issueを作成します。登録文にはプログラムのハッシュと、選定内容にランダムな値を加えて計算した照合値だけを載せます。private.json を手元に保存し、ノートや選定画面は公開せずに保管します。
3. 登録したIssue番号を入力して測定します。ZIPを保存し、最終セルの出力全文を同じIssueのコメントに投稿してください。入力と照合用の乱数はこの段階で公開します。失敗も同じIssueに記録し、再試行は同じ選定で行います。
4. 受付時には、登録文の時刻と編集履歴、公開結果との一致、以前の記録・区間との重複を確認します。実行権限者は [AA14 external replay](https://github.com/Hironori-Sushiki-S11/RSA-2048-Collapse-S11/actions/workflows/aa14-independent.yml) の Run workflow で、コメントから selection、nonce、result、**最初の登録文から commitment** を指定します。公開前の入力をここに記入しないでください。

登録と実行の前後関係は参加者の記録も併せて判断します。ノートの番号入力は自己申告です。登録ハッシュは開示内容との一致を確認します。事前の試行の有無や実行者の独立性には別の証拠が必要です。既知のDora3件でのCI動作確認は外部試験の件数に含めません。

## Linuxで実行する場合

[固定した実行ファイル](https://github.com/Hironori-Sushiki-S11/RSA-2048-Collapse-S11/blob/2d877d2bfcf6ef31ed9aa4d4c6bc99eafe69a1ce/aa_review/aa14_external/trial.py) を新しい空ディレクトリに置きます。Python 3.12、NumPy 2.3.5を使用。公開コードと波形を取得する通信が必要です。入力値はシェル履歴に残さないようにします。

~~~bash
echo 'dd0300b88df7aab2af4ac030ddb2b9fb0f8d2a958d3c547b7e6cd3cec557811b  trial.py' | sha256sum -c -
read -rs selection
python3 trial.py prepare "$selection"
unset selection
# register.txt のみを公開し、登録が済んでから次を実行
python3 trial.py run
~~~

ランタイム切断時は元の private.json を新しい作業場所に戻し、同じコードで run から再開します。結果は evidence/reveal.md と aa14-evidence.zip に出力されます。照合対象は波形3件と各方式の区画別判定9組。処理時間・メモリは環境別に記録します。

## Independent review

Choose three distinct MIT-BIH IDs (100–109) and zero-based offsets (0–646928) on your own host. Post only register.txt in a new GitHub issue before measuring. Keep private.json secret until disclosure. Run the frozen benchmark and post evidence/reveal.md to the original issue, including unfavorable outcomes. Report failed runs. A maintainer can verify the original commitment and replay the disclosed trial. The public Dora control checks software consistency.
