using UnityEngine;
using C = MeshKit.C;

/// Cage : montants en acier, filet souple qui se gonfle, gourde du gardien posée dessus.
/// Repère : origine au milieu de la ligne, +z vers le fond.
public class Cage
{
    public const float H = Rink.NetH + 0.03f, X = Rink.PostX + 0.03f, Deep = 1.05f, Top = 0.52f, Corner = 0.3f, Tube = 0.03f;
    const int NU = 44, TOP = 5, BACK = 13, NV = TOP + BACK;

    public readonly Transform root;
    readonly Transform frame, bottle;
    readonly Vector3[] p, old, home, nrm;
    readonly bool[] pin;
    readonly float[] lenU, lenV;
    readonly Mesh mesh;
    /// Pour les contrôles (mètres) : gonflement du filet, et plus grand mouvement d'un nœud à la dernière image.
    public float Bulge { get { float m = 0; for (int i = 0; i < p.Length; i++) m = Mathf.Max(m, (p[i] - home[i]).magnitude); return m; } }
    public bool BottleOff => bottleOff;
    /// Nœuds du filet, pour le ralenti.
    public Vector3[] Points => p;
    public void Show(Vector3[] net) { mesh.vertices = net; }
    public Transform Bottle => bottle;
    public float Stir { get { float m = 0; if (awake > 0) for (int i = 0; i < p.Length; i++) m = Mathf.Max(m, (p[i] - old[i]).magnitude); return m; } }
    float awake, kick;
    Vector3 bottlePos, bottleVel, bottleSpin;
    bool bottleOff;

    /// Contour vu de dessus : côté gauche, coin rond, fond, coin rond, côté droit. s de 0 à 1.
    static Vector2 Curve(float s, float depth, float half)
    {
        // mêmes proportions en haut et en bas : les mailles restent alignées
        const float a = 0.2f, b = 0.3f;
        bool left = s < 0.5f;
        float q = left ? s : 1 - s, r = Corner, x, z;
        if (q < a) { x = half; z = (depth - r) * q / a; }
        else if (q < b) { float k = (q - a) / (b - a) * Mathf.PI / 2; x = half - r + Mathf.Cos(k) * r; z = depth - r + Mathf.Sin(k) * r; }
        else { x = (half - r) * (1 - (q - b) / (0.5f - b)); z = depth; }
        return new Vector2(left ? -x : x, z);
    }

    static int Id(int u, int v) => v * (NU + 1) + u;

    public Cage(Transform parent, Texture net, int side)
    {
        root = new GameObject("Cage").transform;
        root.SetParent(parent, false);
        root.localPosition = new Vector3(0, 0, side * Rink.GoalZ);
        root.localRotation = Quaternion.Euler(0, side > 0 ? 0 : 180, 0);
        frame = new GameObject("Montants").transform;
        frame.SetParent(root, false);

        var k = new MeshKit();
        foreach (int q in new[] { -1, 1 })
        {
            k.Tube(new Vector3(q * X, 0, 0), new Vector3(q * X, H, 0), Tube, C.Red, 16);
            k.Ball(new Vector3(q * X, H, 0), Vector3.one * Tube, C.Red, null, 14);
            k.Tube(new Vector3(q * X, 0, 0), new Vector3(q * X, 0.11f, 0), Tube + 0.004f, C.Blue, 16);
        }
        k.Tube(new Vector3(-X, H, 0), new Vector3(X, H, 0), Tube, C.Red, 16);
        void Rail(float depth, float y, float r, C c)
        {
            const int n = 40;
            for (int i = 0; i < n; i++) { var a = Curve(i / (float)n, depth, X); var b = Curve((i + 1) / (float)n, depth, X); k.Tube(new Vector3(a.x, y, a.y), new Vector3(b.x, y, b.y), r, c, 10); }
        }
        Rail(Top, H, 0.021f, C.White);
        Rail(Deep, 0.03f, 0.028f, C.White);
        for (int i = -1; i <= 1; i += 2) k.Bar(new Vector3(i * 0.3f, 0.03f, Deep), new Vector3(i * 0.3f, H, Top), 0.022f, 0.022f, C.White); // renforts du fond
        k.Bar(new Vector3(0, 0.03f, 0.06f), new Vector3(0, 0.03f, Deep), 0.03f, 0.02f, C.White);
        Mats.Mirror(k.Spawn("Acier", frame, Mats.Shiny).GetComponent<Renderer>());
        // jupe blanche en bas du filet
        var skirt = new MeshKit();
        for (int i = 0; i < 40; i++)
        {
            Vector2 a = Curve(i / 40f, Deep - 0.035f, X - 0.03f), b = Curve((i + 1) / 40f, Deep - 0.035f, X - 0.03f);
            skirt.Quad(new Vector3(a.x, 0.02f, a.y), new Vector3(a.x, 0.2f, a.y - 0.05f * Mathf.Clamp01(a.y)), new Vector3(b.x, 0.2f, b.y - 0.05f * Mathf.Clamp01(b.y)), new Vector3(b.x, 0.02f, b.y), C.White);
        }
        skirt.Spawn("Jupe", frame, Mats.Matte, false);

        // filet : une seule toile, du haut de la barre jusqu'au socle
        int n0 = (NU + 1) * (NV + 1);
        p = new Vector3[n0]; old = new Vector3[n0]; home = new Vector3[n0]; nrm = new Vector3[n0];
        pin = new bool[n0]; lenU = new float[n0]; lenV = new float[n0];
        var uv = new Vector2[n0];
        for (int u = 0; u <= NU; u++)
        {
            float s = u / (float)NU, run = 0;
            Vector2 t = Curve(s, Top, X), d = Curve(s, Deep, X);
            Vector3 hi = new(t.x, H, t.y), lo = new(d.x, 0.03f, d.y), bar = new(t.x, H, 0);
            for (int v = 0; v <= NV; v++)
            {
                int i = Id(u, v);
                float h = v <= TOP ? v / (float)TOP : (v - TOP) / (float)BACK;
                p[i] = v <= TOP ? Vector3.Lerp(bar, hi, h) : Vector3.Lerp(hi, lo, h);
                if (v < TOP) p[i].y -= 0.035f * Mathf.Sin(h * Mathf.PI); // il pend un peu
                pin[i] = v == 0 || v == TOP || v == NV || u == 0 || u == NU;
                if (v > 0) run += (p[i] - p[Id(u, v - 1)]).magnitude;
                uv[i] = new Vector2(s * 66, run * 19);
            }
        }
        for (int v = 0; v <= NV; v++) for (int u = 0; u <= NU; u++)
        {
            int i = Id(u, v);
            if (u < NU) lenU[i] = (p[Id(u + 1, v)] - p[i]).magnitude * 1.035f;
            if (v < NV) lenV[i] = (p[Id(u, v + 1)] - p[i]).magnitude * 1.035f;
        }
        p.CopyTo(old, 0);
        p.CopyTo(home, 0);
        for (int i = 0; i < 90; i++) Cloth(1 / 60f, false, Vector3.zero, Vector3.zero);
        p.CopyTo(home, 0);
        p.CopyTo(old, 0);

        var tri = new int[NU * NV * 6];
        for (int v = 0, o = 0; v < NV; v++) for (int u = 0; u < NU; u++)
        {
            int a = Id(u, v), b = Id(u + 1, v), c = Id(u, v + 1), d = Id(u + 1, v + 1);
            tri[o++] = a; tri[o++] = c; tri[o++] = b; tri[o++] = b; tri[o++] = c; tri[o++] = d;
        }
        for (int i = 0; i < n0; i++) nrm[i] = new Vector3(0, 0.5f, -0.86f);
        mesh = new Mesh { name = "Filet", vertices = p, uv = uv, normals = nrm, triangles = tri };
        mesh.MarkDynamic();
        mesh.bounds = new Bounds(new Vector3(0, 0.6f, 0.5f), new Vector3(3, 2.4f, 2.6f));
        var go = new GameObject("Filet");
        go.transform.SetParent(root, false);
        go.AddComponent<MeshFilter>().sharedMesh = mesh;
        var r = go.AddComponent<MeshRenderer>();
        r.sharedMaterial = Mats.Net(net);
        r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;

        // gourde sur la cage
        var g = new MeshKit();
        g.Surf(16, 14, (u, v) =>
        {
            float t = v, w = t < 0.68f ? 0.036f : t < 0.8f ? Mathf.Lerp(0.036f, 0.022f, (t - 0.68f) / 0.12f) : t < 0.9f ? 0.022f : 0.009f;
            var q = MeshKit.Round(u, w * MeshKit.End(t, 20), w * MeshKit.End(t, 20), 2);
            return new Vector3(q.x, t * 0.22f, q.y);
        }, (_, v) => v > 0.7f ? C.Yellow : v is > 0.25f and < 0.45f ? C.Blue : C.White);
        bottle = g.Spawn("Gourde", root, Mats.Shiny).transform;
        Reset();
    }

    public void Reset()
    {
        bottleOff = false;
        bottlePos = new Vector3(0.28f, H + 0.012f, Top * 0.62f);
        bottleVel = bottleSpin = Vector3.zero;
        bottle.localPosition = bottlePos;
        bottle.localRotation = Quaternion.identity;
    }

    /// Le palet a tapé un montant : la cage, ancrée dans la glace, ne bouge pas ; la gourde peut tomber.
    public void Knock(Vector3 vel, Vector3 at)
    {
        if (at.y > H - 0.12f) Pop(vel * 0.09f);
    }

    void Pop(Vector3 push)
    {
        if (bottleOff) return;
        bottleOff = true;
        bottleVel = new Vector3(push.x + 0.4f, 2.4f + Mathf.Min(1.5f, push.magnitude), Mathf.Max(0.5f, push.z));
        bottleSpin = new Vector3(420, 90, -260);
    }

    /// Fond du filet vu de l'intérieur : distance au tissu (positive = dehors) et direction vers l'extérieur. `at` est dans le repère de la cage.
    static float Skin(Vector3 at, out Vector3 n)
    {
        float t = Mathf.Clamp01(at.y / H), depth = Mathf.Lerp(Deep, Top, t), slope = (Deep - Top) / H;
        float qx = Mathf.Abs(at.x) - (X - Corner), qz = at.z - (depth - Corner), sx = at.x < 0 ? -1 : 1, d;
        if (qx > 0 && qz > 0) { float h = Mathf.Max(1e-4f, Mathf.Sqrt(qx * qx + qz * qz)); d = h - Corner; n = new Vector3(sx * qx / h, slope * qz / h, qz / h); }
        else if (qx > qz) { d = qx - Corner; n = new Vector3(sx, 0, 0); }
        else { d = qz - Corner; n = new Vector3(0, slope, 1); }
        n = n.normalized;
        float up = at.y - (H - 0.03f);
        if (up > d) { d = up; n = Vector3.up; }
        return d;
    }

    Vector3 pushAt, pushN;
    bool pushing;

    /// Le palet contre le filet : la toile le retient comme un ressort très amorti. Rend l'accélération à lui appliquer.
    public bool Hold(ref Vector3 at, ref Vector3 vel, bool inside, float h)
    {
        const float r = 0.038f;
        float d = Skin(at, out var n);
        if (!inside)
        {
            if (at.z < 0.02f || d > r || d < -0.25f) return false;
            // depuis l'extérieur : il enfonce le filet puis repart
            float vn0 = Vector3.Dot(vel, n);
            vel += n * ((2600 * (r - d) - 34 * vn0) * h);
            vel *= Mathf.Exp(-3 * h);
            Touch(at, -n, vel);
            return true;
        }
        d += r;
        if (d <= 0) return false;
        float vn = Vector3.Dot(vel, n);
        // souple au milieu de la toile, presque dur contre le socle, la barre du haut et les montants
        float give = Mathf.Min(1, 0.26f + 2.2f * Mathf.Min(Mathf.Max(0, at.y - 0.06f), Mathf.Min(Mathf.Max(0, H - at.y), Mathf.Max(0, at.z))));
        float hard = 1 / (give * give);
        vel -= n * ((3400 * hard * d + (vn > 0 ? 52 : 90) / give * vn) * h);
        var side = vel - Vector3.Dot(vel, n) * n;
        vel -= side * Mathf.Min(1, 9 * h);
        Touch(at, n, vel);
        return true;
    }

    void Touch(Vector3 at, Vector3 n, Vector3 vel)
    {
        if (vel.sqrMagnitude < 0.25f) return; // palet posé contre le filet : la toile se calme au lieu de vibrer
        pushing = true;
        pushAt = at + n * 0.045f;
        pushN = n;
        // un tir : la toile part avec le palet, puis ondule
        float into = Vector3.Dot(vel, n);
        if (into > 5) kick = Mathf.Min(5, into * 0.22f);
        awake = 3.2f;
        if (n.y > 0.8f || at.y > 0.78f && into > 2) Pop(Vector3.up); // lucarne : la gourde saute
    }

    public void Step(float dt)
    {
        if (dt <= 0) return;
        if (bottleOff)
        {
            bottleVel += Vector3.down * 9.81f * dt;
            bottlePos += bottleVel * dt;
            if (bottlePos.y < 0.036f)
            {
                bottlePos.y = 0.036f;
                bottleVel = new Vector3(bottleVel.x * 0.75f, bottleVel.y < -0.8f ? -bottleVel.y * 0.35f : 0, bottleVel.z * 0.75f);
                bottleSpin *= 0.55f;
                bottle.localRotation = Quaternion.Slerp(bottle.localRotation, Quaternion.Euler(90, bottle.localEulerAngles.y, 0), 0.35f);
            }
            bottle.localPosition = bottlePos;
            bottle.localRotation *= Quaternion.Euler(bottleSpin * dt);
        }
        if (awake <= 0) return;
        if (kick > 0)
        {
            // elle ne s'ajoute qu'une fois, à l'image de l'impact
            for (int i = 0; i < p.Length; i++) if (!pin[i]) old[i] -= pushN * (kick * 0.01f * Mathf.Exp(-(p[i] - pushAt).sqrMagnitude / 0.09f));
            kick = 0;
        }
        awake -= dt;
        int n = Mathf.Max(1, Mathf.CeilToInt(dt / 0.0101f));
        for (int i = 0; i < n; i++) Cloth(dt / n, pushing, pushAt, pushN);
        pushing = false;
        Normals();
        mesh.vertices = p;
        mesh.normals = nrm;
    }

    /// Toile : chaque nœud garde son élan, reste à bonne distance de ses voisins et passe derrière le palet.
    void Cloth(float h, bool push, Vector3 at, Vector3 dir)
    {
        float keep = Mathf.Exp(-1.9f * h), pull = 26 * h * h;
        for (int i = 0; i < p.Length; i++)
        {
            if (pin[i]) continue;
            var was = p[i];
            p[i] += (p[i] - old[i]) * keep + Vector3.down * (2.2f * h * h) + (home[i] - p[i]) * pull;
            old[i] = was;
        }
        for (int k = 0; k < 3; k++)
        {
            for (int v = 1; v < NV; v++) for (int u = 0; u < NU; u++) Tie(Id(u, v), Id(u + 1, v), lenU[Id(u, v)]);
            for (int v = 0; v < NV; v++) for (int u = 1; u < NU; u++) Tie(Id(u, v), Id(u, v + 1), lenV[Id(u, v)]);
            if (!push) continue;
            for (int i = 0; i < p.Length; i++)
            {
                if (pin[i]) continue;
                var d = p[i] - at;
                float behind = Vector3.Dot(d, dir), far = (d - behind * dir).sqrMagnitude;
                if (far > 0.05f || Mathf.Abs(behind) > 0.45f) continue;
                float need = -0.55f * far / 0.05f * 0.3f; // creux arrondi autour du palet
                if (behind < need) p[i] += dir * ((need - behind) * Mathf.Exp(-far / 0.012f));
            }
        }
    }

    void Tie(int a, int b, float len)
    {
        if (pin[a] && pin[b]) return;
        var d = p[b] - p[a];
        float m = d.magnitude;
        if (m <= len || m < 1e-6f) return; // un filet tire, il ne pousse pas
        d *= (m - len) / m;
        if (pin[a]) p[b] -= d;
        else if (pin[b]) p[a] += d;
        else { p[a] += d * 0.5f; p[b] -= d * 0.5f; }
    }

    void Normals()
    {
        for (int v = 0; v <= NV; v++) for (int u = 0; u <= NU; u++)
        {
            var a = p[Id(Mathf.Min(u + 1, NU), v)] - p[Id(Mathf.Max(u - 1, 0), v)];
            var b = p[Id(u, Mathf.Min(v + 1, NV))] - p[Id(u, Mathf.Max(v - 1, 0))];
            var n = Vector3.Cross(b, a);
            nrm[Id(u, v)] = n.sqrMagnitude > 1e-10f ? n.normalized : Vector3.up;
        }
    }
}
