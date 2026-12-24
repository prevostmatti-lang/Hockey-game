using System.Collections.Generic;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.InputSystem.UI;
using UnityEngine.UI;

/// Écran : menu, score, cibles sur la cage, messages.
public class Hud : MonoBehaviour
{
    static readonly Color Navy = new(0.03f, 0.08f, 0.18f, 0.86f), Blue = new(0.11f, 0.36f, 0.95f), Green = new(0.09f, 0.72f, 0.36f), Orange = new(1, 0.58f, 0.08f), Red = new(0.86f, 0.16f, 0.2f), Yellow = new(1, 0.82f, 0.16f);

    Game g;
    Font font;
    Sprite disc, hoop, pill;
    RectTransform canvas, safe;
    GameObject menu, play, end;
    Text score, hint, message, endTitle, endText;
    Image bar, stickBase, stickKnob;
    RectTransform barBox, hintBox;
    readonly RectTransform[] target = new RectTransform[5];
    readonly Image[] face = new Image[5];
    float messageT;

    public void Init(Game game)
    {
        g = game;
        font = Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf");
        disc = Round(128, 64, 0);
        hoop = Round(128, 64, 9);
        pill = Round(64, 32, 0, true);

        var es = new GameObject("Événements").AddComponent<EventSystem>();
        es.gameObject.AddComponent<InputSystemUIInputModule>();
        var c = new GameObject("Écran").AddComponent<Canvas>();
        c.renderMode = RenderMode.ScreenSpaceOverlay;
        c.gameObject.AddComponent<GraphicRaycaster>();
        var s = c.gameObject.AddComponent<CanvasScaler>();
        s.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
        s.referenceResolution = new Vector2(390, 390);
        s.screenMatchMode = CanvasScaler.ScreenMatchMode.Expand;
        canvas = (RectTransform)c.transform;
        safe = Box("Zone sûre", canvas, Vector2.zero, Vector2.one, Vector2.zero, Vector2.zero);

        BuildMenu();
        BuildPlay();
        BuildEnd();
    }

    // ---------- pièces ----------
    static Sprite Round(int size, int r, int hollow, bool slice = false)
    {
        var t = new Texture2D(size, size, TextureFormat.RGBA32, false);
        float c = (size - 1) / 2f;
        for (int y = 0; y < size; y++)
        for (int x = 0; x < size; x++)
        {
            float d = new Vector2(x - c, y - c).magnitude, a = Mathf.Clamp01(r - 0.5f - d);
            if (hollow > 0) a *= Mathf.Clamp01(d - (r - hollow));
            t.SetPixel(x, y, new Color(1, 1, 1, a));
        }
        t.Apply(false, true);
        return Sprite.Create(t, new Rect(0, 0, size, size), Vector2.one / 2, 100, 0, SpriteMeshType.FullRect, slice ? Vector4.one * (size / 2 - 1) : Vector4.zero);
    }

    static RectTransform Box(string name, Transform parent, Vector2 min, Vector2 max, Vector2 pos, Vector2 size)
    {
        var r = new GameObject(name, typeof(RectTransform)).GetComponent<RectTransform>();
        r.SetParent(parent, false);
        r.anchorMin = min;
        r.anchorMax = max;
        r.anchoredPosition = pos;
        r.sizeDelta = size;
        return r;
    }

    Image Pic(string name, Transform parent, Vector2 anchor, Vector2 pos, Vector2 size, Sprite sp, Color col, bool touch = false)
    {
        var i = Box(name, parent, anchor, anchor, pos, size).gameObject.AddComponent<Image>();
        i.sprite = sp;
        i.color = col;
        i.raycastTarget = touch;
        if (sp == pill) { i.type = Image.Type.Sliced; i.pixelsPerUnitMultiplier = 1.6f; }
        return i;
    }

    Text Label(string name, Transform parent, string text, int size, Color col, bool fill = true)
    {
        var r = fill ? Box(name, parent, Vector2.zero, Vector2.one, Vector2.zero, new Vector2(-16, 0)) : Box(name, parent, Vector2.one / 2, Vector2.one / 2, Vector2.zero, new Vector2(360, 60));
        var t = r.gameObject.AddComponent<Text>();
        t.font = font;
        t.text = text;
        t.fontSize = size;
        t.fontStyle = FontStyle.Bold;
        t.alignment = TextAnchor.MiddleCenter;
        t.color = col;
        t.raycastTarget = false;
        return t;
    }

    void Button(Transform parent, string text, string small, Vector2 pos, Vector2 size, Color col, UnityEngine.Events.UnityAction go)
    {
        var i = Pic(text, parent, new Vector2(0.5f, 0.5f), pos, size, pill, col, true);
        var b = i.gameObject.AddComponent<Button>();
        b.onClick.AddListener(go);
        var t = Label("Texte", i.transform, text, 22, Color.white);
        if (small == null) return;
        t.rectTransform.offsetMin = new Vector2(8, size.y * 0.32f);
        var u = Label("Âge", i.transform, small, 13, new Color(1, 1, 1, 0.85f));
        u.rectTransform.offsetMax = new Vector2(-8, -size.y * 0.52f);
    }

    void BuildMenu()
    {
        menu = Box("Menu", safe, Vector2.zero, Vector2.one, Vector2.zero, Vector2.zero).gameObject;
        var top = Box("Titre", menu.transform, new Vector2(0.5f, 1), new Vector2(0.5f, 1), new Vector2(0, -62), new Vector2(380, 90));
        var a = Label("Nom", top, "TÊTE HAUTE !", 40, Color.white);
        a.rectTransform.offsetMin = new Vector2(0, 26);
        var b = Label("Sous-titre", top, "Essai Unity : trouve le trou et tire !", 16, Yellow);
        b.rectTransform.offsetMax = new Vector2(0, -56);
        foreach (var t in new[] { a, b }) t.gameObject.AddComponent<Shadow>().effectDistance = new Vector2(0, -2);
        var row = Box("Niveaux", menu.transform, new Vector2(0.5f, 0), new Vector2(0.5f, 0), new Vector2(0, 74), new Vector2(370, 84));
        Color[] cols = { Green, new(0.95f, 0.6f, 0.1f), Red };
        for (int i = 0; i < 3; i++)
        {
            int lv = i;
            Button(row, Game.Levels[i].name, Game.Levels[i].ages, new Vector2((i - 1) * 122, 0), new Vector2(114, 74), cols[i], () => g.Play(lv));
        }
    }

    void BuildPlay()
    {
        play = Box("Jeu", safe, Vector2.zero, Vector2.one, Vector2.zero, Vector2.zero).gameObject;
        var s = Pic("Score", play.transform, new Vector2(0.5f, 1), new Vector2(0, -28), new Vector2(210, 36), pill, Navy);
        score = Label("Texte", s.transform, "", 17, Color.white);
        var h = Pic("Consigne", play.transform, new Vector2(0.5f, 1), new Vector2(0, -72), new Vector2(330, 38), pill, Blue);
        hintBox = h.rectTransform;
        hint = Label("Texte", h.transform, "", 16, Color.white);

        barBox = Pic("Temps", play.transform, new Vector2(0.5f, 1), new Vector2(0, -100), new Vector2(300, 9), pill, Navy).rectTransform;
        bar = Pic("Reste", barBox, new Vector2(0, 0.5f), Vector2.zero, new Vector2(300, 9), pill, Yellow);
        bar.rectTransform.pivot = new Vector2(0, 0.5f);

        for (int i = 0; i < 5; i++)
        {
            int k = i;
            var hit = Pic("Cible " + i, canvas, Vector2.zero, Vector2.zero, new Vector2(80, 80), disc, new Color(1, 1, 1, 0.001f), true); // zone de toucher large
            target[i] = hit.rectTransform;
            hit.gameObject.AddComponent<Press>().go = () => g.Shoot(k);
            face[i] = Pic("Couleur", target[i], Vector2.one / 2, Vector2.zero, new Vector2(52, 52), disc, Green);
            var ringImg = Pic("Bord", face[i].transform, Vector2.one / 2, Vector2.zero, Vector2.zero, hoop, Color.white);
            ringImg.rectTransform.anchorMin = Vector2.zero;
            ringImg.rectTransform.anchorMax = Vector2.one;
            var dot = Pic("Centre", face[i].transform, Vector2.one / 2, Vector2.zero, Vector2.zero, disc, Color.white);
            dot.rectTransform.anchorMin = Vector2.one * 0.38f;
            dot.rectTransform.anchorMax = Vector2.one * 0.62f;
        }
        stickBase = Pic("Pouce", canvas, Vector2.zero, Vector2.zero, new Vector2(120, 120), hoop, new Color(1, 1, 1, 0.45f));
        stickKnob = Pic("Pouce centre", canvas, Vector2.zero, Vector2.zero, new Vector2(48, 48), disc, new Color(1, 1, 1, 0.6f));

        message = Label("Message", safe, "", 40, Color.white, false);
        message.rectTransform.anchorMin = message.rectTransform.anchorMax = new Vector2(0.5f, 0.3f);
        message.rectTransform.sizeDelta = new Vector2(370, 120);
        var o = message.gameObject.AddComponent<Outline>();
        o.effectColor = new Color(0, 0.05f, 0.15f, 0.9f);
        o.effectDistance = new Vector2(2, -2);
    }

    void BuildEnd()
    {
        end = Box("Fin", safe, Vector2.zero, Vector2.one, Vector2.zero, Vector2.zero).gameObject;
        var p = Pic("Panneau", end.transform, Vector2.one / 2, Vector2.zero, new Vector2(340, 260), pill, Navy, true);
        endTitle = Label("Titre", p.transform, "", 34, Yellow);
        endTitle.rectTransform.offsetMin = new Vector2(8, 160);
        endText = Label("Texte", p.transform, "", 17, Color.white);
        endText.rectTransform.offsetMin = new Vector2(8, 90);
        endText.rectTransform.offsetMax = new Vector2(-8, -90);
        Button(p.transform, "Rejouer", null, new Vector2(-78, -78), new Vector2(144, 54), Green, () => g.Play(System.Array.IndexOf(Game.Levels, g.level)));
        Button(p.transform, "Menu", null, new Vector2(78, -78), new Vector2(144, 54), Blue, () => g.Demo());
    }

    // ---------- mise à jour ----------
    public static bool OverButton(Vector2 at)
    {
        if (!EventSystem.current) return false;
        var hits = new List<RaycastResult>();
        EventSystem.current.RaycastAll(new PointerEventData(EventSystem.current) { position = at }, hits);
        return hits.Count > 0;
    }

    public void Show()
    {
        var s = g.state;
        menu.SetActive(s == Game.State.Menu);
        end.SetActive(s == Game.State.End);
        play.SetActive(s is not (Game.State.Menu or Game.State.End));
        if (s == Game.State.Skate) messageT = 0;
        if (s == Game.State.End)
        {
            endTitle.text = $"{g.goals} but{(g.goals > 1 ? "s" : "")} sur {Game.Tries}";
            endText.text = g.goals >= 4 ? "Quel œil ! Essaie la catégorie au-dessus." : g.goals >= 2 ? "Bien joué. Regarde le gardien avant de tirer : vert, c'est ouvert." : "Attends la cible verte, puis tire vite !";
        }
    }

    public void Say(string text, bool good)
    {
        message.text = text;
        message.fontSize = good ? 58 : 26;
        message.color = good ? Yellow : Color.white;
        messageT = 1.7f;
    }

    Vector2 ToCanvas(Vector2 px) => px / canvas.localScale.x;

    public void Refresh()
    {
        // encoche des téléphones
        var a = Screen.safeArea;
        safe.anchorMin = new Vector2(a.xMin / Screen.width, a.yMin / Screen.height);
        safe.anchorMax = new Vector2(a.xMax / Screen.width, a.yMax / Screen.height);

        messageT -= Time.unscaledDeltaTime;
        message.gameObject.SetActive(messageT > 0 && play.activeSelf);
        bool aim = g.state == Game.State.Aim;
        score.text = $"{g.level.name}   Essai {g.tryNo}/{Game.Tries}   Buts {g.goals}";
        hintBox.gameObject.SetActive(g.state is Game.State.Skate or Game.State.Aim);
        hint.text = aim ? "Touche une cible verte !" : "Glisse ton pouce : patine vers la cage";
        barBox.gameObject.SetActive(aim);
        bar.rectTransform.sizeDelta = new Vector2(300 * Mathf.Clamp01(g.aimLeft), 9);
        for (int i = 0; i < 5; i++)
        {
            target[i].gameObject.SetActive(aim);
            if (!aim) continue;
            float o = g.Openness(i);
            target[i].anchoredPosition = ToCanvas(g.cam.WorldToScreenPoint(g.HoleAt(i)));
            bool closing = g.Closing(i);
            face[i].color = closing ? Orange : o > 0.45f ? Green : new Color(Red.r, Red.g, Red.b, 0.55f);
            face[i].rectTransform.sizeDelta = Vector2.one * g.level.target * Mathf.Lerp(0.42f, 0.9f, o);
        }
        bool thumb = g.steering && g.state is Game.State.Skate or Game.State.Aim && g.steering;
        stickBase.gameObject.SetActive(thumb);
        stickKnob.gameObject.SetActive(thumb);
        if (!thumb) return;
        stickBase.rectTransform.anchoredPosition = ToCanvas(g.stickFrom);
        stickKnob.rectTransform.anchoredPosition = ToCanvas(g.stickFrom + Vector2.ClampMagnitude(g.stickNow - g.stickFrom, 60 * canvas.localScale.x));
    }
}
