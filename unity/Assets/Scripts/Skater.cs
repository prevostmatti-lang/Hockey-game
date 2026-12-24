using UnityEngine;
using C = MeshKit.C;

/// Un joueur : équipement et gestes calculés (aucune animation enregistrée).
public class Skater : Rig
{
    readonly Transform stick;

    // état des gestes
    public float speed, turn, load; // vitesse (m/s), virage (-1..1), armé du tir (0..1)
    float phase, swing, lift, twist, sway, leanSide, strikeT = 9, strikeAim, dribble;
    bool strikeHigh;

    static readonly Vector3 TopHand = new(-0.15f, 0.92f, 0.36f);
    static readonly Vector3 U = new Vector3(0.722f, 0, 0.692f).normalized;
    static readonly Vector3 Heel = new Vector3(TopHand.x, 0, TopHand.z) + U * 0.83f;
    /// Position du palet porté, dans le repère du joueur.
    public static readonly Vector3 PuckSpot = Heel + U * 0.14f + new Vector3(-0.045f, 0, 0.047f);

    public Skater(Transform parent, string team) : base(parent, "player", team, "Joueur", true)
    {
        Blade(legL.c, -1);
        Blade(legR.c, 1);
        foreach (var a in new[] { armL, armR }) Glove(a.c, team);
        stick = Stick();
        // numéro dans le dos : c'est par là qu'on se reconnaît
        var num = Resources.Load<Texture2D>("Art/back9");
        if (num)
        {
            var q = Rink.Plane("Numéro", chest, Mats.Decal(num), new[] { new Vector3(-0.15f, -0.15f, 0), new Vector3(-0.15f, 0.15f, 0), new Vector3(0.15f, 0.15f, 0), new Vector3(0.15f, -0.15f, 0) }, Vector2.one).transform;
            q.position = body.TransformPoint(new Vector3(0, 1.27f, BackZ));
            q.rotation = body.rotation * Quaternion.Euler(6, 0, 0);
        }
        Pose(0);
    }
    const float BackZ = -0.142f;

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
}
