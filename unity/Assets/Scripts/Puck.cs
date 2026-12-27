using UnityEngine;

/// Palet : glisse, air, rebonds sur les bandes, les poteaux, la barre et le filet.
public class Puck
{
    public Vector3 pos, vel;
    public bool inNet;
    public string hit; // dernier choc : "post", "bar", "board", "net"
    public Vector3 hitVel;
    public Quaternion rot = Quaternion.identity;
    public Vector3 spin; // degrés par seconde
    public Cage cage; // le but attaqué
    public System.Func<bool> body; // le palet vient-il de toucher le gardien ? (alors il s'arrête là)
    float quiet; // le filet ne « sonne » qu'une fois par choc
    const float G = 9.81f, R = 0.038f, T = 0.0127f, Post = Cage.Tube;

    public void Step(float dt)
    {
        if (dt <= 0) return;
        bool near = Mathf.Abs(pos.x) < 1.4f && pos.z > Rink.GoalZ - 0.4f && pos.z < Rink.GoalZ + 1.7f;
        // tout près de la cage on découpe finement : rien n'est traversé et le filet reste stable
        int n = Mathf.Max(1, Mathf.CeilToInt(Mathf.Max(vel.magnitude * dt / 0.025f, near ? dt / 0.003f : 0)));
        float h = dt / n;
        quiet -= dt;
        for (int i = 0; i < n; i++) { Small(h); if (body != null && body()) break; }
        // il tourne à plat ; après un choc il voltige, puis se recouche sur la glace
        rot = Quaternion.Euler(spin * dt) * rot;
        spin *= Mathf.Exp(-0.9f * dt);
        if (pos.y < 0.03f)
        {
            var flat = Quaternion.FromToRotation(rot * Vector3.up, Vector3.up * Mathf.Sign((rot * Vector3.up).y + 1e-4f)) * rot;
            rot = Quaternion.Slerp(rot, flat, 1 - Mathf.Exp(-14 * dt));
            spin.x *= Mathf.Exp(-12 * dt);
            spin.z *= Mathf.Exp(-12 * dt);
        }
    }

    void Small(float h)
    {
        bool air = pos.y > 0.021f || vel.y > 0;
        var flat = new Vector3(vel.x, 0, vel.z);
        float sp = flat.magnitude;
        if (sp > 0) flat *= Mathf.Max(0, sp - (0.0034f * sp * sp + (air ? 0 : 0.7f)) * h) / sp;
        float vy = vel.y, was = pos.z - Rink.GoalZ;
        pos += flat * h;
        if (air)
        {
            pos.y += vy * h - 0.5f * G * h * h;
            vy -= G * h;
            if (pos.y <= 0.02f)
            {
                pos.y = 0.02f;
                vy = -vy > 0.9f ? -vy * 0.35f : 0;
                flat *= 0.97f;
            }
        }
        vel = new Vector3(flat.x, vy, flat.z);

        // poteaux (cylindres), puis barre : l'angle de sortie dépend de l'endroit exact du choc
        if (pos.y < Cage.H)
            foreach (float px in new[] { -Cage.X, Cage.X })
            {
                var d = new Vector3(pos.x - px, 0, pos.z - Rink.GoalZ);
                float m = d.magnitude;
                if (m < Post + R && m > 1e-6f) Bounce(d / m, 0.62f, Post + R - m, "post");
            }
        if (Mathf.Abs(pos.x) < Cage.X)
        {
            var d = new Vector3(0, pos.y - Cage.H, pos.z - Rink.GoalZ);
            float m = d.magnitude, r = Post + Mathf.Lerp(T, R, Mathf.Abs(d.z) / Mathf.Max(m, 1e-6f));
            if (m < r && m > 1e-6f) Bounce(d / m, 0.62f, r - m, "bar");
        }
        float z = pos.z - Rink.GoalZ;
        if (!inNet && was <= 0 && z > 0 && Mathf.Abs(pos.x) < Rink.PostX && pos.y < Rink.NetH) inNet = true;
        if (cage != null && z > 0 && z < 1.7f && Mathf.Abs(pos.x) < 1.5f)
        {
            var at = pos - new Vector3(0, 0, Rink.GoalZ);
            float v0 = vel.magnitude;
            if (cage.Hold(ref at, ref vel, inNet, h) && v0 > 5 && quiet <= 0) { quiet = 0.6f; hit = "net"; hitVel = vel; }
        }
        if (inNet && z < 0.05f && vel.z < 0) { vel.z *= -0.1f; pos.z = Rink.GoalZ + 0.05f; } // un but reste un but
        float gap = Rink.Edge(pos, out var o);
        if (gap < R) Bounce(-o, Mathf.Lerp(0.65f, 0.42f, Vector3.Dot(vel, o) / 25), R - gap, "board");
    }

    void Bounce(Vector3 n, float e, float push, string kind)
    {
        pos += n * push;
        float vn = Vector3.Dot(vel, n);
        if (vn >= 0) return;
        var before = vel;
        vel -= (1 + e) * vn * n;
        // la tranche frotte : le choc freine le palet le long de la bande et le fait tourner, et un palet qui tourne repart de travers
        Vector3 r = -n * R, slip = vel + Vector3.Cross(new Vector3(0, spin.y * Mathf.Deg2Rad, 0), r);
        slip = new Vector3(slip.x, 0, slip.z) - new Vector3(n.x, 0, n.z) * Vector3.Dot(slip, n);
        float m = slip.magnitude;
        if (m > 0.01f)
        {
            var j = slip * (-Mathf.Min(0.2f * (1 + e) * -vn, m / 3) / m); // m / 3 : disque plein, au-delà il roule sans glisser
            vel += j;
            spin.y += Vector3.Cross(r, j).y * 2 / (R * R) * Mathf.Rad2Deg;
        }
        if (vn > -1) return;
        hit = kind;
        hitVel = before;
        if (kind != "board") spin += new Vector3(vel.z * 60, 0, -vel.x * 60);
    }

    /// Vitesse de départ pour toucher `target` à la vitesse horizontale `speed` (gravité et air compris).
    public static Vector3 Aim(Vector3 from, Vector3 target, float speed)
    {
        var d = target - from;
        float dist = new Vector2(d.x, d.z).magnitude;
        float t = (Mathf.Exp(0.0034f * dist) - 1) / (0.0034f * speed);
        var v = new Vector3(d.x, 0, d.z).normalized * speed;
        v.y = (d.y + 0.5f * G * t * t) / t;
        return v;
    }
}
