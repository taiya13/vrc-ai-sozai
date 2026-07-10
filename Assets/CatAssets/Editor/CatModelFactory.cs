using UnityEditor;
using UnityEngine;

namespace CatAssets.EditorTools
{
    /// <summary>
    /// 猫アバター(ローポリ・デフォルメ・白猫ベース)の生成。
    ///
    /// 【リグ方針】
    /// スキニングを使わず「パーツ階層式」(木のおもちゃ方式)。
    /// 各パーツはピボット用の空ノードにぶら下がり、アニメーションは
    /// ノードの localRotation / localPosition / localScale だけを動かす。
    /// → ボーン計算ゼロで超軽量、Quest でも安心。デフォルメ世界観とも一致。
    ///
    /// 【階層(アニメーションのパスと一致させること)】
    /// CatModel (Animator)
    /// └─ Root            … 体の上下・傾き
    ///    ├─ Body         … 胴体メッシュ
    ///    ├─ Head         … 首ピボット(頭は大きめ)
    ///    │   ├─ Nose / EyeL / EyeR / EarL / EarR
    ///    ├─ LegFL / LegFR / LegBL / LegBR … 脚(付け根ピボット)
    ///    └─ Tail1 → Tail2 → Tail3         … 尻尾チェーン
    ///
    /// 【サイズ】体長約0.55m・体高約0.5m の小型の猫。原点は足元、前方は +Z。
    /// </summary>
    public static class CatModelFactory
    {
        // Root の基準高さ。アニメーション側(CatAnimationFactory.RootY)と一致させること。
        public const float RootHeight = 0.26f;

        public static GameObject Build(RuntimeAnimatorController controller)
        {
            Material white = CatAssetLibrary.GetMaterial("CatBase", CatAssetLibrary.CatWhite, 0.30f);
            Material pink = CatAssetLibrary.GetMaterial("CatInnerPink", CatAssetLibrary.InnerPink, 0.25f);
            Material nose = CatAssetLibrary.GetMaterial("CatNose", CatAssetLibrary.NosePink, 0.55f);
            Material eye = CatAssetLibrary.GetMaterial("CatEye", CatAssetLibrary.EyeDark, 0.85f);

            GameObject model = new GameObject("CatModel");
            Animator animator = model.AddComponent<Animator>();
            animator.runtimeAnimatorController = controller;
            animator.applyRootMotion = false;
            animator.cullingMode = AnimatorCullingMode.CullUpdateTransforms; // 画面外で自動軽量化

            GameObject root = CatAssetLibrary.Node(model, "Root", new Vector3(0f, RootHeight, 0f));

            // ---- 胴体(丸みのあるシルエット: 楕円球3つの重ね) ----
            CatMeshBuilder body = new CatMeshBuilder();
            body.AddSphere(new Vector3(0f, 0f, -0.02f), new Vector3(0.135f, 0.125f, 0.20f), 12, 9);
            body.AddSphere(new Vector3(0f, -0.005f, 0.10f), new Vector3(0.115f, 0.11f, 0.115f), 10, 8);
            body.AddSphere(new Vector3(0f, 0.005f, -0.13f), new Vector3(0.125f, 0.115f, 0.115f), 10, 8);
            GameObject bodyGO = CatAssetLibrary.Node(root, "Body", Vector3.zero);
            CatAssetLibrary.Attach(bodyGO, CatAssetLibrary.SaveMesh(body.Build("Cat_Body"), "Cat_Body"), white);

            // ---- 頭(少し大きめ・首ピボットで回す) ----
            GameObject head = CatAssetLibrary.Node(root, "Head", new Vector3(0f, 0.10f, 0.16f));

            CatMeshBuilder headMesh = new CatMeshBuilder();
            headMesh.AddSphere(new Vector3(0f, 0.045f, 0.03f), new Vector3(0.105f, 0.10f, 0.10f), 12, 9);   // 頭
            headMesh.AddSphere(new Vector3(0f, -0.005f, 0.105f), new Vector3(0.052f, 0.042f, 0.048f), 8, 6); // マズル
            GameObject headGeo = CatAssetLibrary.Node(head, "HeadMesh", Vector3.zero);
            CatAssetLibrary.Attach(headGeo, CatAssetLibrary.SaveMesh(headMesh.Build("Cat_Head"), "Cat_Head"), white);

            // 鼻(ピンクのちょん)
            CatMeshBuilder noseMesh = new CatMeshBuilder();
            noseMesh.AddSphere(Vector3.zero, new Vector3(0.015f, 0.011f, 0.010f), 8, 5);
            GameObject noseGO = CatAssetLibrary.Node(head, "Nose", new Vector3(0f, 0.022f, 0.150f));
            CatAssetLibrary.Attach(noseGO, CatAssetLibrary.SaveMesh(noseMesh.Build("Cat_Nose"), "Cat_Nose"), nose);

            // 目(左右共通メッシュ・まばたきはノードの scale.y で行う)
            CatMeshBuilder eyeMesh = new CatMeshBuilder();
            eyeMesh.AddSphere(Vector3.zero, new Vector3(0.021f, 0.026f, 0.014f), 8, 6);
            Mesh eyeAsset = CatAssetLibrary.SaveMesh(eyeMesh.Build("Cat_Eye"), "Cat_Eye");
            GameObject eyeL = CatAssetLibrary.Node(head, "EyeL", new Vector3(0.052f, 0.075f, 0.105f));
            CatAssetLibrary.Attach(eyeL, eyeAsset, eye);
            GameObject eyeR = CatAssetLibrary.Node(head, "EyeR", new Vector3(-0.052f, 0.075f, 0.105f));
            CatAssetLibrary.Attach(eyeR, eyeAsset, eye);

            // 耳(丸め外耳=白 + 内耳=ピンク のサブメッシュ。傾きはメッシュに焼き込み、
            //   ノード回転はアニメ用にゼロのまま残す)
            BuildEar(head, "EarL", new Vector3(0.055f, 0.125f, 0.005f), new Vector3(0.32f, 1f, -0.10f), white, pink);
            BuildEar(head, "EarR", new Vector3(-0.055f, 0.125f, 0.005f), new Vector3(-0.32f, 1f, -0.10f), white, pink);

            // ---- 脚(付け根ピボット・丸い肉球先端) ----
            // 長さは「付け根の高さ − 肉球半径 = 接地」になるよう調整済み
            Mesh frontLeg = BuildLegMesh("Cat_LegFront", 0.190f, 0.034f);
            Mesh backLeg = BuildLegMesh("Cat_LegBack", 0.195f, 0.036f);
            AttachLeg(root, "LegFL", new Vector3(0.075f, -0.045f, 0.115f), frontLeg, white);
            AttachLeg(root, "LegFR", new Vector3(-0.075f, -0.045f, 0.115f), frontLeg, white);
            AttachLeg(root, "LegBL", new Vector3(0.082f, -0.040f, -0.135f), backLeg, white);
            AttachLeg(root, "LegBR", new Vector3(-0.082f, -0.040f, -0.135f), backLeg, white);

            // ---- 尻尾(3節チェーン・上向きのS字はメッシュに焼き込み) ----
            GameObject tail1 = CatAssetLibrary.Node(root, "Tail1", new Vector3(0f, 0.06f, -0.185f));
            CatMeshBuilder t1 = new CatMeshBuilder();
            t1.AddSphere(Vector3.zero, new Vector3(0.027f, 0.027f, 0.027f), 8, 6);
            t1.AddTube(Vector3.zero, new Vector3(0f, 0.075f, -0.055f), 0.026f, 0.023f, 8);
            CatAssetLibrary.Attach(tail1, CatAssetLibrary.SaveMesh(t1.Build("Cat_Tail1"), "Cat_Tail1"), white);

            GameObject tail2 = CatAssetLibrary.Node(tail1, "Tail2", new Vector3(0f, 0.075f, -0.055f));
            CatMeshBuilder t2 = new CatMeshBuilder();
            t2.AddSphere(Vector3.zero, new Vector3(0.023f, 0.023f, 0.023f), 8, 6);
            t2.AddTube(Vector3.zero, new Vector3(0f, 0.082f, -0.024f), 0.023f, 0.019f, 8);
            CatAssetLibrary.Attach(tail2, CatAssetLibrary.SaveMesh(t2.Build("Cat_Tail2"), "Cat_Tail2"), white);

            GameObject tail3 = CatAssetLibrary.Node(tail2, "Tail3", new Vector3(0f, 0.082f, -0.024f));
            CatMeshBuilder t3 = new CatMeshBuilder();
            t3.AddSphere(Vector3.zero, new Vector3(0.019f, 0.019f, 0.019f), 8, 6);
            t3.AddTube(Vector3.zero, new Vector3(0f, 0.070f, 0.004f), 0.019f, 0.012f, 8);
            t3.AddSphere(new Vector3(0f, 0.070f, 0.004f), new Vector3(0.016f, 0.016f, 0.016f), 8, 6);
            CatAssetLibrary.Attach(tail3, CatAssetLibrary.SaveMesh(t3.Build("Cat_Tail3"), "Cat_Tail3"), white);

            return CatAssetLibrary.SavePrefab(model, "CatModel");
        }

        /// <summary>耳を作る。tiltDir 方向へ伸びる薄い円錐+内耳。</summary>
        private static void BuildEar(GameObject head, string name, Vector3 pivot, Vector3 tiltDir,
            Material white, Material pink)
        {
            CatMeshBuilder b = new CatMeshBuilder();
            Vector3 dir = tiltDir.normalized;
            b.AddCone(Vector3.zero, dir, 0.080f, 0.036f, 6, 0.55f, 0);                          // 外耳(白)
            b.AddCone(new Vector3(0f, 0.004f, 0.009f), dir, 0.058f, 0.023f, 6, 0.45f, 1);       // 内耳(ピンク・少し前)
            GameObject ear = CatAssetLibrary.Node(head, name, pivot);
            CatAssetLibrary.Attach(ear, CatAssetLibrary.SaveMesh(b.Build("Cat_" + name), "Cat_" + name), white, pink);
        }

        /// <summary>脚メッシュ: 肩の丸み + 円筒 + 肉球先端。ピボットは付け根(上端)。</summary>
        private static Mesh BuildLegMesh(string name, float length, float radius)
        {
            CatMeshBuilder b = new CatMeshBuilder();
            b.AddSphere(Vector3.zero, new Vector3(radius * 1.25f, radius * 1.35f, radius * 1.25f), 8, 6); // 付け根
            b.AddTube(Vector3.zero, new Vector3(0f, -length, 0f), radius, radius * 0.88f, 8);
            b.AddSphere(new Vector3(0f, -length + 0.006f, 0.007f), new Vector3(radius * 1.1f, radius * 0.9f, radius * 1.25f), 8, 6); // 足先
            return CatAssetLibrary.SaveMesh(b.Build(name), name);
        }

        private static void AttachLeg(GameObject root, string name, Vector3 pivot, Mesh mesh, Material mat)
        {
            GameObject leg = CatAssetLibrary.Node(root, name, pivot);
            CatAssetLibrary.Attach(leg, mesh, mat);
        }
    }
}
