using System.Collections.Generic;
using UnityEngine;

/// Panneaux texturés réunis en un seul objet.
public class Sheet
{
    readonly List<Vector3> v = new(), n = new();
    readonly List<Vector2> uv = new();
    readonly List<Color> col = new();
    readonly List<int> t = new();

    /// Coins : bas gauche, haut gauche, haut droit, bas droit (vus de face), puis le rectangle dans la planche.
    public void Quad(Vector3 a, Vector3 b, Vector3 c, Vector3 d, float u0, float u1, float v0, float v1, Color? light = null)
    {
        if (light is { } l) { var foot = l; foot.a = 0; col.AddRange(new[] { foot, l, l, foot }); }
        int i = v.Count;
        v.AddRange(new[] { a, b, c, d });
        var m = Vector3.Cross(b - a, c - a).normalized;
        for (int k = 0; k < 4; k++) n.Add(m);
        uv.AddRange(new[] { new Vector2(u0, v0), new Vector2(u0, v1), new Vector2(u1, v1), new Vector2(u1, v0) });
        t.AddRange(new[] { i, i + 1, i + 2, i, i + 2, i + 3 });
    }

    public Transform Spawn(string name, Transform parent, Material mat)
    {
        var m = new Mesh { name = name, indexFormat = UnityEngine.Rendering.IndexFormat.UInt32 };
        m.SetVertices(v);
        m.SetNormals(n);
        m.SetUVs(0, uv);
        m.SetTriangles(t, 0);
        if (col.Count > 0) m.SetColors(col);
        m.RecalculateBounds();
        var go = new GameObject(name);
        go.transform.SetParent(parent, false);
        go.AddComponent<MeshFilter>().sharedMesh = m;
        var r = go.AddComponent<MeshRenderer>();
        r.sharedMaterial = mat;
        r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
        r.receiveShadows = false;
        return go.transform;
    }
}

/// Public : 42 personnes différentes, une par siège. Quatre groupes qui bougent chacun à leur rythme.
public class Crowd
{
    const int Groups = 4;
    readonly Transform root;
    readonly Sheet[] sheet = new Sheet[Groups];
    readonly Transform[] at = new Transform[Groups];
    readonly Material[] mat = new Material[Groups];
    int last = -1, flip;
    float joy, t;

    public Crowd(Transform parent)
    {
        root = new GameObject("Public").transform;
        root.SetParent(parent, false);
        for (int i = 0; i < Groups; i++) sheet[i] = new Sheet();
    }

    public void Add(Vector3 seat, Vector3 back, Color light, System.Random rand)
    {
        int k = rand.Next(42);
        if (k == last) k = (k + 17) % 42;
        last = k;
        float s = 0.94f + (float)rand.NextDouble() * 0.1f, w = 0.42f * s, u = (k % 16) / 16f, v = 1 - (k / 16 + 1) * 170 / 1024f;
        var side = Vector3.Cross(Vector3.up, back).normalized; // droite de celui qui regarde depuis la glace
        var p = seat + back * (0.06f + (flip++ % 2) * 0.07f) + side * ((float)rand.NextDouble() - 0.5f) * 0.06f; // un sur deux un peu en retrait : ils ne se coupent pas
        Vector3 lo = p + Vector3.up * 0.4f, hi = lo + Vector3.up * 1.055f * s + back * 0.05f; // assis : les hanches sur le siège
        const float e = 1.5f / 2048, f = 1.5f / 1024;
        light *= 0.8f + 0.3f * (float)rand.NextDouble();
        float u0 = u + e, u1 = u + 1 / 16f - e;
        if (rand.Next(2) == 0) (u0, u1) = (u1, u0); // une fois sur deux en miroir : 84 silhouettes
        sheet[last % Groups].Quad(lo - side * w, hi - side * w, hi + side * w, lo + side * w, u0, u1, v + f, v + 170 / 1024f - f, light);
        if (seat.y > 3.4f) return;
        // cuisses et tibias, pour les rangs qu'on voit de près : le bas du dessin (le pantalon) sert de tissu
        var legs = sheet[last % Groups];
        float a = u + 0.36f / 16, b = u + 0.64f / 16, h0 = v + f, h1 = v + 0.07f * 170 / 1024;
        Vector3 hip = lo + Vector3.up * 0.06f, knee = hip - back * 0.42f, foot = knee - back * 0.03f + Vector3.down * 0.44f, half = side * 0.17f;
        legs.Quad(knee - half, hip - half, hip + half, knee + half, a, b, h0, h1, light);
        legs.Quad(foot - half * 0.9f, knee - half, knee + half, foot + half * 0.9f, a, b, h0, h1, light * 0.6f);
    }

    public void Spawn()
    {
        var tex = Resources.Load<Texture2D>("Art/crowd");
        for (int i = 0; i < Groups; i++) { mat[i] = Mats.Crowd(tex); at[i] = sheet[i].Spawn("Rangs " + i, root, mat[i]); }
    }

    /// But : tout le monde se lève, les bras en l'air.
    public void Cheer(float seconds) => joy = seconds;

    public void Step(float dt)
    {
        t += dt;
        joy -= dt;
        for (int i = 0; i < Groups; i++)
        {
            bool up = joy > i * 0.13f && joy > 0;
            mat[i].SetTextureOffset("_BaseMap", new Vector2(0, up ? -0.5f : 0));
            at[i].localPosition = Vector3.up * (up ? Mathf.Abs(Mathf.Sin(t * 7.5f + i * 0.8f)) * 0.09f : Mathf.Max(0, Mathf.Sin(t * 1.1f + i * 1.7f) - 0.7f) * 0.03f);
        }
    }
}
