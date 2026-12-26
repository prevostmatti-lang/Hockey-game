using UnityEngine;

/// Ce que les lames laissent sur la glace : un trait fin par patin, et la neige qui gicle au freinage et dans les virages appuyés.
public class Snow
{
    readonly ParticleSystem dust;
    readonly TrailRenderer[] cuts = new TrailRenderer[2];
    float due;

    public Snow(Transform parent)
    {
        var go = new GameObject("Neige");
        go.transform.SetParent(parent, false);
        dust = go.AddComponent<ParticleSystem>();
        dust.Stop();
        var main = dust.main;
        main.simulationSpace = ParticleSystemSimulationSpace.World;
        main.maxParticles = 260;
        main.gravityModifier = 0.75f;
        main.startSpeed = 0;
        var auto = dust.emission;
        auto.enabled = false;
        var size = dust.sizeOverLifetime;
        size.enabled = true;
        size.size = new ParticleSystem.MinMaxCurve(1, AnimationCurve.Linear(0, 0.5f, 1, 1.6f));
        var fade = dust.colorOverLifetime;
        fade.enabled = true;
        var g = new Gradient();
        g.SetKeys(new[] { new GradientColorKey(Color.white, 0) }, new[] { new GradientAlphaKey(1, 0), new GradientAlphaKey(0.7f, 0.4f), new GradientAlphaKey(0, 1) });
        fade.color = g;
        var r = go.GetComponent<ParticleSystemRenderer>();
        r.sharedMaterial = Mats.Soft("Snow");
        r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
        dust.Play();

        for (int i = 0; i < 2; i++)
        {
            var t = cuts[i] = new GameObject("Trace").AddComponent<TrailRenderer>();
            t.transform.SetParent(parent, false);
            t.transform.rotation = Quaternion.LookRotation(Vector3.up); // à plat sur la glace
            t.alignment = LineAlignment.TransformZ;
            t.sharedMaterial = Mats.Soft("Trace");
            t.time = 9;
            t.minVertexDistance = 0.12f;
            t.widthMultiplier = 0.028f;
            t.startColor = new Color(0.93f, 0.97f, 1, 0.5f);
            t.endColor = new Color(0.93f, 0.97f, 1, 0);
            t.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
        }
    }

    public void Clear() { foreach (var t in cuts) t.Clear(); }

    /// `scrape` : force du raclage, avec le signe du virage (+ à droite) ; `brake` : arrêt chasse-neige, la neige part devant.
    public void Step(float dt, Skater who, Vector3 vel, float scrape, bool brake)
    {
        Vector3 l = who.FootL.position, r = who.FootR.position, side = who.root.right;
        cuts[0].emitting = l.y < 0.215f; // la lame touche
        cuts[1].emitting = r.y < 0.215f;
        cuts[0].transform.position = new Vector3(l.x, 0.006f, l.z);
        cuts[1].transform.position = new Vector3(r.x, 0.006f, r.z);

        float hard = Mathf.Min(1, Mathf.Abs(scrape));
        due = Mathf.Min(due + (hard * 240 + vel.magnitude * 1.2f) * dt, 16);
        for (; due >= 1; due--)
        {
            var from = Random.value < 0.5f ? l : r;
            var away = brake ? vel * Random.Range(0.7f, 1.25f) + side * Random.Range(-1.1f, 1.1f) : vel * 0.45f - side * (Mathf.Sign(scrape) * Random.Range(0.4f, 2.2f) * hard);
            dust.Emit(new ParticleSystem.EmitParams
            {
                position = new Vector3(from.x, 0.03f, from.z) + Random.insideUnitSphere * 0.06f,
                velocity = away + Vector3.up * Random.Range(0.3f, 0.7f + 1.9f * hard),
                startSize = Random.Range(0.04f, 0.09f + 0.17f * hard),
                startLifetime = Random.Range(0.25f, 0.4f + 0.35f * hard),
                startColor = new Color(0.92f, 0.96f, 1, 0.3f + 0.4f * hard),
            }, 1);
        }
    }
}
