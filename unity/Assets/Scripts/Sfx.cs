using System;
using UnityEngine;

/// Sons fabriqués par calcul : rien à télécharger.
public class Sfx : MonoBehaviour
{
    AudioSource one, glide, scrape, crowd, roar;
    float joy;
    readonly AudioClip[] cut = new AudioClip[3];
    AudioClip shot, horn, save, post, bar, board, net, tap;

    void Awake()
    {
        one = gameObject.AddComponent<AudioSource>();
        var r = new System.Random(3);
        float N() => (float)r.NextDouble() * 2 - 1;
        float Sin(float hz, float t) => Mathf.Sin(t * hz * Mathf.PI * 2);
        shot = Make("tir", 0.18f, t => (N() * 0.7f + Sin(190, t)) * Mathf.Exp(-t * 34));
        save = Make("arrêt", 0.22f, t => (N() * 0.35f + Sin(95, t)) * Mathf.Exp(-t * 22));
        // acier creux : partiels inharmoniques, attaque sèche, longue résonance ; la barre sonne plus grave que les poteaux
        float Steel(float f, float t) => (Sin(f, t) * Mathf.Exp(-t * 3.2f) + 0.7f * Sin(f * 2.76f, t) * Mathf.Exp(-t * 5) + 0.45f * Sin(f * 5.4f, t) * Mathf.Exp(-t * 9) + 0.25f * Sin(f * 8.93f, t) * Mathf.Exp(-t * 16)) * 0.42f + N() * 0.5f * Mathf.Exp(-t * 160);
        post = Make("poteau", 1.3f, t => Steel(840, t) * Mathf.Min(1, (1.3f - t) * 8));
        bar = Make("barre", 1.4f, t => Steel(610, t) * Mathf.Min(1, (1.4f - t) * 8));
        board = Make("bande", 0.25f, t => (N() * 0.3f + Sin(120, t)) * Mathf.Exp(-t * 18));
        net = Make("filet", 0.45f, t => N() * 0.3f * Mathf.Exp(-t * 11) * (0.6f + 0.4f * Sin(38, t)));
        tap = Make("touche", 0.06f, t => Sin(660, t) * 0.4f * Mathf.Exp(-t * 50));
        horn = Make("sirène", 1.5f, t => (Mathf.Sign(Sin(233, t)) + Mathf.Sign(Sin(294, t)) + Mathf.Sign(Sin(349, t))) * 0.11f * Mathf.Min(1, t * 20) * Mathf.Min(1, (1.5f - t) * 5));
        // bruit coloré : ne garde que ce qui est entre deux hauteurs (`lo`, `hi` : de 0, grave, à 1, aigu)
        Func<float> Band(float lo, float hi) { float a = 0, b = 0; return () => { a += (N() - a) * hi; b += (a - b) * lo; return a - b; }; }
        // carre qui mord : un crissement qui enfle puis file, jamais deux fois pareil
        for (int i = 0; i < cut.Length; i++)
        {
            var ice = Band(0.12f + 0.05f * i, 0.55f + 0.1f * i);
            float len = 0.3f + 0.05f * i;
            cut[i] = Make("carre " + i, len, t => ice() * 1.1f * Mathf.Pow(Mathf.Sin(Mathf.PI * Mathf.Pow(t / len, 0.6f)), 1.5f) * (0.75f + 0.25f * Sin(47 + 9 * i, t)));
        }
        var hiss = Band(0.06f, 0.35f);
        glide = Loop("glisse", 2, t => hiss() * 0.8f * (0.75f + 0.25f * Sin(1.5f, t)));
        var snow = Band(0.2f, 0.9f);
        scrape = Loop("freinage", 1.5f, t => snow() * (0.7f + 0.3f * Sin(28, t)));
        // le public : des centaines de voix, c'est un souffle grave dont chaque hauteur va et vient
        Func<float> deep = Band(0.012f, 0.05f), mid = Band(0.05f, 0.14f), high = Band(0.14f, 0.3f);
        crowd = Loop("public", 6, t => deep() * 1.6f * (0.7f + 0.3f * Sin(1 / 3f, t)) + mid() * (0.55f + 0.3f * Sin(0.5f, t) + 0.15f * Sin(7 / 6f, t)) + high() * 0.25f * (0.5f + 0.5f * Sin(2 / 3f, t)));
        Func<float> yell = Band(0.09f, 0.22f), whistle = Band(0.3f, 0.5f);
        roar = Loop("clameur", 4, t => yell() * 1.7f * (0.75f + 0.15f * Sin(4.5f, t) + 0.1f * Sin(7.25f, t)) + whistle() * 0.3f * (0.5f + 0.5f * Sin(1.75f, t)));
        crowd.volume = 0.16f;
    }

    const int rate = 22050;

    /// Son court, avec l'écho de la patinoire : une grande salle dure, qui résonne une bonne seconde.
    static AudioClip Make(string name, float seconds, Func<float, float> f)
    {
        int dry = (int)(seconds * rate);
        var d = new float[dry + rate];
        for (int i = 0; i < dry; i++) d[i] = f(i / (float)rate);
        var wet = new float[d.Length];
        foreach (int late in new[] { 1327, 1559, 1801, 2081 }) // quatre échos qui ne tombent jamais ensemble (60 à 95 ms)
        {
            var e = new float[d.Length];
            for (int i = late; i < d.Length; i++) wet[i] += e[i] = d[i - late] * 0.16f + e[i - late] * 0.62f;
        }
        for (int i = 0; i < d.Length; i++) d[i] = Mathf.Clamp(d[i] + wet[i] * Mathf.Min(1, (d.Length - i) / 4000f), -1, 1);
        return Clip(name, d);
    }

    /// Son continu : la fin se fond dans le début, on n'entend pas la boucle.
    AudioSource Loop(string name, float seconds, Func<float, float> f)
    {
        int n = (int)(seconds * rate), fade = rate / 4;
        var d = new float[n];
        for (int i = 0; i < n; i++) d[i] = f(i / (float)rate);
        for (int i = 0; i < fade; i++) { float k = Mathf.PI / 2 * i / fade; d[i] = d[i] * Mathf.Sin(k) + f((n + i) / (float)rate) * Mathf.Cos(k); }
        var s = gameObject.AddComponent<AudioSource>();
        s.clip = Clip(name, d);
        s.loop = true;
        s.volume = 0;
        s.Play();
        return s;
    }

    static AudioClip Clip(string name, float[] d)
    {
        var c = AudioClip.Create(name, d.Length, 1, rate, false);
        c.SetData(d, 0);
        return c;
    }

    public void Shot() => one.PlayOneShot(shot);
    public void Horn() => one.PlayOneShot(horn, 0.8f);
    public void Save() => one.PlayOneShot(save);
    public void Tap() => one.PlayOneShot(tap);
    public void Hit(string what) => one.PlayOneShot(what == "post" ? post : what == "bar" ? bar : what == "net" ? net : board, what is "post" or "bar" ? 1 : 0.8f);
    /// Une carre pousse : plus il va vite, plus le son est vif.
    public void Stride(float k)
    {
        one.pitch = UnityEngine.Random.Range(0.92f, 1.08f);
        one.PlayOneShot(cut[UnityEngine.Random.Range(0, cut.Length)], 0.16f + 0.2f * k);
    }
    /// `k` : vitesse ; `grind` : lames qui raclent (virage appuyé, freinage), de 0 à 1.
    public void Glide(float k, float grind)
    {
        glide.volume = Mathf.Lerp(glide.volume, Mathf.Clamp01(k) * 0.16f, 0.1f);
        glide.pitch = 0.8f + 0.4f * k;
        scrape.volume = Mathf.Lerp(scrape.volume, Mathf.Clamp01(grind) * 0.32f, 0.2f);
    }
    /// Le public réagit : 1 pour un but, moins pour un arrêt.
    public void Crowd(float k) => joy = Mathf.Max(joy, k);
    void Update()
    {
        roar.volume = Mathf.Lerp(roar.volume, joy * 0.5f, 1 - Mathf.Exp(-6 * Time.unscaledDeltaTime));
        joy = Mathf.MoveTowards(joy, 0, 0.3f * Time.unscaledDeltaTime);
    }
}
