using System;
using System.Runtime.InteropServices;
using UnityEngine;
using UnityEngine.UI;

/// Dans l'image : cibles sur la cage et joystick. Menus, score et messages sont dans la page web (mêmes styles que le jeu actuel).
public class Hud : MonoBehaviour
{
    [Serializable] class Info { public string state, level, marks, hint, msg; public int tryNo, tries, goals, say; public float aim; public bool good; }
#if UNITY_WEBGL && !UNITY_EDITOR
    [DllImport("__Internal")] static extern void HudSet(string json);
#else
    static void HudSet(string json) { }
#endif

    static readonly Color Green = new(0.12f, 0.78f, 0.4f), Orange = new(1, 0.6f, 0.1f), Red = new(0.86f, 0.16f, 0.2f);

    Game g;
    readonly Info info = new();
    string sent;
    Sprite disc, hoop, glow;
    RectTransform canvas;
    Image stickBase, stickKnob;
    readonly RectTransform[] target = new RectTransform[5];
    readonly Image[] face = new Image[5], halo = new Image[5];

    public void Init(Game game)
    {
        g = game;
        disc = Round(128, 64, 0);
        hoop = Round(128, 64, 10);
        glow = Round(128, 64, 0, true);
        var c = new GameObject("Écran").AddComponent<Canvas>();
        c.renderMode = RenderMode.ScreenSpaceOverlay;
        var s = c.gameObject.AddComponent<CanvasScaler>();
        s.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
        s.referenceResolution = new Vector2(390, 390);
        s.screenMatchMode = CanvasScaler.ScreenMatchMode.Expand;
        canvas = (RectTransform)c.transform;
        for (int i = 0; i < 5; i++)
        {
            var box = new GameObject("Cible " + i, typeof(RectTransform)).GetComponent<RectTransform>();
            box.SetParent(canvas, false);
            box.anchorMin = box.anchorMax = Vector2.zero;
            target[i] = box;
            halo[i] = Pic("Halo", box, 1.75f, glow, Color.white);
            face[i] = Pic("Couleur", box, 1, disc, Green);
            Pic("Bord", box, 1, hoop, Color.white);
            Pic("Centre", box, 0.26f, disc, Color.white);
        }
        stickBase = Pic("Pouce", canvas, 0, hoop, new Color(1, 1, 1, 0.26f));
        stickKnob = Pic("Pouce centre", canvas, 0, disc, new Color(1, 1, 1, 0.38f));
        stickBase.rectTransform.sizeDelta = Vector2.one * 124;
        stickKnob.rectTransform.sizeDelta = Vector2.one * 54;
    }

    static Sprite Round(int size, int r, int hollow, bool soft = false)
    {
        var t = new Texture2D(size, size, TextureFormat.RGBA32, true);
        float c = (size - 1) / 2f;
        for (int y = 0; y < size; y++)
        for (int x = 0; x < size; x++)
        {
            float d = new Vector2(x - c, y - c).magnitude, a = Mathf.Clamp01(r - 0.5f - d);
            if (hollow > 0) a *= Mathf.Clamp01(d - (r - hollow));
            if (soft) a = Mathf.Pow(Mathf.Clamp01(1 - d / r), 1.6f);
            t.SetPixel(x, y, new Color(1, 1, 1, a));
        }
        t.Apply(true, true);
        return Sprite.Create(t, new Rect(0, 0, size, size), Vector2.one / 2, 100, 0, SpriteMeshType.FullRect);
    }

    /// `part` : taille par rapport au parent (0 : taille fixée à la main, ancrée en bas à gauche).
    static Image Pic(string name, Transform parent, float part, Sprite sp, Color col)
    {
        var r = new GameObject(name, typeof(RectTransform)).GetComponent<RectTransform>();
        r.SetParent(parent, false);
        r.anchorMin = part > 0 ? Vector2.one * (0.5f - part / 2) : Vector2.zero;
        r.anchorMax = part > 0 ? Vector2.one * (0.5f + part / 2) : Vector2.zero;
        r.sizeDelta = Vector2.zero;
        var i = r.gameObject.AddComponent<Image>();
        i.sprite = sp;
        i.color = col;
        i.raycastTarget = false;
        return i;
    }

    public void Say(string text, bool good)
    {
        info.msg = text;
        info.good = good;
        info.say++;
    }

    Vector2 ToCanvas(Vector2 px) => px / canvas.localScale.x;

    public void Refresh()
    {
        bool aim = g.state == Game.State.Aim;
        info.state = g.state switch { Game.State.Menu => "menu", Game.State.End => "end", Game.State.Aim => "aim", Game.State.Skate => "skate", Game.State.Loose => "loose", Game.State.Replay => "replay", _ => "shot" };
        info.level = g.level.name;
        info.tryNo = g.tryNo;
        info.tries = Game.Tries;
        info.goals = g.goals;
        info.marks = g.marks;
        info.aim = aim ? g.level.shotTime * 1.6f : 0;
        info.hint = aim ? "🎯 Touche une cible verte !" : g.state != Game.State.Skate || g.tryNo > 1 ? "" : !g.InRange ? "🕹️ Glisse ton pouce pour patiner" : "⬆️ Swipe vers le haut pour tirer"; // consignes au premier essai seulement
        var json = JsonUtility.ToJson(info);
        if (json != sent) HudSet(sent = json);

        for (int i = 0; i < 5; i++)
        {
            target[i].gameObject.SetActive(aim);
            if (!aim) continue;
            float o = g.Openness(i), k = Mathf.Lerp(0.4f, 0.92f, o);
            bool closing = g.Closing(i), open = o > 0 && !closing;
            var col = closing ? Orange : open ? Green : Red;
            target[i].anchoredPosition = ToCanvas(g.cam.WorldToScreenPoint(g.HoleAt(i)));
            target[i].sizeDelta = Vector2.one * g.level.target * k * (open ? 1 + 0.05f * Mathf.Sin(Time.unscaledTime * 9 + i) : 1);
            face[i].color = new Color(col.r, col.g, col.b, open ? 0.92f : closing ? 0.85f : 0.5f);
            halo[i].color = new Color(col.r, col.g, col.b, open ? 0.75f : 0);
        }
        var f = g.Fingers.Steer;
        bool thumb = f != null && g.state is Game.State.Skate or Game.State.Aim or Game.State.Loose;
        stickBase.gameObject.SetActive(thumb);
        stickKnob.gameObject.SetActive(thumb);
        if (!thumb) return;
        stickBase.rectTransform.anchoredPosition = ToCanvas(f.from);
        stickKnob.rectTransform.anchoredPosition = ToCanvas(f.from + Vector2.ClampMagnitude(f.now - f.from, 62 * canvas.localScale.x));
    }
}
