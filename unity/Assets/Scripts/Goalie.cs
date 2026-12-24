using UnityEngine;

/// Gardien. Postures d'après les fiches Hockey Canada (« Stance » et « Butterfly Mechanics ») :
/// - position de base : patins bien plus larges que les épaules, genoux serrés, bassin bas, gants devant soi à hauteur de taille ;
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
    readonly Transform blocker, mitt, shaft, blade;
    Vector3 handL = new(-0.42f, 0.78f, 0.34f), handR = new(0.36f, 0.6f, 0.33f), hips = new(0, 0.55f, -0.2f), heel;
    float lean, pitch = 18, step, breathe, save, twist;

    const float PadLen = 0.86f, Grip = 0.7f;

    /// Tout l'équipement et le maillot viennent de Blender (Gear) ; ici on ne fait que les placer.
    public Goalie(Transform parent) : base(parent, "goalie", null, "Gardien", false)
    {
        var gear = Mats.Relief("gardien");
        foreach (var l in new[] { L, R })
        {
            l.pad = Gear.Spawn("jambiere", body, gear, l.s < 0);
            l.boot = Gear.Spawn("patin", body, gear, l.s < 0);
            l.thigh = Gear.Spawn("cuisse", body, gear, l.s < 0);
        }
        blocker = Gear.Spawn("bouclier", body, gear);
        mitt = Gear.Spawn("mitaine", body, gear);
        shaft = Bone("Manche");
        blade = Bone("Palette");
        Gear.Spawn("culotte", pelvis, gear);
        foreach (var n in new[] { "masque", "visage", "cou" }) Gear.Spawn(n, head, gear);
        Gear.Spawn("grille_acier", head, Mats.Steel, false, false);
        Pose(0);
        // maillot et crosse ont été modelés dans cette posture de base : on les attache aux os maintenant
        var cloth = Mats.Relief("maillot");
        cloth.SetFloat("_Cull", 0); // on voit l'intérieur du col et des manches
        Skin("maillot", cloth, pelvis, chest, armL.a, armL.b, armR.a, armR.b);
        Skin("crosse", gear, shaft, blade); // d'une seule pièce : le talon plie un peu, la palette reste à plat
    }

    Transform Bone(string name)
    {
        var t = new GameObject(name).transform;
        t.SetParent(body, false);
        return t;
    }

    void Skin(string name, Material mat, params Transform[] bones)
    {
        var mesh = Gear.Mesh(name);
        mesh.bindposes = System.Array.ConvertAll(bones, b => b.worldToLocalMatrix * body.localToWorldMatrix);
        var r = new GameObject(name).AddComponent<SkinnedMeshRenderer>();
        r.transform.SetParent(body, false);
        r.sharedMesh = mesh;
        r.bones = bones;
        r.rootBone = bones[0];
        r.updateWhenOffscreen = true;
        r.sharedMaterial = mat;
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
        var wantHips = Vector3.Lerp(new Vector3(0, 0.55f + idle, -0.2f), new Vector3(0, 0.43f, -0.15f), down) + new Vector3(toward * 0.22f + (Ease(R.b) - Ease(L.b)) * -0.07f + go * 0.012f, 0, 0);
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
        var gl = Vector3.Lerp(new Vector3(-0.34f, 0.54f, 0.35f), new Vector3(-0.5f, 0.77f, 0.34f), gloveHi);
        var gr = Vector3.Lerp(new Vector3(0.3f, 0.56f, 0.34f), new Vector3(0.47f, 0.67f, 0.3f), blockHi);
        gl = Vector3.Lerp(gl, new Vector3(-0.44f, Mathf.Lerp(0.46f, 0.72f, gloveHi), 0.33f), both);
        gr = Vector3.Lerp(gr, new Vector3(0.4f, Mathf.Lerp(0.42f, 0.55f, blockHi), 0.33f), both);
        gl += new Vector3(go * 0.012f, sway, 0);
        gr += new Vector3(go * 0.012f, -sway, 0);
        // mitaine ouverte vers le tireur, doigts vers le haut et l'extérieur, paume devant la main
        var tilt = Quaternion.Euler(Mathf.Lerp(4, -6, gloveHi), 8, Mathf.Lerp(62, 42, gloveHi));
        var palm = tilt * new Vector3(0, 0.015f, 0.062f);
        if (saveHole == 1) gl = Vector3.Lerp(gl, savePoint - palm - tilt * PocketAt, save); // le panier vient au palet
        if (saveHole == 0) gr = Vector3.Lerp(gr, savePoint + new Vector3(0, -0.03f, -0.07f), save);
        handL = Follow(handL, gl, saveHole == 1 ? 26 : 13, dt);
        handR = Follow(handR, gr, saveHole == 0 ? 26 : 13, dt);
        Reach(armL, handL, new Vector3(-0.75f, -0.85f, -0.35f));
        Reach(armR, handR, new Vector3(0.75f, -0.85f, -0.35f));
        handL = At(armL.c);
        handR = At(armR.c);

        mitt.localRotation = tilt;
        mitt.localPosition = handL + palm;

        // crosse : la main la tient en haut de la partie large ; le talon se pose sur la glace, jamais dessous
        float five0 = Mathf.Lerp(0.3f, 0.1f, five);
        var aim = new Vector3(five0 + (saveHole == 4 ? save * (savePoint.x + 0.1f) : toward * 0.35f), 0.03f, Mathf.Lerp(0.56f, 0.6f, down));
        float drop = handR.y - aim.y;
        Vector3 flat = new Vector3(aim.x - handR.x, 0, aim.z - handR.z).normalized, spot;
        if (drop < Grip * 0.985f) spot = new Vector3(handR.x, aim.y, handR.z) + flat * Mathf.Sqrt(Grip * Grip - drop * drop);
        else spot = handR + (new Vector3(aim.x, aim.y, aim.z) - handR).normalized * Grip; // main très haute : la palette quitte la glace
        heel = spot;
        var dir = (handR - heel).normalized;
        // bouclier le long de l'avant-bras, la planche parallèle au manche : il passe derrière sans la traverser
        var up = Vector3.Slerp((At(armR.b) - handR).normalized, Vector3.up, 0.45f);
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
        l.b = dt <= 0 ? want : Mathf.MoveTowards(l.b, want, dt * (want > l.b ? 5.2f : 2.2f)); // descendre vite, se relever plus lentement
        l.reach = Follow(l.reach, saveHole >= 2 && Mathf.Sign(savePoint.x) == l.s ? save : 0, 14, dt);
        float b = Ease(l.b);
        // déplacement : la jambe de tête s'écarte, l'autre pousse puis se ramène
        float w = Mathf.Repeat(step + (l.s * go > 0 ? 0 : 0.42f), 1), amp = Mathf.Clamp01(Mathf.Abs(go) / 1.6f);
        float hop = amp * Mathf.Sin(w * Mathf.PI * 2) * 0.075f, up = amp * Mathf.Max(0, Mathf.Sin(w * Mathf.PI * 2 + 0.8f)) * 0.018f;
        var foot = new Vector3(l.s * Mathf.Lerp(0.36f, 0.57f, side) + Mathf.Sign(go) * hop, Mathf.Lerp(0.072f, 0.088f, side) + up, 0.03f);
        var top = new Vector3(l.s * Mathf.Lerp(0.3f, 0.095f, five) + Mathf.Sign(go) * hop * 0.3f, 0.738f, 0.31f);
        var stand = Frame(top - foot, new Vector3(l.s * 0.16f, 0, 1));
        // papillon : jambière couchée, face au tireur ; la droite passe un peu devant la gauche au milieu
        float far = Mathf.Lerp(0.72f, 0.8f, side) + l.reach * Mathf.Clamp(Mathf.Abs(savePoint.x) - 0.6f, 0, 0.18f), gap = Mathf.Lerp(0.12f, -0.02f, five);
        var toe = new Vector3(l.s * (far + gap), 0.147f, 0.0f);
        var lie = Frame(new Vector3(-l.s, 0.02f, l.s > 0 ? 0.2f : 0.15f), new Vector3(0, 0.13f, 1));
        l.pos = Vector3.Lerp(foot, toe, b) + Vector3.up * Mathf.Sin(b * Mathf.PI) * 0.03f;
        l.rot = Quaternion.Slerp(stand, lie, b);
        // les genoux se touchent mais ne se traversent pas
        float inner = l.s * (l.pos + l.rot * new Vector3(0, PadLen, 0)).x - 0.13f * Mathf.Abs((l.rot * Vector3.right).x), limit = Mathf.Lerp(-0.008f, -0.1f, Mathf.InverseLerp(0.8f, 1, b));
        if (inner < limit) l.pos.x += l.s * (limit - inner);
    }

    /// Fond du panier de la mitaine, dans son repère (le palet y reste quand il l'attrape).
    static readonly Vector3 PocketAt = new(0.048f, 0.127f, -0.016f);
    public Vector3 Pocket => mitt.TransformPoint(PocketAt);
}
