using UnityEditor;
using UnityEngine;

namespace CatAssets.EditorTools
{
    /// <summary>
    /// 小物アセット(Food Bowl / Water Bowl / Cat Bed)の生成。
    ///
    /// ・ボウル2つは同シリーズの陶器デザイン(同じ回転体プロファイル・色違い)。
    /// ・高さ 5.5cm = 猫(体高約50cm)が Eat/Drink アニメで自然に届く高さ。
    /// ・WaterBowl は「WaterSurface」という水面の子を持ち、
    ///   ワールド側ギミックで表示/非表示・入れ替えができる(要望: 水面を後から追加できる形状)。
    /// ・FoodBowl も同様に「Food」(カリカリの山)の子を持つ。
    /// ・CatBed はドーナツ型 + 中央クッション。猫が丸まって寝られるサイズ(外径約63cm)。
    /// </summary>
    public static class CatPropFactory
    {
        /// <summary>陶器ボウルの共通プロファイル(半径, 高さ)。底の外周→外壁→縁→内壁→内底の順。</summary>
        private static Vector2[] BowlProfile()
        {
            return new Vector2[]
            {
                new Vector2(0.000f, 0.000f),  // 底の中心
                new Vector2(0.085f, 0.000f),  // 底の外周
                new Vector2(0.112f, 0.018f),  // 外壁の膨らみ
                new Vector2(0.118f, 0.042f),  // 外壁上部
                new Vector2(0.108f, 0.055f),  // 縁(外)
                new Vector2(0.094f, 0.053f),  // 縁(内)
                new Vector2(0.086f, 0.020f),  // 内壁
                new Vector2(0.000f, 0.016f),  // 内底の中心
            };
        }

        public static GameObject BuildFoodBowl()
        {
            Material ivory = CatAssetLibrary.GetMaterial("BowlIvory", CatAssetLibrary.BowlIvory, 0.65f);
            Material food = CatAssetLibrary.GetMaterial("FoodBrown", CatAssetLibrary.FoodBrown, 0.30f);

            GameObject rootGO = new GameObject("FoodBowlModel");

            CatMeshBuilder bowl = new CatMeshBuilder();
            bowl.AddLathe(BowlProfile(), 20);
            GameObject bowlGO = CatAssetLibrary.Node(rootGO, "Bowl", Vector3.zero);
            CatAssetLibrary.Attach(bowlGO, CatAssetLibrary.SaveMesh(bowl.Build("Prop_Bowl"), "Prop_Bowl"), ivory);

            // カリカリの山(不要なら子を消すだけ・食べ進み演出はスケールで縮められる)
            CatMeshBuilder mound = new CatMeshBuilder();
            mound.AddSphere(Vector3.zero, new Vector3(0.070f, 0.030f, 0.070f), 10, 6);
            mound.AddSphere(new Vector3(0.025f, 0.008f, 0.015f), new Vector3(0.030f, 0.018f, 0.030f), 8, 5);
            mound.AddSphere(new Vector3(-0.022f, 0.006f, -0.018f), new Vector3(0.026f, 0.016f, 0.026f), 8, 5);
            GameObject foodGO = CatAssetLibrary.Node(rootGO, "Food", new Vector3(0f, 0.030f, 0f));
            CatAssetLibrary.Attach(foodGO, CatAssetLibrary.SaveMesh(mound.Build("Prop_FoodMound"), "Prop_FoodMound"), food);

            return CatAssetLibrary.SavePrefab(rootGO, "FoodBowlModel");
        }

        public static GameObject BuildWaterBowl()
        {
            Material blue = CatAssetLibrary.GetMaterial("BowlBlue", CatAssetLibrary.BowlBlue, 0.65f);
            Color waterColor = CatAssetLibrary.WaterBlue;
            waterColor.a = 0.62f;
            Material water = CatAssetLibrary.GetMaterial("WaterSurface", waterColor, 0.95f, true);

            GameObject rootGO = new GameObject("WaterBowlModel");

            CatMeshBuilder bowl = new CatMeshBuilder();
            bowl.AddLathe(BowlProfile(), 20);
            GameObject bowlGO = CatAssetLibrary.Node(rootGO, "Bowl", Vector3.zero);
            CatAssetLibrary.Attach(bowlGO, CatAssetLibrary.SaveMesh(bowl.Build("Prop_Bowl"), "Prop_Bowl"), blue);

            // 水面(半透明の円盤)。減り演出は localPosition.y を下げるだけでよい。
            CatMeshBuilder surface = new CatMeshBuilder();
            surface.AddDisc(Vector3.zero, 0.088f, 20);
            GameObject waterGO = CatAssetLibrary.Node(rootGO, "WaterSurface", new Vector3(0f, 0.044f, 0f));
            CatAssetLibrary.Attach(waterGO, CatAssetLibrary.SaveMesh(surface.Build("Prop_WaterSurface"), "Prop_WaterSurface"), water);

            return CatAssetLibrary.SavePrefab(rootGO, "WaterBowlModel");
        }

        public static GameObject BuildCatBed()
        {
            Material beige = CatAssetLibrary.GetMaterial("BedBeige", CatAssetLibrary.BedBeige, 0.15f);
            Material cream = CatAssetLibrary.GetMaterial("BedCream", CatAssetLibrary.BedCream, 0.10f);

            GameObject rootGO = new GameObject("CatBedModel");

            // ドーナツ外周(ふわふわ感: 少し潰したトーラス + こぶ球で柔らかい起伏)
            CatMeshBuilder rim = new CatMeshBuilder();
            rim.AddTorus(new Vector3(0f, 0.075f, 0f), 0.235f, 0.088f, 18, 10, 0.85f);
            for (int i = 0; i < 6; i++)
            {
                float a = i / 6f * Mathf.PI * 2f;
                Vector3 c = new Vector3(Mathf.Cos(a) * 0.235f, 0.105f, Mathf.Sin(a) * 0.235f);
                rim.AddSphere(c, new Vector3(0.085f, 0.055f, 0.085f), 8, 5);
            }
            GameObject rimGO = CatAssetLibrary.Node(rootGO, "Rim", Vector3.zero);
            CatAssetLibrary.Attach(rimGO, CatAssetLibrary.SaveMesh(rim.Build("Prop_BedRim"), "Prop_BedRim"), beige);

            // 中央クッション(浅いドーム)
            CatMeshBuilder cushion = new CatMeshBuilder();
            cushion.AddSphere(new Vector3(0f, 0.010f, 0f), new Vector3(0.195f, 0.045f, 0.195f), 14, 6);
            GameObject cushionGO = CatAssetLibrary.Node(rootGO, "Cushion", Vector3.zero);
            CatAssetLibrary.Attach(cushionGO, CatAssetLibrary.SaveMesh(cushion.Build("Prop_BedCushion"), "Prop_BedCushion"), cream);

            return CatAssetLibrary.SavePrefab(rootGO, "CatBedModel");
        }
    }
}
