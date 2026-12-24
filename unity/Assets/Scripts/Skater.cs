using UnityEngine;

/// Un joueur : gestes calculés (aucune animation enregistrée). La posture est recopiée dans tools/unity_art/joueur/pose.py : garder les deux pareilles.
public class Skater : Rig
{
    readonly Transform stick, cuffL, cuffR;

    // état des gestes
    public float speed, turn, load; // vitesse (m/s), virage (-1..1), armé du tir (0..1)
    float phase, swing, lift, twist, sway, leanSide, strikeT = 9, strikeAim, dribble;
    bool strikeHigh;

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

        // jambes : une pousse vers l'extérieur et l'arrière pendant que l'autre glisse sous le corps
        float Push(int s, out float up)
        {
            float u = Mathf.Repeat(phase + (s > 0 ? 0.5f : 0), 1);
            up = u is >= 0.45f and < 0.8f ? Mathf.Sin((u - 0.45f) / 0.35f * Mathf.PI) * 0.08f * go : 0;
            return go * (u < 0.45f ? Ease(u / 0.45f) : u < 0.8f ? 1 - Ease((u - 0.45f) / 0.35f) : 0);
        }
        float pl = Push(-1, out float ul), pr = Push(1, out float ur);
        sway = Follow(sway, (pl - pr) * 0.08f, 10, dt);

        body.localRotation = Quaternion.Euler(0, 0, -leanSide * 16);
        float drop = 0.23f + 0.03f * go + 0.04f * load, tilt = 42 + 6 * go;
        pelvis.position = body.TransformPoint(waist + new Vector3(sway, -drop, -0.13f));
        Rot(pelvis, Quaternion.Euler(tilt * 0.5f, twist * 15, -sway * 60));
        Rot(chest, Quaternion.Euler(tilt, -18 + twist * 57, -6 + sway * 40));
        Rot(head, Quaternion.Euler(8, twist * 8, 0)); // la tête reste levée : on regarde le jeu

        void Leg(Limb l, int s, float p, float other, float up)
        {
            // talon levé en fin de poussée : la pointe reste sur la glace
            float th = p * 14 * Mathf.Deg2Rad, y = up + Ankle * Mathf.Cos(th) + 0.2f * Mathf.Sin(th);
            Reach(l, new Vector3(s * (0.17f + 0.33f * p - 0.1f * other), y, 0.03f - 0.45f * p), new Vector3(s * 0.3f, 0, 1));
            Rot(l.c, Quaternion.Euler(-up * 160 + p * 14, s * (8 + 34 * p), s * p * 14));
        }
        Leg(legL, -1, pl, pr, ul);
        Leg(legR, 1, pr, pl, ur);

        // crosse, puis les mains dessus
        var turnQ = Quaternion.Euler(0, swing * Mathf.Rad2Deg, 0);
        var flat = new Vector3(U.x, 0, U.z);
        stick.localRotation = turnQ * Quaternion.AngleAxis(-lift * Mathf.Rad2Deg, Vector3.Cross(Vector3.up, flat));
        stick.localPosition = TopHand + Vector3.down * 0.02f;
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
