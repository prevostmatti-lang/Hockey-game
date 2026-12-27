using System.Collections.Generic;
using UnityEngine;

/// Dessine des pièces simples dans un seul maillage. Les couleurs viennent d'une palette : un matériau suffit.
public class MeshKit
{
    public enum C { White, Ice, Blue, Navy, Red, Wine, Yellow, Dark, Steel, Skin, Fire, Grey, Concrete, Seat, Net, Black }

    static readonly Color32[] Colors =
    {
        new(240, 243, 246, 255), new(226, 236, 244, 255), new(28, 92, 225, 255), new(12, 32, 74, 255),
        new(214, 32, 40, 255), new(104, 14, 26, 255), new(250, 200, 30, 255), new(24, 27, 34, 255),
        new(176, 186, 196, 255), new(224, 172, 138, 255), new(240, 122, 0, 255), new(120, 130, 142, 255),
        new(46, 54, 68, 255), new(24, 48, 104, 255), new(232, 236, 240, 255), new(8, 9, 12, 255),
    };

    static Texture2D palette;
    public static Texture2D Palette
    {
        get
        {
            if (palette) return palette;
            palette = new Texture2D(16, 1, TextureFormat.RGBA32, false) { filterMode = FilterMode.Point, wrapMode = TextureWrapMode.Clamp };
            palette.SetPixels32(Colors);
            palette.Apply();
            return palette;
        }
    }

    readonly List<Vector3> v = new();
    readonly List<Vector3> n = new();
    readonly List<Vector2> uv = new();
    readonly List<int> t = new();

    int Add(Vector3 p, Vector3 normal, C c)
    {
        v.Add(p);
        n.Add(normal);
        uv.Add(new Vector2(((int)c + 0.5f) / 16f, 0.5f));
        return v.Count - 1;
    }

    /// Quatre coins dans le sens des aiguilles d'une montre, vus de face.
    public void Quad(Vector3 a, Vector3 b, Vector3 c, Vector3 d, C col)
    {
        var nn = Vector3.Cross(b - a, c - a).normalized;
        int i = Add(a, nn, col);
        Add(b, nn, col);
        Add(c, nn, col);
        Add(d, nn, col);
        t.AddRange(new[] { i, i + 1, i + 2, i, i + 2, i + 3 });
    }

    public void Box(Vector3 center, Vector3 size, C col, Quaternion? rot = null)
    {
        var q = rot ?? Quaternion.identity;
        var h = size * 0.5f;
        Vector3 P(float x, float y, float z) => center + q * new Vector3(x * h.x, y * h.y, z * h.z);
        Quad(P(-1, -1, -1), P(-1, 1, -1), P(1, 1, -1), P(1, -1, -1), col);
        Quad(P(1, -1, 1), P(1, 1, 1), P(-1, 1, 1), P(-1, -1, 1), col);
        Quad(P(-1, -1, 1), P(-1, 1, 1), P(-1, 1, -1), P(-1, -1, -1), col);
        Quad(P(1, -1, -1), P(1, 1, -1), P(1, 1, 1), P(1, -1, 1), col);
        Quad(P(-1, 1, -1), P(-1, 1, 1), P(1, 1, 1), P(1, 1, -1), col);
        Quad(P(-1, -1, 1), P(-1, -1, -1), P(1, -1, -1), P(1, -1, 1), col);
    }

    /// Barre rectangulaire entre deux points.
    public void Bar(Vector3 a, Vector3 b, float w, float d, C col) =>
        Box((a + b) * 0.5f, new Vector3(w, d, (b - a).magnitude), col, Quaternion.LookRotation(b - a, Mathf.Abs((b - a).normalized.y) > 0.99f ? Vector3.forward : Vector3.up));

    public void Tube(Vector3 a, Vector3 b, float r, C col, int seg = 10)
    {
        var q = Quaternion.FromToRotation(Vector3.up, b - a);
        int first = v.Count;
        for (int i = 0; i <= seg; i++)
        {
            float k = i * Mathf.PI * 2 / seg;
            var o = q * new Vector3(Mathf.Cos(k), 0, Mathf.Sin(k));
            Add(a + o * r, o, col);
            Add(b + o * r, o, col);
        }
        for (int i = 0; i < seg; i++)
        {
            int k = first + i * 2;
            t.AddRange(new[] { k, k + 1, k + 2, k + 2, k + 1, k + 3 });
        }
    }

    public void Ball(Vector3 center, Vector3 radii, C col, Quaternion? rot = null, int seg = 14)
    {
        var q = rot ?? Quaternion.identity;
        int first = v.Count, rows = seg / 2;
        for (int j = 0; j <= rows; j++)
        for (int i = 0; i <= seg; i++)
        {
            float a = Mathf.PI * j / rows, b = Mathf.PI * 2 * i / seg;
            var o = new Vector3(Mathf.Sin(a) * Mathf.Cos(b), Mathf.Cos(a), Mathf.Sin(a) * Mathf.Sin(b));
            Add(center + q * Vector3.Scale(o, radii), (q * new Vector3(o.x / radii.x, o.y / radii.y, o.z / radii.z)).normalized, col);
        }
        for (int j = 0; j < rows; j++)
        for (int i = 0; i < seg; i++)
        {
            int k = first + j * (seg + 1) + i;
            t.AddRange(new[] { k, k + 1, k + seg + 1, k + 1, k + seg + 2, k + seg + 1 });
        }
    }

    /// Point d'un « carré arrondi » : n = 2 donne une ellipse, n grand une planche aux bords doux.
    public static Vector2 Round(float u, float a, float b, float n)
    {
        float c = Mathf.Cos(u * Mathf.PI * 2), s = Mathf.Sin(u * Mathf.PI * 2);
        return new Vector2(a * Mathf.Sign(c) * Mathf.Pow(Mathf.Abs(c), 2 / n), b * Mathf.Sign(s) * Mathf.Pow(Mathf.Abs(s), 2 / n));
    }

    /// Répartit les anneaux plus serrés aux deux bouts, et arrondit ces bouts.
    public static float Tight(float v) => 0.5f - 0.5f * Mathf.Cos(v * Mathf.PI);
    public static float End(float v, float n = 8) => Mathf.Pow(Mathf.Max(0, 1 - Mathf.Pow(Mathf.Abs(2 * v - 1), n)), 1 / n);

    /// Surface lisse f(u, v) : u fait le tour, v avance. `col` rend null là où il y a un trou ; `tex` donne le point de la planche de textures.
    public void Surf(int nu, int nv, System.Func<float, float, Vector3> f, System.Func<float, float, C?> col, System.Func<Vector3, Vector3, Vector2> tex = null, bool own = false)
    {
        var p = new Vector3[nu + 1, nv + 1];
        var m = new Vector3[nu + 1, nv + 1];
        const float e = 0.004f;
        var mid = Vector3.zero;
        for (int i = 0; i <= nu; i++) for (int j = 0; j <= nv; j++) { p[i, j] = f(i / (float)nu, j / (float)nv); mid += p[i, j]; }
        mid /= (nu + 1) * (nv + 1);
        float vote = 0;
        for (int i = 0; i <= nu; i++)
        for (int j = 0; j <= nv; j++)
        {
            float u = i / (float)nu, w = Mathf.Clamp(j / (float)nv, e * 2, 1 - e * 2);
            // « normalized » rend zéro (donc du noir) pour les très petits produits : on agrandit d'abord
            m[i, j] = (Vector3.Cross((f(u, w + e) - f(u, w - e)) * 1000, (f(u + e, w) - f(u - e, w)) * 1000)).normalized;
            vote += Vector3.Dot(m[i, j], p[i, j] - mid);
        }
        if (vote < 0) for (int i = 0; i <= nu; i++) for (int j = 0; j <= nv; j++) m[i, j] = -m[i, j];
        for (int i = 0; i <= nu; i++) for (int j = 0; j <= nv; j++) if (m[i, j].sqrMagnitude < 0.5f) m[i, j] = (p[i, j] - mid).normalized;
        for (int i = 0; i < nu; i++)
        for (int j = 0; j < nv; j++)
        {
            var c = col((i + 0.5f) / nu, (j + 0.5f) / nv);
            if (c == null) continue;
            int k = v.Count;
            foreach (var (a, b) in new[] { (i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j) })
            {
                Add(p[a, b], m[a, b], c.Value);
                if (tex != null) uv[^1] = tex(p[a, b], m[a, b]);
                if (own) uv[^1] = new Vector2(a / (float)nu, 1 - b / (float)nv);
            }
            var face = Vector3.Cross(v[k + 1] - v[k], v[k + 2] - v[k]) + Vector3.Cross(v[k + 2] - v[k], v[k + 3] - v[k]);
            bool ok = Vector3.Dot(face, m[i, j] + m[i + 1, j + 1]) >= 0;
            t.AddRange(ok ? new[] { k, k + 1, k + 2, k, k + 2, k + 3 } : new[] { k, k + 2, k + 1, k, k + 3, k + 2 });
        }
    }

    public Mesh Build(string name)
    {
        var m = new Mesh { name = name, indexFormat = UnityEngine.Rendering.IndexFormat.UInt32 };
        m.SetVertices(v);
        m.SetNormals(n);
        m.SetUVs(0, uv);
        m.SetTriangles(t, 0);
        m.RecalculateBounds();
        return m;
    }

    public GameObject Spawn(string name, Transform parent, Material mat, bool shadows = true)
    {
        var go = new GameObject(name);
        go.transform.SetParent(parent, false);
        go.AddComponent<MeshFilter>().sharedMesh = Build(name);
        var r = go.AddComponent<MeshRenderer>();
        r.sharedMaterial = mat;
        r.shadowCastingMode = shadows ? UnityEngine.Rendering.ShadowCastingMode.On : UnityEngine.Rendering.ShadowCastingMode.Off;
        return go;
    }
}

/// Matériaux créés dans l'éditeur (Resources/Mats) : ainsi les bons shaders sont inclus dans la version web.
public static class Mats
{
    static Material Get(string name, Texture tex = null)
    {
        var m = new Material(Resources.Load<Material>("Mats/" + name));
        if (tex) m.SetTexture("_BaseMap", tex);
        return m;
    }

    static Material matte;
    public static Material Matte => matte ? matte : matte = Get("Matte", MeshKit.Palette);
    static Material shiny;
    public static Material Shiny => shiny ? shiny : shiny = Get("Shiny", MeshKit.Palette);
    static Material steel;
    public static Material Steel { get { if (!steel) { steel = Get("Shiny"); steel.SetFloat("_Metal", 1); steel.SetColor("_BaseColor", new Color(0.72f, 0.73f, 0.75f, 0.8f)); } return steel; } }
    /// Image + relief (Art/<nom> et Art/<nom>-relief) ; la brillance est dans l'alpha de l'image.
    public static Material Relief(string name) { var m = Get("Relief", Resources.Load<Texture2D>("Art/" + name)); m.SetTexture("_BumpMap", Resources.Load<Texture2D>($"Art/{name}-relief")); return m; }
    /// Glace.shader : `light` est la lumière reçue, mesurée par Cycles.
    public static Material Ice(Texture light)
    {
        var m = Get("Ice", Resources.Load<Texture2D>("Art/lignes"));
        m.SetTexture("_Logo", Resources.Load<Texture2D>("logo"));
        m.SetTexture("_Givre", Resources.Load<Texture2D>("Art/givre"));
        m.SetTexture("_Coeur", Resources.Load<Texture2D>("Art/coeur"));
        m.SetTexture("_Lumiere", light);
        return m;
    }
    /// Décor (Arene.shader). kind : 0 couleur des sommets, 1 avec texture et relief, 2 image telle quelle.
    public static Material Arena(Texture t, int kind, float glow = 0)
    {
        var m = Get("Arena", t);
        if (kind == 1) m.SetTexture("_BumpMap", Resources.Load<Texture2D>($"Art/{t.name}-relief"));
        m.SetTexture("_Usure", Resources.Load<Texture2D>("Art/usure"));
        m.SetFloat("_Tex", kind);
        m.SetFloat("_Glow", glow);
        return m;
    }
    public static Material Pane { get { var m = Get("Pane"); m.SetTexture("_Usure", Resources.Load<Texture2D>("Art/usure")); return m; } }
    public static Material Net(Texture t) => Get("Net", t);
    public static Material Cloth(Texture t) => Get("Matte", t);
    public static Material Gloss(Texture t) => Get("Shiny", t);
    public static Material Crowd(Texture t) => Get("Crowd", t);
    public static Material Soft(string name) => Get(name); // Trace ou Snow (Lueur.shader)
    public static Material Sign(Texture t) => Get("Sign", t);
}
