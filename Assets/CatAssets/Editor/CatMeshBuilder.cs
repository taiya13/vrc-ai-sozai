using System.Collections.Generic;
using UnityEngine;

namespace CatAssets.EditorTools
{
    /// <summary>
    /// ローポリメッシュを組み立てる小さなビルダー。
    ///
    /// 面の向き(ワインディング)は「外向きヒント」との内積で自動補正するため、
    /// 呼び出し側は頂点の並び順を気にしなくてよい。
    /// Unity の規約: 三角形 (v0,v1,v2) の表向き法線 = Cross(v1-v0, v2-v0)。
    /// </summary>
    public class CatMeshBuilder
    {
        private readonly List<Vector3> verts = new List<Vector3>();
        private readonly List<List<int>> subTris = new List<List<int>>();

        private List<int> Tris(int submesh)
        {
            while (subTris.Count <= submesh) subTris.Add(new List<int>());
            return subTris[submesh];
        }

        /// <summary>三角形を追加。outward(外向き方向のヒント)に合わせて表裏を自動補正する。</summary>
        private void AddTri(int i0, int i1, int i2, Vector3 outward, int submesh)
        {
            Vector3 n = Vector3.Cross(verts[i1] - verts[i0], verts[i2] - verts[i0]);
            List<int> t = Tris(submesh);
            if (Vector3.Dot(n, outward) >= 0f) { t.Add(i0); t.Add(i1); t.Add(i2); }
            else { t.Add(i0); t.Add(i2); t.Add(i1); }
        }

        /// <summary>楕円球。radii で3軸別の半径を指定できる。</summary>
        public void AddSphere(Vector3 center, Vector3 radii, int lonSegs, int latSegs, int submesh = 0)
        {
            int baseIndex = verts.Count;
            for (int lat = 0; lat <= latSegs; lat++)
            {
                float theta = (float)lat / latSegs * Mathf.PI;
                float y = Mathf.Cos(theta);
                float r = Mathf.Sin(theta);
                for (int lon = 0; lon <= lonSegs; lon++)
                {
                    float phi = (float)lon / lonSegs * Mathf.PI * 2f;
                    Vector3 p = new Vector3(Mathf.Cos(phi) * r, y, Mathf.Sin(phi) * r);
                    verts.Add(center + Vector3.Scale(p, radii));
                }
            }
            int stride = lonSegs + 1;
            for (int lat = 0; lat < latSegs; lat++)
            {
                for (int lon = 0; lon < lonSegs; lon++)
                {
                    int a = baseIndex + lat * stride + lon;
                    int b = a + stride;
                    Vector3 quadCenter = (verts[a] + verts[a + 1] + verts[b] + verts[b + 1]) * 0.25f;
                    Vector3 outward = quadCenter - center;
                    AddTri(a, a + 1, b, outward, submesh);
                    AddTri(a + 1, b + 1, b, outward, submesh);
                }
            }
        }

        /// <summary>2点間をつなぐ開いた円筒(脚・尻尾用)。端は AddSphere を重ねて丸める。</summary>
        public void AddTube(Vector3 from, Vector3 to, float radiusFrom, float radiusTo, int sides, int submesh = 0)
        {
            Vector3 axis = (to - from).normalized;
            Quaternion q = Quaternion.FromToRotation(Vector3.up, axis);
            int baseIndex = verts.Count;
            for (int ring = 0; ring <= 1; ring++)
            {
                Vector3 c = ring == 0 ? from : to;
                float r = ring == 0 ? radiusFrom : radiusTo;
                for (int s = 0; s <= sides; s++)
                {
                    float phi = (float)s / sides * Mathf.PI * 2f;
                    Vector3 p = new Vector3(Mathf.Cos(phi) * r, 0f, Mathf.Sin(phi) * r);
                    verts.Add(c + q * p);
                }
            }
            int stride = sides + 1;
            for (int s = 0; s < sides; s++)
            {
                int a = baseIndex + s;
                int b = a + stride;
                Vector3 quadCenter = (verts[a] + verts[a + 1] + verts[b] + verts[b + 1]) * 0.25f;
                // 外向き = 軸からの放射方向
                Vector3 onAxis = from + axis * Vector3.Dot(quadCenter - from, axis);
                Vector3 outward = quadCenter - onAxis;
                AddTri(a, a + 1, b, outward, submesh);
                AddTri(a + 1, b + 1, b, outward, submesh);
            }
        }

        /// <summary>円錐(耳用)。dir 方向へ height 伸びる。depthScale で前後方向に潰して薄い耳にできる。</summary>
        public void AddCone(Vector3 baseCenter, Vector3 dir, float height, float baseRadius,
            int sides, float depthScale, int submesh = 0)
        {
            Vector3 axis = dir.normalized;
            Quaternion q = Quaternion.FromToRotation(Vector3.up, axis);
            int baseIndex = verts.Count;
            for (int s = 0; s <= sides; s++)
            {
                float phi = (float)s / sides * Mathf.PI * 2f;
                // ローカル z を depthScale で潰す(耳を薄くする)
                Vector3 p = new Vector3(Mathf.Cos(phi) * baseRadius, 0f, Mathf.Sin(phi) * baseRadius * depthScale);
                verts.Add(baseCenter + q * p);
            }
            int apex = verts.Count;
            verts.Add(baseCenter + axis * height);
            int baseCap = verts.Count;
            verts.Add(baseCenter);

            for (int s = 0; s < sides; s++)
            {
                int a = baseIndex + s;
                Vector3 mid = (verts[a] + verts[a + 1]) * 0.5f;
                Vector3 onAxis = baseCenter + axis * Vector3.Dot(mid - baseCenter, axis);
                AddTri(a, a + 1, apex, mid - onAxis, submesh);      // 側面: 放射方向が外
                AddTri(a, a + 1, baseCap, -axis, submesh);          // 底面: 軸の逆向きが外
            }
        }

        /// <summary>
        /// 回転体(器用)。profile は (半径, 高さ) の列。
        /// 「底の中心 → 外周 → 外壁を上 → 縁 → 内壁を下 → 内底の中心」の順に描くこと。
        /// 外向き = プロファイル進行方向 (dr,dy) に対する法線 (dy,-dr)。
        /// </summary>
        public void AddLathe(Vector2[] profile, int segments, int submesh = 0)
        {
            int baseIndex = verts.Count;
            for (int i = 0; i < profile.Length; i++)
            {
                for (int s = 0; s <= segments; s++)
                {
                    float phi = (float)s / segments * Mathf.PI * 2f;
                    verts.Add(new Vector3(Mathf.Cos(phi) * profile[i].x, profile[i].y, Mathf.Sin(phi) * profile[i].x));
                }
            }
            int stride = segments + 1;
            for (int i = 0; i < profile.Length - 1; i++)
            {
                Vector2 d = profile[i + 1] - profile[i];
                Vector2 n2 = new Vector2(d.y, -d.x); // プロファイル法線(外向き)
                for (int s = 0; s < segments; s++)
                {
                    float phiMid = (s + 0.5f) / segments * Mathf.PI * 2f;
                    Vector3 outward = new Vector3(Mathf.Cos(phiMid) * n2.x, n2.y, Mathf.Sin(phiMid) * n2.x);
                    int a = baseIndex + i * stride + s;
                    int b = a + stride;
                    AddTri(a, a + 1, b, outward, submesh);
                    AddTri(a + 1, b + 1, b, outward, submesh);
                }
            }
        }

        /// <summary>ドーナツ(ベッド用)。heightScale で上下に潰せる。</summary>
        public void AddTorus(Vector3 center, float majorRadius, float minorRadius,
            int majorSegs, int minorSegs, float heightScale, int submesh = 0)
        {
            int baseIndex = verts.Count;
            for (int i = 0; i <= majorSegs; i++)
            {
                float a = (float)i / majorSegs * Mathf.PI * 2f;
                Vector3 ringCenter = center + new Vector3(Mathf.Cos(a) * majorRadius, 0f, Mathf.Sin(a) * majorRadius);
                Vector3 radial = new Vector3(Mathf.Cos(a), 0f, Mathf.Sin(a));
                for (int j = 0; j <= minorSegs; j++)
                {
                    float b = (float)j / minorSegs * Mathf.PI * 2f;
                    Vector3 p = ringCenter + radial * (Mathf.Cos(b) * minorRadius)
                        + Vector3.up * (Mathf.Sin(b) * minorRadius * heightScale);
                    verts.Add(p);
                }
            }
            int stride = minorSegs + 1;
            for (int i = 0; i < majorSegs; i++)
            {
                float aMid = (i + 0.5f) / majorSegs * Mathf.PI * 2f;
                Vector3 ringCenter = center + new Vector3(Mathf.Cos(aMid) * majorRadius, 0f, Mathf.Sin(aMid) * majorRadius);
                for (int j = 0; j < minorSegs; j++)
                {
                    int a = baseIndex + i * stride + j;
                    int b = a + stride;
                    Vector3 quadCenter = (verts[a] + verts[a + 1] + verts[b] + verts[b + 1]) * 0.25f;
                    Vector3 outward = quadCenter - ringCenter;
                    AddTri(a, a + 1, b, outward, submesh);
                    AddTri(a + 1, b + 1, b, outward, submesh);
                }
            }
        }

        /// <summary>上向きの円盤(水面用)。</summary>
        public void AddDisc(Vector3 center, float radius, int segments, int submesh = 0)
        {
            int centerIndex = verts.Count;
            verts.Add(center);
            int baseIndex = verts.Count;
            for (int s = 0; s <= segments; s++)
            {
                float phi = (float)s / segments * Mathf.PI * 2f;
                verts.Add(center + new Vector3(Mathf.Cos(phi) * radius, 0f, Mathf.Sin(phi) * radius));
            }
            for (int s = 0; s < segments; s++)
                AddTri(centerIndex, baseIndex + s, baseIndex + s + 1, Vector3.up, submesh);
        }

        public Mesh Build(string name)
        {
            Mesh mesh = new Mesh();
            mesh.name = name;
            mesh.SetVertices(verts);
            mesh.subMeshCount = subTris.Count;
            for (int i = 0; i < subTris.Count; i++)
                mesh.SetTriangles(subTris[i], i);
            mesh.RecalculateNormals();
            mesh.RecalculateBounds();
            return mesh;
        }
    }
}
