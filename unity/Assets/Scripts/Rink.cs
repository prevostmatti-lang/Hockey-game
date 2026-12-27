using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;
using C = MeshKit.C;

/// Patinoire de 26 × 60 m : décor et lumière calculés par Blender (Models/arene), glace, public, cages. On attaque vers +z.
public static class Rink
{
    public const float HX = 13, HZ = 30, R = 8.5f, GoalZ = 26, PostX = 0.915f, NetH = 1.22f, NetD = 1f;

    static List<Vector3> Outline(float grow, int steps = 16)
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

    static Texture2D NetTexture()
    {
        var t = new Texture2D(32, 32, TextureFormat.RGBA32, true) { wrapMode = TextureWrapMode.Repeat, filterMode = FilterMode.Trilinear, anisoLevel = 4 };
        for (int y = 0; y < 32; y++) for (int x = 0; x < 32; x++) t.SetPixel(x, y, x < 5 || y < 5 ? new Color(0.97f, 0.98f, 1, 1) : new Color(0.95f, 0.96f, 0.98f, 0));
        t.Apply(true, true);
        return t;
    }

    // ---- patinoire fabriquée et éclairée par Blender (tools/unity_art/arene, format décrit dans sortie.py)
    [System.Serializable] class Part { public string name; public int nv, nt, at; }
    [System.Serializable] class Head { public Part[] parts; public float[] lo, hi, sieges, sondes, glace; public float max; }
    static float[] probes;

    static Mesh Load(byte[] data, int start, Part p, Bounds box)
    {
        var m = new Mesh { name = p.name, indexFormat = IndexFormat.UInt32 };
        m.SetVertexBufferParams(p.nv, new VertexAttributeDescriptor(VertexAttribute.Position, VertexAttributeFormat.UNorm16, 4), new VertexAttributeDescriptor(VertexAttribute.Normal, VertexAttributeFormat.SNorm8, 4), new VertexAttributeDescriptor(VertexAttribute.Color, VertexAttributeFormat.UNorm16, 4), new VertexAttributeDescriptor(VertexAttribute.TexCoord0, VertexAttributeFormat.Float16, 2), new VertexAttributeDescriptor(VertexAttribute.TexCoord1, VertexAttributeFormat.UNorm8, 4));
        const MeshUpdateFlags quiet = MeshUpdateFlags.DontRecalculateBounds | MeshUpdateFlags.DontValidateIndices;
        m.SetVertexBufferData(data, start + p.at, 0, p.nv * 28, 0, quiet);
        var t = new uint[p.nt * 3];
        System.Buffer.BlockCopy(data, start + p.at + p.nv * 28, t, 0, t.Length * 4);
        m.SetIndexBufferParams(t.Length, IndexFormat.UInt32);
        m.SetIndexBufferData(t, 0, 0, t.Length, quiet);
        m.subMeshCount = 1;
        m.SetSubMesh(0, new SubMeshDescriptor(0, t.Length), quiet);
        m.bounds = box;
        m.UploadMeshData(true);
        return m;
    }

    /// Lumière renvoyée par la glace et la salle à cet endroit (sondes de Cycles, un quart de patinoire), sans les projecteurs.
    public static SphericalHarmonicsL2 Ambient(Vector3 p)
    {
        float[] zs = { 0, 10, 18, 25 };
        float z = Mathf.Clamp(Mathf.Abs(p.z), 0, 24.99f), fx = Mathf.Clamp01(Mathf.Abs(p.x) / 9);
        int k = z < 10 ? 0 : z < 18 ? 1 : 2;
        float fz = (z - zs[k]) / (zs[k + 1] - zs[k]);
        var sh = new SphericalHarmonicsL2();
        for (int i = 0; i < 9; i++) for (int c = 0; c < 3; c++)
        {
            float At(int x, int j) => probes[((x * 4 + j) * 9 + i) * 3 + c];
            float v = Mathf.Lerp(Mathf.Lerp(At(0, k), At(0, k + 1), fz), Mathf.Lerp(At(1, k), At(1, k + 1), fz), fx);
            if (p.x < 0 && (i is 3 or 4 or 7)) v = -v; // de l'autre côté, tout est retourné
            if (p.z < 0 && (i is 2 or 5 or 7)) v = -v;
            sh[c, i] = v;
        }
        return sh;
    }

    public const int IceLayer = 4; // glace, ce qui est posé dessus et coques des sièges : le miroir (Miroir.cs) ne les voit pas

    public static void Build(Transform root, bool fine)
    {
        var data = Resources.Load<TextAsset>("Models/arene").bytes;
        int n = System.BitConverter.ToInt32(data, 0), start = 4 + n;
        var head = JsonUtility.FromJson<Head>(System.Text.Encoding.UTF8.GetString(data, 4, n));
        probes = head.sondes;
        Vector3 lo = new(head.lo[0], head.lo[1], head.lo[2]), hi = new(head.hi[0], head.hi[1], head.hi[2]);
        Shader.SetGlobalVector("_ArLo", new Vector4(lo.x, lo.y, lo.z, head.max));
        Shader.SetGlobalVector("_ArTaille", hi - lo);
        var box = new Bounds((lo + hi) / 2, hi - lo);
        var signs = Resources.Load<Texture2D>("Art/signs");
        foreach (var p in head.parts)
        {
            if (p.name == (fine ? "sieges-legers" : "sieges")) continue;
            var mesh = Load(data, start, p, box);
            var mat = p.name switch { "verre" => Mats.Pane, "led" => Mats.Arena(null, 0, 12), "annonces" => Mats.Arena(signs, 2), "beton" or "tole" => Mats.Arena(Resources.Load<Texture2D>("Art/" + p.name), 1), _ => Mats.Arena(null, 0) };
            foreach (int x in new[] { 1, -1 }) foreach (int z in new[] { 1, -1 })
            {
                if (p.name == "annonces" && (x < 0 || z < 0)) continue; // un texte ne se retourne pas
                var part = Put(p.name, root, mesh, mat);
                part.localScale = new Vector3(x, 1, z);
                if (p.name.StartsWith("sieges")) part.gameObject.layer = IceLayer; // cachés par le public dans un reflet flou
            }
        }

        // Glace
        var edge = Outline(0);
        var ice = new Mesh { name = "Glace" };
        var pts = new List<Vector3> { Vector3.zero };
        pts.AddRange(edge);
        var tris = new List<int>();
        for (int i = 0; i < edge.Count; i++) tris.AddRange(new[] { 0, 1 + i, 1 + (i + 1) % edge.Count });
        ice.SetVertices(pts);
        ice.SetTriangles(tris, 0);
        ice.RecalculateBounds();
        var light = new Texture2D(40, 91, TextureFormat.RGBAHalf, false) { wrapMode = TextureWrapMode.Clamp };
        var px = new Color[40 * 91];
        for (int i = 0; i < px.Length; i++) px[i] = new Color(head.glace[i * 3], head.glace[i * 3 + 1], head.glace[i * 3 + 2]);
        light.SetPixels(px);
        light.Apply(false, true);
        Put("Glace", root, ice, Mats.Ice(light)).gameObject.layer = IceLayer;

        // Public : une personne sur chaque siège, sauf quelques places libres
        crowd = new Crowd(root);
        var rand = new System.Random(11);
        for (int i = 0; i < head.sieges.Length; i += 7) foreach (int x in new[] { 1, -1 }) foreach (int z in new[] { 1, -1 })
        {
            var s = head.sieges;
            if (rand.NextDouble() < 0.16) continue;
            crowd.Add(new Vector3(s[i] * x, s[i + 1], s[i + 2] * z), new Vector3(Mathf.Sin(s[i + 3]) * x, 0, Mathf.Cos(s[i + 3]) * z), new Color(s[i + 4], s[i + 5], s[i + 6]) + new Color(0.055f, 0.05f, 0.045f) * Mathf.SmoothStep(0, 1, (s[i + 1] - 6.5f) / 2.5f), rand);
        }
        crowd.Spawn();

        // bannières, bandeau lumineux et écran central
        var led = new Sheet();
        Along(11.12f, (a, b, i) =>
        {
            float q = i % 32; // 12 tours de texte de 32 pas
            led.Quad(a + Vector3.up * 6.33f, a + Vector3.up * 7.25f, b + Vector3.up * 7.25f, b + Vector3.up * 6.33f, q / 32, (q + 1) / 32, 1 - 296 / 1024f, 1 - 200 / 1024f);
        }, 0.5925f);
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
        var kit = new MeshKit();
        kit.Box(new Vector3(0, 11.4f, 0), new Vector3(5.15f, 3.3f, 5.15f), C.Dark);
        kit.Spawn("Cube", root, Mats.Matte, false);

        var net = NetTexture();
        goal = new Cage(root, net, 1);
        new Cage(root, net, -1);
    }

    static Transform Put(string name, Transform root, Mesh mesh, Material mat)
    {
        var go = new GameObject(name);
        go.transform.SetParent(root, false);
        go.AddComponent<MeshFilter>().sharedMesh = mesh;
        var r = go.AddComponent<MeshRenderer>();
        r.sharedMaterial = mat;
        r.shadowCastingMode = ShadowCastingMode.Off;
        return go.transform;
    }

    public static Crowd crowd;
    public static Cage goal;

    /// Parcourt la patinoire (contour agrandi de `grow`) par pas réguliers : début, fin, numéro du pas.
    static void Along(float grow, System.Action<Vector3, Vector3, int> go, float pas)
    {
        var o = Outline(grow); // même contour que les murs : sinon ils passent devant les panneaux dans les coins
        float total = 0;
        for (int i = 0; i < o.Count; i++) total += (o[(i + 1) % o.Count] - o[i]).magnitude;
        int n = Mathf.RoundToInt(total / pas), at = 0;
        float each = total / n, seg = (o[1] - o[0]).magnitude, done = 0;
        Vector3 Point(float s)
        {
            while (s > done + seg && at < o.Count - 1) { done += seg; at++; seg = (o[(at + 1) % o.Count] - o[at]).magnitude; }
            return Vector3.Lerp(o[at], o[(at + 1) % o.Count], seg > 0 ? (s - done) / seg : 0);
        }
        var a = Point(0);
        for (int i = 0; i < n; i++) { var b = Point((i + 1) * each); go(a, b, i); a = b; }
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
