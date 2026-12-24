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
        // trait lissé : `far` est la distance au bord du dessin (négative dedans)
        void Fill(float x0, float x1, float z0, float z1, System.Func<float, float, float> far, Color32 c)
        {
            int i0 = Mathf.Max(0, Mathf.FloorToInt((x0 + HX) * S) - 1), i1 = Mathf.Min(W - 1, Mathf.CeilToInt((x1 + HX) * S) + 1);
            int j0 = Mathf.Max(0, Mathf.FloorToInt((z0 + HZ) * S) - 1), j1 = Mathf.Min(H - 1, Mathf.CeilToInt((z1 + HZ) * S) + 1);
            for (int j = j0; j <= j1; j++) for (int i = i0; i <= i1; i++)
            {
                float k = 0.5f - far((i + 0.5f) / S - HX, (j + 0.5f) / S - HZ) * S;
                if (k > 0) px[j * W + i] = Color32.Lerp(px[j * W + i], c, k);
            }
        }
        void Rect(float x0, float x1, float z0, float z1, Color32 c) => Fill(x0, x1, z0, z1, (x, z) => Mathf.Max(Mathf.Max(x0 - x, x - x1), Mathf.Max(z0 - z, z - z1)), c);
        // `half` : 0 cercle entier, 1 ou -1 seulement la moitié tournée vers le centre
        void Ring(float cx, float cz, float r0, float r1, Color32 c, int half = 0) => Fill(cx - r1, cx + r1, cz - r1, cz + r1, (x, z) =>
        {
            float d = Mathf.Sqrt((x - cx) * (x - cx) + (z - cz) * (z - cz)), f = d - r1;
            if (r0 > 0) f = Mathf.Max(f, r0 - d);
            return half == 0 ? f : Mathf.Max(f, (z - cz) * half);
        }, c);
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
            Ring(0, s * GoalZ, 0, 1.8f, crease, s);
            Ring(0, s * GoalZ, 1.75f, 1.8f, red, s);
            Rect(-11.8f, 11.8f, s * GoalZ - 0.03f, s * GoalZ + 0.03f, red);
            Rect(-13, 13, s * 7.5f - 0.15f, s * 7.5f + 0.15f, blue);
            foreach (int q in new[] { -1, 1 })
            {
                Ring(q * 7, s * 20, 4.45f, 4.5f, red);
                Ring(q * 7, s * 20, 0, 0.3f, red);
                Ring(q * 7, s * 6, 0, 0.3f, red);
                foreach (int a in new[] { -1, 1 }) foreach (int b in new[] { -1, 1 })
                {
                    // « L » autour du point et traits sur le cercle, comme sur une vraie glace
                    float X0 = q * 7 + a * 0.6f, Z0 = s * 20 + b * 0.35f;
                    Rect(Mathf.Min(X0, X0 + a * 0.9f), Mathf.Max(X0, X0 + a * 0.9f), Z0 - 0.025f, Z0 + 0.025f, red);
                    Rect(X0 - 0.025f, X0 + 0.025f, Mathf.Min(Z0, Z0 + b * 1.2f), Mathf.Max(Z0, Z0 + b * 1.2f), red);
                    Rect(q * 7 + a * 4.5f - (a < 0 ? 0.6f : 0), q * 7 + a * 4.5f + (a > 0 ? 0.6f : 0), s * 20 + b * 0.85f - 0.025f, s * 20 + b * 0.85f + 0.025f, red);
                }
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
        for (int y = 0; y < 32; y++) for (int x = 0; x < 32; x++) t.SetPixel(x, y, x < 5 || y < 5 ? new Color(0.97f, 0.98f, 1, 1) : new Color(0.95f, 0.96f, 0.98f, 0));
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
            void Wall(float y0, float y1, C c) => kit.Quad(Y(a, y0), Y(a, y1), Y(b, y1), Y(b, y0), c);
            Wall(0, 0.2f, C.Yellow);
            Wall(0.2f, 1.02f, C.White);
            Wall(1.02f, 1.1f, C.Blue);
            kit.Quad(Y(a, 1.1f), Y(A, 1.1f), Y(B, 1.1f), Y(b, 1.1f), C.Blue);
            glass.Quad(Y(b, 1.1f), Y(b, 2.6f), Y(a, 2.6f), Y(a, 1.1f), C.White);
            int posts = Mathf.Max(1, Mathf.RoundToInt((b - a).magnitude / 2.4f));
            for (int k = 0; k < posts; k++)
            {
                var p = Vector3.Lerp(A, B, k / (float)posts);
                kit.Box(new Vector3(p.x, 1.85f, p.z), new Vector3(0.05f, 1.5f, 0.05f), C.Steel);
            }
        }
        // Panneaux des bandes : 8,3 m d'annonces, puis 4 m de blanc
        var signs = Resources.Load<Texture2D>("Art/signs");
        var ads = new Sheet();
        Along(0, (a, b, sa, sb) =>
        {
            float q = Mathf.Repeat(sa + 0.05f, 12.4f), len = sb - sa;
            if (q + len > 8.31f) return;
            var o = -Out(a, b) * 0.012f;
            ads.Quad(a + o + Vector3.up * 0.225f, a + o + Vector3.up * 0.995f, b + o + Vector3.up * 0.995f, b + o + Vector3.up * 0.225f, q / 8.3f, (q + len) / 8.3f, 1 - 192 / 1024f, 1);
        }, 0.415f);
        ads.Spawn("Annonces", root, Mats.Cloth(signs));

        // Gradins : deux étages, escaliers, garde-corps, et le public (des silhouettes dessinées, tournées vers la glace)
        crowd = new Crowd(root);
        var led = new Sheet();
        var rand = new System.Random(11);
        for (int row = 0; row < 17; row++)
        {
            bool high = row >= 10;
            float off = high ? 11.2f + (row - 10) * 0.85f : 1.9f + row * 0.85f, y = high ? 7.3f + (row - 10) * 0.6f : 0.75f + row * 0.46f;
            var lo = Outline(off);
            var hi = Outline(off + 0.85f);
            for (int i = 0; i < lo.Count; i++)
            {
                int j = (i + 1) % lo.Count;
                Vector3 a = lo[i], b = lo[j], A = hi[i], B = hi[j], u = Vector3.up * y, d = Vector3.up * (y - 0.6f);
                if ((b - a).sqrMagnitude < 1e-6f) continue;
                kit.Quad(a + d, a + u, b + u, b + d, C.Concrete);
                kit.Quad(a + u, A + u, B + u, b + u, row % 2 == 0 ? C.Concrete : C.Dark);
            }
            Along(off + 0.42f, (a, b, sa, sb) =>
            {
                var up = Vector3.up * y;
                if (Aisle((a + b) * 0.5f, off))
                {
                    // escalier : une marche intermédiaire et son nez jaune
                    var o = Out(a, b);
                    Vector3 A = a - o * 0.42f + up, B = b - o * 0.42f + up, nose = Vector3.up * 0.15f, step = Vector3.up * 0.2f;
                    kit.Quad(A, A + nose, B + nose, B, C.Grey);
                    kit.Quad(A + nose, A + step, B + step, B + nose, C.Yellow);
                    kit.Quad(a - o * 0.42f + up + Vector3.up * 0.2f, a + o * 0.1f + up + Vector3.up * 0.2f, b + o * 0.1f + up + Vector3.up * 0.2f, b - o * 0.42f + up + Vector3.up * 0.2f, C.Grey);
                    return;
                }
                crowd.Add((a + b) * 0.5f + up, Out(a, b), rand);
            }, 0.66f);
            if (row is 0 or 10)
                Along(off - 0.03f, (a, b, _, _) =>
                {
                    kit.Bar(a + Vector3.up * (y + 0.72f), b + Vector3.up * (y + 0.72f), 0.045f, 0.045f, C.Steel);
                    kit.Bar(a + Vector3.up * y, a + Vector3.up * (y + 0.72f), 0.03f, 0.03f, C.Steel);
                }, 2.4f);
            if (row == 10)
                Along(off - 0.06f, (a, b, sa, sb) =>
                {
                    float q = Mathf.Repeat(sa, 19.2f), len = Mathf.Min(sb - sa, 0.6f);
                    led.Quad(a + Vector3.up * (y - 0.95f), a + Vector3.up * (y - 0.05f), b + Vector3.up * (y - 0.05f), b + Vector3.up * (y - 0.95f), q / 19.2f, (q + len) / 19.2f, 1 - 296 / 1024f, 1 - 200 / 1024f);
                }, 0.6f);
        }
        crowd.Spawn();
        // dessous de l'étage, murs, plafond, charpente
        var under = Outline(11.2f);
        var back = Outline(10.3f);
        var wall = Outline(17.4f);
        for (int i = 0; i < wall.Count; i++)
        {
            int j = (i + 1) % wall.Count;
            if ((wall[j] - wall[i]).sqrMagnitude < 1e-6f) continue;
            kit.Quad(wall[i], wall[i] + Vector3.up * 16, wall[j] + Vector3.up * 16, wall[j], C.Navy);
            kit.Quad(under[i] + Vector3.up * 6.35f, back[i] + Vector3.up * 6.35f, back[j] + Vector3.up * 6.35f, under[j] + Vector3.up * 6.35f, C.Dark);
            kit.Quad(back[i], back[i] + Vector3.up * 6.35f, back[j] + Vector3.up * 6.35f, back[j], C.Dark);
        }
        kit.Quad(new Vector3(-32, 16, -49), new Vector3(32, 16, -49), new Vector3(32, 16, 49), new Vector3(-32, 16, 49), C.Dark);
        for (int z = -40; z <= 40; z += 8)
        {
            kit.Bar(new Vector3(-30, 14.9f, z), new Vector3(30, 14.9f, z), 0.16f, 0.16f, C.Grey);
            kit.Bar(new Vector3(-30, 13.9f, z), new Vector3(30, 13.9f, z), 0.16f, 0.16f, C.Grey);
            for (int x = -28; x < 28; x += 4) kit.Bar(new Vector3(x, 13.9f, z), new Vector3(x + 2, 14.9f, z), 0.07f, 0.07f, C.Grey);
            for (int x = -26; x < 28; x += 4) kit.Bar(new Vector3(x, 14.9f, z), new Vector3(x + 2, 13.9f, z), 0.07f, 0.07f, C.Grey);
        }
        // bannières et écran central
        var flags = new Sheet();
        foreach (int s in new[] { -1, 1 }) foreach (float x in new[] { -9.6f, -4.8f, 0, 4.8f, 9.6f })
        {
            float w = 1.25f, z = s * 25;
            Vector3 P(float k, float y) => new(x + s * k * w, y, z); // face vers le centre
            flags.Quad(P(-1, 9.6f), P(-1, 13.5f), P(1, 13.5f), P(1, 9.6f), 0, 384 / 2048f, 1 - 910 / 1024f, 1 - 310 / 1024f);
        }
        flags.Spawn("Bannières", root, Mats.Cloth(signs));
        for (int i = 0; i < 4; i++)
        {
            var q = Quaternion.Euler(0, i * 90, 0);
            Vector3 P(float x, float y) => new Vector3(0, 11.4f, 0) + q * new Vector3(x, y, -2.6f);
            led.Quad(P(-2.5f, -1.55f), P(-2.5f, 1.55f), P(2.5f, 1.55f), P(2.5f, -1.55f), 400 / 2048f, 1040 / 2048f, 1 - 710 / 1024f, 1 - 310 / 1024f);
        }
        led.Spawn("Écrans", root, Mats.Sign(signs));
        kit.Box(new Vector3(0, 11.4f, 0), new Vector3(5.15f, 3.3f, 5.15f), C.Dark);
        kit.Spawn("Aréna", root, Mats.Matte, false);
        glass.Spawn("Vitres", root, Mats.Glass, false);
        var lamps = new MeshKit();
        for (int z = -28; z <= 28; z += 8) foreach (int x in new[] { -9, -3, 3, 9 }) lamps.Box(new Vector3(x, 13.7f, z), new Vector3(1.6f, 0.14f, 0.7f), C.White);
        var glow = new Material(Mats.Matte);
        glow.EnableKeyword("_EMISSION");
        glow.SetColor("_EmissionColor", Color.white * 3f);
        lamps.Spawn("Lampes", root, glow, false);

        var net = NetTexture();
        goal = new Cage(root, net, 1);
        new Cage(root, net, -1);
    }

    public static Crowd crowd;
    public static Cage goal;

    /// Parcourt la patinoire (contour agrandi de `grow`) par pas réguliers : début, fin, distances parcourues.
    static void Along(float grow, System.Action<Vector3, Vector3, float, float> go, float pas)
    {
        var o = Outline(grow, 16);
        float total = 0;
        for (int i = 0; i < o.Count; i++) total += (o[(i + 1) % o.Count] - o[i]).magnitude;
        int n = Mathf.FloorToInt(total / pas), at = 0;
        float each = total / n, seg = (o[1] - o[0]).magnitude, done = 0;
        Vector3 Point(float s)
        {
            while (s > done + seg && at < o.Count - 1) { done += seg; at++; seg = (o[(at + 1) % o.Count] - o[at]).magnitude; }
            return Vector3.Lerp(o[at], o[(at + 1) % o.Count], seg > 0 ? (s - done) / seg : 0);
        }
        var a = Point(0);
        for (int i = 0; i < n; i++) { var b = Point((i + 1) * each); go(a, b, i * pas, (i + 1) * pas); a = b; }
    }

    /// Escaliers : aux mêmes endroits à chaque rang, bien droits du bas vers le haut.
    static bool Aisle(Vector3 p, float off)
    {
        float cx = HX - R, cz = HZ - R, qx = Mathf.Abs(p.x), qz = Mathf.Abs(p.z);
        if (qx > cx && qz > cz)
        {
            float a = Mathf.Atan2(qz - cz, qx - cx);
            foreach (float at in new[] { 0.3f, 1.27f }) if (Mathf.Abs(a - at) * (R + off) < 0.62f) return true;
            return false;
        }
        return qz <= cz && (Mathf.Abs(qz - 5) < 0.62f || Mathf.Abs(qz - 14) < 0.62f);
    }

    static Vector3 Out(Vector3 a, Vector3 b) => Vector3.Cross(b - a, Vector3.up).normalized;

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
