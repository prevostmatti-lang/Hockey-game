using UnityEngine;

/// Un joueur : gestes calculés (aucune animation enregistrée). La posture est recopiée dans tools/unity_art/joueur/pose.py : garder les deux pareilles.
public class Skater : Rig
{
    readonly Transform stick, cuffL, cuffR;

    // état des gestes
    public float speed, turn, load; // vitesse (m/s), virage (-1..1), armé du tir (0..1)
    float phase, swing, lift, twist, sway, leanSide, strikeT = 9, strikeAim, dribble;
    bool strikeHigh;
    float crossT, until; // 0 : foulée droite, 1 : pas croisés ; moment du cycle où le croisé en cours est fini
    int inside; // côté intérieur du virage

    // Croisé : trajet des deux patins sur un cycle, { x vers l'intérieur du virage, z, hauteur }. Expliqué et copié de src/gait.js.
    static readonly float[][] Outer = {
        new[] { 0.201f, 0.215f, 0.125f, 0.035f, -0.051f, -0.19f, -0.354f, -0.404f, -0.252f, 0.014f },
        new[] { 0.26f, 0.195f, 0.148f, 0.138f, 0.091f, -0.024f, -0.117f, -0.072f, 0.093f, 0.239f },
        new[] { 0f, 0f, 0f, 0f, 0f, 0f, 0f, 0.015f, 0.07f, 0.07f },
    };
    static readonly float[][] Inner = {
        new[] { 0.212f, 0.194f, 0.126f, 0.075f, 0.013f, -0.105f, -0.233f, -0.248f, -0.103f, 0.1f },
        new[] { 0.02f, 0.087f, 0.042f, -0.04f, -0.103f, -0.163f, -0.248f, -0.316f, -0.286f, -0.142f },
        new[] { 0f, 0f, 0f, 0f, 0f, 0f, 0f, 0.012f, 0.045f, 0.045f },
    };

    static float Loop(float[] k, float u)
    {
        int n = k.Length;
        float f = Mathf.Repeat(u, 1) * n;
        int i = (int)f % n;
        float t = f - Mathf.Floor(f), a = k[(i + n - 1) % n], b = k[i], c = k[(i + 1) % n], d = k[(i + 2) % n];
        return b + 0.5f * t * (c - a + t * (2 * a - 5 * b + 4 * c - d + t * (3 * (b - c) + d - a)));
    }

    static readonly Vector3 TopHand = new(-0.20f, 0.92f, 0.42f);
    static readonly Vector3 U = new Vector3(0.722f, 0, 0.692f).normalized;
    static readonly Vector3 Heel = new Vector3(TopHand.x, 0, TopHand.z) + U * 0.83f;
    /// Position du palet porté, dans le repère du joueur.
    public static readonly Vector3 PuckSpot = Heel + U * 0.14f + new Vector3(-0.045f, 0, 0.047f);

    /// Tout l'équipement vient de Blender (tools/unity_art/joueur) ; ici on ne fait que le placer.
    public Skater(Transform parent) : base(parent, "player", "Joueur")
    {
        var gear = Mats.Relief("joueur");
        foreach (var l in new[] { legL, legR })
        {
            bool left = l == legL;
            Gear.Spawn("joueur/bas", l.b, gear, left);
            foreach (var n in new[] { "patin", "support", "lame" }) Gear.Spawn("joueur/" + n, l.c, gear, left);
        }
        Gear.Spawn("joueur/gant", armL.c, gear, true);
        Gear.Spawn("joueur/gant", armR.c, gear);
        cuffL = Gear.Spawn("joueur/manchette", body, gear, true);
        cuffR = Gear.Spawn("joueur/manchette", body, gear);
        foreach (var n in new[] { "casque", "cou" }) Gear.Spawn("joueur/" + n, head, gear);
        var dark = new Material(Mats.Steel);
        dark.SetColor("_BaseColor", new Color(0.3f, 0.3f, 0.31f)); // acier noirci
        Gear.Spawn("joueur/grille", head, dark, false, false);
        var skin = Mats.Relief("gardien");
        skin.SetColor("_BaseColor", Color.white * 1.6f); // ses ombres ont été calculées sous le masque du gardien, plus fermé
        Gear.Spawn("visage", head, skin);
        stick = Gear.Spawn("joueur/crosse", body, gear);
        Pose(0);
        // maillot et culotte ont été modelés dans cette posture de base : on les attache aux os maintenant
        Skin("joueur/maillot", Cloth("maillot-joueur"), pelvis, chest, armL.a, armL.b, armR.a, armR.b);
        Skin("joueur/culotte", Cloth("joueur"), pelvis, legL.a, legR.a);
        Mirror();
    }

    const float Ankle = 0.185f; // hauteur de la cheville au-dessus de la glace, lame comprise

    /// Frappe : `aim` est l'angle vers la cible, dans le repère du joueur (radians, + à droite).
    public void Strike(float aim, bool high)
    {
        strikeT = 0;
        strikeAim = aim;
        strikeHigh = high;
        load = 0;
    }

    public void Pose(float dt)
    {
        float go = Mathf.Clamp01(speed / 5);
        phase += dt * (0.35f + 0.13f * speed) * (1 - 0.2f * crossT) * (speed > 0.4f ? 1 : 0);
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

        // croisés : virage appuyé et lancé ; un croisé commencé va au bout, même si le virage est bref
        if (crossT <= 0)
        {
            inside = leanSide < 0 ? -1 : 1;
            until = Mathf.Abs(leanSide) > 0.25f ? phase + 0.9f : 0;
        }
        bool crossing = speed > 3 && (phase < until ? leanSide * inside > -0.15f : crossT > 0 && leanSide * inside > 0.15f);
        crossT = Mathf.MoveTowards(crossT, crossing ? 1 : 0, dt * 2.5f);
        float cross = Ease(crossT); // passage en douceur, sans à-coup
        float look = leanSide * cross; // la tête et les épaules tournent dans le virage

        // jambes : une pousse vers l'extérieur et l'arrière pendant que l'autre glisse sous le corps
        float Push(int s, out float up)
        {
            float u = Mathf.Repeat(phase + (s > 0 ? 0.5f : 0), 1);
            up = u is >= 0.45f and < 0.8f ? Mathf.Sin((u - 0.45f) / 0.35f * Mathf.PI) * 0.08f * go : 0;
            return go * (u < 0.45f ? Ease(u / 0.45f) : u < 0.8f ? 1 - Ease((u - 0.45f) / 0.35f) : 0);
        }
        float pl = Push(-1, out float ul), pr = Push(1, out float ur);
        sway = Follow(sway, (pl - pr) * 0.08f * (1 - cross), 10, dt);

        body.localRotation = Quaternion.Euler(0, 0, -leanSide * (16 + 5 * cross));
        float drop = 0.23f + 0.03f * go + 0.04f * load + 0.05f * cross, tilt = 42 + 6 * go;
        pelvis.position = body.TransformPoint(waist + new Vector3(sway, -drop, -0.13f));
        Rot(pelvis, Quaternion.Euler(tilt * 0.5f, twist * 15, -sway * 60));
        Rot(chest, Quaternion.Euler(tilt, -18 + twist * 57 + look * 10, -6 + sway * 40));
        Rot(head, Quaternion.Euler(8, twist * 8 + look * 22, 0)); // la tête reste levée : on regarde le jeu

        void Leg(Limb l, int s, float p, float other, float up)
        {
            float x = s * (0.17f + 0.33f * p - 0.1f * other), z = 0.03f - 0.45f * p, toe = s * (8 + 34 * p), roll = s * p * 14;
            if (cross > 0)
            {
                var path = s == inside ? Inner : Outer;
                float u = phase + (s > 0 ? 0.75f : 0.25f), cx = Loop(path[0], u), ext = Mathf.Clamp01(-cx / 0.4f); // même instant de poussée que la foulée
                x = Mathf.Lerp(x, inside * cx, cross);
                z = Mathf.Lerp(z, Loop(path[1], u), cross);
                up = Mathf.Lerp(up, Mathf.Max(0, Loop(path[2], u)), cross);
                p = Mathf.Lerp(p, ext, cross);
                toe = Mathf.Lerp(toe, inside * (s == inside ? 8 : 40 * cx), cross);
                roll = Mathf.Lerp(roll, -inside * ext * 14, cross);
            }
            // talon levé en fin de poussée : la pointe reste sur la glace
            float th = p * 14 * Mathf.Deg2Rad, y = up + Ankle * Mathf.Cos(th) + 0.2f * Mathf.Sin(th);
            var ice = Quaternion.Inverse(body.localRotation) * new Vector3(x, 0, z); // le corps penche, les lames restent sur la glace
            Reach(l, ice + Vector3.up * y, new Vector3(s * 0.3f * (1 - cross), 0, 1));
            Rot(l.c, Quaternion.Euler(-up * 160 + p * 14, toe, roll));
        }
        Leg(legL, -1, pl, pr, ul);
        Leg(legR, 1, pr, pl, ur);

        // crosse, puis les mains dessus
        var turnQ = Quaternion.Euler(0, swing * Mathf.Rad2Deg, 0);
        var flat = new Vector3(U.x, 0, U.z);
        stick.localRotation = turnQ * Quaternion.AngleAxis(-lift * Mathf.Rad2Deg, Vector3.Cross(Vector3.up, flat));
        // le corps penche dans un virage, mais le talon de la crosse reste sur la glace, avec le palet
        Quaternion tip = body.localRotation, flatBack = Quaternion.Inverse(tip);
        Vector3 hold = TopHand + Vector3.down * 0.02f, shaft = stick.localRotation * (TopHand - Heel), heel = hold - shaft, up_ = (tip * hold - heel).normalized;
        stick.localRotation = flatBack * Quaternion.FromToRotation(shaft, up_) * stick.localRotation;
        stick.localPosition = flatBack * (heel + up_ * shaft.magnitude);
        Vector3 axis = stick.localRotation * (Heel - TopHand).normalized, top = stick.localPosition;
        // main du haut : paume vers le bas sur le bout de la crosse ; main du bas : elle pousse le manche
        Reach(armL, top, new Vector3(-0.75f, -0.2f, -0.7f));
        Vector3 sh = At(armR.a);
        float grip = 0.42f, max = (armR.la + armR.lb) * 0.985f;
        while (grip > 0.16f && (top + axis * grip - sh).magnitude > max) grip -= 0.01f;
        Reach(armR, top + axis * grip, new Vector3(0.75f, -0.5f, -0.45f));
        Hold(armL, cuffL, -1, axis, turnQ * new Vector3(-0.25f, 1, 0.1f));
        Hold(armR, cuffR, 1, axis, turnQ * new Vector3(0.35f, -0.45f, -0.8f));
    }

    /// Main fermée sur le manche, `back` : où regarde le dos de la main ; la manchette du gant suit l'avant-bras.
    void Hold(Limb a, Transform cuff, int s, Vector3 axis, Vector3 back)
    {
        Vector3 arm = (At(a.b) - At(a.c)).normalized, x = s * Vector3.ProjectOnPlane(back, axis).normalized, y = Vector3.Cross(axis, x);
        float k = Mathf.Clamp(Mathf.Atan2(Vector3.Dot(arm, axis), Vector3.Dot(arm, y)), -0.6f, 0.6f); // le manche passe en biais dans la paume
        y = y * Mathf.Cos(k) + axis * Mathf.Sin(k);
        Rot(a.c, Quaternion.LookRotation(Vector3.Cross(x, y), y));
        cuff.position = a.c.TransformPoint(new Vector3(s * 0.012f, 0.074f, 0));
        x = Vector3.ProjectOnPlane(x, arm).normalized;
        Rot(cuff, Quaternion.LookRotation(Vector3.Cross(x, arm), arm));
    }
}
