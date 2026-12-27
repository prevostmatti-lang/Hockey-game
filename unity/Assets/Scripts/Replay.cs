using System.Collections.Generic;
using UnityEngine;

/// Ralenti façon télévision : les dernières secondes (os, crosse, palet, filet) sont gardées, puis rejouées vues du bord de la glace.
public class Replay
{
    class Shot { public float t, flex; public Vector3[] pos, net; public Quaternion[] rot; }

    const float Every = 1 / 90f, Keep = 3.2f; // secondes de jeu
    readonly Transform[] parts;
    readonly Skater who;
    readonly Cage cage;
    readonly Queue<Shot> spare = new();
    readonly List<Shot> film = new();
    float clock, left, end; // left : instant où le palet quitte la crosse ; end : instant du but

    public Replay(Skater who, Cage cage, params Transform[] roots)
    {
        (this.who, this.cage) = (who, cage);
        var all = new List<Transform>();
        foreach (var r in roots) all.AddRange(r.GetComponentsInChildren<Transform>());
        parts = all.ToArray();
    }

    public void Clear() { foreach (var s in film) spare.Enqueue(s); film.Clear(); clock = 0; left = -1; }
    public void Left() => left = clock;
    public void Goal() => end = clock;
    public bool Ready => left >= 0 && film.Count > 20;

    public void Record(float dt)
    {
        clock += dt;
        if (film.Count > 0 && clock - film[^1].t < Every) return; // au ralenti du jeu, une image sur plusieurs suffit
        while (film.Count > 0 && film[0].t < clock - Keep) { spare.Enqueue(film[0]); film.RemoveAt(0); }
        var s = spare.Count > 0 ? spare.Dequeue() : new Shot { pos = new Vector3[parts.Length], rot = new Quaternion[parts.Length], net = new Vector3[cage.Points.Length] };
        (s.t, s.flex) = (clock, who.Flex);
        for (int i = 0; i < parts.Length; i++) parts[i].GetLocalPositionAndRotation(out s.pos[i], out s.rot[i]);
        cage.Points.CopyTo(s.net, 0);
        film.Add(s);
    }

    float at;
    /// 0 : le palet est encore sur la crosse ; 1 : la caméra l'a rejoint.
    public float Fly => Mathf.Clamp01((at - left) / 0.3f);
    public void Start() => at = Mathf.Max(film[0].t, left - 0.45f);

    /// Avance le film ; faux quand il est fini.
    public bool Play(float real)
    {
        // très lent pendant la poussée de la crosse et quand le palet entre, un peu plus vite entre les deux
        at += real * (at < left + 0.04f || at > end - 0.12f ? 0.28f : 0.6f);
        int i = film.FindIndex(s => s.t > at);
        if (i < 0 || at > end + 0.45f) { Show(film[^1], film[^1], 0); return false; }
        var a = film[Mathf.Max(0, i - 1)];
        Show(a, film[i], Mathf.InverseLerp(a.t, film[i].t, at));
        return true;
    }

    void Show(Shot a, Shot b, float u)
    {
        for (int i = 0; i < parts.Length; i++) parts[i].SetLocalPositionAndRotation(Vector3.Lerp(a.pos[i], b.pos[i], u), Quaternion.Slerp(a.rot[i], b.rot[i], u));
        who.Bend(Mathf.Lerp(a.flex, b.flex, u));
        cage.Show(u < 0.5f ? a.net : b.net);
    }
}
