using System.Collections.Generic;
using UnityEngine;
using C = MeshKit.C;

/// Patinoire de 26 × 60 m : glace, bandes, vitres, cages, gradins. On attaque vers +z.
public static class Rink
{
    public const float HX = 13, HZ = 30, R = 8.5f, GoalZ = 26, PostX = 0.915f, NetH = 1.22f, NetD = 1f;

    static List<Vector3> Outline(float grow, int steps = 10)
    {
        var o = new List<Vector3>();
        float cx = HX - R, cz = HZ - R;
        var c = new[] { new Vector2(cx, cz), new Vector2(cx, -cz), new Vector2(-cx, -cz), new Vector2(-cx, cz) };
        for (int k = 0; k < 4; k++)
        for (int i = 0; i <= steps; i++)
        {
            float a = Mathf.PI * 0.5f - (k + i / (float)steps) * Mathf.PI * 0.5f; // sens des aiguilles d'une montre, vu de dessus
            o.Add(new Vector3(c[k].x + Mathf.Cos(a) * (R + grow), 0, c[k].y + Mathf.Sin(a) * (R + grow)));
        }
        return o;
    }

    static Texture2D IceTexture()
    {
        const int W = 1040, H = 2400;
        const float S = 40; // points par mètre
        var px = new Color32[W * H];
        var rand = new System.Random(4);
        for (int i = 0; i < px.Length; i++)
        {
            byte k = (byte)(236 + rand.Next(6));
            px[i] = new Color32((byte)(k - 6), k, (byte)(k + 8), 255);
        }
        Color32 red = new(206, 34, 44, 255), blue = new(24, 70, 190, 255), crease = new(150, 200, 236, 255);
        void Dot(float x, float z, Color32 c)
        {
            int i = Mathf.RoundToInt((x + HX) * S), j = Mathf.RoundToInt((z + HZ) * S);
            if (i >= 0 && j >= 0 && i < W && j < H) px[j * W + i] = c;
        }
        void Rect(float x0, float x1, float z0, float z1, Color32 c)
        {
            for (float z = z0; z < z1; z += 1 / S) for (float x = x0; x < x1; x += 1 / S) Dot(x, z, c);
        }
        void Ring(float cx, float cz, float r0, float r1, Color32 c, System.Func<float, float, bool> keep = null)
        {
            for (float z = -r1; z <= r1; z += 1 / S)
            for (float x = -r1; x <= r1; x += 1 / S)
            {
                float d = x * x + z * z;
                if (d <= r1 * r1 && d >= r0 * r0 && (keep == null || keep(x, z))) Dot(cx + x, cz + z, c);
            }
        }
        // traces de lames
        for (int k = 0; k < 900; k++)
        {
            float x = (float)rand.NextDouble() * 26 - 13, z = (float)rand.NextDouble() * 60 - 30, a = (float)rand.NextDouble() * 6.28f, turn = ((float)rand.NextDouble() - 0.5f) * 0.05f;
            for (int i = 0; i < 90; i++)
            {
                a += turn;
                x += Mathf.Cos(a) / S;
                z += Mathf.Sin(a) / S;
                Dot(x, z, new Color32(246, 250, 253, 255));
            }
        }
        foreach (int s in new[] { -1, 1 })
        {
            Ring(0, s * GoalZ, 0, 1.8f, crease, (_, z) => z * s < 0);
            Ring(0, s * GoalZ, 1.75f, 1.8f, red, (_, z) => z * s < 0);
            Rect(-11.8f, 11.8f, s * GoalZ - 0.03f, s * GoalZ + 0.03f, red);
            Rect(-13, 13, s * 7.5f - 0.15f, s * 7.5f + 0.15f, blue);
            foreach (int q in new[] { -1, 1 })
            {
                Ring(q * 7, s * 20, 4.45f, 4.5f, red);
                Ring(q * 7, s * 20, 0, 0.3f, red);
                Ring(q * 7, s * 6, 0, 0.3f, red);
            }
        }
        Rect(-13, 13, -0.15f, 0.15f, red);
        Ring(0, 0, 4.45f, 4.5f, blue);
        var t = new Texture2D(W, H, TextureFormat.RGBA32, true) { anisoLevel = 8, wrapMode = TextureWrapMode.Clamp, filterMode = FilterMode.Trilinear };
        t.SetPixels32(px);
        t.Apply(true, true);
        return t;
    }

    static Texture2D NetTexture()
    {
        var t = new Texture2D(32, 32, TextureFormat.RGBA32, true) { wrapMode = TextureWrapMode.Repeat, filterMode = FilterMode.Trilinear, anisoLevel = 4 };
        for (int y = 0; y < 32; y++) for (int x = 0; x < 32; x++) t.SetPixel(x, y, x < 5 || y < 5 ? new Color(0.95f, 0.96f, 0.98f, 1) : new Color(0.95f, 0.96f, 0.98f, 0.04f));
        t.Apply(true, true);
        return t;
    }

    public static GameObject Plane(string name, Transform parent, Material mat, Vector3[] corners, Vector2 tile)
    {
        var m = new Mesh { name = name, vertices = corners, uv = new[] { Vector2.zero, new Vector2(0, tile.y), tile, new Vector2(tile.x, 0) }, triangles = new[] { 0, 1, 2, 0, 2, 3 } };
        m.RecalculateNormals();
        m.RecalculateBounds();
        var go = new GameObject(name);
        go.transform.SetParent(parent, false);
        go.AddComponent<MeshFilter>().sharedMesh = m;
        var r = go.AddComponent<MeshRenderer>();
        r.sharedMaterial = mat;
        r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
        return go;
    }

    public static void Build(Transform root)
    {
        // Glace
        var edge = Outline(0);
        var ice = new Mesh { name = "Glace" };
        var pts = new List<Vector3> { Vector3.zero };
        pts.AddRange(edge);
        var tris = new List<int>();
        for (int i = 0; i < edge.Count; i++) tris.AddRange(new[] { 0, 1 + i, 1 + (i + 1) % edge.Count });
        ice.SetVertices(pts);
        ice.SetUVs(0, pts.ConvertAll(p => new Vector2((p.x + HX) / (2 * HX), (p.z + HZ) / (2 * HZ))));
        ice.SetTriangles(tris, 0);
        ice.RecalculateNormals();
        ice.RecalculateBounds();
        var iceGo = new GameObject("Glace");
        iceGo.transform.SetParent(root, false);
        iceGo.AddComponent<MeshFilter>().sharedMesh = ice;
        iceGo.AddComponent<MeshRenderer>().sharedMaterial = Mats.Ice(IceTexture());

        var logo = Resources.Load<Texture2D>("logo");
        if (logo) Plane("Logo", root, Mats.Decal(logo), new[] { new Vector3(-3.4f, 0.004f, -3.4f), new Vector3(-3.4f, 0.004f, 3.4f), new Vector3(3.4f, 0.004f, 3.4f), new Vector3(3.4f, 0.004f, -3.4f) }, Vector2.one);

        // Bandes : plinthe jaune, panneau blanc, lisse bleue ; puis la vitre
        var kit = new MeshKit();
        var glass = new MeshKit();
        var outer = Outline(0.12f);
        for (int i = 0; i < edge.Count; i++)
        {
            int j = (i + 1) % edge.Count;
            Vector3 a = edge[i], b = edge[j], A = outer[i], B = outer[j];
            if ((b - a).sqrMagnitude < 1e-6f) continue;
            Vector3 Y(Vector3 p, float y) => new(p.x, y, p.z);
            void Wall(float y0, float y1, C c) => kit.Quad(Y(b, y0), Y(b, y1), Y(a, y1), Y(a, y0), c);
            Wall(0, 0.2f, C.Yellow);
            Wall(0.2f, 1.02f, C.White);
            Wall(1.02f, 1.1f, C.Blue);
            kit.Quad(Y(a, 1.1f), Y(b, 1.1f), Y(B, 1.1f), Y(A, 1.1f), C.Blue);
            glass.Quad(Y(b, 1.1f), Y(b, 2.6f), Y(a, 2.6f), Y(a, 1.1f), C.White);
            int posts = Mathf.Max(1, Mathf.RoundToInt((b - a).magnitude / 2.4f));
            for (int k = 0; k < posts; k++)
            {
                var p = Vector3.Lerp(A, B, k / (float)posts);
                kit.Box(new Vector3(p.x, 1.85f, p.z), new Vector3(0.05f, 1.5f, 0.05f), C.Steel);
            }
        }
        // Gradins et public
        var rand = new System.Random(11);
        C[] shirts = { C.Blue, C.Navy, C.Yellow, C.White, C.Blue, C.Grey, C.Red, C.Navy };
        for (int row = 0; row < 12; row++)
        {
            var lo = Outline(2.2f + row * 0.85f);
            var hi = Outline(3.05f + row * 0.85f);
            float y = 0.9f + row * 0.48f;
            for (int i = 0; i < lo.Count; i++)
            {
                int j = (i + 1) % lo.Count;
                Vector3 a = lo[i], b = lo[j], A = hi[i], B = hi[j], u = Vector3.up * y, d = Vector3.up * (y - 0.6f);
                if ((b - a).sqrMagnitude < 1e-6f) continue;
                kit.Quad(b + d, b + u, a + u, a + d, row % 2 == 0 ? C.Concrete : C.Seat);
                kit.Quad(a + u, b + u, B + u, A + u, C.Concrete);
                int seats = Mathf.FloorToInt((b - a).magnitude / 0.62f);
                var face = Quaternion.LookRotation(Vector3.Cross(b - a, Vector3.up));
                for (int k = 0; k < seats; k++)
                {
                    var p = Vector3.Lerp(a, b, (k + 0.5f) / seats) + (A - a) * 0.5f + u;
                    if (rand.NextDouble() < 0.16) continue;
                    float s = 0.9f + (float)rand.NextDouble() * 0.2f;
                    kit.Box(p + Vector3.up * 0.3f * s, new Vector3(0.4f, 0.56f, 0.24f) * s, shirts[rand.Next(shirts.Length)], face);
                    kit.Box(p + Vector3.up * 0.71f * s, new Vector3(0.19f, 0.23f, 0.2f) * s, rand.NextDouble() < 0.3 ? C.Navy : C.Skin, face);
                }
            }
        }
        // Murs, charpente, rampes d'éclairage
        var wall = Outline(13.4f);
        for (int i = 0; i < wall.Count; i++)
        {
            Vector3 a = wall[i], b = wall[(i + 1) % wall.Count], h = Vector3.up * 14;
            if ((b - a).sqrMagnitude > 1e-6f) kit.Quad(b, b + h, a + h, a, C.Navy);
        }
        for (int z = -36; z <= 36; z += 9)
        {
            kit.Bar(new Vector3(-26, 13, z), new Vector3(26, 13, z), 0.35f, 0.5f, C.Grey);
            kit.Bar(new Vector3(-26, 11.8f, z), new Vector3(26, 11.8f, z), 0.2f, 0.2f, C.Grey);
        }
        kit.Spawn("Aréna", root, Mats.Matte, false);
        glass.Spawn("Vitres", root, Mats.Glass, false);
        var lamps = new MeshKit();
        for (int z = -27; z <= 27; z += 9) foreach (int x in new[] { -8, 0, 8 }) lamps.Box(new Vector3(x, 11.6f, z), new Vector3(3, 0.12f, 0.6f), C.White);
        var glow = new Material(Mats.Matte);
        glow.EnableKeyword("_EMISSION");
        glow.SetColor("_EmissionColor", Color.white * 2.2f);
        lamps.Spawn("Lampes", root, glow, false);

        var net = NetTexture();
        BuildCage(root, net, 1);
        BuildCage(root, net, -1);
    }

    static void BuildCage(Transform root, Texture net, int s)
    {
        var cage = new GameObject("Cage").transform;
        cage.SetParent(root, false);
        cage.localPosition = new Vector3(0, 0, s * GoalZ);
        cage.localRotation = Quaternion.Euler(0, s > 0 ? 0 : 180, 0);
        var k = new MeshKit();
        const float X = PostX + 0.03f, H = NetH + 0.03f, r = 0.03f, D = NetD, T = 0.55f;
        k.Tube(new Vector3(-X, 0, 0), new Vector3(-X, H, 0), r, C.Red);
        k.Tube(new Vector3(X, 0, 0), new Vector3(X, H, 0), r, C.Red);
        k.Tube(new Vector3(-X - r, H, 0), new Vector3(X + r, H, 0), r, C.Red);
        k.Tube(new Vector3(-X, 0.03f, 0), new Vector3(-X, 0.03f, D), r, C.White);
        k.Tube(new Vector3(X, 0.03f, 0), new Vector3(X, 0.03f, D), r, C.White);
        k.Tube(new Vector3(-X, 0.03f, D), new Vector3(X, 0.03f, D), r, C.White);
        k.Tube(new Vector3(-X, H, 0), new Vector3(-X, H, T), 0.02f, C.White);
        k.Tube(new Vector3(X, H, 0), new Vector3(X, H, T), 0.02f, C.White);
        k.Tube(new Vector3(-X, H, T), new Vector3(X, H, T), 0.02f, C.White);
        k.Spawn("Montants", cage, Mats.Shiny);
        var m = Mats.Net(net);
        Plane("Filet fond", cage, m, new[] { new Vector3(-X, 0, D), new Vector3(-X, H, T), new Vector3(X, H, T), new Vector3(X, 0, D) }, new Vector2(38, 26));
        Plane("Filet dessus", cage, m, new[] { new Vector3(-X, H, 0), new Vector3(-X, H, T), new Vector3(X, H, T), new Vector3(X, H, 0) }, new Vector2(38, 11));
        foreach (int q in new[] { -1, 1 }) Plane("Filet côté", cage, m, new[] { new Vector3(q * X, 0, 0), new Vector3(q * X, H, 0), new Vector3(q * X, H, T), new Vector3(q * X, 0, D) }, new Vector2(18, 26));
    }

    /// Distance au bord de la patinoire et direction vers l'extérieur.
    public static float Edge(Vector3 p, out Vector3 nrm)
    {
        float ax = Mathf.Abs(p.x), az = Mathf.Abs(p.z), sx = p.x < 0 ? -1 : 1, sz = p.z < 0 ? -1 : 1, cx = HX - R, cz = HZ - R;
        if (ax > cx && az > cz)
        {
            float d = Mathf.Max(1e-5f, new Vector2(ax - cx, az - cz).magnitude);
            nrm = new Vector3(sx * (ax - cx) / d, 0, sz * (az - cz) / d);
            return R - d;
        }
        nrm = HX - ax < HZ - az ? new Vector3(sx, 0, 0) : new Vector3(0, 0, sz);
        return Mathf.Min(HX - ax, HZ - az);
    }
}
