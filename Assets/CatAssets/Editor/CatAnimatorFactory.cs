using System.Collections.Generic;
using UnityEditor;
using UnityEditor.Animations;
using UnityEngine;

namespace CatAssets.EditorTools
{
    /// <summary>
    /// 猫用 AnimatorController の生成。
    ///
    /// 【Udon(CreatureAI)から使うパラメータ契約】
    ///   Speed (float) … 現在の移動速度 [m/s]。0=停止, 歩き〜走りを自動で切替
    ///   State (int)   … 行動。0=移動系(Idle/Walk/Run に Speed で自動分岐)
    ///     1=Sit 2=Sleep 3=Eat 4=Drink 5=Scratch 6=Groom 7=Stretch
    ///     8=Play 9=LookAround 10=Happy 11=Alert
    ///
    /// UdonSharp からは:
    ///   animator.SetFloat("Speed", v); animator.SetInteger("State", n);
    ///
    /// 【遷移設計】
    /// ・全アクションは AnyState から State==n で入る(自己遷移なし)
    /// ・State==0 に戻ると Idle(停止時) / Walk(移動時)へ抜ける
    /// ・クロスフェード 0.2〜0.35 秒。全クリップが共通ニュートラル基準なので
    ///   どの組み合わせでも自然につながる
    /// ・Stretch のみ非ループ(終端がニュートラル姿勢で静止)。制御側は
    ///   2.6秒ほど待って State を 0 か次の行動に戻すこと
    /// </summary>
    public static class CatAnimatorFactory
    {
        public const string ControllerPath = CatAssetLibrary.GeneratedFolder + "/CatAnimator.controller";

        // State int の割り当て(CreatureAI 側の実装と README に合わせる)
        private static readonly string[] ActionStates =
        {
            "Sit", "Sleep", "Eat", "Drink", "Scratch", "Groom", "Stretch",
            "Play", "LookAround", "Happy", "Alert",
        }; // index + 1 = State 値

        public static AnimatorController Build(Dictionary<string, AnimationClip> clips)
        {
            // 既存があれば中身だけ作り直す(GUID を保ち、シーン等からの参照を壊さない)
            AnimatorController controller = AssetDatabase.LoadAssetAtPath<AnimatorController>(ControllerPath);
            if (controller == null)
            {
                controller = AnimatorController.CreateAnimatorControllerAtPath(ControllerPath);
            }
            else
            {
                while (controller.layers.Length > 0) controller.RemoveLayer(0);
                controller.parameters = new AnimatorControllerParameter[0];
                controller.AddLayer("Base Layer");
            }
            controller.AddParameter("Speed", AnimatorControllerParameterType.Float);
            controller.AddParameter("State", AnimatorControllerParameterType.Int);

            AnimatorStateMachine sm = controller.layers[0].stateMachine;

            // ---- 移動系 ----
            AnimatorState idle = AddState(sm, clips["Idle"], "Idle", new Vector3(300f, 0f, 0f));
            AnimatorState walk = AddState(sm, clips["Walk"], "Walk", new Vector3(300f, 80f, 0f));
            AnimatorState run = AddState(sm, clips["Run"], "Run", new Vector3(300f, 160f, 0f));
            sm.defaultState = idle;

            Transition(idle, walk, 0.25f).AddCondition(AnimatorConditionMode.Greater, 0.15f, "Speed");
            Transition(walk, idle, 0.25f).AddCondition(AnimatorConditionMode.Less, 0.10f, "Speed");
            Transition(walk, run, 0.20f).AddCondition(AnimatorConditionMode.Greater, 1.10f, "Speed");
            Transition(run, walk, 0.20f).AddCondition(AnimatorConditionMode.Less, 0.90f, "Speed");

            // ---- アクション系(AnyState から State==n で入る) ----
            for (int i = 0; i < ActionStates.Length; i++)
            {
                string name = ActionStates[i];
                int stateValue = i + 1;
                AnimatorState st = AddState(sm, clips[name], name,
                    new Vector3(560f, -160f + 64f * i, 0f));

                AnimatorStateTransition enter = sm.AddAnyStateTransition(st);
                enter.hasExitTime = false;
                enter.hasFixedDuration = true;
                enter.duration = 0.30f;
                enter.canTransitionToSelf = false;
                enter.AddCondition(AnimatorConditionMode.Equals, stateValue, "State");

                // State==0 に戻ったら移動系へ復帰(停止なら Idle、移動中なら Walk)
                AnimatorStateTransition toIdle = Transition(st, idle, 0.35f);
                toIdle.AddCondition(AnimatorConditionMode.Equals, 0, "State");
                toIdle.AddCondition(AnimatorConditionMode.Less, 0.15f, "Speed");

                AnimatorStateTransition toWalk = Transition(st, walk, 0.30f);
                toWalk.AddCondition(AnimatorConditionMode.Equals, 0, "State");
                toWalk.AddCondition(AnimatorConditionMode.Greater, 0.15f, "Speed");
            }

            EditorUtility.SetDirty(controller);
            AssetDatabase.SaveAssets();
            return controller;
        }

        private static AnimatorState AddState(AnimatorStateMachine sm, AnimationClip clip,
            string name, Vector3 position)
        {
            AnimatorState st = sm.AddState(name, position);
            st.motion = clip;
            st.writeDefaultValues = true; // 未アニメのチャンネルはプレハブ初期値へ戻す
            return st;
        }

        private static AnimatorStateTransition Transition(AnimatorState from, AnimatorState to, float duration)
        {
            AnimatorStateTransition t = from.AddTransition(to);
            t.hasExitTime = false;
            t.hasFixedDuration = true;
            t.duration = duration;
            return t;
        }
    }
}
