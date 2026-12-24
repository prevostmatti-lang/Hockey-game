using System;
using UnityEngine;
using C = MeshKit.C;

/// Un joueur ou un gardien : peau, squelette, équipement, et tous ses gestes calculés (aucune animation enregistrée).
public class Skater
{
    [Serializable] class Parts { public int[] position, uv, normal, skinIndex, skinWeight, index; }
    [Serializable] class Joints { public float[] shR, elR, haR, shL, elL, haL, hipR, knR, anR, hipL, knL, anL, waist, neck; }
    [Serializable] class Head { public string[] bones; public Parts parts; public Joints joints; }

    class Limb { public Transform a, b, c; public Vector3 dirA, dirB; public float la, lb; }

    public readonly Transform root, body;
    readonly bool goalie;
    readonly Transform pelvis, chest, head;
    readonly Vector3 waist;
    readonly Limb armL, armR, legL, legR;
    readonly Transform stick;
    readonly Vector3 restHaL, restHaR, restKnL, restKnR, restAnL, restAnR;

    // état des gestes
    public float speed, turn, load; // vitesse (m/s), virage (-1..1), armé du tir (0..1)
    float phase, swing, lift, twist, sway, leanSide, strikeT = 9, strikeAim, dribble;
    bool strikeHigh;
    public readonly float[] cover = { 1, 1, 1, 1, 1 }; // gardien : HG, HD, BG, BD, jambières (vu du tireur)
    public float butterfly, shuffle;

    static readonly Vector3 TopHand = new(-0.15f, 0.92f, 0.36f);
    static readonly Vector3 U = new Vector3(0.722f, 0, 0.692f).normalized;
    static readonly Vector3 Heel = new Vector3(TopHand.x, 0, TopHand.z) + U * 0.83f;
    /// Position du palet porté, dans le repère du joueur.
    public static readonly Vector3 PuckSpot = Heel + U * 0.14f + new Vector3(-0.045f, 0, 0.047f);

    static Vector3 V(float[] p) => new(-p[0], p[1], p[2]); // la version web a +x à gauche, Unity +x à droite

    public Skater(Transform parent, bool goalie, string team)
    {
        this.goalie = goalie;
        string kind = goalie ? "goalie" : "player";
        var data = Resources.Load<TextAsset>("Models/" + kind).bytes;
        int n = BitConverter.ToInt32(data, 0), at = 4 + n;
        var h = JsonUtility.FromJson<Head>(System.Text.Encoding.UTF8.GetString(data, 4, n));
        var J = h.joints;

        root = new GameObject(goalie ? "Gardien" : "Joueur").transform;
        root.SetParent(parent, false);
        body = new GameObject("Corps").transform;
        body.SetParent(root, false);

        // squelette dans la pose d'origine
        waist = V(J.waist);
        Transform Bone(string name, Transform p, Vector3 pos)
        {
            var b = new GameObject(name).transform;
            b.SetParent(p, false);
            b.position = body.TransformPoint(pos);
            return b;
        }
        pelvis = Bone("pelvis", body, waist);
        chest = Bone("chest", pelvis, waist);
        head = Bone("head", chest, V(J.neck));
        Limb Make(string A, string B, string D, Transform p, float[] a, float[] b, float[] c)
        {
            var l = new Limb { dirA = V(b) - V(a), dirB = V(c) - V(b) };
            l.la = l.dirA.magnitude;
            l.lb = l.dirB.magnitude;
            l.a = Bone(A, p, V(a));
            l.b = Bone(B, l.a, V(b));
            l.c = Bone(D, l.b, V(c));
            return l;
        }
        armL = Make("upL", "foreL", "palmL", chest, J.shL, J.elL, J.haL);
        armR = Make("upR", "foreR", "palmR", chest, J.shR, J.elR, J.haR);
        legL = Make("thighL", "shinL", "footL", pelvis, J.hipL, J.knL, J.anL);
        legR = Make("thighR", "shinR", "footR", pelvis, J.hipR, J.knR, J.anR);
        restHaL = V(J.haL); restHaR = V(J.haR); restKnL = V(J.knL); restKnR = V(J.knR); restAnL = V(J.anL); restAnR = V(J.anR);

        // peau
        int count = h.parts.position[1] / 3;
        var v = new Vector3[count];
        var nn = new Vector3[count];
        var uv = new Vector2[count];
        var bw = new BoneWeight[count];
        float F(int o) => BitConverter.ToSingle(data, o);
        for (int i = 0; i < count; i++)
        {
            int p = at + h.parts.position[0] + i * 12, q = at + h.parts.normal[0] + i * 4, u = at + h.parts.uv[0] + i * 8, s = at + h.parts.skinIndex[0] + i * 4, w = at + h.parts.skinWeight[0] + i * 4;
            v[i] = new Vector3(-F(p), F(p + 4), F(p + 8));
            nn[i] = new Vector3(-(sbyte)data[q], (sbyte)data[q + 1], (sbyte)data[q + 2]).normalized;
            uv[i] = new Vector2(F(u), 1 - F(u + 4));
            bw[i] = new BoneWeight { boneIndex0 = data[s], boneIndex1 = data[s + 1], boneIndex2 = data[s + 2], boneIndex3 = data[s + 3], weight0 = data[w] / 255f, weight1 = data[w + 1] / 255f, weight2 = data[w + 2] / 255f, weight3 = data[w + 3] / 255f };
            // chaussure rigide : sinon elle glisse hors de la lame quand le tibia s'incline
            if (!goalie && v[i].y < restAnL.y - 0.02f) bw[i] = new BoneWeight { boneIndex0 = Array.IndexOf(h.bones, v[i].x < 0 ? "footL" : "footR"), weight0 = 1 };
        }
        int tc = h.parts.index[1];
        var tri = new int[tc];
        for (int i = 0; i < tc; i += 3)
        {
            int o = at + h.parts.index[0] + i * 2;
            tri[i] = BitConverter.ToUInt16(data, o);
            tri[i + 1] = BitConverter.ToUInt16(data, o + 4); // miroir : on inverse le sens des faces
            tri[i + 2] = BitConverter.ToUInt16(data, o + 2);
        }
        var bones = Array.ConvertAll(h.bones, b => Find(b));
        var mesh = new Mesh { name = kind, vertices = v, normals = nn, uv = uv, triangles = tri, boneWeights = bw, bindposes = Array.ConvertAll(bones, b => b.worldToLocalMatrix * body.localToWorldMatrix) };
        mesh.RecalculateBounds();
        var skin = new GameObject("Peau").AddComponent<SkinnedMeshRenderer>();
        skin.transform.SetParent(body, false);
        skin.sharedMesh = mesh;
        skin.bones = bones;
        skin.rootBone = pelvis;
        skin.updateWhenOffscreen = true;
        skin.sharedMaterial = Mats.Cloth(Resources.Load<Texture2D>($"Models/{kind}-{team}"));

        if (goalie) Mitt(team);
        else
        {
            Blade(legL.c, -1);
            Blade(legR.c, 1);
            foreach (var a in new[] { armL, armR }) Glove(a.c, team);
            stick = Stick();
        }
        Pose(0);
    }

    Renderer[] parts;
    bool shown = true;
    /// Vue « dans tes yeux » pendant la visée : on ne dessine pas son propre corps.
    public void Show(bool on)
    {
        if (on == shown) return;
        shown = on;
        parts ??= root.GetComponentsInChildren<Renderer>();
        foreach (var r in parts) r.enabled = on;
    }

    Transform Find(string name) => name switch
    {
        "pelvis" => pelvis, "chest" => chest, "head" => head,
        "upL" => armL.a, "foreL" => armL.b, "palmL" => armL.c, "upR" => armR.a, "foreR" => armR.b, "palmR" => armR.c,
        "thighL" => legL.a, "shinL" => legL.b, "footL" => legL.c, "thighR" => legR.a, "shinR" => legR.b, "footR" => legR.c,
        _ => throw new Exception("Os inconnu : " + name),
    };

    const float Ankle = 0.227f; // hauteur de la cheville au-dessus de la glace, lame comprise

    static void Blade(Transform foot, int s)
    {
        // sous le milieu de la chaussure, qui est décalée vers l'extérieur par rapport à la cheville
        var k = new MeshKit();
        k.Box(new Vector3(0, -0.193f, 0.055f), new Vector3(0.016f, 0.022f, 0.24f), C.White);
        k.Box(new Vector3(0, -0.176f, -0.02f), new Vector3(0.038f, 0.03f, 0.055f), C.White);
        k.Box(new Vector3(0, -0.176f, 0.13f), new Vector3(0.038f, 0.03f, 0.065f), C.White);
        k.Box(new Vector3(0, -0.214f, 0.055f), new Vector3(0.006f, 0.026f, 0.27f), C.Steel);
        var t = k.Spawn("Lame", foot, Mats.Shiny).transform;
        t.localPosition = new Vector3(s * 0.07f, 0, 0);
        t.localRotation = Quaternion.Euler(0, s * 3.5f, 0);
    }

    static void Glove(Transform palm, string team)
    {
        // main fermée : +y vers l'avant-bras, z le long du manche
        var k = new MeshKit();
        C main = team == "blue" ? C.Navy : C.Wine;
        k.Ball(new Vector3(0, 0.005f, 0), new Vector3(0.058f, 0.062f, 0.066f), main);
        for (int i = 0; i < 4; i++) k.Ball(new Vector3(0.028f, -0.018f, -0.045f + i * 0.03f), new Vector3(0.04f, 0.036f, 0.0165f), main);
        k.Ball(new Vector3(-0.02f, 0.0f, 0.06f), new Vector3(0.022f, 0.03f, 0.03f), main);
        k.Ball(new Vector3(0, 0.085f, 0), new Vector3(0.062f, 0.055f, 0.06f), main);
        k.Ball(new Vector3(0, 0.118f, 0), new Vector3(0.065f, 0.016f, 0.063f), C.White);
        k.Spawn("Gant", palm, Mats.Matte);
    }

    void Mitt(string team)
    {
        var k = new MeshKit();
        C main = team == "blue" ? C.Blue : C.Red;
        k.Ball(new Vector3(0, 0.07f, 0.03f), new Vector3(0.15f, 0.16f, 0.055f), C.White);
        k.Ball(new Vector3(0, 0.075f, 0.055f), new Vector3(0.115f, 0.12f, 0.045f), C.Dark);
        k.Ball(new Vector3(0.09f, 0.16f, 0.04f), new Vector3(0.06f, 0.06f, 0.03f), C.White);
        k.Box(new Vector3(0, -0.06f, 0.0f), new Vector3(0.17f, 0.12f, 0.07f), C.White);
        k.Box(new Vector3(0, -0.06f, 0.004f), new Vector3(0.175f, 0.04f, 0.074f), main);
        k.Spawn("Mitaine", armL.c, Mats.Matte);
    }

    Transform Stick()
    {
        var pivot = new GameObject("Crosse").transform;
        pivot.SetParent(body, false);
        var k = new MeshKit();
        Vector3 heel = Heel - TopHand, dir = (-heel).normalized, hosel = heel + dir * 0.06f;
        k.Bar(hosel, dir * 0.07f, 0.021f, 0.029f, C.Dark);
        k.Bar(dir * -0.05f, dir * 0.08f, 0.028f, 0.036f, C.White);
        // palette : courbée vers le coup droit, ruban blanc au milieu
        var side = new Vector3(-U.z, 0, U.x);
        for (int i = 0; i < 9; i++)
        {
            float a = i / 9f, b = (i + 1) / 9f;
            Vector3 P(float t) => heel + U * (t * 0.28f) + side * (0.014f * t * t) + Vector3.up * 0.034f;
            float hgt = i == 8 ? 0.046f : 0.066f;
            k.Box((P(a) + P(b)) * 0.5f, new Vector3(i is > 1 and < 8 ? 0.015f : 0.012f, hgt, 0.034f), i is > 1 and < 8 ? C.White : C.Dark, Quaternion.LookRotation(P(b) - P(a)));
        }
        k.Spawn("Manche", pivot, Mats.Shiny);
        return pivot;
    }

    /// Frappe : `aim` est l'angle vers la cible, dans le repère du joueur (radians, + à droite).
    public void Strike(float aim, bool high)
    {
        strikeT = 0;
        strikeAim = aim;
        strikeHigh = high;
        load = 0;
    }

    static float Ease(float x) => x * x * (3 - 2 * x);
    static float Follow(float a, float b, float w, float dt) => dt <= 0 ? b : Mathf.Lerp(a, b, 1 - Mathf.Exp(-w * dt));

    void Rot(Transform t, Quaternion q) => t.rotation = body.rotation * q;
    Vector3 At(Transform t) => body.InverseTransformPoint(t.position);

    /// Place un membre à deux segments : l'extrémité va vers `target`, l'articulation du milieu vers `pole`.
    void Reach(Limb l, Vector3 target, Vector3 pole)
    {
        Vector3 o = At(l.a), d = target - o;
        float len = Mathf.Clamp(d.magnitude, 0.08f, (l.la + l.lb) * 0.995f);
        d = d.normalized;
        float c = Mathf.Clamp((l.la * l.la + len * len - l.lb * l.lb) / (2 * l.la * len), -1, 1);
        var side = Vector3.ProjectOnPlane(pole, d).normalized;
        var mid = o + d * (l.la * c) + side * (l.la * Mathf.Sqrt(1 - c * c));
        Rot(l.a, Quaternion.FromToRotation(l.dirA, mid - o));
        Rot(l.b, Quaternion.FromToRotation(l.dirB, o + d * len - mid));
    }

    public void Pose(float dt)
    {
        if (goalie) PoseGoalie(dt);
        else PosePlayer(dt);
    }

    void PosePlayer(float dt)
    {
        float go = Mathf.Clamp01(speed / 5);
        phase += dt * (0.35f + 0.13f * speed) * (speed > 0.4f ? 1 : 0);
        dribble += dt * (3 + speed * 0.5f);
        strikeT += dt;

        // crosse : dribble, armé, frappe puis accompagnement
        float wSwing = 0, wLift = 0, wTwist = 0, w = 14;
        if (strikeT < 0.62f)
        {
            float u = strikeT / 0.62f, o = u < 0.5f ? 1 : 1 - (u - 0.5f) * 2;
            wSwing = Mathf.Clamp(strikeAim - 0.6f, -1.7f, 0.8f) * o;
            wLift = (strikeHigh ? 0.75f : 0.3f) * o * Mathf.Min(1, u * 3);
            wTwist = Mathf.Clamp(strikeAim * 0.5f - 0.35f, -0.7f, 0.7f) * o;
            w = strikeT < 0.1f ? 42 : 17;
        }
        else
        {
            wSwing = Mathf.Sin(dribble) * 0.16f * (1 - load) + 0.4f * load;
            wTwist = 0.5f * load;
        }
        swing = Follow(swing, wSwing, w, dt);
        lift = Follow(lift, wLift, w, dt);
        twist = Follow(twist, wTwist, 14, dt);
        leanSide = Follow(leanSide, turn, 5, dt);

        // jambes : une pousse vers l'extérieur et l'arrière pendant que l'autre glisse
        Vector3 Foot(int s, out float push, out float yaw)
        {
            float u = Mathf.Repeat(phase + (s > 0 ? 0.5f : 0), 1), y = 0;
            if (u < 0.45f) push = Ease(u / 0.45f);
            else if (u < 0.8f) { push = 1 - Ease((u - 0.45f) / 0.35f); y = Mathf.Sin((u - 0.45f) / 0.35f * Mathf.PI) * 0.11f; }
            else push = 0;
            push *= go;
            yaw = s * (6 + 34 * push);
            return new Vector3(s * (0.1f + 0.26f * push), y * go, 0.1f - 0.42f * push);
        }
        var fl = Foot(-1, out float pl, out float yl);
        var fr = Foot(1, out float pr, out float yr);
        sway = Follow(sway, (pl - pr) * 0.07f, 10, dt);

        body.localRotation = Quaternion.Euler(0, 0, -leanSide * 16);
        float drop = 0.17f + 0.03f * go + 0.04f * load;
        pelvis.position = body.TransformPoint(waist + new Vector3(sway, -drop, -0.06f));
        float tilt = 35 + 6 * go;
        Rot(pelvis, Quaternion.Euler(tilt * 0.45f, twist * 15, -sway * 60));
        var trunk = Quaternion.Euler(tilt, -21 + twist * 57, -8 + sway * 40);
        Rot(chest, trunk);
        Rot(head, Quaternion.Euler(4, twist * 8, 0)); // la tête reste levée : on regarde le jeu

        Vector3 up = Vector3.up * Ankle;
        Reach(legL, fl + up, new Vector3(-0.18f, 0, 1));
        Reach(legR, fr + up, new Vector3(0.18f, 0, 1));
        Rot(legL.c, Quaternion.Euler(-fl.y * 160 + pl * 6, yl, -pl * 14));
        Rot(legR.c, Quaternion.Euler(-fr.y * 160 + pr * 6, yr, pr * 14));

        // crosse, puis les mains dessus
        var turnQ = Quaternion.Euler(0, swing * Mathf.Rad2Deg, 0);
        var flat = new Vector3(U.x, 0, U.z);
        stick.localRotation = turnQ * Quaternion.AngleAxis(-lift * Mathf.Rad2Deg, Vector3.Cross(Vector3.up, flat));
        stick.localPosition = TopHand + Vector3.down * 0.02f;
        Vector3 axis = stick.localRotation * (Heel - TopHand).normalized, top = stick.localPosition;
        Reach(armL, top, new Vector3(-0.45f, -0.25f, -0.9f));
        Vector3 sh = At(armR.a);
        float grip = 0.4f, max = (armR.la + armR.lb) * 0.985f;
        while (grip > 0.16f && (top + axis * grip - sh).magnitude > max) grip -= 0.01f;
        Reach(armR, top + axis * grip, new Vector3(0.6f, -0.75f, -0.35f));
        Grip(armL, axis);
        Grip(armR, axis);
    }

    void Grip(Limb a, Vector3 axis)
    {
        var back = (At(a.b) - At(a.c)).normalized;
        a.c.rotation = body.rotation * Quaternion.LookRotation(axis, back);
    }

    void PoseGoalie(float dt)
    {
        shuffle += dt * speed * 1.6f;
        float bob = Mathf.Sin(shuffle * Mathf.PI * 2) * Mathf.Clamp01(speed / 2), b = Ease(Mathf.Clamp01(butterfly));
        // le gardien fait face au tireur : sa gauche (mitaine) est à droite de l'image
        float gloveHi = cover[1], blockHi = cover[0], padL = cover[3], padR = cover[2], five = cover[4];
        pelvis.position = body.TransformPoint(waist + new Vector3(0, -0.03f + bob * 0.012f - 0.24f * b, 0));
        Rot(pelvis, Quaternion.Euler(-10 * b, 0, 0));
        Rot(chest, Quaternion.Euler(4 - 14 * b, (gloveHi - blockHi) * -5, (padR - padL) * 4));
        Rot(head, Quaternion.Euler(6, 0, 0));

        void Leg(Limb l, int s, float pad, Vector3 kn, Vector3 an)
        {
            // coin bas fermé : jambière écartée ; ouvert : jambe rentrée. Entre les jambes : genoux serrés ou non
            an.x = s * (Mathf.Lerp(0.34f, 0.64f, pad) + bob * 0.03f * s);
            kn.x = s * Mathf.Lerp(0.36f, 0.2f, five);
            kn = Vector3.Lerp(kn, new Vector3(s * Mathf.Lerp(0.27f, 0.13f, five), 0.1f, 0.2f), b);
            an = Vector3.Lerp(an, new Vector3(s * Mathf.Lerp(0.5f, 0.8f, pad), 0.14f, 0.02f), b);
            Vector3 o = At(l.a), k = o + (kn - o).normalized * l.la;
            Rot(l.a, Quaternion.FromToRotation(l.dirA, k - o));
            var d = (an - k).normalized;
            Rot(l.b, Quaternion.FromToRotation(l.dirB, d));
            Rot(l.c, Quaternion.Slerp(Quaternion.identity, Quaternion.Euler(0, 0, s * 50), b));
        }
        Leg(legL, -1, padL, restKnL, restAnL);
        Leg(legR, 1, padR, restKnR, restAnR);

        float down = 0.2f * b;
        var gl = Vector3.Lerp(new Vector3(-0.4f, 0.6f, 0.34f), new Vector3(-0.6f, 1.02f, 0.22f), gloveHi) + Vector3.down * down * (1 - gloveHi);
        var bl = Vector3.Lerp(new Vector3(0.36f, 0.72f, 0.36f), new Vector3(0.56f, 1.0f, 0.24f), blockHi) + Vector3.down * down * (1 - blockHi);
        Reach(armL, gl, new Vector3(-0.8f, -0.8f, -0.4f));
        Reach(armR, bl, new Vector3(0.8f, -0.8f, -0.4f));
        Rot(armL.c, Quaternion.Euler(-10, 0, Mathf.Lerp(35, 10, gloveHi)));
        Rot(armR.c, Quaternion.Euler(0, 0, Mathf.Lerp(-6, 14, blockHi)));
    }

    /// Où se trouve la partie du corps qui ferme chaque trou (pour l'arrêt).
    public Vector3 Guard(int hole) => hole switch
    {
        0 => armR.c.position, 1 => armL.c.position, 2 => legR.c.position, 3 => legL.c.position, _ => legL.b.position * 0.5f + legR.b.position * 0.5f,
    };
}
