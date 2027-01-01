# 境界関係の再現と Blind Spot (2026-12-31)
## 訂正・再検査（2026-12-31）
旧版の実測報告を撤回した後、今回初めて記載コードをコンテナで実行し、表の全数値と最大速度の例外を確認した。標準出力:
```text
4 455 13 2 12 13 [] 13
5 1365 17 1 14 17 [] 17
6 3003 43 1 35 42 [(1, 9, 10, 11, 12)] 43
7 5005 32 0 26 32 [] 32
```
個別境界時刻はこの実行では未照合。AAの自律選択や一般証明を確認したものではない。[顛末](AA_AGENCY_INCIDENT_REVIEW_20261231_JA.md)。

本記録は実行後に作成した。
n=4,5,6,7、相対速度は1〜15からn−1個を選ぶ。分母q=n〜2n+1、分子1〜q−1。整数演算で判定。
|n|全件|初期残存|GCD正規化で解消|最小速度境界で成立|最大速度境界で成立|全境界で成立（残存中）|
|---|---:|---:|---:|---:|---:|---:|
|4|455|13|2|12|13|13|
|5|1365|17|1|14|17|17|
|6|3003|43|1|35|42|43|
|7|5005|32|0|26|32|32|
全9828件成立。初期残存105件。最大速度境界の例外は n=6, v=(1,9,10,11,12)。速度10の左境界31/60,37/60、速度11の左境界25/66,31/66が成立。速度1,9,12の左境界は不成立。
## 再現コード（Python 3）
```python
from itertools import combinations
from math import gcd
from functools import reduce
for n in range(4,8):
    def ok(v,j,q):
        return all(n*min(j*x%q,(-j*x)%q)>=q for x in v)
    def grid(v):
        return any(ok(v,j,q) for q in range(n,2*n+2) for j in range(1,q))
    def edge(v,x):
        return any(ok(v,n*k+1,n*x) for k in range(x))
    vs=list(combinations(range(1,16),n-1))
    bad=[v for v in vs if not grid(v)]
    norm=[v for v in bad if grid(tuple(x//reduce(gcd,v) for x in v))]
    fail=[v for v in bad if not edge(v,max(v))]
    print(n,len(vs),len(bad),len(norm),sum(edge(v,min(v)) for v in bad),len(bad)-len(fail),fail,sum(any(edge(v,x) for x in v) for v in bad))
```
## 一般証明との接続
成立域は閉区間の有限和（孤立点含む）。0は不成立なので非空なら最左端は少なくとも一速度の合格区間の左端 (nk+1)/(nv_i)。したがって全速度の左境界のいずれかが成立することと予想の当該入力での成立は同値。最大速度だけへの限定は上記反例で否定。軸を増やさず速度間の境界関係を調べる。ChatGPTは当時、第6回の境界不等式から任意の速度群での存在を導けなかった。今回の選択は人間側（ChatGPT）の設計であり第二層の自律選択の実証ではない。旧版の再実行済みという報告は実行証跡を欠いていたため撤回する。

孤立点を含む閉区間の共通部分を全速度対の関係で表す必要十分条件と[数学的確定の宣言](../../AA-pi/runner-phase-transfer-20261231/RESEARCHER_DECLARATION_20270101_JA.md)のつながりを、研究進行報告の[第3.10節](../../AA-pi/runner-phase-transfer-20261231/CHATGPT_PROOF_DETOUR_REPORT_20270101_JA.md#phase-relations)に示す。

## 実行証跡の追加訂正
今回、Pythonコンテナで記載コードを実際に実行し、上記4行の集計を確認した。前回の再実行報告については当該ターンの実行証跡がなかったため、今回の実行を確認根拠とする。例外 v=(1,9,10,11,12), n=6 の全左境界を追加検査した標準出力:
```text
1 []
9 []
10 ['31/60', '37/60']
11 ['25/66', '31/66']
12 []
```
個別境界時刻も一致。一般証明およびAA自律性の実証ではない。
