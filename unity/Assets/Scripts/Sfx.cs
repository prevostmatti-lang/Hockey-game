using System;
using UnityEngine;

/// Sons fabriqués par calcul : rien à télécharger.
public class Sfx : MonoBehaviour
{
    AudioSource one, glide;
    AudioClip shot, horn, save, post, board, net, tap;

    void Awake()
    {
        one = gameObject.AddComponent<AudioSource>();
        glide = gameObject.AddComponent<AudioSource>();
        var r = new System.Random(3);
        float N() => (float)r.NextDouble() * 2 - 1;
        float Sin(float hz, float t) => Mathf.Sin(t * hz * Mathf.PI * 2);
        shot = Make("tir", 0.18f, t => (N() * 0.7f + Sin(190, t)) * Mathf.Exp(-t * 34));
        save = Make("arrêt", 0.22f, t => (N() * 0.35f + Sin(95, t)) * Mathf.Exp(-t * 22));
        post = Make("poteau", 0.7f, t => (Sin(1240, t) + 0.6f * Sin(2130, t) + 0.3f * Sin(3370, t)) * 0.4f * Mathf.Exp(-t * 7));
        board = Make("bande", 0.25f, t => (N() * 0.3f + Sin(120, t)) * Mathf.Exp(-t * 18));
        net = Make("filet", 0.2f, t => N() * 0.25f * Mathf.Exp(-t * 20));
        tap = Make("touche", 0.06f, t => Sin(660, t) * 0.4f * Mathf.Exp(-t * 50));
        horn = Make("sirène", 1.5f, t => (Mathf.Sign(Sin(233, t)) + Mathf.Sign(Sin(294, t)) + Mathf.Sign(Sin(349, t))) * 0.11f * Mathf.Min(1, t * 20) * Mathf.Min(1, (1.5f - t) * 5));
        float low = 0;
        glide.clip = Make("glisse", 1, t => { low += (N() - low) * 0.35f; return low * 0.5f * (0.6f + 0.4f * Sin(2, t)); });
        glide.loop = true;
        glide.volume = 0;
        glide.Play();
    }

    static AudioClip Make(string name, float seconds, Func<float, float> f)
    {
        const int rate = 22050;
        var d = new float[(int)(seconds * rate)];
        for (int i = 0; i < d.Length; i++) d[i] = Mathf.Clamp(f(i / (float)rate), -1, 1);
        var c = AudioClip.Create(name, d.Length, 1, rate, false);
        c.SetData(d, 0);
        return c;
    }

    public void Shot() => one.PlayOneShot(shot);
    public void Horn() => one.PlayOneShot(horn, 0.8f);
    public void Save() => one.PlayOneShot(save);
    public void Tap() => one.PlayOneShot(tap);
    public void Hit(string what) => one.PlayOneShot(what == "post" ? post : what == "net" ? net : board, 0.8f);
    public void Glide(float k) => glide.volume = Mathf.Lerp(glide.volume, Mathf.Clamp01(k) * 0.16f, 0.1f);
}
