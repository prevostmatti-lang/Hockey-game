using System;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

/// Essai Unity : tu patines vers la cage, les trous du gardien s'ouvrent et se ferment, tu tires au bon endroit.
public class Game : MonoBehaviour
{
    public enum State { Menu, Skate, Aim, Shot, Result, End }

    /// Réglages repris de la version web (src/scenarios.js).
    public class Level
    {
        public string name, ages;
        public float goalie, shotTime, holeTime, aimSlow, shotMax, size, target;
    }

    public static readonly Level[] Levels =
    {
        new() { name = "U9", ages = "6-8 ans", goalie = 2.2f, shotTime = 3, holeTime = 1.1f, aimSlow = 0.3f, shotMax = 20, size = 0.85f, target = 62 },
        new() { name = "U11", ages = "9-10 ans", goalie = 3, shotTime = 2, holeTime = 0.8f, aimSlow = 0.35f, shotMax = 24, size = 1, target = 52 },
        new() { name = "U13", ages = "11-12 ans", goalie = 3.8f, shotTime = 1.2f, holeTime = 0.6f, aimSlow = 0.42f, shotMax = 28, size = 1.12f, target = 44 },
    };

    public const int Tries = 5;
    /// Cibles, vues du tireur : haut gauche, haut droit, bas gauche, bas droit, entre les jambières.
    static readonly Vector3[] Holes = { new(-0.7f, 1.02f, 0), new(0.7f, 1.02f, 0), new(-0.72f, 0.17f, 0), new(0.72f, 0.17f, 0), new(0, 0.2f, 0) };

    [NonSerialized] public State state = State.Menu;
    [NonSerialized] public Level level = Levels[0];
    [NonSerialized] public int tryNo, goals;
    [NonSerialized] public float aimLeft; // 1..0
    [NonSerialized] public Vector2 stickFrom, stickNow;
    [NonSerialized] public bool steering;
    [NonSerialized] public Camera cam;

    Skater me, keeper;
    readonly Puck puck = new();
    Transform puckT, ring, lampT;
    Material lampMat;
    Hud hud;
    Sfx sfx;
    System.Random rand = new();

    Vector3 pos, vel, camPos, camLook, keep;
    float yaw, camYaw, fov = 55, stateT, holeT, rest, lamp;
    readonly bool[] open = new bool[5];
    readonly float[] age = new float[5];
    int shotHole = -1;
    bool shotOpen, saved, carrying = true, struck;

    void Start()
    {
        Application.targetFrameRate = 60;
        Build();
        sfx = gameObject.AddComponent<Sfx>();
        hud = gameObject.AddComponent<Hud>();
        hud.Init(this);
        Demo();
    }

    // ---------- monde ----------
    public void Build()
    {
        RenderSettings.ambientMode = AmbientMode.Trilight;
        RenderSettings.ambientSkyColor = new Color(0.62f, 0.7f, 0.82f);
        RenderSettings.ambientEquatorColor = new Color(0.5f, 0.54f, 0.6f);
        RenderSettings.ambientGroundColor = new Color(0.52f, 0.55f, 0.6f); // la glace renvoie la lumière
        RenderSettings.fog = true;
        RenderSettings.fogMode = FogMode.Linear;
        RenderSettings.fogColor = new Color(0.05f, 0.09f, 0.18f);
        RenderSettings.fogStartDistance = 35;
        RenderSettings.fogEndDistance = 110;

        var world = new GameObject("Monde").transform;
        Rink.Build(world);
        var sun = new GameObject("Projecteurs").AddComponent<Light>();
        sun.type = LightType.Directional;
        sun.color = new Color(1, 0.965f, 0.9f);
        sun.intensity = 1.15f;
        sun.shadows = LightShadows.Soft;
        sun.shadowStrength = 0.55f;
        sun.transform.rotation = Quaternion.Euler(58, 28, 0);

        me = new Skater(world, false, "blue");
        keeper = new Skater(world, true, "red");
        var k = new MeshKit();
        k.Tube(new Vector3(0, -0.0127f, 0), new Vector3(0, 0.0127f, 0), 0.038f, MeshKit.C.Black, 20);
        k.Ball(Vector3.zero, new Vector3(0.0375f, 0.0128f, 0.0375f), MeshKit.C.Black, null, 20);
        puckT = k.Spawn("Palet", world, Mats.Matte).transform;
        var r = new MeshKit();
        for (int i = 0; i < 40; i++)
        {
            float a = i * Mathf.PI / 20, b = (i + 1) * Mathf.PI / 20;
            Vector3 P(float t, float d) => new(Mathf.Sin(t) * d, 0, Mathf.Cos(t) * d);
            r.Quad(P(a, 0.52f), P(a, 0.6f), P(b, 0.6f), P(b, 0.52f), MeshKit.C.Yellow);
        }
        ring = r.Spawn("Toi", world, Mats.Matte, false).transform;
        var l = new MeshKit();
        l.Ball(Vector3.zero, new Vector3(0.16f, 0.2f, 0.16f), MeshKit.C.Red);
        lampMat = new Material(Mats.Matte);
        lampMat.EnableKeyword("_EMISSION");
        lampMat.SetColor("_EmissionColor", Color.black);
        lampT = l.Spawn("Lampe de but", world, lampMat, false).transform;
        lampT.position = new Vector3(0, 2.8f, Rink.HZ + 0.1f);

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

        // reflets de l'aréna dans la glace et les visières : calculés une seule fois
        var probe = new GameObject("Reflets").AddComponent<ReflectionProbe>();
        probe.mode = ReflectionProbeMode.Realtime;
        probe.refreshMode = ReflectionProbeRefreshMode.ViaScripting;
        probe.timeSlicingMode = ReflectionProbeTimeSlicingMode.NoTimeSlicing;
        probe.resolution = 128;
        probe.size = new Vector3(70, 40, 100);
        probe.transform.position = new Vector3(0, 2.5f, 8);
        probe.RenderProbe();
    }

    /// Menu : le gardien et le joueur sont visibles derrière les boutons.
    public void Demo()
    {
        Time.timeScale = 1;
        state = State.Menu;
        Place(new Vector3(-2.2f, 0, 13.5f), 8);
        pos = me.root.position;
        camPos = new Vector3(-4.6f, 1.5f, 10.6f);
        camLook = new Vector3(0.4f, 0.9f, 19);
        fov = 42;
        hud?.Show();
    }

    void Place(Vector3 p, float angle)
    {
        pos = p;
        yaw = angle * Mathf.Deg2Rad;
        camYaw = yaw;
        vel = Forward * 2.5f;
        me.root.SetPositionAndRotation(pos, Quaternion.Euler(0, angle, 0));
        carrying = true;
        struck = false;
        shotHole = -1;
        saved = false;
        puck.inNet = false;
        puck.vel = Vector3.zero;
        rest = 0;
        aimLeft = 1;
        keeper.butterfly = 0;
        for (int i = 0; i < 5; i++) { open[i] = false; age[i] = 0; keeper.cover[i] = 1; }
        OpenOne(-1);
        OpenOne(-1);
        keep = new Vector3(0, 0, Rink.GoalZ - 1);
        MoveKeeper(0);
        PuckOnStick();
    }

    Vector3 Forward => new(Mathf.Sin(yaw), 0, Mathf.Cos(yaw));
    void PuckOnStick() => puck.pos = me.root.TransformPoint(Skater.PuckSpot + new Vector3(0, 0.02f, 0));

    // ---------- partie ----------
    public void Play(int lv)
    {
        level = Levels[lv];
        tryNo = goals = 0;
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
        hud?.Show();
    }

    void OpenOne(int not)
    {
        // jamais deux fois le même, et toute la cage y passe : pas seulement les lucarnes
        for (int guard = 0; guard < 20; guard++)
        {
            int i = rand.Next(5);
            if (i == not || open[i]) continue;
            open[i] = true;
            age[i] = 0;
            return;
        }
    }

    public float Openness(int i) => 1 - keeper.cover[i];
    public bool Closing(int i) => !open[i] && Openness(i) > 0.25f;
    public Vector3 HoleAt(int i) => i == 4 ? Vector3.Lerp(new Vector3(0, 0.2f, Rink.GoalZ), new Vector3(keep.x, 0.2f, keep.z), 0.6f) : Holes[i] + new Vector3(0, 0, Rink.GoalZ);

    public void Shoot(int i)
    {
        if (state != State.Aim) return;
        shotHole = i;
        shotOpen = Openness(i) > 0.45f;
        var target = i == 4 ? new Vector3(keep.x * 0.6f, 0.17f, Rink.GoalZ) : HoleAt(i);
        var d = target - pos;
        float rel = Mathf.DeltaAngle(yaw * Mathf.Rad2Deg, Mathf.Atan2(d.x, d.z) * Mathf.Rad2Deg) * Mathf.Deg2Rad;
        me.Strike(rel, Holes[i].y > 0.6f);
        struck = false;
        Go(State.Shot);
    }

    void Release()
    {
        struck = true;
        carrying = false;
        var target = shotHole == 4 ? new Vector3(keep.x * 0.6f, 0.17f, Rink.GoalZ) : HoleAt(shotHole);
        puck.pos.y = 0.05f;
        puck.hit = null;
        puck.vel = Puck.Aim(puck.pos, target, level.shotMax * 0.9f);
        if (Holes[shotHole].y < 0.6f) puck.vel.y = Mathf.Min(puck.vel.y, 2.4f);
        sfx?.Shot();
    }

    void Finish(bool goal)
    {
        if (state == State.Result) return;
        if (goal) { goals++; lamp = 2.2f; sfx?.Horn(); }
        Go(State.Result);
        hud?.Say(goal ? "BUT !" : shotHole < 0 ? "Trop tard : le gardien a tout fermé" : shotOpen ? "Raté de peu !" : "Arrêt : ce trou était fermé", goal);
    }

    // ---------- à chaque image ----------
    void Update()
    {
        float dt = Mathf.Min(Time.deltaTime, 0.05f);
        ReadInput(out var move);
        float slow = state == State.Aim ? level.aimSlow : state == State.Shot && struck ? 0.55f : 1;
        Time.timeScale = Mathf.MoveTowards(Time.timeScale, slow, Time.unscaledDeltaTime * 5);
        Tick(dt, Mathf.Min(Time.unscaledDeltaTime, 0.05f), move);
        hud.Refresh();
    }

    void ReadInput(out Vector2 move)
    {
        move = Vector2.zero;
        var p = Pointer.current;
        if (p != null)
        {
            var at = p.position.ReadValue();
            if (p.press.wasPressedThisFrame) { steering = !Hud.OverButton(at); stickFrom = at; }
            if (!p.press.isPressed) steering = false;
            stickNow = at;
            if (steering)
            {
                float r = Mathf.Min(Screen.width, Screen.height) * 0.17f;
                move = Vector2.ClampMagnitude((at - stickFrom) / r, 1);
                if ((at - stickFrom).magnitude > r * 1.4f) stickFrom = at - (at - stickFrom).normalized * r * 1.4f; // le joystick suit le pouce
            }
        }
        var k = Keyboard.current;
        if (k != null)
        {
            if (k.leftArrowKey.isPressed) move.x -= 1;
            if (k.rightArrowKey.isPressed) move.x += 1;
            if (k.upArrowKey.isPressed) move.y += 1;
            if (k.downArrowKey.isPressed) move.y -= 1;
        }
    }

    public void Tick(float dt, float real, Vector2 move)
    {
        stateT += real;
        lamp -= real;
        lampMat.SetColor("_EmissionColor", lamp > 0 && Mathf.Repeat(lamp, 0.4f) < 0.22f ? new Color(6, 0.3f, 0.2f) : Color.black);
        if (state is State.Skate or State.Aim or State.Shot or State.Result) Skate(dt, state is State.Skate or State.Aim ? move : Vector2.zero);
        else me.speed = Mathf.MoveTowards(me.speed, 0, dt * 3);
        me.load = Mathf.MoveTowards(me.load, state == State.Aim ? 1 : 0, dt * 6);

        float dist = new Vector2(pos.x, Rink.GoalZ - pos.z).magnitude;
        if (state == State.Skate)
        {
            rest -= dt;
            float angle = Mathf.Abs(Mathf.Atan2(pos.x, Rink.GoalZ - pos.z)) * Mathf.Rad2Deg;
            if (dist < 12.5f && dist > 4 && angle < 62 && rest <= 0) { aimLeft = 1; Go(State.Aim); }
            if (dist < 3.4f || pos.z > Rink.GoalZ - 1 || stateT > 25) { shotHole = -1; Finish(false); }
        }
        else if (state == State.Aim)
        {
            aimLeft -= real / (level.shotTime * 1.6f);
            if (aimLeft <= 0 || dist < 3.2f) { rest = 1.1f; Go(State.Skate); }
        }
        else if (state == State.Shot)
        {
            if (!struck && stateT > 0.07f) Release();
            if (struck) FlyShot(dt);
            if (stateT > 2.6f) Finish(false);
        }
        else if (state == State.Result)
        {
            FlyShot(dt);
            if (stateT > 1.9f) NextTry();
        }

        if (carrying) PuckOnStick();
        puckT.position = puck.pos;
        Keep(dt);
        me.Pose(dt);
        keeper.Pose(dt);
        ring.position = new Vector3(pos.x, 0.012f, pos.z);
        ring.gameObject.SetActive(state is State.Skate);
        View(real);
    }

    void Skate(float dt, Vector2 move)
    {
        float v = vel.magnitude, vmax = 6.2f, want;
        if (move.magnitude > 0.12f)
        {
            float to = Mathf.Atan2(move.x, Mathf.Max(move.y, -0.2f) + 0.35f); // par rapport à la caméra
            float heading = camYaw + Mathf.Clamp(to, -1.5f, 1.5f);
            float delta = Mathf.DeltaAngle(yaw * Mathf.Rad2Deg, heading * Mathf.Rad2Deg) * Mathf.Deg2Rad;
            float rate = Mathf.Clamp(delta * 4, -2.6f, 2.6f); // des carres, pas un pivot sur place
            yaw += rate * dt;
            me.turn = Mathf.Clamp(rate * v / 9, -1, 1);
            want = move.y < -0.35f ? 0 : vmax * Mathf.Clamp01(0.45f + move.magnitude * 0.6f);
        }
        else { me.turn = 0; want = Mathf.Max(0, v - 0.6f); }
        bool stop = move.y < -0.35f || state is State.Shot or State.Result; // après le tir on freine : on ne finit pas dans le gardien
        if (stop) want = 0;
        float acc = want > v ? 5.5f * (1 - 0.6f * v / vmax) : stop ? 7 : 0.5f;
        float sp = Mathf.MoveTowards(v, want, acc * dt);
        // la vitesse tourne vers l'avant du joueur, dans la limite de l'accroche des lames
        var goal = Forward * sp;
        vel = Vector3.MoveTowards(vel, goal, (9 + 6) * dt);
        pos += vel * dt;
        float gap = Rink.Edge(pos, out var o);
        if (gap < 0.6f)
        {
            pos -= o * (0.6f - gap);
            float vn = Vector3.Dot(vel, o);
            if (vn > 0) vel -= 1.1f * vn * o;
        }
        if (Mathf.Abs(pos.x) < 1.25f && pos.z > 25.5f && pos.z < 27.4f) { pos.z = 25.5f; vel *= 0.3f; }
        me.speed = Mathf.Max(want > v - 0.05f ? vel.magnitude : vel.magnitude * 0.35f, 0);
        me.root.SetPositionAndRotation(pos, Quaternion.Euler(0, yaw * Mathf.Rad2Deg, 0));
        sfx?.Glide(vel.magnitude / vmax);
    }

    void FlyShot(float dt)
    {
        if (carrying) return;
        var before = puck.pos;
        puck.Step(dt);
        if (puck.hit != null) { sfx?.Hit(puck.hit); puck.hit = null; }
        if (!shotOpen && !saved && before.z < keep.z && puck.pos.z >= keep.z)
        {
            // le palet arrive sur l'équipement : il est freiné et renvoyé
            saved = true;
            puck.pos = new Vector3(puck.pos.x, Mathf.Max(0.02f, puck.pos.y), keep.z - 0.25f);
            puck.vel = new Vector3((puck.pos.x - keep.x) * 4 + (float)rand.NextDouble() - 0.5f, 0.6f, -3.2f);
            sfx?.Save();
            Finish(false);
        }
        if (puck.inNet) Finish(true);
        else if (puck.pos.z > Rink.GoalZ + 1.2f && state == State.Shot) Finish(false);
    }

    void Keep(float dt)
    {
        bool frozen = state is State.Shot or State.Result;
        if (state is State.Skate or State.Aim or State.Menu)
        {
            holeT += dt;
            for (int i = 0; i < 5; i++) if (open[i]) age[i] += dt;
            if (holeT > level.holeTime * 0.5f)
            {
                holeT = 0;
                int old = -1;
                for (int i = 0; i < 5; i++) if (open[i] && age[i] > level.holeTime * 0.95f && (old < 0 || age[i] > age[old])) old = i;
                if (old >= 0) { open[old] = false; OpenOne(old); }
            }
        }
        for (int i = 0; i < 5; i++)
        {
            float to = open[i] ? 0 : 1;
            if (frozen) to = i == shotHole ? (shotOpen ? 0 : 1) : keeper.cover[i];
            keeper.cover[i] = Mathf.MoveTowards(keeper.cover[i], to, dt / (level.holeTime * 0.3f));
        }
        float bf = frozen && struck && shotHole is >= 2 ? 1 : frozen && struck ? 0.35f : 0;
        keeper.butterfly = Mathf.MoveTowards(keeper.butterfly, bf, dt * (bf > 0 ? 6 : 2));
        MoveKeeper(frozen ? dt * 0.15f : dt);
    }

    /// Il se place sur la ligne palet-centre de la cage, à un mètre de sa ligne : l'angle change quand on patine.
    void MoveKeeper(float dt)
    {
        var to = new Vector3(puck.pos.x, 0, Mathf.Min(puck.pos.z, Rink.GoalZ - 1.5f)) - new Vector3(0, 0, Rink.GoalZ);
        var spot = new Vector3(0, 0, Rink.GoalZ) + to.normalized * 1.0f;
        var was = keep;
        keep = dt <= 0 ? spot : Vector3.MoveTowards(keep, spot, level.goalie * dt);
        keeper.speed = dt > 0 ? (keep - was).magnitude / dt : 0;
        var face = new Vector3(puck.pos.x, 0, Mathf.Min(puck.pos.z, keep.z - 1)) - keep;
        keeper.root.SetPositionAndRotation(keep, Quaternion.LookRotation(face));
        keeper.root.localScale = Vector3.one * Mathf.Lerp(1, level.size, 0.8f);
    }

    // ---------- caméra ----------
    void View(float dt)
    {
        bool tall = cam.aspect < 1;
        var goal = new Vector3(0, 0.75f, Rink.GoalZ);
        Vector3 at = camPos, look = camLook;
        float f = tall ? 64 : 46, k = 5;
        if (state is State.Menu or State.End)
        {
            at = new Vector3(tall ? -4.4f : -5.2f, 1.45f, tall ? 9.6f : 10.6f);
            look = new Vector3(tall ? -1.6f : 0.2f, tall ? 0.2f : 0.8f, 18);
            f = tall ? 58 : 40;
        }
        else if (state == State.Aim || (state is State.Shot or State.Result && shotHole >= 0))
        {
            // par-dessus l'épaule, avec un zoom : on voit vraiment ce que le gardien laisse ouvert
            var d = (goal - pos).normalized;
            at = pos + Vector3.up * 1.85f + d * 0.25f - Vector3.Cross(Vector3.up, d) * 0.1f;
            look = goal + Vector3.up * (tall ? -0.35f : -0.05f);
            float dist = Mathf.Max(3, (goal - at).magnitude);
            float half = Mathf.Atan((tall ? 1.35f : 2.7f) / dist); // la cage occupe les deux tiers de la largeur sur un téléphone tenu droit
            f = 2 * Mathf.Atan(Mathf.Tan(half) / cam.aspect) * Mathf.Rad2Deg;
            f = Mathf.Clamp(f, 14, 62);
            k = 7;
            if (state != State.Aim) k = 0; // la caméra ne bouge plus : on suit le palet des yeux
        }
        else
        {
            float to = Mathf.Atan2(-pos.x, Rink.GoalZ + 4 - pos.z); // la caméra garde la cage en vue
            float want = Mathf.LerpAngle(yaw * Mathf.Rad2Deg, to * Mathf.Rad2Deg, 0.6f);
            camYaw = Mathf.LerpAngle(camYaw * Mathf.Rad2Deg, want, 1 - Mathf.Exp(-2.5f * dt)) * Mathf.Deg2Rad;
            var d = new Vector3(Mathf.Sin(camYaw), 0, Mathf.Cos(camYaw));
            at = pos - d * (tall ? 4.4f : 4.9f) + Vector3.up * (tall ? 2.6f : 2.1f);
            look = pos + d * 5 + Vector3.up * 0.6f;
            f += Mathf.Clamp01(vel.magnitude / 6) * 9; // la vue s'élargit avec la vitesse
            k = 9;
        }
        float a = dt <= 0 ? 1 : 1 - Mathf.Exp(-k * dt);
        camPos = Vector3.Lerp(camPos, at, a);
        camLook = Vector3.Lerp(camLook, look, a);
        fov = Mathf.Lerp(fov, f, a);
        bool eyes = state == State.Aim || (state is State.Shot or State.Result && shotHole >= 0);
        me.Show(!eyes || state == State.Aim && new Vector2(camPos.x - pos.x, camPos.z - pos.z).magnitude > 2);
        cam.transform.position = camPos;
        cam.transform.LookAt(camLook);
        cam.fieldOfView = fov;
    }
}
