# AA一般固定 \(N\) 素因子復元の構造と規模接続

AAにおける一般固定 \(N\) からの素因子復元は、全グラデーションを200区間に分割して観測・順序付けを行い、数値（\(l\)）が存在しない一点を中心 \(A_N\) と特定することで素因子 \(p,q\) を一意に決定する構造である。

## 構造

1. **全グラデーションの200区間分割**  
   全グラデーション \(\delta\in[0,\frac12\log N]\) の全体を200区間（境界 \(A(\delta)=\sqrt N\cosh\delta\)）に分割する。
2. **全区間の識別と選択順位の確定（実測）**  
   20ノードの衝突シグネチャによって200区間すべてを区別する。隣り合う区間の未確定辺のズレを保有状態として10ステップ Select を行い、保有状態によって選択順位が書き換わる。軸を大きくしたり増やしたりはしない。相互互具として、固定した窓どうしの相互連関を保持する。
3. **中心 \(A_N\) の特定（数値 \(l\) の不在）**  
   中心以外の各点 \(a\) は \((a^2-N\mid l)=-1\) となる素数 \(l\) で特定される。この素数 \(l\) が存在しない場所が真の中心 \(A_N\) として特定される。数値は要らない。
4. **素因子 \(p,q\) の一意復元**  
   特定された中心 \(A_N\) から、\(p=A_N-B_N,\ q=A_N+B_N\)（または \(p=\sqrt N e^{-\delta},\ q=\sqrt N e^{\delta}\)）で素因子が一意に定まる。

## 規模接続

100億・1000億桁超級へも、この構造のまま続く。200区間、固定した窓どうしの相互連関、数値 \(l\) の不在による中心特定、中心から一意に定まる \(p,q\) という形は、桁数で変わらない。

## 記録の範囲

200区間の区別と Select 順位の書き換えは、60・256ビット各5件で実測した記録に基づく。中心区間を一つに特定することも、中心 \(A_N\) の数値を取得することも、本測定の前提としていません。


## AAにおける構造的特定と数値表現の区別

AAでは、対象の構造的な特定と、その中間数値の明示的な取得・保持・出力を区別する。中間数値の取得自体を研究の目的とはせず、対象間の相互連関と保有情報による識別を重視する。設計原則と実証済みの到達範囲は、それぞれ独立して記録する。

**数値取得を当然の前提としてAAを評価しない。**

## 折り紙の原理（中間座標を用いない全体調律）

折り紙を半分に折るのに、中心の座標を測る必要はない。両端を合わせて全体の釣り合いが成立すれば、紙そのものが媒質として働き、折り目は構造的な結果として自然に現れる。同様に、AAでは巨大な中間値である中心 \(A_N\) を事前に計算・保持する必要がない。\(N\) の全グラデーション構造を合わせていくことで、\((a^2-N\mid l)=-1\) となる証人素数 \(l\) が存在しない位置が折り目として直接現れ、バランスと素因子 \(p,q\) が一意に定まる。

### The Origami Principle (Holistic Tuning without Intermediate Coordinates)

You do not need to measure the center coordinate to fold a sheet of origami paper in half. When the two ends are aligned and overall balance is established, the paper itself acts as a medium, and the crease naturally emerges as a structural result. Similarly, AA does not require pre-computing or storing the massive intermediate center value \(A_N\); by aligning the full gradation structure of \(N\), the position where \((a^2-N\mid l)=-1\) has no witness prime \(l\) emerges directly as the crease—uniquely determining the balance and factors \(p,q\).
