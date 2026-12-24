using UnityEngine;

/// Palet : glisse, air, rebonds sur les bandes, poteaux, filet. Mêmes lois que la version web.
public class Puck
{
    public Vector3 pos, vel;
    public bool inNet;
    public string hit; // dernier choc : "post", "board", "net"
    const float G = 9.81f, R = 0.038f, Post = 0.03f;

    public void Step(float dt)
    {
        int n = Mathf.Max(1, Mathf.CeilToInt(vel.magnitude * dt / 0.03f));
        float h = dt / n;
        for (int i = 0; i < n; i++) Small(h);
    }

    void Small(float h)
    {
        bool air = pos.y > 0.021f || vel.y > 0;
        var flat = new Vector3(vel.x, 0, vel.z);
        float sp = flat.magnitude;
        if (sp > 0) flat *= Mathf.Max(0, sp - (0.0034f * sp * sp + (air ? 0 : 0.7f)) * h) / sp;
        float vy = vel.y, was = pos.z - Rink.GoalZ;
        var prev = pos;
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

        // poteaux, puis barre
        if (pos.y < Rink.NetH + Post)
            foreach (float px in new[] { -(Rink.PostX + Post), Rink.PostX + Post })
            {
                var d = new Vector3(pos.x - px, 0, pos.z - Rink.GoalZ);
                if (d.magnitude < Post + R && d.magnitude > 1e-6f) Bounce(d.normalized, 0.7f, Post + R - d.magnitude, "post");
            }
        if (Mathf.Abs(pos.x) < Rink.PostX + Post)
        {
            var d = new Vector3(0, pos.y - Rink.NetH - Post, pos.z - Rink.GoalZ);
            if (d.magnitude < Post + 0.02f && d.magnitude > 1e-6f) Bounce(d.normalized, 0.7f, Post + 0.02f - d.magnitude, "post");
        }
        float z = pos.z - Rink.GoalZ;
        if (!inNet && was <= 0 && z > 0 && Mathf.Abs(pos.x) < Rink.PostX && pos.y < Rink.NetH) inNet = true;
        if (inNet)
        {
            if (z > Rink.NetD - 0.1f) { pos.z = Rink.GoalZ + Rink.NetD - 0.1f; vel = new Vector3(vel.x * 0.2f, Mathf.Min(vel.y, 0), -vel.z * 0.04f); hit = "net"; }
            if (Mathf.Abs(pos.x) > Rink.PostX - R) { pos.x = Mathf.Sign(pos.x) * (Rink.PostX - R); vel.x *= -0.05f; vel.z *= 0.5f; }
            if (pos.y > Rink.NetH - 0.03f) { pos.y = Rink.NetH - 0.03f; vel.y = Mathf.Min(vel.y, 0); }
        }
        else if (z > 0 && z < Rink.NetD && Mathf.Abs(pos.x) < Rink.PostX && pos.y < Rink.NetH) { pos = prev; vel *= -0.15f; hit = "net"; }
        float gap = Rink.Edge(pos, out var o);
        if (gap < R) Bounce(-o, 0.55f, R - gap, "board");
    }

    void Bounce(Vector3 n, float e, float push, string kind)
    {
        pos += n * push;
        float vn = Vector3.Dot(vel, n);
        if (vn >= 0) return;
        vel -= (1 + e) * vn * n;
        if (vn < -1) hit = kind;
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
