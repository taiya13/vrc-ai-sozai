# vrc-ai-sozai — 猫AI用アセット集

[VRChat-CreatureAI](https://github.com/taiya13/VRChat-CreatureAI)(生きているように行動する猫AI)で使う
3Dアセット・アニメーション素材のリポジトリです。

- 少しデフォルメされたローポリデザイン(合計 約2,000〜3,000ポリゴン)
- パステル・ナチュラルの優しい配色
- スキニング不使用の「パーツ階層式リグ」= Quest でも安心の超軽量
- VCC (VRChat Creator Companion) の Worlds プロジェクト + UdonSharp でそのまま使用可能

## 収録内容

| アセット | 内容 |
|---|---|
| 猫アバター (CatModel) | 白猫ベース・四足歩行・頭大きめ・丸い耳。目/耳/尻尾が独立ノードで表情付けが容易 |
| Food Bowl | 陶器風・丸形・アイボリー。カリカリの山(Food)付き |
| Water Bowl | Food Bowl と同シリーズ・淡ブルー。半透明の水面(WaterSurface)付き |
| Cat Bed | ドーナツ型・ふわふわ形状・猫が丸まって寝られるサイズ(外径約63cm) |
| アニメーション14種 | Idle / Walk / Run / Sit / Sleep / Eat / Drink / Scratch / Groom / Stretch / Play / LookAround / Happy / Alert |
| AnimatorController | 上記14種を自然なクロスフェードでつないだ状態機械(Udon から2パラメータで制御) |

## 導入方法

アセットは「Unity エディタ内で決定的に生成する」方式です。FBX等のバイナリを持たないので、
Git 上で差分が読め、数値を変えて何度でも再生成できます。

1. VCC で Worlds プロジェクトを開く(CreatureAI を導入済みのプロジェクトでOK)
2. このリポジトリの `Assets/CatAssets` フォルダをプロジェクトの `Assets/` にコピー
   (または `dist/CatAssets.unitypackage` をインポート)
3. メニュー **`CatAssets > 1. 全アセットを生成`** を実行
   → `Assets/CatAssets/Generated/` にメッシュ・マテリアル・アニメ・プレハブが生成されます

## CreatureAI との連携

1. CreatureAI 側で `CreatureAI > 2. テスト用の猫を作成` を実行しておく
2. **`CatAssets > 2. シーンの Cat に猫モデルを取り付け`**
   → 仮のカプセル(Body)が本物の猫モデルに置き換わります
3. **`CatAssets > 3. FoodBowl・Bed の見た目を差し替え`**
   → ポイントの仮メッシュがボウル・ベッドに置き換わります

### Udon(UdonSharp)からのアニメーション制御

`CatModel` の Animator は2つのパラメータだけで駆動します。
CreatureAI の `CreatureAnimator`(Phase 9 予定)からは次のように書き込みます:

```csharp
animator.SetFloat("Speed", currentSpeed);  // m/s。Idle/Walk/Run を自動で切替
animator.SetInteger("State", state);       // 下表の行動番号
```

| State | 行動 | | State | 行動 |
|---|---|---|---|---|
| 0 | 移動系(Idle/Walk/Run) | | 6 | Groom(毛づくろい) |
| 1 | Sit(おすわり) | | 7 | Stretch(伸び)※非ループ |
| 2 | Sleep(眠り) | | 8 | Play(遊び) |
| 3 | Eat(食事) | | 9 | LookAround(周囲を見る) |
| 4 | Drink(飲水) | | 10 | Happy(うれしい) |
| 5 | Scratch(爪とぎ) | | 11 | Alert(警戒) |

- どの状態間も 0.2〜0.35 秒のクロスフェードで自然につながります
  (全クリップが共通ニュートラル姿勢を基準に作られているため)
- `Stretch` のみ非ループ。約2.6秒後に State を 0 か次の行動へ戻してください
- CreatureAI の Goal との対応目安: Eat→3 / Drink→4 / Sleep→2 / Play→8 /
  IdleWander(待機)→0 または 9 / Flee・警戒→11

## 色違いの猫を作る

猫の体はマテリアル `CatBase` 1枚に集約してあります。
`Assets/CatAssets/Generated/Materials/CatBase.mat` を複製して色を変え、
プレハブバリアントに差し替えるだけで茶トラ・黒猫などの色違いが作れます。
(耳内・鼻・目は別マテリアルなのでそのまま使えます)

## 調整したいとき

数値はすべて `Assets/CatAssets/Editor/` のスクリプトにコメント付きで書かれています。

- 体型・サイズ → `CatModelFactory.cs` / `CatPropFactory.cs`
- 動きの強さ・速さ → `CatAnimationFactory.cs`(角度・秒数を直接編集)
- 遷移の滑らかさ → `CatAnimatorFactory.cs`

編集後に `CatAssets > 1. 全アセットを生成` を再実行すると、既存アセットの
GUID を保ったまま上書き更新されます(シーンやプレハブの参照は壊れません)。

## フォルダ構成

```
Assets/CatAssets/
├── Editor/          生成スクリプト(この中がソース・オブ・トゥルース)
├── Generated/       生成物(Unityメニュー実行後に作られる)
└── USAGE.md         簡易手順
docs/asset_design.md 設計仕様(階層・寸法・アニメ設計の詳細)
dist/                unitypackage(スクリプト一式)
```
