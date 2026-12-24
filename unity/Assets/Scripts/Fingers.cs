using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.InputSystem;

/// Doigts : le premier est le joystick ; un swipe rapide vers le haut (n'importe quel doigt) est un tir. Mêmes seuils que le jeu actuel.
public class Fingers
{
    public class Finger
    {
        public int id;
        public Vector2 from, now;
        public bool steer, alive;
        readonly List<(float t, Vector2 p)> way = new();

        public void Add(float t, Vector2 p)
        {
            now = p;
            way.Add((t, p));
            while (way.Count > 2 && t - way[0].t > 0.4f) way.RemoveAt(0);
        }

        /// Geste terminé : était-ce un swipe vers le haut ? angle (0 = tout droit, + à droite) et force (0..1).
        public bool Flick(out float angle, out float power)
        {
            angle = power = 0;
            float H = Screen.height;
            int e = way.Count - 1;
            while (e > 0 && (way[e].p - way[e - 1].p).magnitude < H * 0.0045f) e--; // petite pause juste avant de lever le doigt
            if (e <= 0 || way[^1].t - way[e].t > 0.18f) return false;
            var a = way[0];
            foreach (var q in way) if (way[e].t - q.t <= 0.22f) { a = q; break; }
            var d = way[e].p - a.p;
            float dt = Mathf.Max(0.016f, way[e].t - a.t), speed = d.magnitude / dt / H;
            if (d.y < H * 0.045f || d.y < Mathf.Abs(d.x) * 0.25f || speed < 0.9f) return false;
            angle = Mathf.Clamp(Mathf.Atan2(d.x, d.y), -1.3f, 1.3f);
            power = Mathf.Clamp01((speed - 0.9f) / 4.5f);
            return true;
        }
    }

    public Action<Finger> down, up;
    public bool canSteer = true; // pendant la visée, un doigt touche une cible : ce n'est pas le joystick
    readonly List<Finger> all = new();
    public Finger Steer => all.Find(f => f.steer);
    public Vector2 Move { get; private set; }
    public bool Space { get; private set; }

    void See(int id, Vector2 p)
    {
        var f = all.Find(q => q.id == id);
        if (f == null)
        {
            f = new Finger { id = id, from = p, steer = canSteer && Steer == null };
            f.Add(Time.unscaledTime, p);
            f.alive = true;
            all.Add(f);
            down?.Invoke(f);
            return;
        }
        f.alive = true;
        f.Add(Time.unscaledTime, p);
    }

    public void Read()
    {
        foreach (var f in all) f.alive = false;
        var ts = Touchscreen.current;
        bool touch = false;
        if (ts != null)
            foreach (var t in ts.touches)
            {
                if (t.press.isPressed || t.press.wasPressedThisFrame) { touch = true; See(t.touchId.ReadValue(), t.position.ReadValue()); }
                else if (t.press.wasReleasedThisFrame) all.Find(q => q.id == t.touchId.ReadValue())?.Add(Time.unscaledTime, t.position.ReadValue()); // la fin du geste compte aussi
            }
        var m = Mouse.current;
        if (!touch && m != null && m.leftButton.isPressed) See(-1, m.position.ReadValue());
        for (int i = all.Count - 1; i >= 0; i--)
        {
            if (all[i].alive) continue;
            var f = all[i];
            all.RemoveAt(i);
            up?.Invoke(f);
        }

        var move = Vector2.zero;
        var s = Steer;
        if (s != null)
        {
            float r = Mathf.Min(Screen.width, Screen.height) * 0.17f;
            var d = s.now - s.from;
            move = Vector2.ClampMagnitude(d / r, 1);
            if (d.magnitude > r * 1.4f) s.from = s.now - d.normalized * r * 1.4f; // le joystick suit le pouce
        }
        var k = Keyboard.current;
        Space = false;
        if (k != null)
        {
            if (k.leftArrowKey.isPressed) move.x -= 1;
            if (k.rightArrowKey.isPressed) move.x += 1;
            if (k.upArrowKey.isPressed) move.y += 1;
            if (k.downArrowKey.isPressed) move.y -= 1;
            Space = k.spaceKey.wasPressedThisFrame;
        }
        Move = move;
    }
}
