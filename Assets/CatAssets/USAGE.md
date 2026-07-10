# CatAssets 使い方(クイック版)

1. メニュー `CatAssets > 1. 全アセットを生成`
   → `Assets/CatAssets/Generated/` にプレハブ・アニメ・AnimatorController が生成されます

2. CreatureAI と組み合わせる場合:
   - `CreatureAI > 2. テスト用の猫を作成` を先に実行
   - `CatAssets > 2. シーンの Cat に猫モデルを取り付け`
   - `CatAssets > 3. FoodBowl・Bed の見た目を差し替え`

3. 単体で確認する場合:
   - `CatAssets > 4. ショールーム配置(全プレハブを並べる)`
   - ▶ Play 中に CatModel の Animator で State(int) を 1〜11 に変えると各行動を確認できます

## Udon からの制御

```csharp
animator.SetFloat("Speed", v);   // m/s: Idle/Walk/Run 自動切替
animator.SetInteger("State", n); // 0:移動系 1:Sit 2:Sleep 3:Eat 4:Drink
                                 // 5:Scratch 6:Groom 7:Stretch(非ループ)
                                 // 8:Play 9:LookAround 10:Happy 11:Alert
```

詳細はリポジトリの README.md / docs/asset_design.md を参照。
