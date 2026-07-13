# 猫モデル 制作パイプライン

VRChat-CreatureAI 用の猫（12221 / 12222）のリグ・アニメーション制作素材一式。
Unity用のFBX成果物は **VRChat-CreatureAI リポジトリの `Assets/CreatureAI/Models/`** にあります。

## 内容

| パス | 内容 |
|---|---|
| `Cat_12221.blend` / `Cat_12222.blend` | リグ＋全13アニメーション入りのBlenderファイル（Blender 4.2+ / bpy 5.0で作成） |
| `source/` | 元のOBJ/MTL（テクスチャJPGは含まず） |
| `pipeline/` | 全自動ビルドスクリプト（OBJ → リグ → 13クリップ → FBX） |
| `preview/` | 確認用レンダリング |

## リビルド方法

Blender不要。Python 3.11 + `pip install bpy` のみで動く。

```bash
cd pipeline
python3.11 final_build.py --obj ../source/12221_Cat_v1_l3.obj --name Cat_12221 --outdir ./out
python3.11 final_build.py --obj ../source/12222_Cat_v1_l3.obj --name Cat_12222 --outdir ./out
```

生成された `out/Cat_1222x.fbx` を VRChat-CreatureAI の `Assets/CreatureAI/Models/` に上書きコピー。

## パイプライン構成

- `catlib.py` — OBJ読み込み・正規化（cm→m、原点=四足の中心の地面）、メッシュからの
  ランドマーク自動検出（足先・背中ライン・耳・尻尾）、ボーン自動配置、
  ボクセルリメッシュ経由のヒートスキン→ウェイト転送（元メッシュは眼球等の交差シェルで
  ボーンヒートが失敗するため）
- `animlib.py` — 自前FK/解析的2ボーンIKソルバ（足の接地位置を直接指定するので
  フットスライドが原理的に出ない）、全ボーン毎フレームキー（クリップ間のポーズ漏れ防止）
- `cat_clips.py` — 13クリップの定義本体。歩速定数 `WALK_SPEED=0.271` / `FLEE_SPEED=1.54` (m/s)
- `dev_check.py` — 任意クリップ・任意フレームをCyclesでレンダして目視確認
- `verify_fbx.py` — 書き出したFBXを再インポートしてテイク数・スケール・動きを検証

## アニメーション追加のしかた

1. `cat_clips.py` の `Cats` クラスにクリップ関数を追加（既存の `idle` などを参考に）
2. `clips()` の一覧に `("Cat_新名前", フレーム数, self.関数)` を登録
3. `final_build.py` を再実行 → FBXに新テイクが追加される
4. Unity側で **CreatureAI > Setup Cat Animations** を再実行

ボーン名・座標系は README_CatModels.md（Unity側）参照。
