using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

/// Essai Unity : tu patines, tu lèves la tête, tu swipes vers le haut quand tu veux tirer, puis tu touches le trou ouvert.
public class Game : MonoBehaviour
{
    public enum State { Menu, Skate, Aim, Shot, Loose, Result, Replay, End } // Loose : rebond, le palet est libre ; Replay : ralenti du but

    /// Réglages repris de la version web (src/scenarios.js).
    public class Level
    {
        public string name, ages;
        public float goalie, shotTime, holeTime, aimSlow, shotMax, size, skull, target, exact, scatter, bite, hands, quick, misread; // skull : tête par rapport au corps ; bite : à quel point le gardien mord aux feintes ; hands : temps de réaction avant que sa main ou sa jambe parte (s) ; quick : vitesse de ses gestes (1 : presque adulte) ; misread : erreur de lecture du tir (m)
    }

    public static readonly Level[] Levels =
    {
        new() { name = "U9", ages = "6-8 ans", goalie = 2.2f, shotTime = 3, holeTime = 1.1f, aimSlow = 0.3f, shotMax = 20, size = 0.85f, skull = 1.17f, target = 62, exact = 0.35f, scatter = 0.06f, bite = 0.5f, hands = 0.41f, quick = 0.57f, misread = 0.27f },
        new() { name = "U11", ages = "9-10 ans", goalie = 3, shotTime = 2, holeTime = 0.8f, aimSlow = 0.35f, shotMax = 24, size = 1, skull = 1.1f, target = 52, exact = 0.65f, scatter = 0.12f, bite = 0.38f, hands = 0.35f, quick = 0.75f, misread = 0.2f },
        new() { name = "U13", ages = "11-12 ans", goalie = 3.8f, shotTime = 1.2f, holeTime = 0.6f, aimSlow = 0.42f, shotMax = 28, size = 1.06f, skull = 1.06f, target = 44, exact = 0.95f, scatter = 0.18f, bite = 0.25f, hands = 0.28f, quick = 0.95f, misread = 0.12f },
    };

    public const int Tries = 5;
    /// Cibles, vues du tireur : haut gauche, haut droit, bas gauche, bas droit, entre les jambières.
    static readonly Vector3[] Holes = { new(-0.7f, 1.02f, 0), new(0.7f, 1.02f, 0), new(-0.72f, 0.17f, 0), new(0.72f, 0.17f, 0), new(0, 0.2f, 0) };

    [NonSerialized] public State state = State.Menu;
    [NonSerialized] public Level level = Levels[0];
    [NonSerialized] public int tryNo, goals;
    [NonSerialized] public string marks = ""; // un chiffre par essai : 1 pour un but, plus 2 pour une feinte
    [NonSerialized] public float aimLeft; // 1..0
    [NonSerialized] public Camera cam;

    Skater me;
    [NonSerialized] public Goalie keeper;
    readonly Fingers fingers = new();
    readonly Puck puck = new();
    Transform puckT, lampT, arrow, spot; // arrow : flèche au sol vers le palet libre ; spot : anneau autour de lui
    Material lampMat;
    TrailRenderer trail;
    LensDistortion lens;
    Snow snow;
    float scrape; // glace grattée : 0 à 1, signe = côté du virage
    bool braking;
    readonly Vector4[] feet = new Vector4[4];
    Hud hud;
    Replay replay;
    float steer; // vitesse à laquelle il tourne (rad/s)
    Vector3 tv; // place de la caméra du ralenti
    Sfx sfx;
    System.Random rand = new();

    Vector3 pos, vel, camPos, camLook, keep;
    float yaw, camYaw, fov = 55, stateT, lamp;
    int shotHole = -1;
    readonly float[] room = new float[5]; // place réelle pour le palet dans chaque trou (0 : fermé, 1 : grand)
    bool shotOpen, saved, caught, under, rang, carrying = true, struck; // caught : dans la mitaine ; under : le gardien est couché dessus
    float still, safe; // palet qui traîne devant le gardien ; temps pour jouer un rebond repris avant d'être harponné
    Vector3 grab; // le palet repris rejoint la palette en un instant, sans se téléporter
    bool seek; float seekThumb; // le pouce pousse vers le palet libre (et sa direction à ce moment-là)
    float flight, lag; // temps depuis le tir ; retard du gardien à contre-pied
    float shotPower = 1, shotZ, near; // départ du tir ; avancée de la caméra derrière lui (0..1)
    int cut; // dernier côté pris en patinant (-1 gauche, 1 droite)
    float cutT, beat; // moment de ce crochet ; temps pendant lequel le gardien reste à contre-pied
    bool deked;
    int tricks; // feintes déjà tentées pendant cette montée : il se méfie
    Vector3 shotAt, stopAt; // point visé dans la cage ; point où le palet croise le gardien
    public Fingers Fingers => fingers;
    readonly List<Transform> lamps = new();
    public Miroir mirror;
    /// Profil « ULTRA REALISM » : tous les sièges, cinq ombres, miroir plus fin. Sinon la version téléphone. À choisir avec ?ultra ou ?leger dans l'adresse.
    public static bool Ultra = true;

    void Start()
    {
        Application.targetFrameRate = 60;
        var url = Application.absoluteURL;
        Ultra = url.Contains("ultra") || !url.Contains("leger") && !Application.isMobilePlatform;
        Build();
        sfx = gameObject.AddComponent<Sfx>();
        hud = gameObject.AddComponent<Hud>();
        hud.Init(this);
#if !UNITY_WEBGL || UNITY_EDITOR
        fingers.down = f => Touch(f.now);
        fingers.up = f => { if (f.Flick(out float a, out float w)) Swipe(a, w); };
#endif
        Demo();
    }

    // ---------- monde ----------
    public void Build()
    {
        // toute la lumière est mesurée par Cycles : 1 = la glace au milieu de la zone d'attaque
        RenderSettings.ambientMode = AmbientMode.Custom;
        RenderSettings.defaultReflectionMode = DefaultReflectionMode.Custom;
        RenderSettings.customReflectionTexture = Resources.Load<Cubemap>("Art/reflet");
        RenderSettings.fog = true;
        RenderSettings.fogMode = FogMode.Linear;
        RenderSettings.fogColor = new Color(0.16f, 0.18f, 0.2f); // air froid, à peine laiteux au loin
        RenderSettings.fogStartDistance = 10;
        RenderSettings.fogEndDistance = 420;

        var world = new GameObject("Monde").transform;
        Rink.Build(world, Ultra);
        // cinq projecteurs font les ombres des joueurs : un principal, quatre autour (le reste de leur lumière est déjà dans les sondes et la glace)
        Light Lamp(string name, LightType type, float power, float tilt, float turn)
        {
            var q = new GameObject(name).AddComponent<Light>();
            q.type = type;
            q.color = new Color(1, 0.985f, 0.955f);
            q.intensity = power;
            q.shadows = LightShadows.Soft;
            q.shadowStrength = 1;
            q.transform.rotation = Quaternion.Euler(tilt, turn, 0);
            return q;
        }
        Lamp("Projecteurs", LightType.Directional, 0.3f, 66, 24);
        for (int i = 0; i < (Ultra ? 4 : 2); i++)
        {
            const float far = 40;
            var spotlight = Lamp("Projecteur " + i, LightType.Spot, (Ultra ? 0.23f : 0.46f) * far * far, 56 + i % 2 * 8, Ultra ? 70 + i * 90 : 110 + i * 150);
            spotlight.range = 60;
            spotlight.spotAngle = 40; // de si loin, la lumière arrive partout pareil
            spotlight.innerSpotAngle = 39;
            spotlight.GetUniversalAdditionalLightData().softShadowQuality = SoftShadowQuality.Low;
            lamps.Add(spotlight.transform);
        }

        me = new Skater(world);
        Shape();
        keeper = new Goalie(world);
        puck.cage = Rink.goal;
        var k = new MeshKit();
        k.Tube(new Vector3(0, -0.0127f, 0), new Vector3(0, 0.0127f, 0), 0.038f, MeshKit.C.Black, 20);
        k.Ball(Vector3.zero, new Vector3(0.0375f, 0.0128f, 0.0375f), MeshKit.C.Black, null, 20);
        var puckGo = k.Spawn("Palet", world, Mats.Matte);
        puckT = puckGo.transform;
        trail = puckGo.AddComponent<TrailRenderer>(); // traînée du tir : on suit le palet des yeux
        trail.sharedMaterial = Mats.Sign(Texture2D.whiteTexture);
        trail.sharedMaterial.SetColor("_BaseColor", new Color(1, 0.55f, 0.1f));
        trail.time = 0.1f;
        trail.startWidth = 0.05f;
        trail.endWidth = 0;
        trail.shadowCastingMode = ShadowCastingMode.Off;
        snow = new Snow(world);
        replay = new Replay(me, Rink.goal, me.root, keeper.root, puckT, Rink.goal.Bottle);
        arrow = new GameObject("Flèche").transform;
        spot = new GameObject("Anneau").transform;
        foreach (var (e, col) in new[] { (0.06f, Color.white), (0, new Color(1, 0.3f, 0)) })
        {
            // orange, avec un bord blanc : elle se voit aussi sur le logo et les lignes
            Vector3 V(float x, float z) => new(x, e > 0 ? 0 : 0.006f, z);
            var paint = Mats.Sign(Texture2D.whiteTexture);
            paint.SetColor("_BaseColor", col);
            var m = new MeshKit();
            m.Quad(V(0, 1.95f + 1.6f * e), V(0.48f + 1.6f * e, 1.3f - e), V(-0.48f - 1.6f * e, 1.3f - e), V(0, 1.95f + 1.6f * e), MeshKit.C.White);
            m.Quad(V(-0.17f - e, 0.8f - e), V(-0.17f - e, 1.3f), V(0.17f + e, 1.3f), V(0.17f + e, 0.8f - e), MeshKit.C.White);
            m.Spawn("Flèche", arrow, paint, false);
            var o = new MeshKit();
            for (int i = 0; i < 28; i++)
            {
                Vector3 P(int k, float d) => V(Mathf.Sin(k * Mathf.PI / 14) * d, Mathf.Cos(k * Mathf.PI / 14) * d);
                o.Quad(P(i, 0.26f - e / 2), P(i, 0.38f + e / 2), P(i + 1, 0.38f + e / 2), P(i + 1, 0.26f - e / 2), MeshKit.C.White);
            }
            o.Spawn("Anneau", spot, paint, false);
        }
        var l = new MeshKit();
        l.Surf(18, 10, (u, v) => { var q = MeshKit.Round(u, 0.085f * MeshKit.End(0.5f + v * 0.5f, 3), 0.085f * MeshKit.End(0.5f + v * 0.5f, 3), 2); return new Vector3(q.x, v * 0.19f, q.y); }, (_, _) => MeshKit.C.Red);
        var foot = new MeshKit();
        foot.Box(new Vector3(0, -0.05f, 0), new Vector3(0.3f, 0.1f, 0.2f), MeshKit.C.Dark);
        foot.Bar(new Vector3(0, -0.1f, 0), new Vector3(0, -0.75f, 0), 0.05f, 0.05f, MeshKit.C.Steel);
        lampMat = new Material(Mats.Matte);
        lampMat.SetColor("_Glow", Color.black);
        lampT = l.Spawn("Lampe de but", world, lampMat, false).transform;
        lampT.position = new Vector3(0, 2.75f, Rink.HZ + 0.1f);
        foot.Spawn("Boîtier", lampT, Mats.Matte, false);

        cam = new GameObject("Caméra").AddComponent<Camera>();
        cam.gameObject.AddComponent<AudioListener>();
        cam.nearClipPlane = 0.1f;
        cam.farClipPlane = 130;
        cam.clearFlags = CameraClearFlags.SolidColor;
        cam.backgroundColor = RenderSettings.fogColor;
        cam.GetUniversalAdditionalCameraData().renderPostProcessing = true;
        cam.GetUniversalAdditionalCameraData().antialiasing = AntialiasingMode.None;

        var vol = new GameObject("Rendu").AddComponent<Volume>();
        vol.isGlobal = true;
        vol.priority = 10;
        vol.sharedProfile = Resources.Load<VolumeProfile>("Look");
        lens = vol.profile.Add<LensDistortion>(true);

        mirror = new Miroir(cam, Ultra ? 0.6f : 0.4f);
        foreach (var t in new[] { arrow, spot }) foreach (var q in t.GetComponentsInChildren<Transform>()) q.gameObject.layer = Rink.IceLayer;
    }

    /// Appelé par la page : son coupé (1) ou non (0).
    public void Mute(int off) => AudioListener.volume = off > 0 ? 0 : 1;

    bool left;
    /// Côté de la palette : 1 gaucher, 0 droitier.
    public void Hand(int l) { left = l > 0; Shape(); }
    void Shape() => me.Shape(left, Mathf.Lerp(1, level.size, 0.8f), level.skull); // même règle de taille que le gardien

    /// Menu : le gardien et le joueur sont visibles derrière les boutons.
    public void Demo()
    {
        Time.timeScale = 1;
        state = State.Menu;
        Place(new Vector3(-6, 0, 0), 0);
        vel = Forward * 6;
        camPos = Vector3.zero; // la vue se place d'un coup (voir View)
    }

    public void Place(Vector3 p, float angle)
    {
        pos = p;
        yaw = angle * Mathf.Deg2Rad;
        camYaw = yaw;
        vel = Forward * 2.5f;
        me.root.SetPositionAndRotation(pos, Quaternion.Euler(0, angle, 0));
        snow.Clear();
        replay.Clear();
        steer = 0;
        Own();
        safe = 0;
        grab = Vector3.zero;
        keeper.wantL = keeper.wantR = 0;
        keeper.beaten = false;
        keeper.quick = level.quick;
        deked = false;
        tricks = 0;
        beat = 0;
        puck.body = Touched;
        Rink.goal.Reset();
        for (int i = 0; i < 5; i++) keeper.cover[i] = 1;
        stance = Stances[0];
        shade = 0;
        keep = new Vector3(0, 0, Rink.GoalZ - 1);
        MoveKeeper(0);
        PuckOnStick();
    }

    /// Le palet est sur sa crosse : au départ, ou en reprenant un rebond.
    void Own()
    {
        carrying = true;
        struck = saved = caught = under = rang = puck.inNet = false;
        shotHole = keeper.saveHole = -1;
        cut = 0;
        aimLeft = 1;
        puck.vel = puck.spin = Vector3.zero;
        puck.rot = Quaternion.identity;
        puck.hit = null;
    }

    Vector3 Forward => new(Mathf.Sin(yaw), 0, Mathf.Cos(yaw));
    void PuckOnStick() => puck.pos = OnStick + grab;
    Vector3 OnStick => me.root.TransformPoint(me.PuckSpot + new Vector3(0, 0.02f, 0));
    static float Flat(Vector3 a, Vector3 b) => new Vector2(a.x - b.x, a.z - b.z).magnitude;

    // ---------- partie ----------
    public void Play(int lv)
    {
        level = Levels[lv];
        Shape();
        tryNo = goals = 0;
        marks = "";
        sfx?.Tap();
        NextTry();
    }

    void NextTry()
    {
        if (tryNo >= Tries) { Go(State.End); return; }
        tryNo++;
        float x = (float)rand.NextDouble() * 12 - 6;
        Place(new Vector3(x, 0, 1 + (float)rand.NextDouble() * 3), Mathf.Atan2(-x * 0.5f, 22) * Mathf.Rad2Deg);
        camPos = pos - Forward * 4.6f + Vector3.up * 2.7f;
        camLook = pos + Forward * 6;
        Go(State.Skate);
    }

    void Go(State s)
    {
        state = s;
        stateT = 0;
    }

    /// Changement de direction devant la cage : si le gardien mord, il part un peu du mauvais côté et un trou s'ouvre de l'autre.
    /// Il mord plus souvent si on coupe vif, franchement et à la bonne distance ; moins si on répète.
    void Feints(float dt)
    {
        beat -= dt;
        if (beat > 0 || state != State.Skate || !InRange) return;
        var d = (new Vector3(0, 0, Rink.GoalZ) - pos).normalized;
        float side = Vector3.Dot(vel, Vector3.Cross(Vector3.up, d));
        if (Mathf.Abs(side) < 2) return; // il faut vraiment partir d'un côté, puis de l'autre : un petit virage n'est pas une feinte
        int s = side > 0 ? 1 : -1;
        if (cut == -s && stateT - cutT < 1.25f) // à pleine vitesse, un crochet vif prend 0,9 s
        {
            float far = (pos - keep).magnitude, q = 0.4f * Mathf.InverseLerp(1.25f, 0.65f, stateT - cutT) + 0.3f * Mathf.InverseLerp(2, 4, Mathf.Abs(side)) + 0.3f * Mathf.InverseLerp(14, 9, far) * Mathf.InverseLerp(2, 4, far);
            bool bites = rand.NextDouble() < level.bite * (0.35f + 0.85f * q) * Mathf.Pow(0.6f, tricks);
            if (bites)
            {
                beat = 0.6f + 0.5f * level.bite;
                deked = true;
                stance = Stances[s > 0 ? 7 : 4]; // il pousse du mauvais côté
                stanceT = beat + level.holeTime * 0.5f;
                sfx?.Tap();
                hud?.Say("⭐ Feinte !", false);
            }
            tricks++;
        }
        cut = s;
        cutT = stateT;
    }
    public bool Deked => deked;
    public bool Caught => caught || under;

    /// Attitudes entières, comme un vrai gardien : ce sont elles qui laissent des trous (numéros de Holes).
    /// shade : côté vers lequel il s'est décalé (+1 : à droite du tireur).
    class Stance { public int shade; public bool down; public int[] open; }
    static readonly Stance[] Stances =
    {
        new() { open = new[] { 2, 3 } }, // position de base
        new() { down = true, open = new[] { 0, 1 } }, // papillon trop tôt
        new() { shade = 1, open = new[] { 0, 2 } }, new() { shade = 1, down = true, open = new[] { 0 } }, new() { shade = 1, open = new[] { 4, 2 } }, // décalé, papillon décalé, en pleine poussée
        new() { shade = -1, open = new[] { 1, 3 } }, new() { shade = -1, down = true, open = new[] { 1 } }, new() { shade = -1, open = new[] { 4, 3 } },
    };
    Stance stance = Stances[0];
    float stanceT, shade;

    void NextStance()
    {
        // il ne tombe en papillon que si un tir menace, et se relève toujours entre deux ; de côté, il protège plutôt son poteau proche
        bool threat = state == State.Aim || (puck.pos - keep).magnitude < 9;
        // le joueur traverse : s'il se décale, c'est en l'accompagnant, jamais à contresens ; l'espace s'ouvre derrière lui
        var can = System.Array.FindAll(Stances, s => s != stance && (!s.down || (threat && !stance.down)) && (s.shade * vel.x >= 0 || Mathf.Abs(vel.x) < 1.5f));
        var next = can[rand.Next(can.Length)];
        if (Mathf.Abs(puck.pos.x) > 2.5f && next.shade * puck.pos.x < 0) next = can[rand.Next(can.Length)];
        stance = next;
        stanceT = level.holeTime * (0.8f + 0.4f * (float)rand.NextDouble());
    }

    public float Openness(int i) => room[i];

    /// Un palet passerait-il ? On suit sa trajectoire vers chaque trou et on mesure la place qu'il reste jusqu'au corps du gardien.
    void Measure(int i)
    {
        Vector3 to = i == 4 ? FiveHole : HoleAt(i), way = to - pos;
        var from = me.root.TransformPoint(me.ShotSpot(Mathf.DeltaAngle(yaw * Mathf.Rad2Deg, Mathf.Atan2(way.x, way.z) * Mathf.Rad2Deg) * Mathf.Deg2Rad)) + vel * 0.15f; // le palet part du bout du geste, un instant plus tard
        var ghost = new Puck { pos = new Vector3(from.x, 0.05f, from.z), vel = Launch(from, to) };
        float gap = 1;
        for (int n = 0; n < 250 && ghost.pos.z < Rink.GoalZ - 0.05f; n++)
        {
            float far = (ghost.pos - keep).magnitude;
            if (far < 1.9f) gap = Mathf.Min(gap, keeper.Near(ghost.pos, out _));
            ghost.Step((far > 2.3f ? 0.25f : 0.03f) / ghost.vel.magnitude);
        }
        room[i] = Mathf.Clamp01((gap - Contact) / 0.1f);
    }
    int look; // une cible mesurée par image : chacune est à jour douze fois par seconde
    const float Contact = 0.035f;
    Vector3 FiveHole => new(keep.x * 0.6f, 0.13f, Rink.GoalZ);
    Vector3 Launch(Vector3 from, Vector3 to)
    {
        from.y = 0.05f;
        float run = Mathf.Max(0, Vector3.Dot(vel, (to - from).normalized)); // l'élan du patineur s'ajoute au palet
        var v = Puck.Aim(from, to, level.shotMax * Mathf.Lerp(0.8f, 1, shotPower) + 0.5f * run);
        if (to.y < 0.4f) v.y = Mathf.Min(v.y, 2.4f);
        return v;
    }
    public bool Closing(int i) => room[i] > 0 && room[i] < 0.55f; // le trou se referme (ou il est tout petit)
    public Vector3 HoleAt(int i) => i == 4 ? Vector3.Lerp(new Vector3(0, 0.2f, Rink.GoalZ), new Vector3(keep.x, 0.2f, keep.z), 0.6f) : Holes[i] + new Vector3(0, 0, Rink.GoalZ);

    /// Un doigt se pose : pendant la visée, on tire là où il touche la cage.
    void Touch(Vector2 at)
    {
        if (state == State.Replay) { NextTry(); return; } // toucher l'écran passe le ralenti
        if (state != State.Aim) return;
        int best = -1;
        float near = Mathf.Min(Screen.width, Screen.height) * 0.13f;
        for (int i = 0; i < 5; i++)
        {
            float d = ((Vector2)cam.WorldToScreenPoint(HoleAt(i)) - at).magnitude;
            if (d < near) { near = d; best = i; }
        }
        if (best < 0) return;
        // le point exact touché compte : trop près du poteau, c'est le poteau (les petits sont plus aidés)
        var ray = cam.ScreenPointToRay(at);
        var hit = ray.GetPoint((Rink.GoalZ - ray.origin.z) / ray.direction.z);
        Shoot(best, Vector3.Lerp(Vector3.zero, hit - HoleAt(best), level.exact));
    }

    /// Tape lue par la page web : « x y », de 0 à 1 depuis le coin en bas à gauche.
    public void Tapped(string s)
    {
        var p = s.Split(' ');
        var c = System.Globalization.CultureInfo.InvariantCulture;
        Touch(new Vector2(float.Parse(p[0], c) * Screen.width, float.Parse(p[1], c) * Screen.height));
    }

    /// Swipe lu par la page web : « angle force ».
    public void Flicked(string s)
    {
        var p = s.Split(' ');
        var c = System.Globalization.CultureInfo.InvariantCulture;
        Swipe(float.Parse(p[0], c), float.Parse(p[1], c));
    }

    /// Swipe rapide vers le haut : c'est le joueur, et lui seul, qui décide de tirer.
    public void Swipe(float angle, float power)
    {
        if (state != State.Skate) return;
        var d = new Vector3(0, 0, Rink.GoalZ) - pos;
        float off = Mathf.Abs(Mathf.DeltaAngle(camYaw * Mathf.Rad2Deg + angle * 52, Mathf.Atan2(d.x, d.z) * Mathf.Rad2Deg));
        if (d.z < 0.8f) { hud?.Say("Reviens devant la cage pour tirer", false); return; }
        if (d.magnitude > Range) { hud?.Say("Trop loin : approche-toi encore", false); return; }
        if (off > 40) { hud?.Say("Swipe en direction de la cage", false); return; }
        shotPower = power;
        aimLeft = 1;
        sfx?.Tap();
        for (int i = 0; i < 5; i++) Measure(i);
        stanceT = Mathf.Clamp(stanceT, level.holeTime * 0.3f, level.holeTime * 0.45f); // le temps de voir les trous ; puis il bouge, attendre c'est perdre sa chance
        Go(State.Aim);
    }
    const float Range = 18;
    public bool InRange => state == State.Skate && Rink.GoalZ - pos.z > 0.8f && (new Vector3(0, 0, Rink.GoalZ) - pos).magnitude < Range;

    public void Shoot(int i, Vector3 off = default)
    {
        if (state != State.Aim) return;
        shotHole = i;
        Measure(i);
        shotOpen = room[i] > 0;
        lag = beat > 0 ? 0.2f : 0;
        var hole = i == 4 ? FiveHole : HoleAt(i);
        float n = level.scatter;
        shotAt = hole + new Vector3(off.x + ((float)rand.NextDouble() - 0.5f) * n, off.y + ((float)rand.NextDouble() - 0.5f) * n, 0);
        shotAt.x = Mathf.Clamp(shotAt.x, -1.02f, 1.02f);
        shotAt.y = Mathf.Clamp(shotAt.y, 0.06f, 1.32f);
        shotAt.z = Rink.GoalZ;
        var d = shotAt - pos;
        float rel = Mathf.DeltaAngle(yaw * Mathf.Rad2Deg, Mathf.Atan2(d.x, d.z) * Mathf.Rad2Deg) * Mathf.Deg2Rad;
        me.Strike(rel, Holes[i].y > 0.6f, Launch(puck.pos, shotAt).magnitude - Vector3.Dot(vel, d.normalized)); // la crosse avance déjà avec lui
        struck = false;
        Go(State.Shot);
    }

    void Release()
    {
        struck = true;
        carrying = false;
        shotZ = Mathf.Min(puck.pos.z, Rink.GoalZ - 2);
        near = 0;
        puck.pos.y = 0.05f;
        puck.hit = null;
        puck.vel = Launch(puck.pos, shotAt);
        flight = 0;
        puck.spin = new Vector3(0, 1400, 0);
        sfx?.Shot();
        // où le palet croisera-t-il le gardien ? c'est là qu'il envoie son gant, son bouclier ou sa jambière
        var fwd = keeper.root.forward;
        var ghost = new Puck { pos = puck.pos, vel = puck.vel };
        for (int i = 0; i < 400 && Vector3.Dot(ghost.pos - keep, fwd) > 0.33f; i++) ghost.Step(0.005f);
        // un enfant lit moins bien la trajectoire : il vise un peu à côté
        stopAt = ghost.pos + keeper.root.right * (((float)rand.NextDouble() * 2 - 1) * level.misread) + Vector3.up * (((float)rand.NextDouble() * 2 - 1) * level.misread);
        stopAt.y = Mathf.Max(0.05f, stopAt.y);
        replay.Left();
        puck.Step(me.Late);
    }

    string why = "";
    void Finish(bool goal)
    {
        if (state == State.Result) return;
        keeper.beaten = goal;
        if (goal) { goals++; lamp = 2.6f; sfx?.Horn(); sfx?.Crowd(1); Rink.crowd.Cheer(2.6f); replay.Goal(); }
        else sfx?.Crowd(0.45f);
        marks += (goal ? 1 : 0) + (deked ? 2 : 0);
        Go(State.Result);
        hud?.Say(goal ? deked ? "BUT ! ⭐" : "BUT !" : shotHole < 0 ? why : rang ? "POTEAU !" : !saved ? "Raté de peu !" : (caught ? "Attrapé ! " : "Arrêt ! ") + (shotOpen ? shotHole >= 2 && Flat(pos, keep) < Close ? "De près, il ferme le bas" : "Tire de plus près" : "Ce trou était fermé"), goal);
    }

    /// Le gardien ou le poteau a repoussé le tir : le palet est à prendre.
    void Loosen(string text)
    {
        saved = true; // il ne l'arrête plus : le palet ricoche sur lui
        rang = seek = false;
        still = 0;
        hud?.Say(text, false); // petit message : le grand cacherait le palet
        Go(State.Loose);
    }

    void Rebound(float dt)
    {
        if (stateT > 0.4f) keeper.saveHole = -1; // son geste est fini, il se relève
        FlyShot(dt);
        if (state != State.Loose) return;
        if (stateT > 0.15f && puck.pos.y < 0.3f && Flat(puck.pos, OnStick) < 0.95f)
        {
            grab = puck.pos - OnStick;
            Own();
            safe = 2.5f;
            sfx?.Tap();
            if (pos.z > Rink.GoalZ - 1) hud?.Say("Pouce vers le bas : reviens devant la cage", false);
            Go(State.Skate);
            return;
        }
        // il ne couvre qu'un palet qui traîne devant lui, si le joueur n'arrive pas
        still = Flat(puck.pos, keep) < 1.3f && puck.vel.magnitude < 2 && Flat(puck.pos, pos) > 2.5f ? still + dt : 0;
        bool gone = puck.pos.z < 6; // il a quitté la zone d'attaque : l'essai est fini
        if (still < 0.8f && stateT < 15 && !gone) return;
        under = still >= 0.8f;
        shotHole = -1;
        why = under ? "Le gardien couvre le palet !" : gone ? "Le palet est sorti de la zone" : "Trop long : l'arbitre a sifflé";
        Finish(false);
    }

    // ---------- à chaque image ----------
    void Update()
    {
        float dt = Mathf.Min(Time.deltaTime, 0.05f);
        fingers.canSteer = state != State.Aim; // poser le pouce avant le début de l'essai suivant marche aussi
        fingers.Read();
        var move = fingers.Move;
        Time.timeScale = Mathf.MoveTowards(Time.timeScale, Slow, Time.unscaledDeltaTime * 5);
        Tick(dt, Mathf.Min(Time.unscaledDeltaTime, 0.05f), move);
        if (fingers.Space && state == State.Skate) Swipe(0, 0.6f);
        hud?.Refresh();
        Ease();
    }

    int slow, seen;
    /// Téléphone lent : si trop d'images prennent plus de 22 ms, l'image devient un peu moins fine, et le jeu reste fluide.
    void Ease()
    {
        if (stateT < 0.5f) return; // un changement d'écran peut accrocher, ça ne compte pas
        if (Time.unscaledDeltaTime > 0.022f) slow++;
        if (++seen < 120) return;
        if (slow > 60 && UniversalRenderPipeline.asset.renderScale > 0.71f) UniversalRenderPipeline.asset.renderScale -= 0.15f;
        slow = seen = 0;
    }

    /// Ralenti : pendant la visée, puis quand le palet arrive au gardien et entre dans la cage.
    public float Slow => state == State.Aim ? level.aimSlow
        : state == State.Shot && struck ? Rink.GoalZ - puck.pos.z < 2.5f ? 0.2f : 0.55f
        : state == State.Result && puck.inNet && stateT < 0.7f ? 0.3f : 1;

    public void Tick(float dt, float real, Vector2 move)
    {
        stateT += real;
        lamp -= real;
        lampMat.SetColor("_Glow", lamp > 0 && Mathf.Repeat(lamp, 0.4f) < 0.22f ? new Color(6, 0.3f, 0.2f) : Color.black);
        if (state == State.Menu) { camYaw += 0.95f * dt; Skate(dt, new Vector2(0, 1)); } // au menu, il tourne autour du logo
        else if (state == State.Replay)
        {
            Rink.crowd.Step(real);
            if (!replay.Play(real)) NextTry();
            View(real);
            return;
        }
        else if (state is State.Skate or State.Aim or State.Shot or State.Loose or State.Result) Skate(dt, state is State.Skate or State.Aim or State.Loose ? move : Vector2.zero);
        else me.speed = Mathf.MoveTowards(me.speed, 0, dt * 3);
        me.load = Mathf.MoveTowards(me.load, state == State.Aim ? 1 : 0, dt * 6);

        safe -= real;
        grab *= Mathf.Exp(-dt / 0.05f);

        // le gardien bouge avant le palet : le palet touche le corps tel qu'on le verra à l'écran
        Keep(dt);
        keeper.Pose(dt);
        if (state == State.Skate)
        {
            // pas de visée automatique : on tire quand on swipe vers le haut
            if (safe <= 0 && (pos - keep).magnitude < 1.5f && Rink.GoalZ - pos.z > 0.2f)
            {
                // trop près : le gardien pique le palet avec sa crosse
                carrying = false;
                puck.pos.y = 0.02f;
                puck.vel = new Vector3(pos.x < 0 ? -5 : 5, 0, -4);
                sfx?.Hit("board");
                shotHole = -1;
                why = "Harponné ! Tire avant d'être sur lui";
                Finish(false);
            }
            else if (stateT > 40) { shotHole = -1; why = "Trop long : l'arbitre a sifflé"; Finish(false); }
        }
        else if (state == State.Aim)
        {
            aimLeft -= real / (level.shotTime * 1.6f);
            if (aimLeft <= 0 || (pos - keep).magnitude < (safe > 0 ? 1 : 1.9f)) { hud?.Say("Trop tard : reswipe pour tirer", false); Go(State.Skate); }
        }
        else if (state == State.Shot)
        {
            if (struck) FlyShot(dt);
            if (stateT > 3.5f) Finish(false);
        }
        else if (state == State.Loose) Rebound(dt);
        else if (state == State.Result)
        {
            FlyShot(dt);
            if (keeper.beaten && replay.Ready && stateT > 1.7f)
            {
                var after = me.root.position;
                replay.Start();
                replay.Play(0);
                trail.Clear();
                snow.Clear();
                // un peu devant le tireur, du côté où il ne va pas (sinon du côté du milieu) : on voit sa crosse, puis le palet filer vers la cage
                var line = (Rink.goal.root.position - me.root.position).normalized;
                var right = Vector3.Cross(Vector3.up, line);
                float drift = Vector3.Dot(after - me.root.position, right), away = Mathf.Abs(drift) > 0.4f ? -Mathf.Sign(drift) : me.root.position.x > 0 ? -1 : 1;
                tv = me.root.position + line * 2.6f + right * (away * 3.6f) + Vector3.up * 1.15f;
                hud?.Say("🎬 Ralenti", false);
                Go(State.Replay);
            }
            else if (stateT > 2.7f) NextTry();
        }

        Feints(dt);
        Rink.goal.Step(dt);
        Rink.crowd.Step(real);
        me.Pose(dt);
        if (carrying) PuckOnStick(); // après la pose : le palet est là où la palette vient d'arriver
        if (state == State.Shot && !struck && !me.Winding) Release();
        snow.Step(dt, me, vel, scrape, braking, cam.transform);
        if (caught) puck.pos = Vector3.Lerp(puck.pos, keeper.Pocket, 1 - Mathf.Exp(-30 * dt)); // il glisse au fond du panier
        if (under) puck.pos = Vector3.Lerp(puck.pos, keep + Vector3.up * 0.02f, 1 - Mathf.Exp(-9 * dt)); // il tombe, et le gardien se couche dessus
        if (state == State.Aim) Measure(look = (look + 1) % 5);
        puckT.SetPositionAndRotation(puck.pos, puck.rot);
        trail.emitting = state == State.Shot && struck;
        spot.gameObject.SetActive(state == State.Loose);
        spot.position = new Vector3(puck.pos.x, 0.012f, puck.pos.z);
        arrow.gameObject.SetActive(state == State.Loose && Flat(puck.pos, pos) > 2.2f);
        arrow.SetPositionAndRotation(new Vector3(pos.x, 0.012f, pos.z), Quaternion.Euler(0, Mathf.Atan2(puck.pos.x - pos.x, puck.pos.z - pos.z) * Mathf.Rad2Deg, 0));
        if (state != State.Menu) replay.Record(dt);
        View(real);
    }

    /// Où aller pour rejoindre `to` : tout droit, ou d'abord vers un coin si la cage et le gardien sont sur le chemin.
    Vector3 Around(Vector3 to)
    {
        bool cut = false;
        for (int i = 0; i <= 20; i++)
        {
            var q = Vector3.Lerp(pos, to, i / 20f);
            cut |= Mathf.Abs(q.x) < 1.6f && q.z > 24.9f && q.z < 27.8f && Flat(q, to) > 1.1f; // un palet contre la cage s'attrape sans la contourner
        }
        if (!cut) return to;
        float side = Mathf.Abs(pos.x) > 0.3f ? pos.x : to.x, front = 24.5f, behind = 28.2f;
        bool up = to.z > pos.z, clear = Mathf.Abs(pos.x) > 1.9f; // déjà sur le côté : il longe la cage
        return new Vector3(side < 0 ? -2.2f : 2.2f, 0, up == clear ? behind : front);
    }

    void Skate(float dt, Vector2 move)
    {
        const float Curve = 6.2f, Straight = 8; // m/s dans un virage appuyé, en ligne droite
        float v = vel.magnitude, vmax = Straight, want;
        bool stop = state == State.Result || state == State.Shot && (struck && flight > 0.4f || Flat(pos, keep) < 4.5f); // il finit son geste, puis il freine avant le gardien
        bool soft = cam.aspect < 1 && state != State.Menu; // en portrait l'image est étroite : un virage y paraît bien plus violent
        // Les carres tiennent une force de côté limitée : lancé, le virage est large ; plus lent, il devient serré (rayon = v² / accroche).
        float grip = soft ? 11.5f : 13.5f, sharp = Mathf.Min(soft ? 1.8f : 2.6f, grip / Mathf.Max(v, 1)), bend = 0, rate = 0;
        if (move.magnitude > 0.12f)
        {
            float to = Mathf.Atan2(move.x, Mathf.Max(move.y, -0.2f) + 0.35f); // par rapport à la caméra
            float heading = camYaw + Mathf.Clamp(to, -1.5f, 1.5f);
            float delta = Mathf.DeltaAngle(yaw * Mathf.Rad2Deg, heading * Mathf.Rad2Deg) * Mathf.Deg2Rad;
            bool wide = false, back = move.y < -0.35f;
            float Turn(float a, float b) => Mathf.DeltaAngle(a * Mathf.Rad2Deg, b * Mathf.Rad2Deg) * Mathf.Deg2Rad;
            if (state == State.Loose)
            {
                // palet libre, pouce de son côté (même vers le bas) : il s'aligne dessus, et freine s'il va trop vite pour tourner
                var way = puck.pos + puck.vel * 0.3f - pos;
                float dir = Mathf.Atan2(way.x, way.z), thumb = Mathf.Atan2(move.x, move.y);
                if (!seek || Mathf.Abs(Turn(seekThumb, thumb)) > 0.7f) { seek = Mathf.Abs(Turn(camYaw + thumb, dir)) < 1.2f; seekThumb = thumb; } // la caméra tourne : le choix tient tant que le pouce ne change pas
                if (seek) { way = Around(pos + way) - pos; delta = Turn(yaw, Mathf.Atan2(way.x, way.z)); }
                wide = v > 0.3f && Flat(way, Vector3.zero) < 2.4f * v * Mathf.Sin(Mathf.Min(Mathf.PI / 2, Mathf.Abs(delta))) / sharp;
            }
            else if (seek = state == State.Skate && back && pos.z > Rink.GoalZ - (seek ? 6 : 1))
            {
                // palet repris derrière la cage, pouce vers le bas : il la contourne et revient devant
                var way = Around(new Vector3(pos.x, 0, Rink.GoalZ - 8)) - pos;
                delta = Turn(yaw, Mathf.Atan2(way.x, way.z));
            }
            stop |= seek ? wide : back;
            rate = Mathf.Clamp(delta * (soft ? 3 : 4), -sharp, sharp);
            bend = Mathf.Abs(rate) / sharp;
            vmax = Mathf.Lerp(Straight, Curve, bend);
            want = vmax * Mathf.Clamp01(0.45f + move.magnitude * 0.6f) * (soft ? 1 - 0.3f * bend : 1);
        }
        else { seek = false; want = Mathf.Max(0, v - 0.6f); }
        steer = Mathf.Lerp(steer, rate, 1 - Mathf.Exp(-10 * dt)); // passer d'une carre à l'autre prend un instant
        yaw += steer * dt;
        me.turn = Mathf.Clamp(Mathf.Atan(steer * v / 9.81f) / 0.88f, -1, 1); // il se penche juste assez pour tenir son virage
        if (stop) want = 0;
        float acc = want > v ? Mathf.Lerp(8.5f, 5.5f, bend) * (1 - 0.6f * v / vmax) * me.Drive : stop ? 7 : 0.5f + bend; // les carres mordent un peu, mais il garde sa glisse
        float sp = Mathf.MoveTowards(v, want, acc * dt);
        scrape = stop ? v / 5 : bend > 0.4f ? Mathf.Sign(me.turn) * (bend - 0.4f) * v / 6 : 0;
        me.brake = braking = stop && v > 1;
        // la vitesse tourne vers l'avant du joueur, dans la limite de l'accroche des lames
        var goal = Forward * sp;
        vel = Vector3.MoveTowards(vel, goal, (grip + 3) * dt);
        pos += vel * dt;
        float gap = Rink.Edge(pos, out var o);
        if (gap < 0.6f)
        {
            pos -= o * (0.6f - gap);
            float vn = Vector3.Dot(vel, o);
            if (vn > 0) vel -= 1.1f * vn * o;
        }
        float beside = 1.25f - Mathf.Abs(pos.x), front = pos.z - 25.5f, behind = 27.4f - pos.z;
        if (Mathf.Min(beside, front, behind) > 0)
        {
            // la cage : il ressort du côté par où il est entré
            if (front <= beside && front <= behind) pos.z = 25.5f;
            else if (beside <= behind) pos.x = Mathf.Sign(pos.x) * 1.25f;
            else pos.z = 27.4f;
            vel *= 0.3f;
        }
        // on ne passe pas à travers le gardien
        var off = pos - keep;
        off.y = 0;
        if (off.magnitude < 1.05f && off.sqrMagnitude > 1e-4f)
        {
            var side = off.normalized;
            pos = new Vector3(keep.x, 0, keep.z) + side * 1.05f;
            float into = Vector3.Dot(vel, side);
            if (into < 0) vel -= into * side;
        }
        me.speed = Mathf.Max(want > v - 0.05f ? vel.magnitude : vel.magnitude * 0.35f, 0);
        me.root.SetPositionAndRotation(pos, Quaternion.Euler(0, yaw * Mathf.Rad2Deg, 0));
        sfx?.Glide(state == State.Menu ? 0 : vel.magnitude / Straight, state == State.Menu ? 0 : Mathf.Abs(scrape));
        if (me.Pushed && state != State.Menu) sfx?.Stride(vel.magnitude / Straight);
    }

    void FlyShot(float dt)
    {
        if (carrying || caught || under) return;
        puck.Step(dt);
        if (puck.hit != null)
        {
            sfx?.Hit(puck.hit);
            if (puck.hit is "post" or "bar")
            {
                Rink.goal.Knock(puck.hitVel, puck.pos);
                rang = true;
            }
            puck.hit = null;
        }
        // il lui faut le temps de lire le tir, puis sa main ou sa jambe part vers le palet : de près, elle arrive trop tard
        flight += dt;
        if (flight > level.hands + lag && !saved && !puck.inNet && shotHole >= 0 && (keeper.saveHole >= 0 || puck.pos.z < keep.z)) // déjà passé : il ne part plus
        {
            var p = keeper.savePoint = keeper.root.InverseTransformPoint(stopAt); // à chaque image : il glisse en même temps
            if (keeper.saveHole < 0) keeper.saveHole = p.y > 0.38f ? p.x > 0 ? 0 : 1 : Mathf.Abs(p.x) < 0.2f ? 4 : p.x > 0 ? 2 : 3;
        }
        if (puck.inNet) Finish(true);
        else if (puck.pos.z > Rink.GoalZ + 1.2f && state == State.Shot) Finish(false);
        else if (rang && state == State.Shot && puck.vel.z < 0 && puck.pos.z < Rink.GoalZ - 0.6f) Loosen("Poteau ! Le palet revient en jeu");
    }

    /// À chaque petit pas du palet : touche-t-il le corps du gardien qu'on voit ?
    bool Touched()
    {
        if (caught || shotHole < 0 || puck.inNet || !struck || (puck.pos - keep).magnitude > 1.9f) return false;
        float d = keeper.Near(puck.pos, out var part);
        if (d > Contact) return false;
        if (saved || puck.vel.z <= 0) { Ricochet(d); return false; }
        stopAt = puck.pos;
        Save(part, d);
        return true;
    }

    /// Après un rebond ou un poteau, le palet ricoche encore sur ce qu'on voit du gardien.
    void Ricochet(float d, float bounce = 0.3f)
    {
        float Gap(Vector3 step) => keeper.Near(puck.pos + step, out _);
        Vector3 x = Vector3.right * 0.02f, y = Vector3.up * 0.02f, z = Vector3.forward * 0.02f, n = new(Gap(x) - Gap(-x), Mathf.Max(0, Gap(y) - Gap(-y)), Gap(z) - Gap(-z)); // il peut retomber sur une jambière
        // un bras ou une jambière est venu dessus : il ressort devant lui (ou derrière, s'il revenait du poteau)
        if (d <= 0 || n.sqrMagnitude < 1e-8f) n = keeper.root.forward * (keeper.root.InverseTransformPoint(puck.pos).z < 0 ? -1 : 1);
        n = n.normalized;
        puck.pos += n * (Contact - d);
        float vn = Vector3.Dot(puck.vel, n);
        if (vn < 0) puck.vel -= (1 + bounce) * vn * n;
    }

    /// Le palet arrive sur l'équipement : chaque pièce le renvoie à sa façon.
    void Save(string part, float d)
    {
        saved = true;
        float any = (float)rand.NextDouble();
        switch (part)
        {
            case "glove": caught = true; puck.vel = puck.spin = Vector3.zero; break; // mitaine : il le garde
            case "body": case "blocker" when keeper.root.InverseTransformPoint(stopAt).z <= 0.3f: under = true; break; // plastron : il tombe, le gardien se couche dessus
            case var _ when any > 0.8f: under = true; break; // bien maîtrisé
            default:
                // il repart selon l'endroit touché et la matière : bouclier dur, jambières plus molles
                Ricochet(d, part == "blocker" ? 0.5f : 0.38f);
                puck.vel = Vector3.ClampMagnitude(puck.vel, 4 + 3 * (float)rand.NextDouble()); // la mousse avale le plus gros du choc : le rebond reste jouable
                break;
        }
        puck.spin = new Vector3(any * 700, 600, 300);
        sfx?.Save();
        if (caught || under) Finish(false); // l'essai s'arrête seulement s'il tient le palet
        else Loosen("Rebond ! Le palet est libre");
    }

    const float Close = 9; // plus près, le palet arrive avant la fin de son temps de réaction
    void Keep(float dt)
    {
        bool frozen = state is State.Shot or State.Result;
        if (beat <= 0 && !frozen)
        {
            stanceT -= dt;
            if (stanceT <= 0) NextStance();
        }
        for (int i = 0; i < 5; i++)
        {
            float to = System.Array.IndexOf(stance.open, i) >= 0 ? 0 : 1;
            if (frozen) to = keeper.cover[i];
            keeper.cover[i] = Mathf.MoveTowards(keeper.cover[i], to, dt / (level.holeTime * 0.3f));
        }
        if (!frozen) shade = Mathf.MoveTowards(shade, stance.shade * (Mathf.Abs(vel.x) < 1.5f ? 0.2f : 0.12f), level.goalie * 0.3f * dt);
        // tir de près : pas le temps de lire où va le palet ; il a vu l'armé, donc il tombe en papillon dès le départ pour couvrir le bas
        bool block = state == State.Shot && struck && flight > level.hands * 0.5f && (pos - keep).magnitude < Close;
        keeper.wantL = keeper.wantR = stance.down || under || block || keeper.saveHole >= 2 ? 1 : 0; // les deux jambes se couchent ensemble : papillon, ou tir bas à arrêter
        keeper.still = state == State.Loose && keeper.saveHole >= 0;
        // palet loin : il reste haut et détendu ; un tir menace : il descend et écarte les patins
        float far = (puck.pos - keep).magnitude;
        keeper.ready = state is State.Skate or State.Menu ? Mathf.InverseLerp(17, 11, far) : 1;
        keeper.post = !frozen && Mathf.Abs(puck.pos.x) > 3 && far < 6 ? (puck.pos.x > 0 ? -1 : 1) : frozen ? keeper.post : 0; // il nous fait face : notre droite est sa gauche
        var see = keeper.root.InverseTransformPoint(puck.pos);
        keeper.look = Mathf.Atan2(see.x, Mathf.Max(0.3f, see.z));
        MoveKeeper(dt);
    }

    const float Lead = 0.15f, Push = 0.2f; // il vise la place où le palet sera dans 0,15 s ; ses patins mettent 0,2 s à l'y amener
    Vector3 read, faceTo, keepV; // le palet tel qu'il le lit, ce qu'il regarde, sa vitesse

    /// Il se place sur la ligne palet-centre de la cage, à un mètre de sa ligne : l'angle change quand on patine.
    /// Il suit le mouvement qu'il voit ; un crochet le prend donc à contre-pied. Il ne connaît jamais un tir avant son départ.
    void MoveKeeper(float dt)
    {
        var line = new Vector3(0, 0, Rink.GoalZ);
        float front = Rink.GoalZ - 0.9f;
        bool gone = state == State.Shot && struck; // le tir est parti : il lui faut un temps de réaction pour lire la nouvelle trajectoire
        if (dt <= 0 || state != State.Result && !(gone && flight < level.hands + lag))
        {
            var going = carrying ? vel : puck.vel;
            float t = dt <= 0 ? 0 : going.z > 0.1f ? Mathf.Clamp((front - puck.pos.z) / going.z, 0, Lead) : Lead;
            read = puck.pos + going * t;
        }
        if (!gone && state != State.Result) faceTo = Vector3.Lerp(puck.pos, read, 0.5f); // il ne se tourne pas pendant l'arrêt : il glisse face au tireur
        var to = new Vector3(read.x, 0, Mathf.Min(read.z, front)) - line;
        float wide = Mathf.Abs(to.x) / Mathf.Max(0.1f, -to.z), out_ = Mathf.Lerp(0.85f, 0.62f, Mathf.Clamp01((wide - 0.8f) / 1.6f)); // angle fermé : il recule contre son poteau
        var spot = line + to.normalized * out_;
        spot.x += beat > 0 ? -cut * 0.24f : shade;
        // il pousse, prend de la vitesse, puis freine sur ses carres
        keepV = dt <= 0 ? Vector3.zero : Vector3.MoveTowards(keepV, Vector3.ClampMagnitude((spot - keep) / Push, level.goalie), level.goalie * 3.5f * dt);
        keep = dt <= 0 ? spot : keep + keepV * dt;
        var q = Quaternion.LookRotation(new Vector3(faceTo.x, 0, Mathf.Min(faceTo.z, keep.z - 0.7f)) - keep);
        keeper.root.SetPositionAndRotation(keep, dt <= 0 ? q : Quaternion.Slerp(keeper.root.rotation, q, 1 - Mathf.Exp(-10 * dt)));
        keeper.root.localScale = Vector3.one * Mathf.Lerp(1, level.size, 0.8f);
        float sl = dt > 0 ? Vector3.Dot(keepV, keeper.root.right) : 0;
        keeper.slide = Mathf.Lerp(keeper.slide, sl, dt > 0 ? 1 - Mathf.Exp(-9 * dt) : 1);
    }

    // ---------- caméra ----------
    void View(float dt)
    {
        bool tall = cam.aspect < 1;
        var goal = new Vector3(0, 0.75f, Rink.GoalZ);
        Vector3 at = camPos, look = camLook;
        float f = tall ? 64 : 46, k = 5, round = 0;
        if (state is State.Menu or State.End)
        {
            // toute la patinoire, qui balance doucement : le logo et le titre tombent sur le plafond sombre
            float w = Mathf.Sin(Time.unscaledTime * 0.12f);
            at = new Vector3(w * 3, 2.8f, -19);
            look = new Vector3(w * -2, tall ? 2.8f : 1.7f, 0); // couché : le tableau d'affichage reste hors de l'image
            f = tall ? 64 : 50;
            if (camPos == Vector3.zero) { camPos = at; camLook = look; fov = f; }
        }
        else if (state == State.Replay)
        {
            // caméra de télévision : elle ne bouge pas, elle pivote et zoome, du geste du tireur jusqu'au but
            float fly = Mathf.SmoothStep(0, 1, replay.Fly);
            Vector3 man = me.root.TransformPoint(new Vector3(0.25f, 0.72f, 0.35f)), disc = puckT.position + Vector3.up * 0.15f;
            var gap = Vector3.ProjectOnPlane(tv - me.root.position, Vector3.up);
            if (gap.magnitude < 3) tv += gap.normalized * (3 - gap.magnitude); // il arrive dessus : elle recule
            tv.z = Mathf.Min(tv.z, Rink.GoalZ - 4); // jamais dans le coin ni derrière la cage
            tv.x = Mathf.Clamp(tv.x, -Rink.HX + 0.6f, Rink.HX - 0.6f);
            at = tv;
            look = Vector3.Lerp(man, Vector3.Lerp(disc, goal + Vector3.down * 0.15f, 0.5f), fly);
            f = 2 * Mathf.Atan(Mathf.Lerp(1.15f, 1.35f, fly) / (look - at).magnitude) * Mathf.Rad2Deg;
            if (tall) f = Mathf.Min(70, f * 1.25f);
            k = stateT <= 0 ? 1000 : 9;
        }
        else if (state == State.Aim || (state is State.Shot or State.Result && shotHole >= 0))
        {
            // par-dessus l'épaule, avec un zoom : on voit vraiment ce que le gardien laisse ouvert
            var d = (goal - pos).normalized;
            at = pos + Vector3.up * 1.85f + d * 0.25f - Vector3.Cross(Vector3.up, d) * 0.1f;
            look = goal + Vector3.up * (tall ? 0.05f : 0.02f);
            k = 7;
            float wide = tall ? 1.35f : 2.7f; // la cage occupe les deux tiers de la largeur sur un téléphone tenu droit
            if (state != State.Aim)
            {
                // le tir est parti : la caméra avance derrière le palet, du côté visé, pour voir le palet passer le gardien et finir au filet
                bool legs = shotHole == 4; // entre les jambes : de plus en côté, sinon le gardien cache le palet derrière lui
                float side = Mathf.Sign(legs ? pos.x : Holes[shotHole].x);
                if (struck) near = Mathf.Max(near, Mathf.Clamp01((puck.pos.z - shotZ) / (Rink.GoalZ - 1 - shotZ)));
                at = Vector3.Lerp(at, goal + (legs ? new Vector3(side * 1.9f, 1.35f, -2.2f) : new Vector3(side * 1.6f, 0.95f, -2.6f)), near);
                look = Vector3.Lerp(look, goal + (legs ? new Vector3(0, -0.35f, -0.6f) : new Vector3(side * 0.25f, -0.2f, -0.1f)), near);
                k = struck ? 8 : 0;
                wide = Mathf.Lerp(wide, tall ? 1 : 2.2f, near);
            }
            float dist = Mathf.Max(3, (goal - at).magnitude);
            float half = Mathf.Atan(wide / dist);
            f = 2 * Mathf.Atan(Mathf.Tan(half) / cam.aspect) * Mathf.Rad2Deg;
            f = Mathf.Clamp(f, 14, 62);
        }
        else
        {
            float to = Mathf.Atan2(-pos.x, Rink.GoalZ + 4 - pos.z); // la caméra garde la cage en vue
            float want = Mathf.LerpAngle(yaw * Mathf.Rad2Deg, to * Mathf.Rad2Deg, 0.6f);
            camYaw = Mathf.LerpAngle(camYaw * Mathf.Rad2Deg, want, 1 - Mathf.Exp(-2.5f * dt)) * Mathf.Deg2Rad;
            var d = new Vector3(Mathf.Sin(camYaw), 0, Mathf.Cos(camYaw));
            at = pos - d * (tall ? 3.2f : 2.9f) + Vector3.up * (tall ? 2.1f : 1.7f);
            look = pos + d * 5 + Vector3.up * 0.6f;
            f = (tall ? 84 : 68) + Mathf.Clamp01(vel.magnitude / 7) * 12; // grand angle, qui s'élargit encore avec la vitesse
            round = 0.5f;
            k = 9;
        }
        float a = dt <= 0 ? 1 : 1 - Mathf.Exp(-k * dt);
        camPos = Vector3.Lerp(camPos, at, a);
        camLook = Vector3.Lerp(camLook, look, a);
        fov = Mathf.Lerp(fov, f, a);
        bool eyes = state == State.Aim || (state is State.Shot or State.Result && shotHole >= 0);
        me.Show(!eyes || state == State.Aim && new Vector2(camPos.x - pos.x, camPos.z - pos.z).magnitude > 2);
        for (int i = 0; i < 4; i++)
        {
            var foot = i < 2 ? me.Foot(i) : keeper.Foot(i - 2) + keeper.root.forward * 0.1f; // le bas des jambières dépasse devant les patins
            feet[i] = new Vector4(foot.x, foot.z, i < 2 ? 0.07f : 0.17f, Mathf.Clamp01(1.4f - foot.y * 4)); // un patin levé n'assombrit plus la glace
        }
        Shader.SetGlobalVectorArray("_Under", feet);
        cam.transform.position = camPos;
        cam.transform.LookAt(camLook);
        cam.fieldOfView = fov;
        Frame();
        // effet fish-eye, seulement quand on patine : il s'efface vite pour viser, les cibles sont posées sur l'image droite
        lens.intensity.value = Mathf.Lerp(lens.intensity.value, round, dt <= 0 ? 1 : 1 - Mathf.Exp(-(round > 0 ? 6 : 16) * dt));
        if (lens.intensity.value < 0.001f) lens.intensity.value = 0; // presque nul, la carte graphique le lit comme zéro et brouille toute l'image
        float bulge = Mathf.Max(0.01f, lens.intensity.value) * 160 * Mathf.Deg2Rad;
        lens.scale.value = 0.7071f * bulge / Mathf.Atan(1.4142f * Mathf.Tan(bulge / 2)); // juste assez de zoom pour que les coins restent dans l'image (formule de Lens Distortion, URP)
    }

    /// Rendu : miroir de la glace, projecteurs autour de l'action, lumière de la salle là où est le joueur. À refaire quand la caméra bouge.
    public void Frame()
    {
        mirror.Place();
        var mid = Vector3.Lerp(me.root.position, keeper.root.position, 0.5f);
        mid = Vector3.MoveTowards(me.root.position, mid, 9);
        foreach (var l in lamps) l.position = mid - l.forward * 40;
        RenderSettings.ambientProbe = Rink.Ambient(me.root.position);
    }
}
