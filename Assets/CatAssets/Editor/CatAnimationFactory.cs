using System.Collections.Generic;
using UnityEditor;
using UnityEngine;

namespace CatAssets.EditorTools
{
    /// <summary>
    /// 猫の14種アニメーションクリップ生成。
    ///
    /// 【つくりの方針】
    /// ・全クリップが「共通ニュートラル姿勢」(Root y=0.26 / 回転すべて0)を基準にした
    ///   差分で作られており、どの状態間でも 0.2〜0.35 秒のクロスフェードで自然につながる。
    /// ・主要チャンネル(Root/Head/脚/尻尾/耳)はクリップ側で必ずキーを持つよう
    ///   自動フィルする(ブレンド中に姿勢が跳ねないようにするため)。
    /// ・回転は localEulerAnglesRaw(度)。符号の目安:
    ///     X+ = 前(下)に倒れる / Y+ = 右を向く / Z+ = 左に傾ぐ(横揺れ)
    /// ・数値はデフォルメ猫として手付けした初期値。Animation ウィンドウを開かなくても
    ///   このファイルの数値を変えて再生成すれば調整できる。
    /// </summary>
    public static class CatAnimationFactory
    {
        public const float RootY = CatModelFactory.RootHeight;

        // 階層パス(CatModelFactory の階層と一致させること)
        private const string ROOT = "Root";
        private const string HEAD = "Root/Head";
        private const string EARL = "Root/Head/EarL";
        private const string EARR = "Root/Head/EarR";
        private const string EYEL = "Root/Head/EyeL";
        private const string EYER = "Root/Head/EyeR";
        private const string LFL = "Root/LegFL";
        private const string LFR = "Root/LegFR";
        private const string LBL = "Root/LegBL";
        private const string LBR = "Root/LegBR";
        private const string TAIL1 = "Root/Tail1";
        private const string TAIL2 = "Root/Tail1/Tail2";
        private const string TAIL3 = "Root/Tail1/Tail2/Tail3";

        public static Dictionary<string, AnimationClip> BuildAll()
        {
            Dictionary<string, AnimationClip> clips = new Dictionary<string, AnimationClip>();
            clips["Idle"] = Idle();
            clips["Walk"] = Walk();
            clips["Run"] = Run();
            clips["Sit"] = Sit();
            clips["Sleep"] = Sleep();
            clips["Eat"] = Eat();
            clips["Drink"] = Drink();
            clips["Scratch"] = Scratch();
            clips["Groom"] = Groom();
            clips["Stretch"] = Stretch();
            clips["Play"] = Play();
            clips["LookAround"] = LookAround();
            clips["Happy"] = Happy();
            clips["Alert"] = Alert();
            return clips;
        }

        // ================= 各クリップ =================

        /// <summary>立ち待機: 呼吸 + 尻尾のゆらぎ + 耳ピク + まばたき。</summary>
        private static AnimationClip Idle()
        {
            Clip c = new Clip("Cat_Idle", 4.0f, true);
            c.Pos(ROOT, 'y', Sine(4f, 3f, 0.004f, RootY));                  // 呼吸
            c.Rot(TAIL1, 'z', Sine(4f, 2f, 9f));
            c.Rot(TAIL2, 'z', Sine(4f, 2f, 13f, 0f, 70f));
            c.Rot(TAIL3, 'z', Sine(4f, 2f, 17f, 0f, 140f));
            c.Rot(HEAD, 'y', K(0, 0, 1.6f, 0, 1.95f, 8f, 2.7f, 8f, 3.05f, 0, 4f, 0)); // ちら見
            c.Rot(HEAD, 'x', Sine(4f, 1f, 1.5f));
            c.Rot(EARL, 'z', K(0, 0, 2.1f, 0, 2.22f, -16f, 2.38f, 0, 4f, 0));          // 耳ピク
            c.Rot(EARR, 'z', K(0, 0, 3.1f, 0, 3.22f, 16f, 3.38f, 0, 4f, 0));
            Blink(c, 1.45f);
            return c.Save();
        }

        /// <summary>歩き: 対角の脚ペア(FL+BR / FR+BL)・0.9秒サイクル。</summary>
        private static AnimationClip Walk()
        {
            Clip c = new Clip("Cat_Walk", 0.9f, true);
            c.Rot(LFL, 'x', Sine(0.9f, 1f, 30f));
            c.Rot(LBR, 'x', Sine(0.9f, 1f, 30f));
            c.Rot(LFR, 'x', Sine(0.9f, 1f, 30f, 0f, 180f));
            c.Rot(LBL, 'x', Sine(0.9f, 1f, 30f, 0f, 180f));
            c.Pos(ROOT, 'y', Sine(0.9f, 2f, 0.007f, RootY, 90f));
            c.Rot(ROOT, 'z', Sine(0.9f, 1f, 1.5f));
            c.Rot(HEAD, 'x', Sine(0.9f, 2f, 2f, 1f));
            c.Rot(TAIL1, 'z', Sine(0.9f, 1f, 8f));
            c.Rot(TAIL2, 'z', Sine(0.9f, 1f, 12f, 0f, 90f));
            c.Rot(TAIL1, 'x', Const(0.9f, -10f)); // 尻尾を少し立てて上機嫌に
            return c.Save();
        }

        /// <summary>走り: 前脚ペア/後脚ペアのバウンド・0.5秒サイクル。</summary>
        private static AnimationClip Run()
        {
            Clip c = new Clip("Cat_Run", 0.5f, true);
            c.Rot(LFL, 'x', Sine(0.5f, 1f, 48f));
            c.Rot(LFR, 'x', Sine(0.5f, 1f, 48f, 0f, 28f));
            c.Rot(LBL, 'x', Sine(0.5f, 1f, 48f, 0f, 180f));
            c.Rot(LBR, 'x', Sine(0.5f, 1f, 48f, 0f, 208f));
            c.Pos(ROOT, 'y', Sine(0.5f, 1f, 0.020f, RootY + 0.01f, 90f));
            c.Rot(ROOT, 'x', Sine(0.5f, 1f, 5f));
            c.Rot(HEAD, 'x', Sine(0.5f, 1f, 3f, -2f, 180f));
            c.Rot(EARL, 'x', Const(0.5f, -18f)); // 耳を後ろへ
            c.Rot(EARR, 'x', Const(0.5f, -18f));
            c.Rot(TAIL1, 'x', Sine(0.5f, 1f, 6f, -18f)); // 尻尾は流す
            c.Rot(TAIL2, 'x', Sine(0.5f, 1f, 8f, -6f, 90f));
            return c.Save();
        }

        /// <summary>おすわり: 腰を落として前脚は立てる。尻尾は前に巻いて先だけ揺れる。</summary>
        private static AnimationClip Sit()
        {
            Clip c = new Clip("Cat_Sit", 3.0f, true);
            c.Pos(ROOT, 'y', Sine(3f, 2f, 0.003f, 0.215f));  // 低い姿勢で呼吸
            c.Rot(ROOT, 'x', Const(3f, -22f));               // 鼻先を上げ、おしりを下げる
            c.Rot(LBL, 'x', Const(3f, 55f));                 // 後脚を畳む
            c.Rot(LBR, 'x', Const(3f, 55f));
            c.Rot(LFL, 'x', Const(3f, 22f));                 // 前脚は接地を保つ
            c.Rot(LFR, 'x', Const(3f, 22f));
            c.Rot(HEAD, 'x', Const(3f, 8f));                 // 目線は水平に戻す
            c.Rot(TAIL1, 'z', Const(3f, 48f));               // 尻尾を体に巻く
            c.Rot(TAIL2, 'z', Const(3f, 30f));
            c.Rot(TAIL3, 'z', Sine(3f, 1f, 14f, 18f));     // 先端だけゆらゆら
            Blink(c, 1.6f);
            return c.Save();
        }

        /// <summary>眠り: 丸くなって伏せ、ゆっくり呼吸。目は閉じる。</summary>
        private static AnimationClip Sleep()
        {
            Clip c = new Clip("Cat_Sleep", 5.0f, true);
            c.Pos(ROOT, 'y', Sine(5f, 2f, 0.004f, 0.145f));  // 深い呼吸
            c.Rot(ROOT, 'x', Const(5f, -5f));
            c.Rot(ROOT, 'z', Const(5f, 12f));                // 少し横倒し
            c.Rot(HEAD, 'x', Const(5f, 30f));                // 頭を沈める
            c.Rot(HEAD, 'y', Const(5f, 16f));
            c.Rot(LFL, 'x', Const(5f, 68f));                 // 脚は全部畳む
            c.Rot(LFR, 'x', Const(5f, 68f));
            c.Rot(LBL, 'x', Const(5f, 62f));
            c.Rot(LBR, 'x', Const(5f, 62f));
            c.Rot(TAIL1, 'z', Const(5f, 70f));               // 尻尾で体を包む
            c.Rot(TAIL2, 'z', Const(5f, 42f));
            c.Rot(TAIL3, 'z', Const(5f, 28f));
            c.Scale(EYEL, 'y', Const(5f, 0.08f));            // 目を閉じる
            c.Scale(EYER, 'y', Const(5f, 0.08f));
            c.Rot(EARL, 'z', K(0, 0, 3.3f, 0, 3.42f, -12f, 3.58f, 0, 5f, 0)); // 寝耳ピク
            return c.Save();
        }

        /// <summary>食事: 頭を下げてもぐもぐ。</summary>
        private static AnimationClip Eat()
        {
            Clip c = new Clip("Cat_Eat", 1.4f, true);
            c.Rot(ROOT, 'x', Const(1.4f, 6f));               // 前傾
            c.Pos(ROOT, 'y', Const(1.4f, RootY - 0.015f));
            c.Rot(HEAD, 'x', K(0, 42f, 0.35f, 52f, 0.7f, 42f, 1.05f, 52f, 1.4f, 42f)); // もぐもぐ
            c.Rot(EARL, 'x', Const(1.4f, 8f));               // 耳は前向き(集中)
            c.Rot(EARR, 'x', Const(1.4f, 8f));
            c.Rot(TAIL1, 'z', Sine(1.4f, 1f, 6f));
            c.Rot(TAIL3, 'z', Sine(1.4f, 1f, 10f, 0f, 90f));
            return c.Save();
        }

        /// <summary>飲水: 頭を下げて小刻みにぺろぺろ。</summary>
        private static AnimationClip Drink()
        {
            Clip c = new Clip("Cat_Drink", 1.2f, true);
            c.Rot(ROOT, 'x', Const(1.2f, 5f));
            c.Pos(ROOT, 'y', Const(1.2f, RootY - 0.012f));
            c.Rot(HEAD, 'x', Sine(1.2f, 3f, 3.5f, 47f));     // 速く小さい上下=ラッピング
            c.Rot(EARL, 'x', Const(1.2f, 6f));
            c.Rot(EARR, 'x', Const(1.2f, 6f));
            c.Rot(TAIL1, 'z', Sine(1.2f, 1f, 5f));
            c.Rot(TAIL3, 'z', Sine(1.2f, 1f, 8f, 0f, 90f));
            return c.Save();
        }

        /// <summary>爪とぎ: 立ち上がって前脚を交互にシャカシャカ。</summary>
        private static AnimationClip Scratch()
        {
            Clip c = new Clip("Cat_Scratch", 1.2f, true);
            c.Rot(ROOT, 'x', Const(1.2f, -34f));             // 上体を起こす
            c.Pos(ROOT, 'y', Const(1.2f, RootY + 0.012f));
            c.Rot(LBL, 'x', Const(1.2f, 34f));               // 後脚で支える
            c.Rot(LBR, 'x', Const(1.2f, 34f));
            c.Rot(LFL, 'x', Sine(1.2f, 2f, 16f, -52f));      // 交互ストローク
            c.Rot(LFR, 'x', Sine(1.2f, 2f, 16f, -52f, 180f));
            c.Rot(HEAD, 'x', Const(1.2f, 2f));               // 爪とぎ先を見上げる
            c.Rot(TAIL1, 'z', Sine(1.2f, 1f, 10f));
            c.Rot(TAIL2, 'z', Sine(1.2f, 1f, 12f, 0f, 90f));
            return c.Save();
        }

        /// <summary>毛づくろい: 座って前脚を上げ、顔を寄せてぺろぺろ。</summary>
        private static AnimationClip Groom()
        {
            Clip c = new Clip("Cat_Groom", 2.6f, true);
            c.Pos(ROOT, 'y', Const(2.6f, 0.22f));
            c.Rot(ROOT, 'x', Const(2.6f, -18f));
            c.Rot(LBL, 'x', Const(2.6f, 50f));
            c.Rot(LBR, 'x', Const(2.6f, 50f));
            c.Rot(LFR, 'x', Const(2.6f, 18f));                                 // 右前脚で支える
            c.Rot(LFL, 'x', K(0, -70f, 0.65f, -95f, 1.3f, -70f, 1.95f, -95f, 2.6f, -70f)); // 左前脚を顔へ
            c.Rot(HEAD, 'x', Sine(2.6f, 2f, 5f, 26f));                          // 舐める動き
            c.Rot(HEAD, 'y', Const(2.6f, 22f));                                 // 上げた脚の方を向く
            c.Rot(TAIL1, 'z', Const(2.6f, 35f));
            c.Rot(TAIL3, 'z', Sine(2.6f, 1f, 12f, 15f));
            return c.Save();
        }

        /// <summary>伸び: 前脚を伸ばしおしりを上げる、猫の代表ポーズ。ループしない。</summary>
        private static AnimationClip Stretch()
        {
            Clip c = new Clip("Cat_Stretch", 2.6f, false);
            c.Pos(ROOT, 'y', K(0, RootY, 0.55f, 0.205f, 1.9f, 0.205f, 2.6f, RootY));
            c.Rot(ROOT, 'x', K(0, 0, 0.55f, 15f, 1.4f, 18f, 1.9f, 15f, 2.6f, 0)); // 胸を沈めおしりを上げる
            c.Rot(LFL, 'x', K(0, 0, 0.55f, -68f, 1.9f, -68f, 2.6f, 0));            // 前脚を前へ伸ばす
            c.Rot(LFR, 'x', K(0, 0, 0.55f, -68f, 1.9f, -68f, 2.6f, 0));
            c.Rot(LBL, 'x', K(0, 0, 0.55f, -16f, 1.9f, -16f, 2.6f, 0));
            c.Rot(LBR, 'x', K(0, 0, 0.55f, -16f, 1.9f, -16f, 2.6f, 0));
            c.Rot(HEAD, 'x', K(0, 0, 0.55f, -22f, 1.9f, -22f, 2.6f, 0));           // あごを上げる
            c.Rot(TAIL1, 'x', K(0, 0, 0.55f, -32f, 1.9f, -32f, 2.6f, 0));          // 尻尾ぴん
            c.Rot(TAIL2, 'x', K(0, 0, 0.55f, -14f, 1.9f, -14f, 2.6f, 0));
            return c.Save();
        }

        /// <summary>遊び: しゃがみ→ぴょん→着地→猫パンチ。</summary>
        private static AnimationClip Play()
        {
            Clip c = new Clip("Cat_Play", 1.6f, true);
            c.Pos(ROOT, 'y', K(0, RootY, 0.25f, 0.212f, 0.45f, 0.325f, 0.62f, 0.238f, 0.85f, RootY, 1.6f, RootY));
            c.Rot(ROOT, 'x', K(0, 0, 0.25f, 8f, 0.45f, -12f, 0.62f, 4f, 0.85f, 0, 1.6f, 0));
            c.Rot(LFL, 'x', K(0, 0, 0.35f, -30f, 0.55f, -38f, 0.8f, 0, 1.0f, -72f, 1.18f, -30f, 1.35f, 0, 1.6f, 0)); // 跳び+パンチ
            c.Rot(LFR, 'x', K(0, 0, 0.35f, -30f, 0.55f, -38f, 0.8f, 0, 1.6f, 0));
            c.Rot(LBL, 'x', K(0, 0, 0.25f, 25f, 0.45f, -20f, 0.62f, 10f, 0.85f, 0, 1.6f, 0));
            c.Rot(LBR, 'x', K(0, 0, 0.25f, 25f, 0.45f, -20f, 0.62f, 10f, 0.85f, 0, 1.6f, 0));
            c.Rot(HEAD, 'x', K(0, 2f, 0.25f, 10f, 0.45f, -8f, 0.85f, 4f, 1.1f, 12f, 1.6f, 2f)); // 獲物を注視
            c.Rot(TAIL1, 'z', Sine(1.6f, 2f, 22f));
            c.Rot(TAIL2, 'z', Sine(1.6f, 2f, 26f, 0f, 90f));
            c.Rot(EARL, 'x', Const(1.6f, 6f));
            c.Rot(EARR, 'x', Const(1.6f, 6f));
            return c.Save();
        }

        /// <summary>周囲を見る: 左右をゆっくり見回す。耳も連動。</summary>
        private static AnimationClip LookAround()
        {
            Clip c = new Clip("Cat_LookAround", 5.0f, true);
            c.Rot(HEAD, 'y', K(0, 0, 0.5f, 0, 1.05f, -42f, 2.0f, -42f, 2.6f, 8f, 3.05f, 38f, 4.1f, 38f, 4.7f, 0, 5f, 0));
            c.Rot(HEAD, 'x', K(0, 0, 1.05f, -4f, 2.0f, -4f, 3.05f, 2f, 4.1f, 2f, 5f, 0));
            c.Rot(EARL, 'z', K(0, 0, 1.05f, -8f, 2.0f, -8f, 3.05f, 6f, 4.1f, 6f, 5f, 0));
            c.Rot(EARR, 'z', K(0, 0, 1.05f, -6f, 2.0f, -6f, 3.05f, 8f, 4.1f, 8f, 5f, 0));
            c.Pos(ROOT, 'y', Sine(5f, 4f, 0.003f, RootY));
            c.Rot(TAIL1, 'z', Sine(5f, 2f, 8f));
            c.Rot(TAIL3, 'z', Sine(5f, 2f, 14f, 0f, 120f));
            Blink(c, 2.25f);
            return c.Save();
        }

        /// <summary>うれしい: 尻尾ぴん立て+ふりふり、小さくはずむ。</summary>
        private static AnimationClip Happy()
        {
            Clip c = new Clip("Cat_Happy", 1.4f, true);
            c.Rot(TAIL1, 'x', Const(1.4f, -55f));            // 尻尾を立てる
            c.Rot(TAIL1, 'z', Sine(1.4f, 3f, 16f));        // ふりふり
            c.Rot(TAIL2, 'z', Sine(1.4f, 3f, 20f, 0f, 90f));
            c.Rot(TAIL3, 'z', Sine(1.4f, 3f, 24f, 0f, 180f));
            c.Pos(ROOT, 'y', Sine(1.4f, 2f, 0.012f, RootY + 0.006f, 90f)); // はずむ
            c.Rot(HEAD, 'z', Sine(1.4f, 1f, 8f));            // 首かしげ
            c.Rot(EARL, 'z', Sine(1.4f, 2f, 8f, -6f));
            c.Rot(EARR, 'z', Sine(1.4f, 2f, 8f, 6f, 180f));
            c.Rot(LFL, 'x', Sine(1.4f, 2f, 8f));             // 足踏み
            c.Rot(LFR, 'x', Sine(1.4f, 2f, 8f, 0f, 180f));
            Blink(c, 0.7f);
            return c.Save();
        }

        /// <summary>警戒: 低い姿勢で固まり、耳を前に立てて周囲を素早く確認。尻尾の先が神経質に動く。</summary>
        private static AnimationClip Alert()
        {
            Clip c = new Clip("Cat_Alert", 2.4f, true);
            c.Pos(ROOT, 'y', Const(2.4f, 0.225f));           // 身を低く
            c.Rot(ROOT, 'x', Const(2.4f, 4f));
            c.Rot(HEAD, 'x', Const(2.4f, -8f));              // 頭を上げて注視
            c.Rot(HEAD, 'y', K(0, 0, 0.3f, 0, 0.45f, 18f, 1.0f, 18f, 1.15f, -14f, 1.9f, -14f, 2.1f, 0, 2.4f, 0));
            c.Rot(EARL, 'x', Const(2.4f, 14f));              // 耳を前へ
            c.Rot(EARR, 'x', Const(2.4f, 14f));
            c.Rot(LFL, 'x', Const(2.4f, 8f));                // 脚は溜め
            c.Rot(LFR, 'x', Const(2.4f, 8f));
            c.Rot(LBL, 'x', Const(2.4f, 12f));
            c.Rot(LBR, 'x', Const(2.4f, 12f));
            c.Rot(TAIL1, 'x', Const(2.4f, -30f));
            c.Rot(TAIL3, 'z', K(0, 0, 0.5f, 0, 0.6f, 22f, 0.72f, -18f, 0.85f, 0, 1.5f, 0, 1.6f, 20f, 1.75f, 0, 2.4f, 0)); // 先端ピクピク
            return c.Save();
        }

        // ================= ヘルパー =================

        /// <summary>まばたき(両目 scale.y を一瞬つぶす)をクリップに追加。</summary>
        private static void Blink(Clip c, float at)
        {
            float d = c.Duration;
            AnimationCurve blink = K(0, 1f, at, 1f, at + 0.07f, 0.08f, at + 0.18f, 1f, d, 1f);
            c.Scale(EYEL, 'y', blink);
            c.Scale(EYER, 'y', blink);
        }

        /// <summary>時刻,値 の組からスムーズ接線のカーブを作る。</summary>
        private static AnimationCurve K(params float[] timeValuePairs)
        {
            Keyframe[] keys = new Keyframe[timeValuePairs.Length / 2];
            for (int i = 0; i < keys.Length; i++)
                keys[i] = new Keyframe(timeValuePairs[i * 2], timeValuePairs[i * 2 + 1]);
            AnimationCurve curve = new AnimationCurve(keys);
            for (int i = 0; i < keys.Length; i++)
                curve.SmoothTangents(i, 0f);
            return curve;
        }

        /// <summary>サイン波カーブ(ループ用: 始点と終点の値・傾きが一致する)。</summary>
        private static AnimationCurve Sine(float duration, float cycles, float amp,
            float center = 0f, float phaseDeg = 0f)
        {
            int samples = Mathf.Max(8, Mathf.RoundToInt(cycles * 8f));
            Keyframe[] keys = new Keyframe[samples + 1];
            for (int i = 0; i <= samples; i++)
            {
                float t = duration * i / samples;
                float a = 2f * Mathf.PI * cycles * i / samples + phaseDeg * Mathf.Deg2Rad;
                keys[i] = new Keyframe(t, center + amp * Mathf.Sin(a));
            }
            AnimationCurve curve = new AnimationCurve(keys);
            for (int i = 0; i <= samples; i++)
                curve.SmoothTangents(i, 0f);
            return curve;
        }

        private static AnimationCurve Const(float duration, float value)
        {
            return K(0f, value, duration, value);
        }

        /// <summary>クリップ組み立て用の小さなラッパー。主要チャンネルの自動フィルを持つ。</summary>
        private class Clip
        {
            public readonly float Duration;
            private readonly AnimationClip clip;
            private readonly HashSet<string> written = new HashSet<string>();

            public Clip(string name, float duration, bool loop)
            {
                Duration = duration;
                clip = new AnimationClip();
                clip.name = name;
                clip.frameRate = 60f;
                AnimationClipSettings settings = AnimationUtility.GetAnimationClipSettings(clip);
                settings.loopTime = loop;
                AnimationUtility.SetAnimationClipSettings(clip, settings);
            }

            public void Rot(string path, char axis, AnimationCurve curve)
            {
                Set(path, "localEulerAnglesRaw." + axis, curve);
            }

            public void Pos(string path, char axis, AnimationCurve curve)
            {
                Set(path, "m_LocalPosition." + axis, curve);
            }

            public void Scale(string path, char axis, AnimationCurve curve)
            {
                Set(path, "m_LocalScale." + axis, curve);
            }

            private void Set(string path, string property, AnimationCurve curve)
            {
                written.Add(path + "|" + property);
                AnimationUtility.SetEditorCurve(clip,
                    EditorCurveBinding.FloatCurve(path, typeof(Transform), property), curve);
            }

            /// <summary>未指定の主要チャンネルにニュートラル値の定数カーブを敷き、ブレンドを安定させる。</summary>
            private void FillNeutral()
            {
                FillPos(ROOT, 'y', RootY);
                string[] rotPaths = { ROOT, HEAD, LFL, LFR, LBL, LBR, TAIL1, TAIL2, TAIL3, EARL, EARR };
                foreach (string p in rotPaths)
                {
                    FillRot(p, 'x');
                    FillRot(p, 'y');
                    FillRot(p, 'z');
                }
            }

            private void FillRot(string path, char axis)
            {
                if (!written.Contains(path + "|localEulerAnglesRaw." + axis))
                    Rot(path, axis, Const(Duration, 0f));
            }

            private void FillPos(string path, char axis, float value)
            {
                if (!written.Contains(path + "|m_LocalPosition." + axis))
                    Pos(path, axis, Const(Duration, value));
            }

            public AnimationClip Save()
            {
                FillNeutral();
                string path = CatAssetLibrary.AnimationFolder + "/" + clip.name + ".anim";
                AnimationClip existing = AssetDatabase.LoadAssetAtPath<AnimationClip>(path);
                if (existing != null)
                {
                    EditorUtility.CopySerialized(clip, existing);
                    EditorUtility.SetDirty(existing);
                    return existing;
                }
                AssetDatabase.CreateAsset(clip, path);
                return clip;
            }
        }
    }
}
