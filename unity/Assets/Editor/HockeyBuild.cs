using System.IO;
using UnityEditor;
using UnityEditor.Build;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

/// Menu « Hockey » : prépare le projet, prend des captures, fabrique la version web.
public static class HockeyBuild
{
    const string ScenePath = "Assets/Scenes/Hockey.unity";

    [MenuItem("Hockey/1. Préparer le projet")]
    public static void Setup()
    {
        Directory.CreateDirectory("Assets/Resources/Mats");
        foreach (var guid in AssetDatabase.FindAssets("t:Texture2D", new[] { "Assets/Resources" }))
        {
            var path = AssetDatabase.GUIDToAssetPath(guid);
            var ti = (TextureImporter)AssetImporter.GetAtPath(path);
            if (path.EndsWith(".hdr"))
            {
                ti.textureShape = TextureImporterShape.TextureCube;
                ti.generateCubemap = TextureImporterGenerateCubemap.Cylindrical;
                var ts = new TextureImporterSettings();
                ti.ReadTextureSettings(ts);
                ts.cubemapConvolution = TextureImporterCubemapConvolution.Specular; // flou selon la rugosité
                ts.seamlessCubemap = true;
                ti.SetTextureSettings(ts);
                ti.maxTextureSize = 512;
                ti.mipmapEnabled = true;
                ti.filterMode = FilterMode.Trilinear;
                ti.textureCompression = TextureImporterCompression.CompressedHQ;
                ti.SetPlatformTextureSettings(new TextureImporterPlatformSettings { name = "WebGL", overridden = true, maxTextureSize = 256, format = TextureImporterFormat.RGB9E5 }); // lisible par tous les téléphones
                ti.SaveAndReimport();
                continue;
            }
            bool alpha = path.Contains("logo") || path.Contains("crowd"), bump = path.Contains("relief"), fine = path.Contains("/gardien") || path.Contains("/tenue") || path.Contains("/joueur.") || path.Contains("/joueur-gaucher"), big = path.Contains("givre") || path.Contains("crowd") || path.Contains("signs") || fine;
            ti.maxTextureSize = big ? 2048 : 1024;
            ti.textureType = bump ? TextureImporterType.NormalMap : TextureImporterType.Default;
            ti.anisoLevel = 8;
            ti.filterMode = FilterMode.Trilinear;
            ti.alphaIsTransparency = alpha;
            bool map = path.Contains("/givre") || path.Contains("/coeur") || path.Contains("/usure") || path.Contains("/maille"); // des mesures, pas des couleurs
            ti.sRGBTexture = !map;
            if (path.Contains("/lignes")) { ti.npotScale = TextureImporterNPOTScale.ToNearest; ti.wrapMode = TextureWrapMode.Mirror; ti.maxTextureSize = 4096; }
            ti.mipmapEnabled = true;
            ti.mipMapsPreserveCoverage = path.Contains("crowd"); // sinon le public maigrit au loin
            ti.alphaTestReferenceValue = 0.5f;
            ti.textureCompression = TextureImporterCompression.CompressedHQ;
            // ASTC : le format des téléphones et tablettes
            ti.SetPlatformTextureSettings(new TextureImporterPlatformSettings { name = "WebGL", overridden = true, maxTextureSize = path.Contains("/lignes") ? 4096 : big ? 2048 : 1024, format = path.Contains("logo") || path.Contains("/givre") || path.Contains("/lignes") ? TextureImporterFormat.ASTC_5x5 : bump ? TextureImporterFormat.ASTC_8x8 : TextureImporterFormat.ASTC_6x6 });
            ti.SaveAndReimport();
        }

        Material Mat(string name, float smooth, float metal, bool clear, Color col, bool twoSided = false)
        {
            var path = $"Assets/Resources/Mats/{name}.mat";
            var m = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (!m) { m = new Material(Shader.Find("Universal Render Pipeline/Lit")); AssetDatabase.CreateAsset(m, path); }
            m.SetFloat("_Smoothness", smooth);
            m.SetFloat("_Metallic", metal);
            m.SetColor("_BaseColor", col);
            m.SetFloat("_Surface", clear ? 1 : 0);
            m.SetFloat("_Blend", 0);
            m.SetFloat("_Cull", twoSided ? 0 : 2);
            BaseShaderGUI.SetupMaterialBlendMode(m);
            if (clear) m.renderQueue = 3000;
            EditorUtility.SetDirty(m);
            return m;
        }
        // nos propres shaders (Assets/Shaders)
        foreach (var (name, shader) in new[] { ("Relief", "Hockey/Tenue"), ("Matte", "Hockey/Tenue"), ("Shiny", "Hockey/Tenue"), ("Ice", "Hockey/Glace"), ("Arena", "Hockey/Arene"), ("Pane", "Hockey/Vitre"), ("Crowd", "Hockey/Public"), ("Trace", "Hockey/Lueur"), ("Snow", "Hockey/Lueur") })
        {
            var path = $"Assets/Resources/Mats/{name}.mat";
            var m = AssetDatabase.LoadAssetAtPath<Material>(path);
            var sh = Shader.Find(shader);
            if (!m) { m = new Material(sh); AssetDatabase.CreateAsset(m, path); }
            m.shader = sh;
            m.shaderKeywords = System.Array.Empty<string>();
            m.renderQueue = -1;
            if (shader == "Hockey/Tenue") { m.SetFloat("_Cull", 2); m.SetColor("_BaseColor", new Color(1, 1, 1, name == "Matte" ? 0.3f : name == "Shiny" ? 0.72f : 1)); }
            if (shader == "Hockey/Lueur") { m.SetFloat("_Shape", name == "Trace" ? 0 : 1); m.SetFloat("_Add", 10); }
            EditorUtility.SetDirty(m);
        }
        var net = Mat("Net", 0.1f, 0, true, Color.white, true);
        net.SetFloat("_SrcBlendAlpha", 0); // garde la hauteur rangée dans l'alpha (Miroir.cs)
        net.SetFloat("_DstBlendAlpha", 1);
        var sign = AssetDatabase.LoadAssetAtPath<Material>("Assets/Resources/Mats/Sign.mat"); // écrans lumineux
        if (!sign) { sign = new Material(Shader.Find("Universal Render Pipeline/Unlit")); AssetDatabase.CreateAsset(sign, "Assets/Resources/Mats/Sign.mat"); }
        sign.SetColor("_BaseColor", new Color(1.1f, 1.1f, 1.15f));
        EditorUtility.SetDirty(sign);
        foreach (var old in new[] { "Glass", "Glow", "Mirror", "IceDeep", "Beam" }) AssetDatabase.DeleteAsset($"Assets/Resources/Mats/{old}.mat");

        var look = ScriptableObject.CreateInstance<VolumeProfile>();
        AssetDatabase.CreateAsset(look, "Assets/Resources/Look.asset");
        T Fx<T>() where T : VolumeComponent { var c = look.Add<T>(true); AssetDatabase.AddObjectToAsset(c, look); return c; }
        Fx<Tonemapping>().mode.value = TonemappingMode.ACES;
        var b = Fx<Bloom>(); b.intensity.value = 0.22f; b.threshold.value = 1.4f; b.scatter.value = 0.7f; // halo des projecteurs dans l'objectif
        Fx<Vignette>().intensity.value = 0.22f;
        var ca = Fx<ColorAdjustments>(); ca.postExposure.value = 0.95f; ca.contrast.value = 6; ca.saturation.value = -4;
        Fx<LiftGammaGain>().gamma.value = new Vector4(1, 1, 1, 0.14f); // les tribunes restent lisibles dans la pénombre
        var grain = Fx<FilmGrain>(); grain.type.value = FilmGrainLookup.Thin1; grain.intensity.value = 0.18f; grain.response.value = 0.8f;
        EditorUtility.SetDirty(look);

        var names = QualitySettings.names;
        int was = QualitySettings.GetQualityLevel();
        for (int i = 0; i < names.Length; i++) { QualitySettings.SetQualityLevel(i, false); QualitySettings.skinWeights = SkinWeights.FourBones; }
        QualitySettings.SetQualityLevel(was, false);
        for (int i = 0; i < names.Length; i++)
        {
            if (QualitySettings.GetRenderPipelineAssetAt(i) is not UniversalRenderPipelineAsset rp) continue;
            rp.shadowDistance = 34;
            rp.msaaSampleCount = 4;
            rp.renderScale = 1;
            rp.supportsHDR = true;
            var so = new SerializedObject(rp);
            void Set(string p, bool v) { var q = so.FindProperty(p); if (q != null) q.boolValue = v; }
            void Num(string p, int v) { var q = so.FindProperty(p); if (q != null) q.intValue = v; }
            Set("m_SoftShadowsSupported", true);
            Set("m_MainLightShadowsSupported", true);
            Num("m_MainLightShadowmapResolution", 2048);
            Num("m_ShadowCascadeCount", 1);
            Num("m_AdditionalLightsRenderingMode", 1);
            Num("m_AdditionalLightsPerObjectLimit", 4);
            Set("m_AdditionalLightShadowsSupported", true);
            Num("m_AdditionalLightsShadowmapResolution", 2048);
            Num("m_AdditionalLightsShadowResolutionTierHigh", 1024);
            Num("m_HDRColorBufferPrecision", 1); // garde l'alpha
            so.ApplyModifiedPropertiesWithoutUndo();
            EditorUtility.SetDirty(rp);
        }

        var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
        new GameObject("Jeu").AddComponent<Game>();
        Directory.CreateDirectory("Assets/Scenes");
        EditorSceneManager.SaveScene(scene, ScenePath);
        EditorBuildSettings.scenes = new[] { new EditorBuildSettingsScene(ScenePath, true) };

        PlayerSettings.companyName = "Tete Haute";
        PlayerSettings.productName = "Tête Haute - essai Unity";
        PlayerSettings.colorSpace = ColorSpace.Linear;
        PlayerSettings.runInBackground = false;
        PlayerSettings.stripEngineCode = true;
        PlayerSettings.SetManagedStrippingLevel(NamedBuildTarget.WebGL, ManagedStrippingLevel.High);
        PlayerSettings.WebGL.template = "PROJECT:Hockey";
        PlayerSettings.WebGL.compressionFormat = WebGLCompressionFormat.Gzip;
        PlayerSettings.WebGL.decompressionFallback = true; // GitHub Pages n'annonce pas la compression
        PlayerSettings.WebGL.nameFilesAsHashes = true;
        PlayerSettings.WebGL.dataCaching = true;
        PlayerSettings.WebGL.exceptionSupport = WebGLExceptionSupport.ExplicitlyThrownExceptionsOnly;
        PlayerSettings.WebGL.initialMemorySize = 128;
        AssetDatabase.SaveAssets();
        Debug.Log("HOCKEY: projet prêt");
    }

    /// Captures de contrôle, sans ouvrir de fenêtre : -quoi gardien,jeu,filet
    public static void Shots()
    {
        var args = System.Environment.GetCommandLineArgs();
        int at = System.Array.IndexOf(args, "-quoi");
        string what = at >= 0 ? args[at + 1] : "gardien,jeu,filet";
        EditorSceneManager.OpenScene(ScenePath);
        Directory.CreateDirectory("Captures");
        var g = Object.FindFirstObjectByType<Game>();
        Game.Ultra = !System.Array.Exists(args, a => a == "-telephone");
        g.Build();
        g.Demo();
        foreach (var sk in Object.FindObjectsByType<SkinnedMeshRenderer>(FindObjectsSortMode.None)) sk.forceMatrixRecalculationPerRender = true; // plusieurs photos dans la même image
        void Save(string name, int w, int h)
        {
            var rt = new RenderTexture(w, h, 24, RenderTextureFormat.ARGB32) { antiAliasing = 4 };
            g.cam.targetTexture = rt;
            g.cam.aspect = w / (float)h;
            g.Frame();
            g.mirror.cam.Render();
            g.cam.Render();
            RenderTexture.active = rt;
            var t = new Texture2D(w, h, TextureFormat.RGB24, false);
            t.ReadPixels(new Rect(0, 0, w, h), 0, 0);
            t.Apply();
            File.WriteAllBytes($"Captures/{name}.jpg", t.EncodeToJPG(88));
            RenderTexture.active = null;
        }
        void Snap(string name, int w = 390, int h = 700)
        {
            g.cam.aspect = w / (float)h;
            for (int i = 0; i < 40; i++) g.Tick(0, 0.05f, Vector2.zero);
            Save(name, w, h);
        }
        void Close(string name, string who, Vector3 from, float high, float zoom = 38, int w = 390, int h = 520)
        {
            var t = GameObject.Find(who).transform;
            g.cam.fieldOfView = zoom;
            g.cam.transform.position = t.TransformPoint(from);
            g.cam.transform.LookAt(t.position + Vector3.up * high);
            Save(name, w, h);
        }
        void Run(int n, Vector2 move, float dt = 1 / 60f) { for (int i = 0; i < n; i++) g.Tick(dt, dt, move); }
        void Approach(int lv)
        {
            g.Play(lv);
            for (int i = 0; i < 900 && Rink.GoalZ - GameObject.Find("Joueur").transform.position.z > 10; i++) g.Tick(1 / 60f, 1 / 60f, new Vector2(0, 1));
            g.Swipe(0, 0.8f);
            Run(30, Vector2.zero, 1 / 200f);
        }
        Save("rien", 390, 700); // la première image part avant les textures
        // posture exacte pour Blender (tools/unity_art/portier) : place de chaque os dans le repère du corps
        void Bones(string name, string who = "Gardien")
        {
            var o = GameObject.Find(who).transform.Find("Corps");
            var lines = new System.Collections.Generic.List<string>();
            foreach (var t in o.GetComponentsInChildren<Transform>())
            {
                var m = o.worldToLocalMatrix * t.localToWorldMatrix;
                var n = new string[12];
                for (int i = 0; i < 12; i++) n[i] = m[i / 4, i % 4].ToString("0.######", System.Globalization.CultureInfo.InvariantCulture);
                lines.Add($"{t.name.Replace(' ', '_')} {string.Join(" ", n)}");
            }
            File.WriteAllLines($"Captures/os-{name}.txt", lines);
        }
        if (what.Contains("gardien"))
        {
            var k = g.keeper;
            void Hold(float b, float[] cover, int hole = -1, Vector3 to = default)
            {
                k.wantL = k.wantR = b;
                cover.CopyTo(k.cover, 0);
                k.saveHole = hole;
                k.savePoint = to;
                k.slide = 0;
                k.look = 0;
                for (int i = 0; i < 60; i++) k.Pose(1 / 60f);
            }
            float[] all = { 1, 1, 1, 1, 1 };
            Hold(0, all);
            Bones("debout");
            Close("g1-debout-face", "Gardien", new Vector3(0, 1.1f, 3.6f), 0.68f);
            Close("g2-debout-cote", "Gardien", new Vector3(-3.4f, 1.1f, 0.7f), 0.68f);
            Close("g3-debout-34", "Gardien", new Vector3(2.4f, 1.3f, 2.6f), 0.68f);
            Hold(1, all);
            Bones("papillon");
            Close("g4-papillon-face", "Gardien", new Vector3(0, 1.1f, 3.6f), 0.55f);
            Close("g5-papillon-34", "Gardien", new Vector3(-2.4f, 1.3f, 2.6f), 0.5f);
            Hold(0.45f, all, 1, new Vector3(-0.62f, 1.02f, 0.33f));
            Close("g6-mitaine", "Gardien", new Vector3(0, 1.1f, 3.6f), 0.68f);
            Hold(0.45f, all, 0, new Vector3(0.6f, 1.0f, 0.33f));
            Close("g7-bouclier", "Gardien", new Vector3(0, 1.1f, 3.6f), 0.68f);
            Hold(0, new float[] { 0, 1, 1, 0, 0 });
            Close("g8-trous", "Gardien", new Vector3(0, 1.1f, 3.6f), 0.68f);
            Hold(1, new float[] { 0, 1, 1, 1, 0 });
            Close("g11-papillon-trous", "Gardien", new Vector3(0, 1.1f, 3.6f), 0.55f);
            Hold(0, new float[] { 0, 1, 1, 0, 0 });
            Close("g10-mitaine", "Gardien", new Vector3(-0.5f, 1.05f, 1.7f), 0.85f, 24);
            Close("g9-masque", "Gardien", new Vector3(0.35f, 1.35f, 1.5f), 1.15f, 26);
        }
        if (what.Contains("patineur"))
        {
            // le joueur immobile, crosse devant lui, sous les angles de planches/position.png ; posture pour Blender (tools/unity_art/patineur)
            var m = new Skater(GameObject.Find("Joueur").transform.parent);
            m.root.name = "Modèle";
            m.root.SetPositionAndRotation(new Vector3(0, 0, 8), Quaternion.identity);
            Bones("joueur", "Modèle");
            Close("m1-face", "Modèle", new Vector3(0, 1, 5), 0.86f, 24, 800, 900);
            Close("m2-profil", "Modèle", new Vector3(5, 1, 0.3f), 0.86f, 24, 800, 900);
            Close("m3-dos", "Modèle", new Vector3(0, 1, -5), 0.86f, 24, 800, 900);
            Close("m4-trois", "Modèle", new Vector3(-2.4f, 1.5f, 3.6f), 0.86f, 26, 800, 900);
            Close("m5-tete", "Modèle", new Vector3(0.7f, 1.55f, 1.9f), 1.42f, 20, 800, 800);
            Close("m6-mains", "Modèle", new Vector3(-0.5f, 1.1f, 2.2f), 0.8f, 22, 800, 800);
            Close("m7-patins", "Modèle", new Vector3(1.4f, 0.5f, 1.4f), 0.2f, 26, 800, 600);
            Object.DestroyImmediate(m.root.gameObject);
            m = new Skater(GameObject.Find("Joueur").transform.parent); // gaucher : même joueur en miroir, écritures à l'endroit
            m.root.name = "Modèle";
            m.root.position = new Vector3(0, 0, 8);
            m.Shape(true, 1, 1.1f);
            Close("m8-gaucher-face", "Modèle", new Vector3(0, 1, 5), 0.86f, 24, 800, 900);
            Close("m9-gaucher-dos", "Modèle", new Vector3(0, 1, -5), 0.86f, 24, 800, 900);
            Object.DestroyImmediate(m.root.gameObject);
        }
        if (what.Contains("jeu"))
        {
            g.Demo();
            Run(70, Vector2.zero);
            Snap("j1-menu");
            Snap("j1-menu-paysage", 760, 350);
            g.Play(0);
            Run(80, new Vector2(0.2f, 1));
            Snap("j2-patine");
            Close("k1-joueur-face", "Joueur", new Vector3(0.7f, 1.2f, 3.2f), 0.75f, 34, 600, 700);
            Close("k2-joueur-dos", "Joueur", new Vector3(-1.2f, 1.7f, -3f), 0.75f, 34, 600, 700);
            Close("k3-mains", "Joueur", new Vector3(-0.6f, 1.2f, 2f), 0.85f, 26, 600, 600);
            Close("k4-tete", "Joueur", new Vector3(0.5f, 1.4f, 1.6f), 1.3f, 24, 600, 600);
            g.Play(0);
            Run(100, new Vector2(0, 1));
            Run(16, new Vector2(0, -1));
            Close("k5-freine-dos", "Joueur", new Vector3(-1.2f, 1.7f, -3f), 0.75f, 34, 600, 700);
            Close("k6-freine-face", "Joueur", new Vector3(1.6f, 1.2f, 3f), 0.7f, 34, 600, 700);
            Approach(0);
            Snap("j3-vise");
            Snap("j4-paysage", 760, 350);
            Debug.Log($"HOCKEY: état {g.state}, ouverture {g.Openness(0):0.0} {g.Openness(1):0.0} {g.Openness(2):0.0} {g.Openness(3):0.0} {g.Openness(4):0.0}");
            g.cam.transform.position = new Vector3(0, 3, -2);
            g.cam.transform.LookAt(new Vector3(0, 6.5f, 26));
            g.cam.fieldOfView = 60;
            Save("j5-arena", 760, 430);
        }
        if (what.Contains("tir"))
        {
            // le geste du tir, vu de face et de côté ; le palet reste-t-il sur la palette jusqu'au bout ?
            for (int hand = 0; hand < 2; hand++) // droitier, puis gaucher
            {
            g.Hand(hand);
            Approach(0);
            var disc = GameObject.Find("Palet").transform;
            var stick = GameObject.Find("Joueur").transform.Find("crosse") ?? System.Array.Find(GameObject.Find("Joueur").GetComponentsInChildren<Transform>(), t => t.name.Contains("crosse"));
            var speeds = "";
            for (int i = -2, k = 0; i < 44; i++)
            {
                if (i == 0) g.Shoot(0);
                var was = disc.position;
                Run(1, Vector2.zero);
                if (i < 20) speeds += $" {(disc.position - was).magnitude * 60:0}";
                if (System.Array.IndexOf(new[] { -2, 3, 6, 9, 11, 13, 16, 22, 30, 40 }, i) < 0) continue;
                foreach (var r in GameObject.Find("Joueur").GetComponentsInChildren<Renderer>()) r.enabled = true; // la vue « dans les yeux » le cache
                Close($"t-{"dg"[hand]}-face{k}", "Joueur", new Vector3(1.4f, 1.2f, 3.4f), 0.7f, 36, 300, 340);
                Close($"t-{"dg"[hand]}-cote{k++}", "Joueur", new Vector3(3.6f, 1.2f, 0.4f), 0.7f, 36, 300, 340);
            }
            Debug.Log($"HOCKEY: tir, vitesse du palet image par image (m/s) :{speeds}");
            }
            g.Hand(0);
        }
        if (what.Contains("video"))
        {
            // le joueur suivi de face, droitier puis gaucher : ligne droite, virage à gauche, à droite, puis le tir ; 60 images par seconde, Captures/video/<main>-<image>.jpg
            Directory.CreateDirectory("Captures/video");
            foreach (var t in Object.FindObjectsByType<TrailRenderer>(FindObjectsSortMode.None)) t.forceRenderingOff = true;
            for (int hand = 0; hand < 2; hand++)
            {
                g.Hand(hand);
                for (int part = 0, n = 0; part < 2; part++)
                {
                    if (part == 0) { g.Play(1); Run(30, new Vector2(0, 1)); } else { Approach(1); g.Shoot(0); }
                    for (int i = 0; i < (part == 0 ? 120 : 45); i++, n++)
                    {
                        Run(1, part == 1 ? Vector2.zero : i < 30 ? new Vector2(0, 1) : new Vector2(i < 75 ? -0.8f : 0.8f, 0.7f));
                        foreach (var r in GameObject.Find("Joueur").GetComponentsInChildren<Renderer>()) r.enabled = true; // la vue « dans les yeux » le cache
                        Close($"video/{hand}-{n:000}", "Joueur", new Vector3(hand == 0 ? 1.6f : -1.6f, 1.2f, 3.2f), 0.75f, 36, 640, 640);
                    }
                }
            }
            g.Hand(0);
        }
        if (what.Contains("film"))
        {
            // cinq tirs, un vers chaque trou, filmés de près à 60 images par seconde : Captures/film/<tir>-<image>.jpg
            Directory.CreateDirectory("Captures/film");
            foreach (var t in Object.FindObjectsByType<TrailRenderer>(FindObjectsSortMode.None)) t.forceRenderingOff = true; // sans les aides : on regarde le gardien
            foreach (var r in Object.FindObjectsByType<Renderer>(FindObjectsInactive.Include, FindObjectsSortMode.None)) if (System.Array.Exists(r.GetComponentsInParent<Transform>(true), t => t.name is "Anneau" or "Flèche")) r.forceRenderingOff = true;
            for (int hole = 0; hole < 5; hole++)
            {
                Approach(2);
                g.Shoot(hole);
                for (int i = 0; i < 54; i++)
                {
                    Run(1, Vector2.zero);
                    g.cam.transform.position = new Vector3(hole == 3 || hole == 1 ? -1.5f : 1.5f, 1.15f, 21.6f);
                    g.cam.transform.LookAt(new Vector3(0, 0.62f, 25.2f));
                    g.cam.fieldOfView = 34;
                    Save($"film/{hole}-{i:000}", 640, 480);
                }
                Debug.Log($"HOCKEY: film trou {hole} : {(g.goals > 0 ? "but" : g.Caught ? "palet bloqué" : "arrêt")}");
            }
        }
        if (what.Contains("reference"))
        {
            // scène de référence, toujours pareille : joueur lancé vers la cage, gardien en place ; cinq cadrages fixes pour comparer avant et après
            g.Play(1);
            g.Place(new Vector3(3.2f, 0, 10), -14);
            Run(74, new Vector2(0, 1));
            void View(string name, Vector3 from, Vector3 to, float zoom, int w = 1600, int h = 900)
            {
                g.cam.fieldOfView = zoom;
                g.cam.transform.position = from;
                g.cam.transform.LookAt(to);
                Save("ref-" + name, w, h);
            }
            var p = GameObject.Find("Joueur").transform.position;
            Save("ref-jeu", 1080, 1920);
            View("generale", new Vector3(-10, 5.2f, 6), new Vector3(1, 0.4f, 22), 46);
            View("proche", p + new Vector3(-1.5f, 1.35f, 2.1f), p + Vector3.up * 0.92f, 42);
            View("glace", new Vector3(-3.4f, 0.16f, 15.2f), new Vector3(0.7f, 0.75f, 24), 44);
            View("bande", new Vector3(6.6f, 1.5f, 22.6f), new Vector3(11.4f, 0.95f, 27.4f), 52);
            View("gardien", new Vector3(1.5f, 1.15f, 22), new Vector3(-0.1f, 0.62f, 25.2f), 34);
        }
        if (what.Contains("physique"))
        {
            // patinage : départ, arrêt et rayon de virage ; palet : sortie de bande et rotation
            foreach (float forme in new[] { 390 / 700f, 760 / 350f })
            {
                g.Play(1);
                g.cam.aspect = forme;
                var body = GameObject.Find("Joueur").transform;
                g.Place(new Vector3(0, 0, -20), 0);
                Vector3 Fast(Vector2 m) { var a = body.position; Run(1, m); return (body.position - a) * 60; }
                float t5 = 0, top = 0;
                for (int i = 1; i <= 180; i++) { top = Fast(new Vector2(0, 1)).magnitude; if (t5 == 0 && top > 5) t5 = i / 60f; }
                string turns = "";
                g.Place(new Vector3(-6, 0, -14), 0);
                Run(150, new Vector2(0, 1));
                for (int i = 0; i < 90; i++)
                {
                    float y0 = body.eulerAngles.y, v = Fast(new Vector2(1, 0.3f)).magnitude, w = Mathf.DeltaAngle(y0, body.eulerAngles.y) * Mathf.Deg2Rad * 60;
                    if (i % 15 == 14) turns += $" {v:0.0} m/s {v / Mathf.Max(0.01f, Mathf.Abs(w)):0.0} m ({v * Mathf.Abs(w) / 9.81f:0.0} g)";
                }
                g.Place(new Vector3(0, 0, -20), 0);
                Run(180, new Vector2(0, 1));
                float from = body.position.z;
                int stop = 0;
                while (stop < 200 && Fast(new Vector2(0, -1)).magnitude > 0.4f) stop++;
                Debug.Log($"HOCKEY: patinage {(forme < 1 ? "portrait" : "paysage")} : 5 m/s en {t5:0.00} s, {top:0.0} m/s en 3 s ; virage :{turns} ; arrêt en {stop / 60f:0.0} s, {body.position.z - from:0.0} m");
            }
            foreach (float a in new[] { 15f, 45f, 75f })
            {
                var p = new Puck { pos = new Vector3(8, 0.02f, 0), vel = new Vector3(Mathf.Sin(a * Mathf.Deg2Rad), 0, Mathf.Cos(a * Mathf.Deg2Rad)) * 20 };
                while (p.vel.x > 0) p.Step(1 / 240f);
                Debug.Log($"HOCKEY: palet sur la bande à {a} degrés, 20 m/s : ressort à {Mathf.Atan2(-p.vel.x, p.vel.z) * Mathf.Rad2Deg:0} degrés, {p.vel.magnitude:0.0} m/s, {p.spin.y / 360:0.0} tours/s");
            }
        }
        if (what.Contains("ralenti"))
        {
            // le ralenti télé après un but, en portrait puis en paysage
            foreach (var (nom, w, h) in new[] { ("p", 390, 700), ("l", 760, 350) })
                for (int essai = 0; essai < 60; essai++)
                {
                    Approach(0);
                    int hole = 0;
                    for (int i = 1; i < 5; i++) if (g.Openness(i) > g.Openness(hole)) hole = i;
                    g.cam.aspect = w / (float)h;
                    g.Shoot(hole);
                    for (int i = 0; i < 400 && g.state is Game.State.Shot or Game.State.Result; i++) g.Tick(g.Slow / 60, 1 / 60f, Vector2.zero);
                    if (g.state != Game.State.Replay) continue;
                    int n = 0, len = 0;
                    for (; len < 600 && g.state == Game.State.Replay; len++)
                    {
                        if (len % 20 == 4 && n < 14) Save($"r{nom}{n++}", w, h);
                        g.Tick(1 / 60f, 1 / 60f, Vector2.zero);
                    }
                    Debug.Log($"HOCKEY: ralenti {nom} : {len / 60f:0.0} s, {n} images");
                    break;
                }
        }
        if (what.Contains("croise"))
        {
            // à-coups des chevilles et des genoux, dans le repère du joueur : tout droit, puis au menu (il tourne en rond), puis des virages courts
            foreach (var (nom, menu, periode) in new[] { ("tout droit", false, 0), ("long virage", true, 0), ("virages courts", false, 45) })
            {
                if (menu) g.Demo(); else g.Play(0);
                Run(60, new Vector2(0, 1));
                var root = GameObject.Find("Joueur").transform;
                var bones = System.Array.ConvertAll(new[] { "footL", "footR", "shinL", "shinR" }, n => System.Array.Find(root.GetComponentsInChildren<Transform>(), t => t.name == n));
                Vector3[] a = null, b = null;
                float worst = 0, sum = 0;
                string when = "";
                int count = 0;
                for (int i = 0; i < 150; i++)
                {
                    Run(1, periode > 0 ? new Vector2(i / periode % 2 == 0 ? 0.9f : -0.9f, 0.6f) : new Vector2(0, 1));
                    var c = System.Array.ConvertAll(bones, t => root.InverseTransformPoint(t.position));
                    if (a != null) for (int j = 0; j < 4; j++) { float acc = (a[j] - 2 * b[j] + c[j]).magnitude * 3600; if (acc > worst) { worst = acc; when = $"image {i}, os {bones[j].name}, z {root.position.z:0.0} : {a[j]:0.000} {b[j]:0.000} {c[j]:0.000}"; } sum += acc; count++; }
                    a = b;
                    b = c;
                }
                Debug.Log($"HOCKEY: à-coups {nom} : moyenne {sum / count:0}, max {worst:0} m/s² ({when})");
            }
            foreach (int k in new[] { 1, -1 })
            {
                // 1 : au menu, il tourne en rond ; -1 : en jeu, un seul coup de pouce à gauche
                if (k > 0) { g.Demo(); Run(200, Vector2.zero); }
                else { g.Play(0); Run(60, new Vector2(0, 1)); Run(12, new Vector2(-1, 0.6f)); }
                for (int i = 0; i < 6; i++)
                {
                    Run(k > 0 ? 8 : 9, new Vector2(-0.4f, 1));
                    Close($"x{k}-face{i}", "Joueur", new Vector3(0.5f, 1.1f, 3.6f), 0.7f, 36, 300, 380);
                    Close($"x{k}-dos{i}", "Joueur", new Vector3(0, 1.4f, -3.6f), 0.7f, 36, 300, 380);
                    if (i == 3) foreach (var (vue, d) in new[] { ("face", new Vector3(0.3f, 1.2f, 2.4f)), ("gauche", new Vector3(-2.2f, 1.3f, 1f)), ("droite", new Vector3(2.2f, 1.3f, 1f)) })
                        Close($"x{k}-mains-{vue}", "Joueur", d, 0.9f, 30, 800, 800);
                }
            }
        }
        if (what.Contains("but"))
            foreach (int hole in new[] { 0, 1, 2, 3, 4 })
            {
                // le tir vu par la caméra du jeu, ralenti compris
                for (int essai = 0; essai < 30; essai++) { Approach(0); if (g.Openness(hole) > 0.45f) break; }
                g.cam.aspect = 390 / 700f;
                g.Shoot(hole);
                float t = 0;
                for (int i = 0, n = 0; i < 260 && n < 8; i++)
                {
                    g.Tick(g.Slow / 60, 1 / 60f, Vector2.zero);
                    t += 1 / 60f;
                    if (g.Slow is 0.2f or 0.3f && i % 8 == 0) Save($"v{hole}-{n++}", 390, 700);
                }
                Debug.Log($"HOCKEY: tir trou {hole} : {g.state}, buts {g.goals}, {t:0.0} s");
            }
        if (what.Contains("arrets"))
            for (int lv = 0; lv < 3; lv++)
            {
                // tirs dans un trou ouvert, de 5 à 15 m : combien de buts, et combien de palets passés à travers le gardien qu'on voit
                float[] fars = { 5, 8, 10, 13, 15 };
                int shots = 0, ins = 0, through = 0, closed = 0;
                var by = new int[5];
                var tried = new int[5];
                for (int n = 0; n < 100; n++)
                {
                    float far = fars[n % 5] + 1, a = (n * 0.37f % 1 - 0.5f) * 1.6f;
                    g.Play(lv);
                    g.Place(new Vector3(Mathf.Sin(a) * far, 0, Rink.GoalZ - Mathf.Cos(a) * far), -a * Mathf.Rad2Deg);
                    Run(20 + n * 7 % 20, Vector2.zero);
                    g.Swipe(0, 0.8f);
                    Run(5, Vector2.zero, 1 / 200f);
                    var free = System.Array.FindAll(new[] { 0, 1, 2, 3, 4 }, h => g.Openness(h) > 0);
                    if (g.state != Game.State.Aim || free.Length == 0) { closed++; continue; }
                    System.Array.Sort(free, (p, q) => g.Openness(q).CompareTo(g.Openness(p)));
                    g.Shoot(free[0]); // le trou le mieux ouvert
                    var disc = GameObject.Find("Palet").transform;
                    var was = disc.position;
                    bool crossed = false;
                    for (int i = 0; i < 400 && g.state is Game.State.Shot or Game.State.Loose or Game.State.Result && i < 260; i++)
                    {
                        var before = g.state; // l'instant de l'arrêt ne compte pas : le palet touche le gardien
                        g.Tick(1 / 120f, 1 / 120f, Vector2.zero);
                        if (g.state == before && !g.Caught && (disc.position - g.keeper.root.position).magnitude < 1.6f && !crossed && Crosses(was, disc.position))
                        {
                            crossed = true;
                            Debug.Log($"HOCKEY: traversé {Game.Levels[lv].name} tir {n} {g.state} de {g.keeper.root.InverseTransformPoint(was)} à {g.keeper.root.InverseTransformPoint(disc.position)}, but {g.goals}");
                        }
                        was = disc.position;
                    }
                    shots++;
                    tried[n % 5]++;
                    if (crossed) through++; // but ou non
                    if (g.goals == 0) continue;
                    ins++;
                    by[n % 5]++;
                }
                Debug.Log($"HOCKEY: arrêts {Game.Levels[lv].name} : {ins} buts sur {shots} tirs, {through} fois à travers le gardien (rebonds compris), {closed} fois aucun trou ; " + string.Join(", ", System.Array.ConvertAll(new[] { 0, 1, 2, 3, 4 }, i => $"{fars[i]} m {by[i]}/{tried[i]}")));
            }
        if (what.Contains("lecture"))
            for (int lv = 0; lv < 3; lv++)
            {
                // suivi : le joueur traverse devant la cage ; de combien le gardien est-il derrière la ligne palet-cage ?
                Vector3 net = new Vector3(0, 0, Rink.GoalZ);
                float behind = 0, pace = 0, worst = 0;
                int seen = 0;
                var disc = GameObject.Find("Palet").transform;
                float Line() { var to = new Vector3(disc.position.x, 0, Mathf.Min(disc.position.z, Rink.GoalZ - 0.9f)) - net; return to.normalized.x * 0.85f; }
                for (int n = 0; n < 24; n++)
                {
                    int side = n % 2 == 0 ? 1 : -1;
                    g.Play(lv);
                    g.cam.aspect = 390 / 700f;
                    g.Place(new Vector3(-7 * side, 0, 15 + n % 4 * 1.5f), 90 * side);
                    float was = Line();
                    for (int i = 0; i < 110 && g.state == Game.State.Skate; i++)
                    {
                        Run(1, new Vector2(i < 70 ? side : -side, 0.3f)); // il traverse, puis il coupe dans l'autre sens
                        float now = Line(), v = (now - was) * 60, late = (now - g.keeper.root.position.x) * Mathf.Sign(v);
                        was = now;
                        if (i < 15 || Mathf.Abs(v) < 0.25f) continue;
                        behind += late; pace += Mathf.Abs(v); seen++;
                        worst = Mathf.Max(worst, late);
                    }
                }
                Debug.Log($"HOCKEY: suivi {Game.Levels[lv].name} : {behind / seen * 100:0.0} cm derrière la ligne en moyenne ({behind / pace * 1000:0} ms), pire {worst * 100:0} cm, sur {seen} images");
                // arrêt : quand le geste part-il, et le palet est-il déjà passé ?
                float start = 0, slip = 0;
                int shots = 0, moved = 0, after = 0, none = 0, lying = 0;
                for (int n = 0; n < 60; n++)
                {
                    float far = 5 + n % 5 * 2.2f, a = (n * 0.37f % 1 - 0.5f) * 1.4f;
                    g.Play(lv);
                    g.Place(new Vector3(Mathf.Sin(a) * far, 0, Rink.GoalZ - Mathf.Cos(a) * far), -a * Mathf.Rad2Deg);
                    Run(20 + n * 7 % 20, Vector2.zero);
                    g.Swipe(0, 0.8f);
                    Run(5, Vector2.zero, 1 / 200f);
                    if (g.state != Game.State.Aim) continue;
                    g.Shoot(n % 5);
                    var k = g.keeper.root;
                    var from = k.position;
                    float left = Line();
                    float t = -1, gesture = -1, passed = -1;
                    bool down = g.keeper.wantL > 0; // déjà au papillon : seul le geste du gant ou de la jambe compte
                    var was = disc.position;
                    for (int i = 0; i < 400 && g.state == Game.State.Shot; i++)
                    {
                        g.Tick(1 / 120f, 1 / 120f, Vector2.zero);
                        if (t < 0 && (disc.position - was).magnitude * 120 > 11) { t = 0; slip += Mathf.Abs(k.position.x - from.x - (Line() - left)); }
                        else if (t >= 0) t += 1 / 120f;
                        was = disc.position;
                        if (t < 0) continue;
                        if (gesture < 0 && (g.keeper.saveHole >= 0 || !down && g.keeper.wantL > 0)) gesture = t;
                        if (passed < 0 && k.InverseTransformPoint(disc.position).z < 0.1f) passed = t;
                    }
                    shots++;
                    if (gesture < 0) { if (down) lying++; else none++; continue; }
                    moved++;
                    start += gesture;
                    if (passed >= 0 && passed <= gesture) after++;
                }
                Debug.Log($"HOCKEY: réaction {Game.Levels[lv].name} : {shots} tirs, geste {start / Mathf.Max(1, moved):0.00} s après le départ du palet, {after} fois après son passage, {none} fois debout sans geste, {lying} fois déjà au papillon ; écart pris pendant l'armé {slip / shots * 100:0.0} cm");
            }
        if (what.Contains("rebonds"))
            for (int lv = 0; lv < 3; lv++)
            {
                // un enfant tire, puis pousse son pouce vers le palet (0,3 s de retard) et retire : que deviennent les rebonds ?
                int shots = 0, loose = 0, taken = 0, second = 0, covered = 0, lost = 0, first = 0;
                float wait = 0;
                for (int n = 0; n < 60; n++)
                {
                    float far = 6 + n % 4 * 2, a = (n * 0.37f % 1 - 0.5f) * 1.4f;
                    g.Play(lv);
                    g.Place(new Vector3(Mathf.Sin(a) * far, 0, Rink.GoalZ - Mathf.Cos(a) * far), -a * Mathf.Rad2Deg);
                    g.cam.aspect = n % 2 == 0 ? 390 / 700f : 760 / 350f;
                    Run(20, Vector2.zero);
                    var body = GameObject.Find("Joueur").transform;
                    var disc = GameObject.Find("Palet").transform;
                    var seen = new System.Collections.Generic.Queue<Vector2>();
                    bool was = false, got = false, back = false;
                    float t = 0, since = 0;
                    for (int i = 0; i < 1500 && g.state != Game.State.Result; i++)
                    {
                        if (g.state == Game.State.Skate) { since += 1 / 60f; if (since > 0.3f) g.Swipe(0, 0.8f); }
                        if (g.state == Game.State.Aim)
                        {
                            int hole = n % 5;
                            if (got) for (int h = 0; h < 5; h++) if (g.Openness(h) > g.Openness(hole)) hole = h;
                            g.Shoot(hole);
                        }
                        var way = Quaternion.Inverse(Quaternion.Euler(0, g.cam.transform.eulerAngles.y, 0)) * (disc.position - body.position);
                        seen.Enqueue(new Vector2(way.x, way.z).normalized);
                        var thumb = seen.Count > 18 ? seen.Dequeue() : Vector2.zero;
                        if (g.state != Game.State.Loose) { back = g.state == Game.State.Skate && body.position.z > Rink.GoalZ - (back ? 5 : 1); thumb = g.state != Game.State.Skate ? Vector2.zero : back ? new Vector2(0, -1) : new Vector2(0, 0.5f); }
                        var before = g.state;
                        g.Tick(1 / 60f, 1 / 60f, thumb);
                        if (g.state == Game.State.Shot) since = 0;
                        if (g.state == Game.State.Loose && !was) { was = true; loose++; }
                        if (g.state == Game.State.Loose) t += 1 / 60f;
                        if (before == Game.State.Loose && g.state == Game.State.Skate && !got) { got = true; taken++; wait += t; since = 0; }
                    }
                    if (was && !got) Debug.Log($"HOCKEY: rebond manqué {Game.Levels[lv].name} {n} après {t:0.0} s : gardien le tient {g.Caught}, palet {disc.position}, joueur {body.position}");
                    shots++;
                    if (g.goals > 0) { if (was) second++; else first++; }
                    else if (g.Caught) covered++;
                    else if (g.state == Game.State.Result) lost++;
                    else Debug.Log($"HOCKEY: essai {n} pas fini : {g.state}, palet {disc.position}, joueur {body.position}");
                }
                Debug.Log($"HOCKEY: rebonds {Game.Levels[lv].name} : {shots} tirs, {first} buts directs, {loose} rebonds, {taken} repris en {wait / Mathf.Max(1, taken):0.0} s, {second} buts ensuite ; {covered} fois le gardien tient le palet, {lost} autres fins");
            }
        if (what.Contains("fleche"))
            for (int n = 0, k = 0; n < 200 && k < 4; n++)
            {
                g.Play(1);
                g.Place(new Vector3(n % 5 - 2, 0, 17), 0);
                Run(20, Vector2.zero);
                g.Swipe(0, 0.8f);
                g.Shoot(n % 5);
                for (int i = 0; i < 90 && g.state != Game.State.Loose; i++) Run(1, Vector2.zero);
                if (g.state != Game.State.Loose) continue;
                g.cam.aspect = k % 2 == 0 ? 390 / 700f : 760 / 350f;
                Run(k < 2 ? 20 : 45, Vector2.zero);
                if (g.state == Game.State.Loose) Save($"f{k++}", k % 2 == 1 ? 390 : 760, k % 2 == 1 ? 700 : 350);
            }
        // le segment coupe-t-il un triangle du gardien dessiné ?
        bool Crosses(Vector3 p, Vector3 q)
        {
            var d = q - p;
            bool Any(Mesh m, Matrix4x4 to)
            {
                var v = System.Array.ConvertAll(m.vertices, x => to.MultiplyPoint3x4(x));
                var t = m.triangles;
                for (int i = 0; i < t.Length; i += 3)
                {
                    Vector3 o = v[t[i]], e = v[t[i + 1]] - o, f = v[t[i + 2]] - o, h = Vector3.Cross(d, f);
                    float det = Vector3.Dot(e, h);
                    if (Mathf.Abs(det) < 1e-12f) continue;
                    var s = p - o;
                    float u = Vector3.Dot(s, h) / det;
                    if (u < 0 || u > 1) continue;
                    var c = Vector3.Cross(s, e);
                    float w = Vector3.Dot(d, c) / det, k = Vector3.Dot(f, c) / det;
                    if (w >= 0 && u + w <= 1 && k >= 0 && k <= 1) return true;
                }
                return false;
            }
            foreach (var m in g.keeper.root.GetComponentsInChildren<MeshFilter>()) if (Any(m.sharedMesh, m.transform.localToWorldMatrix)) return true;
            foreach (var r in g.keeper.root.GetComponentsInChildren<SkinnedMeshRenderer>())
            {
                var m = new Mesh();
                r.BakeMesh(m, true);
                bool hit = Any(m, r.transform.localToWorldMatrix);
                Object.DestroyImmediate(m);
                if (hit) return true;
            }
            return false;
        }
        if (what.Contains("vitesse"))
        {
            // temps d'une image à la taille d'un iPhone, avec puis sans chaque effet
            g.Play(0);
            Run(80, new Vector2(0.2f, 1));
            var rt = new RenderTexture(1170, 2100, 24, RenderTextureFormat.ARGB32) { antiAliasing = 4 };
            g.cam.targetTexture = rt;
            g.cam.aspect = 1170 / 2100f;
            var dot = new Texture2D(1, 1);
            bool glass = true;
            float Time(int n)
            {
                var watch = System.Diagnostics.Stopwatch.StartNew();
                for (int i = 0; i < n; i++) { if (glass) { g.Frame(); g.mirror.cam.Render(); } g.cam.Render(); RenderTexture.active = rt; dot.ReadPixels(new Rect(0, 0, 1, 1), 0, 0); } // la lecture attend la fin du dessin
                return (float)watch.Elapsed.TotalMilliseconds / n;
            }
            Time(60);
            string log = $"tout {Time(120):0.00} ms";
            foreach (var l in Object.FindObjectsByType<Light>(FindObjectsSortMode.None)) if (l.type == LightType.Spot) l.enabled = false;
            log += $", sans les projecteurs d'appoint {Time(120):0.00} ms";
            glass = false;
            log += $", ni le miroir {Time(120):0.00} ms";
            Debug.Log((Game.Ultra ? "HOCKEY: ultra" : "HOCKEY: téléphone") + ", une image : " + log);
        }
        if (what.Contains("bandes"))
        {
            // tour complet des balustrades, à hauteur d'homme
            for (int i = 0; i < 6; i++)
            {
                float t = i * 60 * Mathf.Deg2Rad;
                g.cam.transform.position = new Vector3(Mathf.Sin(t) * 3, 1.7f, Mathf.Cos(t) * 14);
                g.cam.transform.LookAt(new Vector3(Mathf.Sin(t) * 13, 0.7f, Mathf.Cos(t) * 30));
                g.cam.fieldOfView = 40;
                Save("b" + i, 760, 260);
            }
            // feinte : gauche puis droite vers la cage, le gardien doit partir du mauvais côté
            foreach (int first in new[] { -1, 1 })
            {
                g.Play(1);
                Run(80, new Vector2(0, 1));
                Run(32, new Vector2(first, 0.6f));
                Run(50, new Vector2(-first, 0.6f));
                Debug.Log($"HOCKEY: feinte {first} -> réussie={g.Deked}, trous {g.Openness(0):0.0} {g.Openness(1):0.0} {g.Openness(2):0.0} {g.Openness(3):0.0}, gardien x={g.keeper.root.position.x:0.00}");
                Snap("d" + first);
            }
            foreach (var (nom, pas) in new[] { ("vive", 32), ("molle", 60) })
                for (int lv = 0; lv < 3; lv++)
                {
                    int ok = 0, encore = 0;
                    for (int n = 0; n < 60; n++)
                    {
                        g.Play(lv);
                        Run(80, new Vector2(0, 1));
                        Run(pas, new Vector2(1, 0.6f));
                        Run(60, new Vector2(-1, 0.6f)); // on tient le contre-crochet le temps qu'il prenne
                        if (g.Deked) { ok++; continue; }
                        Run(pas, new Vector2(1, 0.6f));
                        if (g.Deked) encore++;
                    }
                    Debug.Log($"HOCKEY: feinte {nom} niveau {lv} : {ok * 100 / 60} % du premier coup, {encore * 100 / Mathf.Max(1, 60 - ok)} % en répétant");
                }
            g.Play(1);
            Run(200, new Vector2(0, 1));
            Debug.Log($"HOCKEY: tout droit -> feinte={g.Deked}");
        }
        if (what.Contains("filet"))
            for (int hole = 0; hole < 5; hole++)
            {
                Approach(1);
                bool wide = g.Openness(hole) > 0.45f;
                g.Shoot(hole);
                int n = 0;
                for (; n < 200 && g.state == Game.State.Shot; n++) g.Tick(1 / 120f, 1 / 120f, Vector2.zero);
                Run(6, Vector2.zero, 1 / 120f);
                Snap2($"f{hole}-{(wide ? "but" : "arret")}");
                if (wide) Net("n" + hole);
                Debug.Log($"HOCKEY: cible {hole} ouverte={wide} -> buts {g.goals}, état {g.state}, {n} images");
            }
        void Net(string name)
        {
            for (int i = 0; i < 3; i++)
            {
                g.cam.transform.position = new Vector3(-2.6f, 1.7f, Rink.GoalZ + 1.9f);
                g.cam.transform.LookAt(new Vector3(0, 0.6f, Rink.GoalZ + 0.4f));
                g.cam.fieldOfView = 46;
                Save($"{name}-{i}", 520, 420);
                Run(4, Vector2.zero, 1 / 120f);
            }
        }
        void Snap2(string name) { g.cam.aspect = 390 / 520f; Save(name, 390, 520); }
        if (what.Contains("filet"))
        {
            // physique seule : cage vide, tirs à toutes les hauteurs, puis poteau et barre
            g.keeper.Show(false);
            var disc = GameObject.Find("Palet").transform;
            var bad = 0;
            foreach (var (name, to, speed) in new[] { ("bas", new Vector3(0.3f, 0.06f, 0), 26f), ("mi", new Vector3(-0.35f, 0.62f, 0), 26f), ("haut", new Vector3(0.6f, 1.12f, 0), 26f), ("lucarne-g", new Vector3(-0.7f, 1.02f, 0), 22f), ("lucarne-d", new Vector3(0.7f, 0.96f, 0), 19f), ("coin", new Vector3(-0.85f, 0.25f, 0), 30f), ("fort", new Vector3(0, 0.5f, 0), 38f), ("poteau", new Vector3(0.945f, 0.5f, 0), 26f), ("poteau-int", new Vector3(0.9f, 0.5f, 0), 26f), ("barre", new Vector3(0.2f, 1.27f, 0), 26f), ("barre-int", new Vector3(0.2f, 1.225f, 0), 26f) })
            {
                Rink.goal.Reset();
                var from = new Vector3(1.5f, 0.05f, 16);
                var line = new Vector3(0, 0, Rink.GoalZ);
                var p = new Puck { pos = from, vel = Puck.Aim(from, to + line, speed), cage = Rink.goal };
                float deep = 0, stir = 0, bulge = 0;
                string hits = "";
                int shot = 0;
                for (int i = 0; i < 260; i++)
                {
                    p.Step(1 / 60f);
                    if (p.hit != null) { hits += " " + p.hit; if (p.hit is "post" or "bar") Rink.goal.Knock(p.hitVel, p.pos); p.hit = null; if (shot == 0) shot = i; }
                    Rink.goal.Step(1 / 60f);
                    if (i > 200) stir = Mathf.Max(stir, Rink.goal.Stir); // le filet doit s'être calmé
                    if (p.inNet) bulge = Mathf.Max(bulge, Rink.goal.Bulge);
                    if (p.inNet) deep = Mathf.Max(deep, p.pos.z - Rink.GoalZ);
                    if (shot > 0 && (i == shot + 1 || i == shot + 4) && (name is "mi" or "lucarne-g" or "barre"))
                    {
                        disc.SetPositionAndRotation(p.pos, p.rot);
                        g.cam.transform.position = new Vector3(-2.4f, 1.5f, Rink.GoalZ + 2);
                        g.cam.transform.LookAt(new Vector3(0, 0.6f, Rink.GoalZ + 0.4f));
                        g.cam.fieldOfView = 46;
                        Save($"p-{name}-{(i == shot + 1 ? 0 : 1)}", 520, 420);
                    }
                }
                var end = p.pos - line;
                bool through = p.inNet && (end.z > 1.12f || end.z < -0.05f || Mathf.Abs(end.x) > 1f || end.y > 1.3f);
                if (through) bad++;
                Debug.Log($"HOCKEY: palet {name} -> but={p.inNet}, chocs:{hits}, fond {deep:0.00} m, arrêt ({end.x:0.00} {end.y:0.00} {end.z:0.00}), filet gonflé de {bulge * 100:0} cm puis agité de {stir * 1000:0.0} mm, gourde {(Rink.goal.BottleOff ? "tombée" : "en place")}{(through ? " TRAVERSE" : "")}");
            }
            Debug.Log($"HOCKEY: {bad} palet(s) à travers le filet");
        }
        Debug.Log("HOCKEY: captures faites");
    }

    [MenuItem("Hockey/2. Fabriquer la version web")]
    public static void Web()
    {
        PlayerSettings.SetIl2CppCodeGeneration(NamedBuildTarget.WebGL, Il2CppCodeGeneration.OptimizeSize);
        var r = BuildPipeline.BuildPlayer(new BuildPlayerOptions { scenes = new[] { ScenePath }, locationPathName = "Web", target = BuildTarget.WebGL, options = BuildOptions.None });
        Debug.Log($"HOCKEY: version web {r.summary.result}, {r.summary.totalErrors} erreur(s)");
        if (r.summary.result != UnityEditor.Build.Reporting.BuildResult.Succeeded) throw new BuildFailedException("La version web a échoué");
    }
}
