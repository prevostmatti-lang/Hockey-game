using UnityEngine;
using C = MeshKit.C;

/// Gardien. Postures d'après les fiches Hockey Canada (« Stance » et « Butterfly Mechanics ») :
/// - position de base : genoux fléchis, tibias et dos inclinés pareil, patins un peu plus larges que les épaules, gants devant soi ;
/// - papillon : genoux joints, jambières couchées face au tireur, buste droit, gants devant, palette sur la glace devant l'espace.
/// Repère : +z vers le tireur, +x à sa droite (bouclier et crosse), -x à sa gauche (mitaine).
public class Goalie : Rig
{
    /// Un trou fermé vaut 1, ouvert 0. Vu du tireur : haut gauche, haut droit, bas gauche, bas droit, entre les jambières.
    public readonly float[] cover = { 1, 1, 1, 1, 1 };
    /// Papillon, jambe par jambe (0 debout, 1 au sol) : ce que le jeu demande.
    public float wantL, wantR;
    /// Vitesse latérale dans son repère (m/s, + vers sa droite).
    public float slide;
    /// Point à arrêter, dans son repère, et le trou visé (-1 : aucun).
    public Vector3 savePoint;
    public int saveHole = -1;
    /// Direction du palet, pour le regard (radians).
    public float look;

    class Leg { public Transform pad, boot, thigh; public int s; public float b, reach; public Vector3 pos; public Quaternion rot = Quaternion.identity; }
    readonly Leg L = new() { s = -1 }, R = new() { s = 1 };
    readonly Transform blocker, mitt, shaft, blade, foreL, foreR;
    Vector3 handL = new(-0.42f, 0.78f, 0.34f), handR = new(0.36f, 0.6f, 0.33f), hips = new(0, 0.6f, -0.2f), heel;
    float lean, pitch = 18, step, breathe, save, twist;

    const float PadLen = 0.86f, Grip = 0.7f;

    public Goalie(Transform parent, string team) : base(parent, "goalie", team, "Gardien", false)
    {
        var gear = Mats.Cloth(Resources.Load<Texture2D>("Art/gear-" + team));
        C main = team == "blue" ? C.Blue : C.Red, trim = team == "blue" ? C.Navy : C.Wine;
        foreach (var l in new[] { L, R })
        {
            l.pad = Pad(l.s, gear);
            l.boot = Boot();
            l.thigh = Thigh(trim);
        }
        blocker = Blocker(gear, main);
        mitt = Mitt(gear, main);
        shaft = Shaft(gear, main);
        blade = Blade();
        foreL = Fore(main);
        foreR = Fore(main);
        Mask(main);
        var k = new MeshKit();
        k.Ball(new Vector3(0, 0, 0.02f), new Vector3(0.2f, 0.17f, 0.17f), trim, null, 18); // culotte
        var p = k.Spawn("Culotte", pelvis, Mats.Matte).transform;
        p.localPosition = new Vector3(0, -0.06f, 0);
        Pose(0);
    }

    // ---------- équipement ----------
    static Vector2 Sheet(float x, float y, float w, float h, float u, float v) => new((x + u * w) / 1024f, 1 - (y + (1 - v) * h) / 1024f);
    static readonly Vector2 Plain = new(0.93f, 0.8f); // blanc uni de la planche

    Transform Part(MeshKit k, string name, Material m)
    {
        var t = k.Spawn(name, body, m).transform;
        return t;
    }

    static float Keys(float x, params float[] k)
    {
        for (int i = 2; i < k.Length; i += 2) if (x <= k[i]) return Mathf.SmoothStep(k[i - 1], k[i + 1], Mathf.InverseLerp(k[i - 2], k[i], x));
        return k[^1];
    }

    /// Jambière : une planche plate, un peu cintrée au pied et au genou. Origine au milieu du bas, +y vers la cuisse, +z face au tireur.
    Transform Pad(int s, Material gear)
    {
        var g = new MeshKit();
        g.Surf(28, 26, (u, v) =>
        {
            float t = MeshKit.Tight(v), y = t * PadLen, e = MeshKit.End(t, 14);
            var r = MeshKit.Round(u, Keys(t, 0, 0.118f, 0.14f, 0.136f, 0.4f, 0.142f, 0.7f, 0.146f, 1, 0.128f) * e, 0.05f * Mathf.Lerp(0.35f, 1, e), 5);
            float curve = 0.055f * Mathf.Pow(Mathf.Max(0, 1 - y / 0.17f), 2) + 0.045f * Mathf.Pow(Mathf.Max(0, (y - 0.52f) / 0.34f), 2);
            return new Vector3(r.x, y, r.y + curve);
        }, (_, _) => C.White, (p, n) => n.z < -0.3f ? Plain : Sheet(6, 6, 320, 980, Mathf.Clamp01(0.5f - s * p.x / 0.292f), Mathf.Clamp01(p.y / PadLen)));
        var t = Part(g, "Jambière", gear);
        // derrière : mollet, sangles, appui du genou
        var k = new MeshKit();
        k.Surf(14, 6, (u, v) => { var r = MeshKit.Round(u, Mathf.Lerp(0.062f, 0.085f, v), Mathf.Lerp(0.062f, 0.08f, v), 2); return new Vector3(r.x, 0.06f + v * 0.44f, r.y - 0.1f); }, (_, _) => C.Dark);
        foreach (float y in new[] { 0.14f, 0.27f, 0.4f }) k.Surf(16, 3, (u, v) => { var r = MeshKit.Round(u, 0.098f, 0.1f, 3); return new Vector3(r.x, y + v * 0.026f, r.y - 0.075f); }, (_, _) => C.Grey);
        k.Box(new Vector3(-s * 0.075f, 0.45f, -0.085f), new Vector3(0.09f, 0.15f, 0.08f), C.White);
        k.Spawn("Sangles", t, Mats.Matte);
        return t;
    }

    /// Patin de gardien : coque blanche basse, lame longue et plate. Origine à la cheville, +z vers la pointe.
    Transform Boot()
    {
        var k = new MeshKit();
        k.Surf(16, 14, (u, v) =>
        {
            float t = MeshKit.Tight(v), z = Mathf.Lerp(-0.12f, 0.19f, t), e = MeshKit.End(t, 4), hgt = Keys(t, 0, 0.055f, 0.35f, 0.06f, 0.6f, 0.042f, 1, 0.034f);
            var r = MeshKit.Round(u, 0.048f * e, hgt * e, 3);
            return new Vector3(r.x, r.y - 0.075f + hgt, z);
        }, (u, v) => u > 0.5f ? C.White : C.Dark);
        k.Surf(14, 5, (u, v) => { var r = MeshKit.Round(u, 0.05f, 0.058f, 2.4f); return new Vector3(r.x, -0.02f + v * 0.12f, r.y - 0.045f); }, (_, _) => C.Dark);
        k.Box(new Vector3(0, -0.085f, 0.03f), new Vector3(0.05f, 0.022f, 0.27f), C.White);
        k.Box(new Vector3(0, -0.104f, 0.03f), new Vector3(0.007f, 0.022f, 0.3f), C.Steel);
        return Part(k, "Patin", Mats.Shiny);
    }

    Transform Thigh(C trim)
    {
        // longueur 1 le long de +y : étirée ensuite entre la hanche et le genou
        var k = new MeshKit();
        k.Surf(16, 8, (u, v) => { var r = MeshKit.Round(u, Mathf.Lerp(0.135f, 0.108f, v) * MeshKit.End(v, 6), Mathf.Lerp(0.14f, 0.115f, v) * MeshKit.End(v, 6), 2.4f); return new Vector3(r.x, v * 1.1f - 0.05f, r.y); }, (_, v) => v is > 0.7f and < 0.8f ? C.White : trim);
        return Part(k, "Cuisse", Mats.Matte);
    }

    /// Bouclier : planche verticale devant la main droite. Origine dans la main, +y vers le coude, +z face au tireur.
    Transform Blocker(Material gear, C main)
    {
        var g = new MeshKit();
        g.Surf(26, 18, (u, v) =>
        {
            float t = MeshKit.Tight(v), y = Mathf.Lerp(-0.165f, 0.235f, t), e = MeshKit.End(t, 12);
            var r = MeshKit.Round(u, 0.108f * e, 0.019f, 7);
            return new Vector3(r.x, y, r.y + 0.07f - 0.05f * Mathf.Pow(Mathf.Max(0, (y - 0.08f) / 0.155f), 2));
        }, (_, _) => C.White, (p, n) => n.z < -0.3f ? Plain : Sheet(342, 6, 260, 480, Mathf.Clamp01(p.x / 0.216f + 0.5f), Mathf.InverseLerp(-0.165f, 0.235f, p.y)));
        var t = Part(g, "Bouclier", gear);
        var k = new MeshKit();
        k.Ball(new Vector3(0, -0.01f, 0.01f), new Vector3(0.052f, 0.056f, 0.05f), C.White);
        for (int i = 0; i < 4; i++) k.Ball(new Vector3(-0.045f + i * 0.026f, -0.03f, -0.028f), new Vector3(0.0145f, 0.032f, 0.026f), C.White, null, 10);
        k.Surf(14, 5, (u, v) => { var r = MeshKit.Round(u, 0.062f + 0.014f * v, 0.056f + 0.012f * v, 2.6f); return new Vector3(r.x, 0.03f + v * 0.15f, r.y); }, (_, v) => v > 0.75f ? main : C.White);
        k.Spawn("Main droite", t, Mats.Matte);
        return t;
    }

    /// Mitaine ouverte face au tireur : poche creuse, panier lacé en haut, manchette. Origine dans la main, +y vers les doigts, +z face au tireur.
    Transform Mitt(Material gear, C main)
    {
        var g = new MeshKit();
        float[] rr = { 0, 0.3f, 0.6f, 0.8f, 0.93f, 1, 0.99f, 0.86f, 0.55f, 0 }, zz = { -0.052f, -0.047f, -0.026f, 0.004f, 0.036f, 0.026f, -0.012f, -0.062f, -0.09f, -0.098f };
        Vector2 Prof(float v) { float x = v * 9; int i = Mathf.Min(8, (int)x); float q = Mathf.SmoothStep(0, 1, x - i) * 0.35f + (x - i) * 0.65f; return new Vector2(Mathf.Lerp(rr[i], rr[i + 1], q), Mathf.Lerp(zz[i], zz[i + 1], q)); }
        g.Surf(30, 27, (u, v) =>
        {
            var p = Prof(v);
            float a = u * Mathf.PI * 2, c = Mathf.Cos(a), s = Mathf.Sin(a);
            float w = 0.158f + 0.012f * s, h = s > 0 ? 0.185f : 0.15f; // plus haute que large, doigts en haut
            float nib = 1 + 0.07f * Mathf.Exp(-Mathf.Pow((a - 0.95f) / 0.28f, 2)); // pouce, côté corps
            return new Vector3(c * w * p.x * nib, 0.05f + s * h * p.x * nib, p.y);
        }, (_, _) => C.White, (p, n) => n.z < -0.05f ? Plain : Sheet(342, 506, 470, 480, Mathf.Clamp01(p.x / 0.35f + 0.5f), Mathf.InverseLerp(-0.115f, 0.245f, p.y)));
        var t = Part(g, "Mitaine", gear);
        var k = new MeshKit();
        k.Surf(20, 8, (u, v) => { float q = MeshKit.Tight(v), e = MeshKit.End(q, 8); var r = MeshKit.Round(u, Mathf.Lerp(0.098f, 0.088f, q) * e, 0.05f * e, 4); return new Vector3(r.x, -0.2f + q * 0.14f, r.y - 0.02f); }, (_, v) => v is > 0.35f and < 0.6f ? main : C.White);
        k.Spawn("Manchette", t, Mats.Matte);
        return t;
    }

    /// Crosse, de la glace (origine au talon) vers la main (+y) : partie large, manche fin, embout.
    Transform Shaft(Material gear, C main)
    {
        var g = new MeshKit();
        g.Surf(20, 6, (u, v) => { var r = MeshKit.Round(u, Mathf.Lerp(0.047f, 0.044f, v), 0.0125f, 6); return new Vector3(r.x, Mathf.Lerp(0.02f, 0.68f, v), r.y); }, (_, _) => C.White, (p, n) => Sheet(618, 6, 100, 660, Mathf.Clamp01(p.x / 0.094f + 0.5f), Mathf.InverseLerp(0.02f, 0.68f, p.y)));
        var t = Part(g, "Crosse", gear);
        var k = new MeshKit();
        k.Surf(12, 4, (u, v) => { var r = MeshKit.Round(u, Mathf.Lerp(0.044f, 0.0155f, Mathf.Min(1, v * 4)), 0.0115f, 5); return new Vector3(r.x, Mathf.Lerp(0.675f, 1.24f, v), r.y); }, (_, _) => main);
        k.Bar(new Vector3(0, 1.16f, 0), new Vector3(0, 1.26f, 0), 0.036f, 0.03f, C.White);
        k.Ball(new Vector3(0, 1.265f, 0), new Vector3(0.024f, 0.016f, 0.02f), C.White, null, 10);
        k.Spawn("Manche", t, Mats.Shiny);
        return t;
    }

    /// Palette : posée à plat sur la glace, du talon vers -x. Ruban blanc, légère courbe.
    Transform Blade()
    {
        var k = new MeshKit();
        k.Surf(14, 20, (u, v) =>
        {
            float t = MeshKit.Tight(v), e = MeshKit.End(t, 7), x = Mathf.Lerp(0.05f, -0.36f, t);
            var r = MeshKit.Round(u, 0.013f * Mathf.Lerp(0.5f, 1, e), 0.044f * Mathf.Lerp(0.25f, 1, e), 5);
            return new Vector3(x, 0.046f * (1 + 0.1f * t) + r.y * (1 + 0.1f * t), r.x + 0.022f * t * t);
        }, (_, v) => v < 0.28f ? C.Dark : C.White);
        return Part(k, "Palette", Mats.Shiny);
    }

    Transform Fore(C main)
    {
        var k = new MeshKit();
        k.Surf(14, 6, (u, v) => { var r = MeshKit.Round(u, Mathf.Lerp(0.088f, 0.07f, v) * MeshKit.End(v, 6), Mathf.Lerp(0.088f, 0.066f, v) * MeshKit.End(v, 6), 2.2f); return new Vector3(r.x, v * 1.05f - 0.03f, r.y); }, (_, _) => main);
        return Part(k, "Avant-bras", Mats.Matte);
    }

    /// Masque : coque, menton avancé, grille en acier, visage derrière.
    void Mask(C main)
    {
        var k = new MeshKit();
        Vector3 Shell(float u, float v, float k2)
        {
            float a = (u - 0.25f) * Mathf.PI * 2, e = v * Mathf.PI, ce = Mathf.Cos(e), se = Mathf.Sin(e); // a = 0 devant
            float low = Mathf.Max(0, -ce);
            float x = Mathf.Sin(a) * se * (0.121f - 0.034f * low), y = ce * (ce > 0 ? 0.135f : 0.165f), z = Mathf.Cos(a) * se * (0.142f + 0.02f * low * Mathf.Max(0, Mathf.Cos(a)));
            return new Vector3(x * k2, y * k2 + 0.13f, z * k2 + 0.035f);
        }
        bool Hole(float u, float v) { float a = Mathf.Abs((u - 0.25f) * 360); return v is > 0.4f and < 0.68f && a < 47 - 26 * Mathf.Abs(v - 0.53f) / 0.14f * 0.5f; }
        k.Surf(48, 30, (u, v) => Shell(u, v, 1), (u, v) =>
        {
            if (Hole(u, v)) return null;
            float a = Mathf.Abs((u - 0.25f) * 360);
            if (a > 180) a = 360 - a;
            if (v < 0.4f && a < 9) return C.Fire;
            if (v < 0.36f - 0.1f * Mathf.Cos(a * Mathf.Deg2Rad * 3)) return main;
            if (a is > 62 and < 72 && v is > 0.35f and < 0.75f) return main;
            return v > 0.93f ? C.Dark : C.White;
        });
        k.Surf(30, 16, (u, v) => Shell(u, v, 0.93f), (u, v) => Mathf.Abs((u - 0.25f) * 360) < 70 && v is > 0.3f and < 0.8f ? null : C.Black);
        // visage
        k.Ball(new Vector3(0, 0.115f, 0.03f), new Vector3(0.084f, 0.115f, 0.098f), C.Skin, null, 20);
        k.Ball(new Vector3(0, 0.102f, 0.132f), new Vector3(0.014f, 0.022f, 0.014f), C.Skin, null, 10);
        foreach (int s in new[] { -1, 1 })
        {
            k.Ball(new Vector3(s * 0.032f, 0.128f, 0.113f), new Vector3(0.0165f, 0.0095f, 0.009f), C.White, null, 10);
            k.Ball(new Vector3(s * 0.031f, 0.128f, 0.12f), new Vector3(0.0075f, 0.0085f, 0.004f), C.Black, null, 8);
            k.Ball(new Vector3(s * 0.033f, 0.148f, 0.113f), new Vector3(0.021f, 0.0045f, 0.008f), C.Dark, Quaternion.Euler(0, 0, s * 8), 8);
        }
        k.Surf(14, 3, (u, v) => { var r = MeshKit.Round(u, 0.07f, 0.075f, 2); return new Vector3(r.x, -0.09f + v * 0.14f, r.y + 0.005f); }, (_, _) => C.Dark); // cou
        k.Spawn("Masque", head, Mats.Shiny);
        // grille : barreaux ronds qui suivent la coque
        var w = new MeshKit();
        void Wire(System.Func<float, (float, float)> f, float r)
        {
            const int n = 8;
            for (int i = 0; i < n; i++) { var (u0, v0) = f(i / (float)n); var (u1, v1) = f((i + 1) / (float)n); w.Tube(Shell(u0, v0, 1.035f), Shell(u1, v1, 1.035f), r, C.Steel, 6); }
        }
        foreach (float v in new[] { 0.395f, 0.44f, 0.535f, 0.585f, 0.635f, 0.685f }) Wire(q => (0.25f + Mathf.Lerp(-1, 1, q) * (48 - 13 * Mathf.Abs(v - 0.53f) / 0.14f) / 360, v), v is 0.395f or 0.685f ? 0.0042f : 0.0032f);
        foreach (float a in new[] { -44f, -29, -14.5f, 0, 14.5f, 29, 44 }) Wire(q => (0.25f + a / 360, Mathf.Lerp(0.395f, 0.685f, q)), Mathf.Abs(a) > 40 ? 0.0042f : 0.003f);
        w.Spawn("Grille", head, Mats.Shiny, false);
    }

    // ---------- postures ----------
    static Quaternion Frame(Vector3 along, Vector3 face)
    {
        along = along.normalized;
        return Quaternion.LookRotation(Vector3.ProjectOnPlane(face, along), along);
    }

    public void Pose(float dt)
    {
        breathe += dt;
        float go = Mathf.Clamp(slide, -3, 3);
        step += dt * (Mathf.Abs(go) > 0.15f ? 2.1f : 0);
        save = Follow(save, saveHole >= 0 ? 1 : 0, saveHole >= 0 ? 15 : 5, dt);
        float five = cover[4], blockHi = cover[0], gloveHi = cover[1];

        PoseLeg(L, wantL, cover[3], five, go, dt);
        PoseLeg(R, wantR, cover[2], five, go, dt);
        float down = (Ease(L.b) + Ease(R.b)) * 0.5f, both = Mathf.Min(Ease(L.b), Ease(R.b));

        // bassin et buste : bas et penché debout, redressé au papillon ; il accompagne le geste vers le palet
        float toward = save * Mathf.Clamp(savePoint.x, -0.8f, 0.8f), idle = Mathf.Sin(breathe * 1.7f) * 0.006f;
        var wantHips = Vector3.Lerp(new Vector3(0, 0.6f + idle, -0.2f), new Vector3(0, 0.43f, -0.15f), down) + new Vector3(toward * 0.22f + (Ease(R.b) - Ease(L.b)) * -0.07f + go * 0.012f, 0, 0);
        hips = Follow(hips, wantHips, 16, dt);
        lean = Follow(lean, toward * -16 - go * 2.4f, 12, dt);
        pitch = Follow(pitch, Mathf.Lerp(18, 3, down), 12, dt);
        twist = Follow(twist, Mathf.Clamp(look * Mathf.Rad2Deg, -25, 25), 8, dt);
        pelvis.position = body.TransformPoint(hips);
        Rot(pelvis, Quaternion.Euler(Mathf.Lerp(8, -4, down), twist * 0.2f, lean * 0.4f));
        Rot(chest, Quaternion.Euler(pitch, twist * 0.35f, lean));
        Rot(head, Quaternion.Euler(Mathf.Lerp(10, 8, down) + (saveHole >= 2 ? 10 * save : 0), twist * 1.4f + toward * 26, lean * 0.3f));

        foreach (var l in new[] { L, R })
        {
            l.pad.localPosition = l.pos;
            l.pad.localRotation = l.rot;
            Vector3 knee = l.pos + l.rot * new Vector3(0, 0.47f, -0.09f), hip = At(pelvis) + body.InverseTransformDirection(pelvis.rotation * new Vector3(l.s * 0.095f, -0.05f, 0.01f));
            l.thigh.localPosition = hip;
            l.thigh.localRotation = Frame(knee - hip, Vector3.forward);
            l.thigh.localScale = new Vector3(1, (knee - hip).magnitude, 1);
            // debout la lame est à plat sur la glace ; couché, la pointe s'étire derrière la jambière
            float b = Ease(l.b);
            var ankle = l.pos + l.rot * new Vector3(0, Mathf.Lerp(0.065f, 0.05f, b), -0.085f);
            if (b < 0.5f) ankle.y = Mathf.Lerp(0.115f, ankle.y, b * 2);
            l.boot.localPosition = ankle;
            l.boot.localRotation = Quaternion.Slerp(Quaternion.Euler(0, l.s * 14, -l.s * 6), l.rot * Quaternion.Euler(62, 0, 0), b);
        }

        // gants : devant soi, à hauteur de hanche ; ils montent pour fermer les lucarnes
        float sway = Mathf.Sin(breathe * 2.3f) * 0.008f;
        var gl = Vector3.Lerp(new Vector3(-0.36f, 0.62f, 0.33f), new Vector3(-0.5f, 0.9f, 0.31f), gloveHi);
        var gr = Vector3.Lerp(new Vector3(0.3f, 0.56f, 0.34f), new Vector3(0.47f, 0.67f, 0.3f), blockHi);
        gl = Vector3.Lerp(gl, new Vector3(-0.44f, Mathf.Lerp(0.46f, 0.72f, gloveHi), 0.33f), both);
        gr = Vector3.Lerp(gr, new Vector3(0.4f, Mathf.Lerp(0.42f, 0.55f, blockHi), 0.33f), both);
        gl += new Vector3(go * 0.012f, sway, 0);
        gr += new Vector3(go * 0.012f, -sway, 0);
        if (saveHole == 1) gl = Vector3.Lerp(gl, savePoint + new Vector3(0, -0.05f, 0.03f), save);
        if (saveHole == 0) gr = Vector3.Lerp(gr, savePoint + new Vector3(0, -0.03f, -0.07f), save);
        handL = Follow(handL, gl, saveHole == 1 ? 26 : 13, dt);
        handR = Follow(handR, gr, saveHole == 0 ? 26 : 13, dt);
        Reach(armL, handL, new Vector3(-0.75f, -0.85f, -0.35f));
        Reach(armR, handR, new Vector3(0.75f, -0.85f, -0.35f));
        handL = Hold(armL, foreL);
        handR = Hold(armR, foreR);

        // mitaine ouverte vers le tireur, doigts vers le haut et l'extérieur ; bouclier le long de l'avant-bras
        mitt.localPosition = handL;
        mitt.localRotation = Quaternion.Euler(Mathf.Lerp(4, -8, gloveHi), 8, Mathf.Lerp(34, 14, gloveHi));
        var up = Vector3.Slerp((At(armR.b) - handR).normalized, Vector3.up, 0.45f);
        blocker.localPosition = handR;
        blocker.localRotation = Frame(up, new Vector3(0.12f, 0, 1));

        // crosse : la main la tient en haut de la partie large ; le talon se pose sur la glace, jamais dessous
        float five0 = Mathf.Lerp(0.3f, 0.1f, five);
        var aim = new Vector3(five0 + (saveHole == 4 ? save * (savePoint.x + 0.1f) : toward * 0.35f), 0.03f, Mathf.Lerp(0.56f, 0.6f, down));
        float drop = handR.y - aim.y;
        Vector3 flat = new Vector3(aim.x - handR.x, 0, aim.z - handR.z).normalized, spot;
        if (drop < Grip * 0.985f) spot = new Vector3(handR.x, aim.y, handR.z) + flat * Mathf.Sqrt(Grip * Grip - drop * drop);
        else spot = handR + (new Vector3(aim.x, aim.y, aim.z) - handR).normalized * Grip; // main très haute : la palette quitte la glace
        heel = spot;
        var dir = (handR - heel).normalized;
        shaft.localPosition = heel - Vector3.up * 0.012f;
        shaft.localRotation = Frame(dir, Vector3.forward);
        blade.localPosition = new Vector3(heel.x, Mathf.Max(0, heel.y - 0.03f), heel.z);
        blade.localRotation = Quaternion.Euler(0, Mathf.Lerp(6, 0, down), 0);
    }

    Vector3 Hold(Limb a, Transform fore)
    {
        Vector3 e = At(a.b), h = At(a.c);
        fore.localPosition = e;
        fore.localRotation = Frame(h - e, Vector3.forward);
        fore.localScale = new Vector3(1, (h - e).magnitude * 0.9f, 1);
        return h;
    }

    void PoseLeg(Leg l, float want, float side, float five, float go, float dt)
    {
        l.b = dt <= 0 ? want : Mathf.MoveTowards(l.b, want, dt * (want > l.b ? 5.2f : 2.2f)); // descendre vite, se relever plus lentement
        l.reach = Follow(l.reach, saveHole >= 2 && Mathf.Sign(savePoint.x) == l.s ? save : 0, 14, dt);
        float b = Ease(l.b);
        // déplacement : la jambe de tête s'écarte, l'autre pousse puis se ramène
        float w = Mathf.Repeat(step + (l.s * go > 0 ? 0 : 0.42f), 1), amp = Mathf.Clamp01(Mathf.Abs(go) / 1.6f);
        float hop = amp * Mathf.Sin(w * Mathf.PI * 2) * 0.075f, up = amp * Mathf.Max(0, Mathf.Sin(w * Mathf.PI * 2 + 0.8f)) * 0.018f;
        var foot = new Vector3(l.s * Mathf.Lerp(0.27f, 0.385f, side) + Mathf.Sign(go) * hop, 0.05f + up, 0.03f);
        var top = new Vector3(l.s * Mathf.Lerp(0.27f, 0.125f, five) + Mathf.Sign(go) * hop * 0.3f, 0.8f, 0.34f);
        var stand = Frame(top - foot, new Vector3(l.s * 0.16f, 0, 1));
        // papillon : jambière couchée, face au tireur ; la droite passe un peu devant la gauche au milieu
        float far = Mathf.Lerp(0.72f, 0.8f, side) + l.reach * Mathf.Clamp(Mathf.Abs(savePoint.x) - 0.6f, 0, 0.18f), gap = Mathf.Lerp(0.12f, -0.02f, five);
        var toe = new Vector3(l.s * (far + gap), 0.147f, 0.0f);
        var lie = Frame(new Vector3(-l.s, 0.02f, l.s > 0 ? 0.2f : 0.15f), new Vector3(0, 0.13f, 1));
        l.pos = Vector3.Lerp(foot, toe, b) + Vector3.up * Mathf.Sin(b * Mathf.PI) * 0.03f;
        l.rot = Quaternion.Slerp(stand, lie, b);
    }

    /// Centre de la mitaine (le palet y reste quand il l'attrape).
    public Vector3 Pocket => mitt.TransformPoint(new Vector3(0, 0.05f, 0.0f));
}
