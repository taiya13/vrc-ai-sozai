using System.Collections.Generic;
using UnityEditor;
using UnityEngine;

namespace CatAssets.EditorTools
{
    /// <summary>
    /// CatAssets のメニュー。VRChat SDK / UdonSharp には依存しない
    /// (どの Unity プロジェクトでも動く)。CreatureAI との連携は
    /// オブジェクト名ベースで行うため、コンパイル依存も無い。
    /// </summary>
    public static class CatAssetMenu
    {
        // ================= 1. 生成 =================

        [MenuItem("CatAssets/1. 全アセットを生成", false, 0)]
        public static void GenerateAll()
        {
            CatAssetLibrary.EnsureFolders();

            // アニメ → コントローラ → モデル(コントローラを参照) → 小物 の順
            Dictionary<string, AnimationClip> clips = CatAnimationFactory.BuildAll();
            UnityEditor.Animations.AnimatorController controller = CatAnimatorFactory.Build(clips);
            GameObject cat = CatModelFactory.Build(controller);
            CatPropFactory.BuildFoodBowl();
            CatPropFactory.BuildWaterBowl();
            CatPropFactory.BuildCatBed();

            AssetDatabase.SaveAssets();
            AssetDatabase.Refresh();

            EditorUtility.DisplayDialog("CatAssets",
                "生成が完了しました。\n\n" +
                "Assets/CatAssets/Generated/\n" +
                "  Prefabs/  CatModel / FoodBowlModel / WaterBowlModel / CatBedModel\n" +
                "  Animations/  14種のクリップ\n" +
                "  CatAnimator.controller\n\n" +
                "・CreatureAI の Cat に付けるには メニュー2\n" +
                "・FoodBowl / Bed の見た目差し替えは メニュー3\n" +
                "・単体で眺めるには Prefab をシーンに置き、Animator の\n" +
                "  State(int) を 1〜11 に変えると各行動を確認できます。", "OK");

            Selection.activeObject = cat;
        }

        // ================= 2. CreatureAI の Cat へ取り付け =================

        [MenuItem("CatAssets/2. シーンの Cat に猫モデルを取り付け", false, 1)]
        public static void AttachToCreatureAICat()
        {
            GameObject prefab = AssetDatabase.LoadAssetAtPath<GameObject>(
                CatAssetLibrary.PrefabFolder + "/CatModel.prefab");
            if (prefab == null)
            {
                EditorUtility.DisplayDialog("CatAssets",
                    "CatModel.prefab がありません。先に『1. 全アセットを生成』を実行してください。", "OK");
                return;
            }

            GameObject cat = Selection.activeGameObject != null && Selection.activeGameObject.name == "Cat"
                ? Selection.activeGameObject
                : GameObject.Find("Cat");
            if (cat == null)
            {
                EditorUtility.DisplayDialog("CatAssets",
                    "シーンに『Cat』が見つかりません。\n" +
                    "先に CreatureAI > 2. テスト用の猫を作成 を実行するか、\n" +
                    "対象の猫オブジェクトを選択してから実行してください。", "OK");
                return;
            }

            // CreatureAI が生成する仮の見た目(Capsule の "Body")を除去
            Transform placeholder = cat.transform.Find("Body");
            if (placeholder != null) Undo.DestroyObjectImmediate(placeholder.gameObject);

            // 既に取り付け済みなら古いモデルを除去(再生成の反映)
            Transform old = cat.transform.Find("CatModel");
            if (old != null) Undo.DestroyObjectImmediate(old.gameObject);

            GameObject model = (GameObject)PrefabUtility.InstantiatePrefab(prefab);
            Undo.RegisterCreatedObjectUndo(model, "Attach CatModel");
            model.transform.SetParent(cat.transform, false);
            model.transform.localPosition = Vector3.zero;
            model.transform.localRotation = Quaternion.identity;

            Selection.activeGameObject = model;
            EditorUtility.DisplayDialog("CatAssets",
                "Cat に猫モデルを取り付けました。\n\n" +
                "AI から動かすには、CreatureAI 側(CreatureAnimator 等)が\n" +
                "この Animator に以下を書き込みます:\n" +
                "  Speed (float) = 移動速度 [m/s]\n" +
                "  State (int)   = 0:移動系 1:Sit 2:Sleep 3:Eat 4:Drink\n" +
                "     5:Scratch 6:Groom 7:Stretch 8:Play 9:LookAround 10:Happy 11:Alert", "OK");
        }

        // ================= 3. ポイントの見た目差し替え =================

        [MenuItem("CatAssets/3. FoodBowl・Bed の見た目を差し替え", false, 2)]
        public static void ReplacePointVisuals()
        {
            int replaced = 0;
            replaced += ReplaceVisual("FoodBowl", "FoodBowlModel") ? 1 : 0;
            replaced += ReplaceVisual("Bed", "CatBedModel") ? 1 : 0;
            replaced += ReplaceVisual("WaterBowl", "WaterBowlModel") ? 1 : 0;

            EditorUtility.DisplayDialog("CatAssets",
                replaced > 0
                    ? replaced + " 個のポイントの見た目を差し替えました。"
                    : "差し替え対象(FoodBowl / Bed / WaterBowl)がシーンに見つかりませんでした。\n" +
                      "先に CreatureAI > 2. テスト用の猫を作成 を実行してください。", "OK");
        }

        /// <summary>ポイント直下の "Mesh" 子をモデルプレハブに入れ替える。</summary>
        private static bool ReplaceVisual(string pointName, string prefabName)
        {
            GameObject point = GameObject.Find(pointName);
            if (point == null) return false;
            GameObject prefab = AssetDatabase.LoadAssetAtPath<GameObject>(
                CatAssetLibrary.PrefabFolder + "/" + prefabName + ".prefab");
            if (prefab == null) return false;

            Transform mesh = point.transform.Find("Mesh");
            if (mesh != null) Undo.DestroyObjectImmediate(mesh.gameObject);
            Transform oldModel = point.transform.Find(prefabName);
            if (oldModel != null) Undo.DestroyObjectImmediate(oldModel.gameObject);

            GameObject model = (GameObject)PrefabUtility.InstantiatePrefab(prefab);
            Undo.RegisterCreatedObjectUndo(model, "Replace point visual");
            model.transform.SetParent(point.transform, false);
            model.transform.localPosition = Vector3.zero;
            return true;
        }

        // ================= 4. ショールーム配置(単体確認用) =================

        [MenuItem("CatAssets/4. ショールーム配置(全プレハブを並べる)", false, 3)]
        public static void PlaceShowroom()
        {
            string[] names = { "CatModel", "FoodBowlModel", "WaterBowlModel", "CatBedModel" };
            float x = 0f;
            foreach (string n in names)
            {
                GameObject prefab = AssetDatabase.LoadAssetAtPath<GameObject>(
                    CatAssetLibrary.PrefabFolder + "/" + n + ".prefab");
                if (prefab == null)
                {
                    EditorUtility.DisplayDialog("CatAssets",
                        "プレハブがありません。先に『1. 全アセットを生成』を実行してください。", "OK");
                    return;
                }
                GameObject go = (GameObject)PrefabUtility.InstantiatePrefab(prefab);
                Undo.RegisterCreatedObjectUndo(go, "Place showroom");
                go.transform.position = new Vector3(x, 0f, 0f);
                x += 0.8f;
            }
        }
    }
}
