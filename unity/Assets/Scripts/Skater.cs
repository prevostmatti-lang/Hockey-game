using UnityEngine;

/// Un joueur : gestes calculés (aucune animation enregistrée). Posture, bras et prise de crosse copiés du jeu complet (animateTo, poseUpper et reachStick dans src/world.js) ;
/// là-bas +x est à sa gauche, ici à sa droite.
public class Skater : Rig
{
    readonly Transform stick;
    readonly Material cloth;
    readonly Quaternion upright; // redresse le buste d'origine, un peu penché

    // état des gestes
    public bool brake; // arrêt de hockey : patins en travers, neige devant
    public float speed, turn, load; // vitesse (m/s), virage (-1..1), armé du tir (0..1)
    float halt, stopT, go, pace, shift, phase, swing, lift, twist, bend, leanSide, strikeT = 9, strikeAim, dribble, weight;
    Vector3 reach;
    bool strikeHigh;
    float choke; // de combien la main du haut a glissé vers le bas du manche (m)
    float crossT, crossS, until; // 0 : foulée droite, 1 : pas croisés ; moment du cycle où le croisé en cours est fini
    int inside; // côté intérieur du virage

    // Trajet des patins sur un cycle, expliqué et copié de src/gait.js : { x, z, hauteur }.
    static readonly float[][] Stride = {
        new[] { 0.09f, 0.08f, 0.08f, 0.1f, 0.15f, 0.25f, 0.4f, 0.5f, 0.38f, 0.18f },
        new[] { 0.13f, 0.11f, 0.08f, 0.05f, 0f, -0.1f, -0.24f, -0.33f, -0.3f, -0.05f },
        new[] { 0f, 0f, 0f, 0f, 0f, 0f, 0f, 0.012f, 0.055f, 0.045f },
    };
    // Croisé : x est compté vers l'intérieur du virage.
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

    static readonly Vector3 TopHand = new(-0.18f, 0.945f, 0.21f); // près de la hanche, coude levé dehors : l'avant-bras descend presque dans l'axe du manche, le poignet reste droit
    static readonly Vector3 U = new(0.6f, 0, 0.8f); // direction talon -> pointe
    static readonly Vector3 Heel = new(0.252f, 0, 0.696f);
    static readonly Vector3 LowHand = 0.27f * (Heel - TopHand).normalized; // main du bas, sur le manche, depuis celle du haut
    static readonly Vector3 Face = new(-0.052f, 0, 0.039f); // de la palette au centre du palet, côté coup droit
    /// Position du palet porté, dans le repère du joueur : il va et vient avec la palette, qui le pousse d'un côté puis passe par-dessus pour le ramener.
    public Vector3 PuckSpot { get; private set; } = Heel + U * 0.14f + Face;
    public Transform FootL => legL.c;
    public Transform FootR => legR.c;

    /// Une seule peau, faite dans la posture de base (tools/unity_art/patineur) ; la crosse est à part.
    public Skater(Transform parent) : base(parent, "Joueur", Vector3.one, 1.15f)
    {
        cloth = Cloth("joueur");
        Skin(Gear.Mesh("joueur/corps"), cloth, bones);
        stick = Gear.Spawn("joueur/crosse", body, cloth);
        var shaft = stick.GetComponentInChildren<MeshFilter>();
        shaft.sharedMesh = shaftMesh = Object.Instantiate(shaft.sharedMesh); // la sienne : elle plie
        straight = shaftMesh.vertices;
        bowed = shaftMesh.vertices;
        upright = Quaternion.FromToRotation(rest[2] - rest[0], Vector3.up);
        Pose(0);
    }

    /// Gaucher : tout le joueur en miroir (main droite en haut, palette à gauche) ; seuls le numéro et l'écusson restent à l'endroit.
    /// `size` : taille selon l'âge ; `skull` : les petits ont la tête plus grosse par rapport au corps.
    public void Shape(bool left, float size, float skull)
    {
        palette = left ? -1 : 1;
        root.localScale = new Vector3(palette * size, size, size);
        head.localScale = Vector3.one * skull;
        cloth.SetTexture("_BaseMap", Resources.Load<Texture2D>(left ? "Art/joueur-gaucher" : "Art/joueur"));
    }
    int palette = 1; // 1 : palette à droite, -1 : à gauche ; ici tout est calculé pour un droitier

    const float Ankle = 0.17f; // hauteur de la cheville au-dessus de la glace, lame comprise

    // Tir : la crosse ramène le palet, puis le pousse jusqu'à la vitesse voulue ; il ne la quitte qu'à la fin. Copié de sweep et stepStroke (src/sim.js).
    Vector3 start, cocked, away; // le palet au début du geste, ramené en arrière, à son départ
    float strokeT = -1, windT, pushT;
    public bool Winding => strokeT >= 0;
    public float Late { get; private set; } // le geste a fini un peu avant la fin de l'image : le palet est déjà parti depuis ce temps-là

    // Manche : pendant la poussée, les mains avancent et le palet résiste ; il plie, puis se détend.
    public float Flex { get; private set; }
    readonly Mesh shaftMesh;
    readonly Vector3[] straight, bowed;
    public void Bend(float f)
    {
        if (Mathf.Abs(f - Flex) < 1e-5f) return;
        Flex = f;
        Vector3 along = Heel - TopHand, way = Vector3.ProjectOnPlane(new Vector3(Mathf.Sin(strikeAim), 0, Mathf.Cos(strikeAim)), along);
        for (int i = 0; i < straight.Length; i++)
        {
            float s = Mathf.Clamp01(Vector3.Dot(straight[i], along) / along.sqrMagnitude);
            bowed[i] = straight[i] + way * (f * 4 * s * (1 - s));
        }
        shaftMesh.vertices = bowed;
    }

    // Une poussée vient de commencer (pour le son) ; force de la poussée en cours : 1 en moyenne.
    public bool Pushed { get; private set; }
    public float Drive => 1 + 0.6f * go * Mathf.Cos((phase - 0.05f) * Mathf.PI * 4);

    /// Trajet du palet : à portée de crosse, et jamais dans les patins. `aim` : angle vers la cible, dans le repère du joueur (radians, + à droite).
    static (Vector3 cocked, Vector3 away) Sweep(float aim)
    {
        Vector3 d = new(Mathf.Sin(aim), 0, Mathf.Cos(aim)), hand = new(TopHand.x, 0, TopHand.z);
        Vector3 Near(Vector3 p)
        {
            float x = p.x > 0.15f && p.z < 0.6f ? Mathf.Max(0.75f, p.x) : p.x;
            return hand + Vector3.ClampMagnitude(new Vector3(x, 0, Mathf.Clamp(p.z, x > 0.15f ? 0.15f : 0.6f, 1.1f)) - hand, 1.12f);
        }
        var end = Near(new Vector3(0.45f, 0, 0.85f) + d * 0.35f);
        return (Near(end - d * 0.95f), end);
    }
    /// D'où part un tir dans cette direction : c'est de là que les trous sont ouverts ou non.
    public Vector3 ShotSpot(float aim) => Sweep(palette * aim).away;

    public void Strike(float aim, bool high, float v)
    {
        aim *= palette;
        (strikeAim, strikeHigh, strokeT, start) = (aim, high, 0, PuckSpot);
        (cocked, away) = Sweep(aim);
        windT = Mathf.Min(0.2f, 0.2f * (start - cocked).magnitude);
        pushT = Mathf.Clamp(2 * (away - cocked).magnitude * root.localScale.y / v, 0.05f, 0.14f); // en accélérant régulièrement, il finit à la vitesse du tir
    }

    public void Pose(float dt)
    {
        // rien ne change d'un coup : ni la cadence, ni le poids qui passe d'un côté à l'autre
        pace = Follow(pace, speed, 6, dt);
        go = Mathf.Clamp01(pace / 3.6f);
        stopT = Mathf.MoveTowards(stopT, brake ? 1 : 0, dt * (brake ? 4 : 3));
        halt = Ease(stopT);
        float before = phase;
        phase += dt * (0.6f + 0.09f * pace) * (1 - 0.25f * crossT) * go; // de longues poussées, pas des petits pas
        Pushed = go > 0.15f && !brake && Mathf.Floor(phase * 2) > Mathf.Floor(before * 2);
        dribble += dt * (3 + pace * 0.5f);
        strikeT += dt;

        // crosse : dribble, armé, frappe puis accompagnement
        float wide = Mathf.Lerp(0.27f, 0.15f, pace / 8) * (1 - 0.5f * Mathf.Abs(leanSide)); // lancé ou dans un virage, il garde le palet plus près
        float wSwing = 0, wLift = 0, wTwist = 0, wBend = 0.12f * load, wWeight = -0.8f * load, w = 14, wrist = 14;
        var wReach = Vector3.zero;
        bool wind = Winding;
        if (wind)
        {
            strokeT += dt;
            float u = strokeT < windT ? Ease(strokeT / windT) : Mathf.Pow(Mathf.Clamp01((strokeT - windT) / pushT), 2), coil = strokeT < windT ? u : 1 - u; // coil : 1 ramené en arrière, 0 il part
            PuckSpot = strokeT < windT ? Vector3.Lerp(start, cocked, u) : Vector3.Lerp(cocked, away, u);
            Vector3 way = new(PuckSpot.x - TopHand.x, 0, PuckSpot.z - TopHand.z), home = Heel + U * 0.14f + Face - new Vector3(TopHand.x, 0, TopHand.z);
            wSwing = Vector3.SignedAngle(home, way, Vector3.up) * Mathf.Deg2Rad;
            wReach = way.normalized * Mathf.Clamp(way.magnitude - home.magnitude, -0.28f, 0.42f);
            wTwist = -0.3f + 0.75f * coil; // les épaules s'éloignent de la cible, puis tournent vers elle
            wWeight = 1 - 1.8f * coil;
            (w, wrist) = (300, 45); // pendant le geste, la palette ne quitte pas le palet
            if (strokeT >= windT + pushT) (Late, strokeT, strikeT, load) = (Mathf.Min(dt, strokeT - windT - pushT), -1, 0, 0);
        }
        else if (strikeT < 0.62f)
        {
            float u = strikeT / 0.62f, o = u < 0.5f ? 1 : 1 - (u - 0.5f) * 2;
            wSwing = Mathf.Clamp(strikeAim - 0.86f, -1.9f, 1.1f) * o;
            wLift = (strikeHigh ? 0.75f : 0.32f) * o * Mathf.Min(1, u * 3);
            wTwist = Mathf.Clamp(strikeAim * 0.5f - 0.28f, -0.7f, 0.7f) * o;
            wBend = 0.16f * o;
            wReach = Vector3.forward * (0.16f * o);
            wWeight = o;
            w = strikeT < 0.1f ? 42 : 17;
        }
        else
        {
            wSwing = Mathf.Sin(dribble) * wide * (1 - load) + 0.4f * load;
            wTwist = 0.45f * load;
        }
        Bend(Mathf.Lerp(Flex, wind && strokeT > windT ? 0.0021f / Mathf.Max(0.05f, pushT) : 0, 1 - Mathf.Exp(-(wind ? 60 : 35) * dt))); // tir fort, poussée brève : il plie plus (4 cm au plus)
        swing = Follow(swing, wSwing, w, dt);
        lift = Follow(lift, wLift, w, dt);
        reach = Follow(reach, wReach, w, dt);
        weight = Follow(weight, wWeight, 14, dt);
        // côté de la palette où est le palet : -1 revers, 1 coup droit ; entre les deux elle se lève et passe par-dessus
        float hand = Mathf.Lerp(Mathf.Clamp(swing / wide, -1, 1), 1, Mathf.Max(load, wind || strikeT < 0.62f ? 1 : 0)), hop = 0.07f * (1 - hand * hand);
        if (!wind) PuckSpot = TopHand + Quaternion.Euler(0, swing * Mathf.Rad2Deg, 0) * (Heel + U * 0.14f + Face * hand - TopHand);
        PuckSpot = new Vector3(PuckSpot.x, 0, PuckSpot.z);
        twist = Follow(twist, wTwist, wrist, dt);
        bend = Follow(bend, wBend, 12, dt);
        shift = Follow(shift, palette * turn, 9, dt);
        leanSide = Follow(leanSide, shift, 9, dt);

        // croisés : virage appuyé et lancé ; un croisé commencé va au bout, même si le virage est bref
        if (crossT <= 0 && crossS < 0.02f)
        {
            inside = leanSide < 0 ? -1 : 1;
            until = Mathf.Abs(leanSide) > 0.25f ? phase + 0.9f : 0;
        }
        bool crossing = pace > 3 && (phase < until ? leanSide * inside > -0.15f : crossT > 0 && leanSide * inside > 0.15f);
        crossT = Mathf.MoveTowards(crossT, crossing ? 1 : 0, dt * 2.5f);
        crossS = Follow(crossS, Ease(crossT), 14, dt); // passage en douceur, même si le croisé s'interrompt
        float cross = crossS * go;
        float look = leanSide * cross; // la tête et les épaules tournent dans le virage

        // le buste accompagne la foulée : il passe au-dessus de la jambe d'appui et tourne un peu
        var tip = Quaternion.Euler(0, 0, -leanSide * (27 + 6 * cross));
        body.localRotation = tip;
        float sway = -Mathf.Cos((phase - 0.12f) * Mathf.PI * 2) * go * (1 - cross);
        float drop = 0.03f + 0.035f * go + 0.09f * load + 0.04f * Mathf.Abs(leanSide) + 0.05f * cross + 0.1f * halt;
        const float R = Mathf.Rad2Deg, Tilt = 0.64f;
        float fold = Tilt + bend + 0.15f * go, spin = twist - 0.12f + 0.1f * sway + 0.17f * look, side = 0.1f * load - 0.06f - 0.06f * sway;
        var waistAt = new Vector3(0.05f * sway - 0.05f * weight, 0.9f - drop, -0.1f - 0.1f * halt + 0.07f * weight); // il s'assoit en arrière pour freiner
        var torso = Quaternion.Euler(fold * R, spin * R, side * R);
        pelvis.position = body.TransformPoint(waistAt);
        Rot(pelvis, Quaternion.Euler(fold * 0.4f * R, twist * 0.3f * R - 42 * halt, 0));
        Rot(chest, torso * upright);
        Rot(head, torso * Quaternion.Euler((0.06f - Tilt - 0.8f * (fold - Tilt)) * R, -spin * 0.85f * R + look * 20, -side * 0.85f * R)); // la tête reste levée : on regarde le jeu

        void Leg(Limb l, int s)
        {
            float u = phase + (s > 0 ? 0 : 0.5f), apart = Loop(Stride[0], u), p = go * Mathf.Clamp01((apart - 0.15f) / 0.35f);
            float x = s * Mathf.Lerp(0.31f, apart, go), z = Mathf.Lerp(0.03f - s * 0.05f * (1 - go), Loop(Stride[1], u), go), up = Mathf.Max(0, Loop(Stride[2], u)) * go, toe = s * (8 + 26 * p), roll = s * p * 14;
            if (cross > 0)
            {
                var path = s == inside ? Inner : Outer;
                float cx = Loop(path[0], u), ext = Mathf.Clamp01(-cx / 0.4f);
                x = Mathf.Lerp(x, inside * cx, cross);
                z = Mathf.Lerp(z, Loop(path[1], u), cross);
                up = Mathf.Lerp(up, Mathf.Max(0, Loop(path[2], u)), cross);
                p = Mathf.Lerp(p, ext, cross);
                toe = Mathf.Lerp(toe, inside * (s == inside ? 8 : 40 * cx), cross);
                roll = Mathf.Lerp(roll, -inside * ext * 14, cross);
            }
            // tir : l'appui passe de la jambe arrière (côté palette) à la jambe avant ; l'arrière s'allonge et la lame se lève
            float W = weight * (1 - cross) * (1 - halt), kick = s > 0 ? Mathf.Max(0, W) : 0;
            z += s > 0 ? -0.3f * kick : 0.14f * Mathf.Abs(W);
            up += 0.07f * kick * kick;
            var across = Quaternion.Euler(0, -58 * halt, 0); // le bassin se met en travers, le buste regarde toujours devant
            if (halt > 0)
            {
                x = Mathf.Lerp(x, s * 0.1f, halt);
                z = Mathf.Lerp(z, 0.02f + s * 0.25f, halt);
                (up, p, roll) = (up * (1 - halt), p * (1 - halt), roll * (1 - halt));
                toe = Mathf.Lerp(toe, -70, halt);
            }
            // talon levé en fin de poussée : la pointe reste sur la glace
            float th = p * 14 * Mathf.Deg2Rad, y = up + Ankle * Mathf.Cos(th) + 0.2f * Mathf.Sin(th);
            var hip = waistAt + Vector3.down * 0.03f + across * new Vector3(s * 0.092f, 0, 0);
            l.a.position = body.TransformPoint(hip);
            Vector3 leg = Quaternion.Inverse(tip) * new Vector3(x, 0, z) + Vector3.up * y - hip; // le corps penche, les lames restent sur la glace
            // presque tendue, la jambe approche de sa longueur en douceur : en butée, le genou claquerait
            float full = l.la + l.lb, over = leg.magnitude / full - 0.94f;
            if (over > 0) leg = leg.normalized * (full * (0.94f + 0.05f * (1 - Mathf.Exp(-over / 0.05f))));
            Reach(l, hip + leg, across * new Vector3(s * 0.3f * (1 - cross), 0, 1));
            Rot(l.c, Quaternion.Euler(-up * 160 + p * 14, toe, roll));
        }
        Leg(legL, -1);
        Leg(legR, 1);

        // crosse, sur la glace : on tourne autour de la main du haut ; quand le corps penche, le talon ne bouge pas, avec le palet
        var hold = Quaternion.Euler(0, swing * R, 0) * Quaternion.AngleAxis(-(lift + hop) * R, Vector3.Cross(Vector3.up, U));
        Vector3 shaft = hold * (TopHand - Heel), top = TopHand + reach, heel = top - shaft, blade = hold * (Heel + U * 0.14f - TopHand), aim = top + blade;
        float slide = Grab(ref top, ref heel, shaft.magnitude, tip * torso, tip * waistAt);
        var flat = Quaternion.Inverse(tip); // la crosse est rangée dans le corps, qui penche
        // la main a bougé : le manche pivote un peu autour d'elle, pour garder la palette contre le palet
        var move = Quaternion.FromToRotation(shaft, top - heel);
        float back = Vector3.SignedAngle(Vector3.ProjectOnPlane(move * blade, Vector3.up), Vector3.ProjectOnPlane(aim - top, Vector3.up), Vector3.up);
        stick.localRotation = flat * Quaternion.AngleAxis(Mathf.Clamp(back, -12, 12), Vector3.up) * move * hold;
        stick.localPosition = flat * top;
        Vector3 grip = stick.localRotation * LowHand, a = stick.localPosition, spine = torso * Vector3.up;
        // très penché ou accroupi, l'épaule descend : la main du haut descend un peu le long du manche, pour rester aussi bas que d'habitude (15 cm sous l'épaule)
        choke = Follow(choke, Mathf.Clamp((Vector3.Dot(a - At(armL.a), spine) + 0.15f) / Mathf.Max(0.5f, -Vector3.Dot(grip.normalized, spine)), 0, 0.13f), 9, dt);
        a += grip.normalized * choke;
        float close = Mathf.Max(0, At(armL.a).x - a.x); // la main du haut part plus dehors que l'épaule (virage penché) : le coude recule au lieu de monter
        void Arm(Limb l, int s, Vector3 hand, Vector3 pole, Vector3 dos, float wrist)
        {
            l.pole = Follow(l.pole, pole, 8, dt); // le coude pivote avec un peu d'inertie
            Reach(l, hand, l.pole);
            // le manche passe dans le creux des doigts, pouce vers la palette ; os de la main : x le long du manche, y vers le dos de la main, z vers le poignet
            var axis = grip.normalized;
            var y = Vector3.ProjectOnPlane(dos, axis).normalized;
            // `wrist` : angle entre l'avant-bras et le dos de la main dans la posture de base ; ailleurs la main tourne autour du manche avec l'avant-bras, sans casser le poignet
            var fore = Vector3.ProjectOnPlane(At(l.b) - At(l.c), axis);
            float roll = Vector3.SignedAngle(y, Quaternion.AngleAxis(wrist, axis) * fore, axis) * Mathf.Clamp01(fore.magnitude / 0.15f);
            y = Quaternion.AngleAxis(Mathf.Clamp(roll, -70, 70), axis) * y;
            Rot(l.c, Quaternion.LookRotation(s * Vector3.Cross(axis, y), y));
        }
        Arm(armL, -1, a, new Vector3(-1 + 3 * close, -0.3f, 0.4f - 12 * close), new Vector3(-0.8f, -0.51f, -0.3f), 50); // coude plié, sorti sur le côté, puis en arrière quand le corps penche ; les paumes se font face, manchettes vers le haut
        Arm(armR, 1, a + grip * Mathf.Max(0.5f, slide - 0.5f * choke / LowHand.magnitude), new Vector3(0.5f, -0.75f, -0.35f), new Vector3(0.5f, -0.22f, -0.83f), -50); // bras presque tendu, coude vers le bas ; la paume pousse le manche
    }

    static float Long(Limb l) => (l.la + l.lb) * 0.94f;

    /// Les bras ont une longueur fixe : c'est la crosse qui s'adapte. La main du haut reste à portée, celle du bas glisse le long du
    /// manche, le talon ne bouge sur la glace que s'il le faut. Renvoie la place de la main du bas (1 : normale).
    /// `torso`, `at` : le buste, dans le repère de la glace.
    float Grab(ref Vector3 top, ref Vector3 heel, float length, Quaternion torso, Vector3 at)
    {
        top = heel + (body.localRotation * top - heel).normalized * length;
        var back = Quaternion.Inverse(torso);
        // ramène une main devant la poitrine, sous l'épaule et à portée de bras
        Vector3 In(Vector3 p, Limb l)
        {
            Vector3 sh = back * (body.localRotation * At(l.a) - at), q = back * (p - at);
            q.z = Mathf.Max(q.z, 0.16f);
            q.y = Mathf.Min(q.y, sh.y - 0.1f);
            return torso * (sh + Vector3.ClampMagnitude(q - sh, Long(l))) + at;
        }
        float grip = LowHand.magnitude, slide = 1;
        for (int i = 0; ; i++)
        {
            top = In(top, armL);
            if (i == 5)
            {
                // le talon glisse sur la glace, à la distance du manche
                float h = top.y - heel.y;
                heel = new Vector3(top.x, heel.y, top.z) + new Vector3(heel.x - top.x, 0, heel.z - top.z).normalized * Mathf.Sqrt(Mathf.Max(0.01f, length * length - h * h));
            }
            // main du bas : le plus loin possible sur le manche sans tendre le bras au-delà de sa longueur
            var low = (heel - top).normalized * grip;
            slide = Mathf.Clamp(1 - 1.2f * ((top + low - body.localRotation * At(armR.a)).magnitude - Long(armR)) / grip, 0.5f, 1);
            if (i == 5) return slide;
            low = top + low * slide;
            var pull = In(low, armR) - low; // ce qui manque au bras du bas
            top += pull;
            heel += new Vector3(pull.x, 0, pull.z);
            top = heel + (top - heel).normalized * length;
        }
    }
}
