using UnityEditor;
using UnityEngine;

namespace CatAssets.EditorTools
{
    /// <summary>
    /// 生成アセットの保存先・マテリアル定義などの共通処理。
    ///
    /// 【カラーパレット方針】
    /// パステル・ナチュラル系。猫の体は CatBase 1枚に集約してあるので、
    /// 色違いの猫は CatBase を複製して色を変えるだけで作れる。
    /// </summary>
    public static class CatAssetLibrary
    {
        public const string RootFolder = "Assets/CatAssets";
        public const string GeneratedFolder = RootFolder + "/Generated";
        public const string MeshFolder = GeneratedFolder + "/Meshes";
        public const string MaterialFolder = GeneratedFolder + "/Materials";
        public const string AnimationFolder = GeneratedFolder + "/Animations";
        public const string PrefabFolder = GeneratedFolder + "/Prefabs";

        // ---- パレット(パステル・ナチュラル) ----
        public static readonly Color CatWhite = new Color(0.984f, 0.973f, 0.953f); // 白猫ベース
        public static readonly Color InnerPink = new Color(0.949f, 0.769f, 0.769f); // 耳の内側
        public static readonly Color NosePink = new Color(0.910f, 0.627f, 0.659f); // 鼻
        public static readonly Color EyeDark = new Color(0.290f, 0.231f, 0.200f); // 目(こげ茶)
        public static readonly Color BowlIvory = new Color(0.949f, 0.922f, 0.867f); // フードボウル(アイボリー)
        public static readonly Color BowlBlue = new Color(0.788f, 0.863f, 0.894f); // ウォーターボウル(淡ブルー)
        public static readonly Color FoodBrown = new Color(0.784f, 0.608f, 0.416f); // カリカリ
        public static readonly Color WaterBlue = new Color(0.659f, 0.812f, 0.878f); // 水面(半透明)
        public static readonly Color BedBeige = new Color(0.910f, 0.847f, 0.784f); // ベッド外周
        public static readonly Color BedCream = new Color(0.980f, 0.953f, 0.910f); // ベッドクッション

        public static void EnsureFolders()
        {
            EnsureFolder("Assets", "CatAssets");
            EnsureFolder(RootFolder, "Generated");
            EnsureFolder(GeneratedFolder, "Meshes");
            EnsureFolder(GeneratedFolder, "Materials");
            EnsureFolder(GeneratedFolder, "Animations");
            EnsureFolder(GeneratedFolder, "Prefabs");
        }

        private static void EnsureFolder(string parent, string name)
        {
            if (!AssetDatabase.IsValidFolder(parent + "/" + name))
                AssetDatabase.CreateFolder(parent, name);
        }

        /// <summary>メッシュを保存(同名があれば置き換え)。</summary>
        public static Mesh SaveMesh(Mesh mesh, string name)
        {
            string path = MeshFolder + "/" + name + ".asset";
            Mesh existing = AssetDatabase.LoadAssetAtPath<Mesh>(path);
            if (existing != null)
            {
                existing.Clear();
                EditorUtility.CopySerialized(mesh, existing);
                EditorUtility.SetDirty(existing);
                return existing;
            }
            AssetDatabase.CreateAsset(mesh, path);
            return mesh;
        }

        /// <summary>Standard シェーダーのマテリアルを取得または作成。</summary>
        public static Material GetMaterial(string name, Color color, float smoothness, bool transparent = false)
        {
            string path = MaterialFolder + "/" + name + ".mat";
            Material m = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (m == null)
            {
                Shader sh = Shader.Find("Standard");
                m = new Material(sh);
                AssetDatabase.CreateAsset(m, path);
            }
            m.color = color;
            m.SetFloat("_Glossiness", smoothness);
            m.SetFloat("_Metallic", 0f);
            if (transparent)
            {
                // Standard の Transparent モード設定(定型)
                m.SetFloat("_Mode", 3f);
                m.SetOverrideTag("RenderType", "Transparent");
                m.SetInt("_SrcBlend", (int)UnityEngine.Rendering.BlendMode.SrcAlpha);
                m.SetInt("_DstBlend", (int)UnityEngine.Rendering.BlendMode.OneMinusSrcAlpha);
                m.SetInt("_ZWrite", 0);
                m.DisableKeyword("_ALPHATEST_ON");
                m.EnableKeyword("_ALPHABLEND_ON");
                m.DisableKeyword("_ALPHAPREMULTIPLY_ON");
                m.renderQueue = 3000;
            }
            EditorUtility.SetDirty(m);
            return m;
        }

        /// <summary>子ノードを作る(位置のみ・回転スケールは初期値)。アニメはこの回転を動かす。</summary>
        public static GameObject Node(GameObject parent, string name, Vector3 localPos)
        {
            GameObject go = new GameObject(name);
            go.transform.SetParent(parent.transform, false);
            go.transform.localPosition = localPos;
            return go;
        }

        /// <summary>ノードにメッシュとマテリアルを付ける(コライダーは付けない=軽量)。</summary>
        public static void Attach(GameObject go, Mesh mesh, params Material[] materials)
        {
            MeshFilter mf = go.AddComponent<MeshFilter>();
            mf.sharedMesh = mesh;
            MeshRenderer mr = go.AddComponent<MeshRenderer>();
            mr.sharedMaterials = materials;
            mr.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.On;
        }

        /// <summary>プレハブとして保存し、シーン上の一時オブジェクトを破棄する。</summary>
        public static GameObject SavePrefab(GameObject temp, string name)
        {
            string path = PrefabFolder + "/" + name + ".prefab";
            GameObject prefab = PrefabUtility.SaveAsPrefabAsset(temp, path);
            Object.DestroyImmediate(temp);
            return prefab;
        }
    }
}
