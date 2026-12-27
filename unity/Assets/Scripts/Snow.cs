using UnityEngine;

/// Ce que les lames laissent sur la glace : un trait fin par patin, et la neige qui gicle au freinage et dans les virages appuyés.
/// La neige est un seul maillage de petits carrés tournés vers la caméra (le système de particules d'Unity ne s'affichait pas dans la version web).
public class Snow
{
    const int Max = 240;
    struct Flake { public Vector3 pos, vel; public float age, life, size, alpha; }
    readonly Flake[] flakes = new Flake[Max];
    readonly Vector3[] corner = new Vector3[Max * 4];
    readonly Color[] tint = new Color[Max * 4];
    readonly Mesh mesh = new() { name = "Neige" };
    readonly TrailRenderer[] cuts = new TrailRenderer[2];
    float due;
    int next;

    public Snow(Transform parent)
    {
        var uv = new Vector2[Max * 4];
        var tris = new int[Max * 6];
        for (int i = 0; i < Max; i++)
        {
            int v = i * 4;
            (uv[v], uv[v + 1], uv[v + 2], uv[v + 3]) = (new(0, 0), new(0, 1), new(1, 1), new(1, 0));
            (tris[i * 6], tris[i * 6 + 1], tris[i * 6 + 2], tris[i * 6 + 3], tris[i * 6 + 4], tris[i * 6 + 5]) = (v, v + 1, v + 2, v, v + 2, v + 3);
        }
        mesh.MarkDynamic();
        mesh.vertices = corner;
        mesh.uv = uv;
        mesh.triangles = tris;
        mesh.bounds = new Bounds(Vector3.zero, Vector3.one * 200);
        var go = new GameObject("Neige");
        go.transform.SetParent(parent, false);
        go.AddComponent<MeshFilter>().sharedMesh = mesh;
        var r = go.AddComponent<MeshRenderer>();
        r.sharedMaterial = Mats.Soft("Snow");
        r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;

        for (int i = 0; i < 2; i++)
        {
            var t = cuts[i] = new GameObject("Trace").AddComponent<TrailRenderer>();
            t.transform.SetParent(parent, false);
            t.transform.rotation = Quaternion.LookRotation(Vector3.up); // à plat sur la glace
            t.gameObject.layer = Rink.IceLayer;
            t.alignment = LineAlignment.TransformZ;
            t.sharedMaterial = Mats.Soft("Trace");
            t.time = 9;
            t.minVertexDistance = 0.12f;
            t.widthMultiplier = 0.018f;
            t.startColor = new Color(0.93f, 0.97f, 1, 0.38f);
            t.endColor = new Color(0.93f, 0.97f, 1, 0);
            t.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
        }
    }

    public void Clear()
    {
        foreach (var t in cuts) t.Clear();
        System.Array.Clear(flakes, 0, Max);
    }

    /// `scrape` : force du raclage, avec le signe du virage (+ à droite) ; `brake` : arrêt chasse-neige, la neige part devant.
    public void Step(float dt, Skater who, Vector3 vel, float scrape, bool brake, Transform eye)
    {
        Vector3 l = who.FootL.position, r = who.FootR.position, side = who.root.right;
        cuts[0].emitting = l.y < 0.215f; // la lame touche
        cuts[1].emitting = r.y < 0.215f;
        cuts[0].transform.position = new Vector3(l.x, 0.006f, l.z);
        cuts[1].transform.position = new Vector3(r.x, 0.006f, r.z);

        float hard = Mathf.Min(1, Mathf.Abs(scrape));
        due = Mathf.Min(due + (hard * 260 + vel.magnitude * 1.2f) * dt, 16);
        for (; due >= 1; due--)
        {
            var from = Random.value < 0.5f ? l : r;
            var away = brake ? vel * Random.Range(0.7f, 1.25f) + side * Random.Range(-1.1f, 1.1f) : vel * 0.45f - side * (Mathf.Sign(scrape) * Random.Range(0.4f, 2.2f) * hard);
            flakes[next = (next + 1) % Max] = new Flake
            {
                pos = new Vector3(from.x, 0.03f, from.z) + Random.insideUnitSphere * 0.06f,
                vel = away + Vector3.up * Random.Range(0.3f, 0.7f + 1.9f * hard),
                size = Random.Range(0.03f, 0.05f + 0.1f * hard),
                life = Random.Range(0.25f, 0.4f + 0.35f * hard),
                alpha = 0.3f + 0.4f * hard,
            };
        }

        Vector3 x = eye.right, y = eye.up;
        for (int i = 0; i < Max; i++)
        {
            ref var f = ref flakes[i];
            float u = f.life > 0 ? f.age / f.life : 1, s = u < 1 ? f.size * (0.5f + 1.1f * u) : 0;
            f.age += dt;
            f.vel += Vector3.down * (7 * dt);
            f.pos += f.vel * dt;
            if (f.pos.y < 0.02f) { f.pos.y = 0.02f; f.vel = new Vector3(f.vel.x * 0.8f, 0, f.vel.z * 0.8f); } // elle se pose
            int v = i * 4;
            Vector3 a = x * s, b = y * s;
            (corner[v], corner[v + 1], corner[v + 2], corner[v + 3]) = (f.pos - a - b, f.pos - a + b, f.pos + a + b, f.pos + a - b);
            tint[v] = tint[v + 1] = tint[v + 2] = tint[v + 3] = new Color(0.92f, 0.96f, 1, f.alpha * (1 - u * u));
        }
        mesh.SetVertices(corner);
        mesh.SetColors(tint);
    }
}
