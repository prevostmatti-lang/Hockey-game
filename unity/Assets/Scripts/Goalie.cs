using System.Collections.Generic;
using UnityEngine;

/// Gardien. Postures d'après les fiches Hockey Canada (« Stance » et « Butterfly Mechanics ») :
/// - position de base : patins bien plus larges que les épaules, genoux serrés, jambières couchées à 45° et posées sur la glace,
///   bassin bas, bouclier et mitaine devant soi juste au-dessus des genoux ;
/// - papillon : genoux joints, jambières couchées face au tireur, buste droit, gants devant, palette sur la glace devant l'espace.
/// Mêmes pièces et mêmes nombres que src/goalie.js : garder les deux pareils.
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

    /// But encaissé : il baisse la tête.
    public bool beaten;

    class Leg { public Transform pad; public Limb limb; public int s; public float b, reach; public Vector3 pos, low; public Quaternion rot = Quaternion.identity; }
    readonly Leg L = new() { s = -1 }, R = new() { s = 1 };
    readonly Transform blocker, mitt, shaft, blade;
    Vector3 handL = new(-0.42f, 0.78f, 0.34f), handR = new(0.36f, 0.6f, 0.33f), hips = new(0, 0.47f, -0.24f), heel;
    public float ready = 1; // 0 : palet loin, haut et détendu ; 1 : prêt, bas et large
    public int post; // collé au poteau : +1 à sa droite, -1 à sa gauche
    float lean, pitch = 20, step, breathe, save, twist, sorry, low = 1;
    Leg first; // en se relevant : la jambe qui plante son patin la première

    const float Grip = 0.7f;
    static readonly Vector3 Bulk = new(1.2f, 1.02f, 1.35f); // le plastron sous le maillot
    readonly Vector3[] padShape = Gear.Mesh("jambiere").vertices, bootShape;

    /// Équipement à lui ; maillot, culotte, cou et patins sont ceux du joueur, élargis par les protections.
    public Goalie(Transform parent) : base(parent, "Gardien", Bulk)
    {
        head.localPosition += new Vector3(0, 0.01f, 0.05f);
        (L.limb, R.limb) = (legL, legR);
        foreach (var l in new[] { L, R }) l.pad = Piece("jambiere", body, "pad", l.s < 0);
        blocker = Piece("bouclier", body, "blocker");
        mitt = Piece("mitaine", body, "glove");
        shaft = Bone("Manche");
        blade = Bone("Palette");
        Piece("masque", head, "body");
        Gear.Spawn("visage", head, Mats.Relief("gardien"));
        Gear.Spawn("grille_acier", head, Mats.Steel, false, false);

        // attache d'un habit à un os : élargi autour du membre, `size.y` dans sa longueur
        Matrix4x4 Bind(int bone, Vector3 size, Vector3 axis)
        {
            var q = Quaternion.FromToRotation(Vector3.up, axis);
            return Matrix4x4.Rotate(q) * Matrix4x4.Scale(size) * Matrix4x4.Rotate(Quaternion.Inverse(q)) * Matrix4x4.Translate(-rest[bone]);
        }
        var wear = Gear.Mesh("joueur/habits");
        var binds = System.Array.ConvertAll(rest, p => Matrix4x4.Translate(-p));
        binds[0] = Bind(0, new Vector3(1.04f, 1, 1.25f), Vector3.up);
        binds[1] = Bind(1, Bulk, Vector3.up);
        binds[2] = Bind(2, new Vector3(1.05f, 1, 1.05f), Vector3.up);
        foreach (var (l, k) in new[] { (armL, 3), (armR, 6) })
        {
            binds[k] = Bind(k, new Vector3(1.3f, 1, 1.3f), l.dirA);
            binds[k + 1] = Bind(k + 1, new Vector3(1.25f, 1, 1.25f), l.dirB);
        }
        foreach (var (l, k) in new[] { (legL, 9), (legR, 12) })
        {
            binds[k] = Bind(k, new Vector3(1.25f, 1, 1.25f), l.dirA);
            binds[k + 2] = Bind(k + 2, new Vector3(1.05f, 1, 0.85f), Vector3.up); // pied raccourci : il tient derrière la jambière
        }
        wear.bindposes = binds;
        var boot = new List<Vector3>();
        var (v, w) = (wear.vertices, wear.boneWeights);
        for (int i = 0; i < v.Length; i++) if (w[i].boneIndex0 == 14) boot.Add(binds[14].MultiplyPoint3x4(v[i]));
        bootShape = boot.ToArray();

        Skin(wear, Cloth("maillot"), bones);
        var stick = Gear.Mesh("crosse"); // d'une seule pièce : le talon plie un peu, la palette reste à plat
        Skin(stick, Mats.Relief("gardien"), new[] { shaft, blade });
        Solid(wear, "body", bones);
        Solid(stick, "pad", shaft, blade);
        Pose(0);
        Mirror();
    }

    // ---------- corps solide : ce qu'on voit est ce qui arrête le palet ----------
    class Volume { public Transform t; public string part; public Bounds[] boxes; }
    readonly List<Volume> solids = new();

    Transform Piece(string name, Transform parent, string part, bool flip = false)
    {
        var t = Gear.Spawn(name, parent, Mats.Relief("gardien"), flip);
        solids.Add(new Volume { t = t.GetChild(0), part = part, boxes = Slices(Gear.Mesh(name).vertices) });
        return t;
    }

    /// Volumes d'une pièce souple, os par os ; pour les bras, les tranches suivent le membre.
    void Solid(Mesh mesh, string part, params Transform[] bones)
    {
        var (v, w, bind) = (mesh.vertices, mesh.boneWeights, mesh.bindposes);
        for (int k = 0; k < bones.Length; k++)
        {
            var t = new GameObject("Volume").transform;
            t.SetParent(bones[k], false);
            foreach (var l in new[] { armL, armR })
                if (bones[k] == l.a || bones[k] == l.b) t.localRotation = Quaternion.FromToRotation(Vector3.up, bones[k] == l.a ? l.dirA : l.dirB);
            var back = Quaternion.Inverse(t.localRotation);
            var pts = new List<Vector3>();
            for (int i = 0; i < v.Length; i++) if (w[i].boneIndex0 == k) pts.Add(back * bind[k].MultiplyPoint3x4(v[i]));
            if (pts.Count > 0) solids.Add(new Volume { t = t, part = bones[k] == legL.c || bones[k] == legR.c ? "pad" : part, boxes = Slices(pts) });
        }
    }

    /// Coupe des points en tranches de 8 cm, chacune une boîte.
    static Bounds[] Slices(IEnumerable<Vector3> points)
    {
        var boxes = new Dictionary<int, Bounds>();
        foreach (var p in points)
        {
            int k = Mathf.FloorToInt(p.y / 0.08f);
            if (!boxes.TryGetValue(k, out var b)) b = new Bounds(p, Vector3.zero);
            b.Encapsulate(p);
            boxes[k] = b;
        }
        return new List<Bounds>(boxes.Values).ToArray();
    }

    /// Distance (m) entre un point du monde et son corps, et la partie la plus proche : pad, blocker, glove ou body.
    public float Near(Vector3 at, out string part)
    {
        float best = float.MaxValue;
        part = null;
        foreach (var s in solids)
        {
            var p = s.t.InverseTransformPoint(at);
            foreach (var b in s.boxes)
            {
                Vector3 c = b.center, e = b.extents;
                float x = Mathf.Max(0, Mathf.Abs(p.x - c.x) - e.x), y = Mathf.Max(0, Mathf.Abs(p.y - c.y) - e.y), z = Mathf.Max(0, Mathf.Abs(p.z - c.z) - e.z);
                float d = x * x + y * y + z * z;
                if (d < best) { best = d; part = s.part; }
            }
        }
        return Mathf.Sqrt(best) * root.lossyScale.x;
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
        float five = saveHole == 4 ? Mathf.Lerp(cover[4], 1, save) : cover[4], blockHi = cover[0], gloveHi = cover[1];

        float kneel = Mathf.Max(wantL, wantR);
        if (kneel > 0 && saveHole < 0 && post == 0) first = null;
        else if (first == null && kneel <= 0) first = (Mathf.Abs(go) > 0.01f ? go : look) > 0 ? L : R; // il pousse du côté opposé à là où il va
        low = Follow(low, ready, 4, dt);
        // collé au poteau : la jambière du poteau au sol, l'autre relevée, prête à pousser
        PoseLeg(L, wantL * (post > 0 && saveHole < 2 ? 0.2f : 1), cover[3], five, go, dt);
        PoseLeg(R, wantR * (post < 0 && saveHole < 2 ? 0.2f : 1), cover[2], five, go, dt);
        float down = (Ease(L.b) + Ease(R.b)) * 0.5f, both = Mathf.Min(Ease(L.b), Ease(R.b));

        // bassin et buste : bas et penché debout, redressé au papillon ; il accompagne le geste vers le palet
        float toward = save * Mathf.Clamp(savePoint.x, -0.8f, 0.8f), idle = Mathf.Sin(breathe * 1.7f) * 0.006f;
        var wantHips = Vector3.Lerp(new Vector3(0, Mathf.Lerp(0.84f, 0.74f, low) + idle, Mathf.Lerp(-0.12f, -0.2f, low)), new Vector3(0, 0.5f, -0.13f), down) + new Vector3(toward * 0.22f + (Ease(R.b) - Ease(L.b)) * -0.07f + go * 0.03f, 0, 0);
        hips = Follow(hips, wantHips, 16, dt);
        lean = Follow(lean, toward * -16 - go * 2.4f, 12, dt);
        pitch = Follow(pitch, Mathf.Lerp(Mathf.Lerp(22, 35, low), 14, down), 12, dt);
        twist = Follow(twist, Mathf.Clamp(look * Mathf.Rad2Deg, -25, 25), 8, dt);
        pelvis.position = body.TransformPoint(hips);
        Rot(pelvis, Quaternion.Euler(Mathf.Lerp(Mathf.Lerp(10, 20, low), 2, down), twist * 0.2f, lean * 0.4f));
        Rot(chest, Quaternion.Euler(pitch, twist * 0.35f, lean));
        sorry = Follow(sorry, beaten ? 1 : 0, 3, dt);
        Rot(head, Quaternion.Euler(sorry * 26 + Mathf.Lerp(Mathf.Lerp(2, -2, low), 8, down) + (saveHole >= 2 ? 10 * save : 0), twist * 1.4f + toward * 26, lean * 0.3f));

        foreach (var l in new[] { L, R })
        {
            l.pad.localPosition = l.pos;
            l.pad.localRotation = l.rot;
            Vector3 knee = l.pos + l.rot * new Vector3(0, 0.45f, -0.09f), hip = At(pelvis) + body.InverseTransformDirection(pelvis.rotation * new Vector3(l.s * 0.1f, -0.05f, 0.01f));
            l.limb.a.position = body.TransformPoint(hip);
            Rot(l.limb.a, Quaternion.FromToRotation(l.limb.dirA, knee - hip));
            // patin caché derrière la jambière : debout, lame dans le coin posé sur la glace ; couché, couché avec elle
            float b = Ease(l.b);
            var edge = l.rot * new Vector3(l.s, 1, 0);
            edge = new Vector3(edge.x, edge.y, 0).normalized;
            var turn = Quaternion.Slerp(Frame(edge, Vector3.forward), l.rot * Quaternion.Euler(62, 0, 0), b);
            var ankle = Vector3.Lerp(l.pos + l.low + edge * 0.17f - Vector3.forward * 0.235f, l.pos + l.rot * new Vector3(-l.s * 0.09f, 0.225f, -0.16f), b);
            ankle.y = Mathf.Max(ankle.y, -Tip(bootShape, turn, l.s, Vector3.down).y);
            l.limb.c.position = body.TransformPoint(ankle);
            Rot(l.limb.c, turn);
        }

        // gants : devant soi, à hauteur de hanche ; ils montent pour fermer les lucarnes
        float sway = Mathf.Sin(breathe * 2.3f) * 0.008f;
        var gl = Vector3.Lerp(new Vector3(-0.35f, 0.6f, 0.34f), new Vector3(-0.42f, 0.86f, 0.3f), gloveHi);
        var gr = Vector3.Lerp(new Vector3(0.37f, 0.55f, 0.34f), new Vector3(0.44f, 0.78f, 0.3f), blockHi);
        gl = Vector3.Lerp(gl, new Vector3(Mathf.Lerp(-0.42f, -0.45f, gloveHi), Mathf.Lerp(0.42f, 0.66f, gloveHi), 0.33f), both);
        gr = Vector3.Lerp(gr, new Vector3(Mathf.Lerp(0.42f, 0.5f, blockHi), Mathf.Lerp(0.4f, 0.62f, blockHi), 0.37f), both);
        gl += new Vector3(go * 0.012f, sway, 0);
        gr += new Vector3(go * 0.012f, -sway, 0);
        // mitaine ouverte vers le tireur, doigts vers le haut et l'extérieur, paume devant la main
        var tilt = Quaternion.Euler(Mathf.Lerp(4, -6, gloveHi), 8, Mathf.Lerp(74, 58, gloveHi));
        var palm = tilt * new Vector3(0, 0.07f, 0.055f);
        if (saveHole == 1) gl = Vector3.Lerp(gl, savePoint - palm - tilt * PocketAt, save); // le panier vient au palet
        if (saveHole == 0) gr = Vector3.Lerp(gr, savePoint + new Vector3(0, -0.03f, -0.07f), save);
        handL = Follow(handL, gl, saveHole == 1 ? 26 : 13, dt);
        handR = Follow(handR, gr, saveHole == 0 ? 26 : 13, dt);
        Reach(armL, handL, new Vector3(-0.5f, -1, -0.4f)); // coudes près du corps
        Reach(armR, handR, new Vector3(0.5f, -1, -0.4f));
        handL = At(armL.c);
        handR = At(armR.c);

        mitt.localRotation = tilt;
        mitt.localPosition = handL + palm;

        // crosse : la main la tient en haut de la partie large ; le talon se pose sur la glace, jamais dessous
        var aim = new Vector3(Mathf.Lerp(Mathf.Lerp(0.24f, 0.18f, five), 0.04f, down) + (saveHole == 4 ? save * (savePoint.x + 0.1f) : toward * 0.35f), Mathf.Lerp(0.16f, 0.03f, five), Mathf.Lerp(0.52f, 0.6f, down)); // il pousse : sa crosse décolle de la glace, le palet passe dessous
        float drop = handR.y - aim.y;
        Vector3 flat = new Vector3(aim.x - handR.x, 0, aim.z - handR.z).normalized, spot;
        float grip = Mathf.Clamp(drop / 0.87f, Grip, 0.95f); // main plus haute : le manche coulisse, la palette reste sur la glace
        if (drop < grip * 0.985f) spot = new Vector3(handR.x, aim.y, handR.z) + flat * Mathf.Sqrt(grip * grip - drop * drop);
        else spot = handR + (aim - handR).normalized * grip; // main très haute : la palette quitte la glace
        heel = spot;
        var dir = (handR - heel).normalized;
        // bouclier dans l'axe de l'avant-bras, haut rentré vers le corps, la planche parallèle au manche : il passe derrière sans la traverser
        var up = Vector3.Slerp((At(armR.b) - handR).normalized, new Vector3(-0.7f, 1, 0).normalized, 0.45f);
        var face = Vector3.ProjectOnPlane(new Vector3(0.12f, 0, 1), dir);
        blocker.localPosition = handR;
        blocker.localRotation = Frame(Vector3.ProjectOnPlane(up, face), face);
        shaft.localPosition = heel - Vector3.up * 0.012f;
        shaft.localRotation = Frame(dir, Vector3.forward);
        blade.localPosition = new Vector3(heel.x, Mathf.Max(0, heel.y - 0.03f), heel.z);
        blade.localRotation = Quaternion.Euler(0, Mathf.Lerp(6, 0, down), 0);
    }

    void PoseLeg(Leg l, float want, float side, float five, float go, float dt)
    {
        bool trail = l.s * go < 0; // jambe qui pousse
        var other = l == L ? R : L;
        // il descend vite (en glissade, la jambe qui pousse se couche après) et se relève un genou après l'autre
        float w = want > l.b ? (trail && Mathf.Abs(go) > 0.4f && saveHole < 0 ? 3 : 5.2f) : first != null && first != l && other.b > 0.45f ? 0 : 2.8f;
        l.b = dt <= 0 ? want : Mathf.MoveTowards(l.b, want, dt * w);
        l.reach = Follow(l.reach, saveHole >= 2 && Mathf.Sign(savePoint.x) == l.s ? save : 0, 14, dt);
        float b = Ease(l.b);
        // déplacement : la jambe arrière se tend et pousse, puis se ramène ; l'autre porte le poids
        float u = Mathf.Repeat(step, 1) * Mathf.PI * 2, amp = Mathf.Clamp01(Mathf.Abs(go) / 0.9f), push = amp * (0.5f - 0.5f * Mathf.Cos(u));
        float hop = l.s * push * (trail ? 0.28f : -0.08f), up = amp * Mathf.Max(0, Mathf.Sin(u + (trail ? 2.8f : 0))) * 0.015f;
        var foot = new Vector3(l.s * Mathf.Lerp(0.34f, 0.46f, low) + hop, 0.1f, -0.02f); // toujours d'aplomb : pour fermer un côté, il s'y décale en entier
        var top = new Vector3(l.s * Mathf.Lerp(0.22f, 0.15f, five) + hop * 0.35f, Mathf.Lerp(0.75f, 0.71f, low), Mathf.Lerp(0.1f, 0.17f, low)); // tibias presque droits, genoux proches
        var stand = Frame(top - foot, new Vector3(l.s * 0.16f, 0, 1));
        // papillon : jambière couchée, face au tireur ; la droite passe un peu devant la gauche au milieu
        float far = Mathf.Lerp(0.72f, 0.8f, side) + l.reach * Mathf.Clamp(Mathf.Abs(savePoint.x) - 0.6f, 0, 0.18f), gap = Mathf.Lerp(0.12f, -0.02f, five);
        var toe = new Vector3(l.s * (far + gap), 0, 0);
        var lie = Frame(new Vector3(-l.s, 0, l.s > 0 ? 0.2f : 0.15f), new Vector3(0, 0.13f, 1));
        l.pos = Vector3.Lerp(foot, toe, b);
        l.rot = Quaternion.Slerp(stand, lie, b);
        // le point le plus bas de la jambière touche la glace, quelle que soit la posture
        l.low = Tip(padShape, l.rot, l.s, Vector3.down);
        l.pos.y = up * (1 - b) - l.low.y;
        // les genoux se touchent mais ne se traversent pas
        float inner = l.s * (l.pos + Tip(padShape, l.rot, l.s, Vector3.left * l.s)).x, limit = Mathf.Lerp(0.001f, -0.1f, Mathf.InverseLerp(0.8f, 1, b));
        if (inner < limit) l.pos.x += l.s * (limit - inner);
    }

    /// Point d'une pièce (miroir pour la gauche) le plus loin dans une direction, une fois tournée.
    static Vector3 Tip(Vector3[] shape, Quaternion rot, float s, Vector3 dir)
    {
        var d = Quaternion.Inverse(rot) * dir;
        d.x *= s;
        float best = float.MinValue;
        var at = Vector3.zero;
        foreach (var v in shape)
        {
            float k = v.x * d.x + v.y * d.y + v.z * d.z;
            if (k > best) { best = k; at = v; }
        }
        return rot * new Vector3(at.x * s, at.y, at.z);
    }

    /// Fond du panier de la mitaine, dans son repère (le palet y reste quand il l'attrape).
    static readonly Vector3 PocketAt = new(0.048f, 0.127f, -0.016f);
    public Vector3 Pocket => mitt.TransformPoint(PocketAt);
}
