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
            ti.maxTextureSize = 1024;
            ti.anisoLevel = 4;
            ti.alphaIsTransparency = path.Contains("logo");
            ti.textureCompression = TextureImporterCompression.CompressedHQ;
            // ASTC : le format des téléphones et tablettes
            ti.SetPlatformTextureSettings(new TextureImporterPlatformSettings { name = "WebGL", overridden = true, maxTextureSize = 1024, format = path.Contains("logo") ? TextureImporterFormat.ASTC_5x5 : TextureImporterFormat.ASTC_6x6 });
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
        Mat("Matte", 0.22f, 0, false, Color.white);
        Mat("Shiny", 0.72f, 0.1f, false, Color.white);
        Mat("Ice", 0.9f, 0, false, Color.white);
        var glass = Mat("Glass", 0.35f, 0, true, new Color(0.7f, 0.85f, 1, 0.06f), true);
        glass.SetFloat("_EnvironmentReflections", 0);
        glass.SetFloat("_SpecularHighlights", 0);
        glass.SetFloat("_BlendModePreserveSpecular", 0);
        glass.EnableKeyword("_ENVIRONMENTREFLECTIONS_OFF");
        glass.EnableKeyword("_SPECULARHIGHLIGHTS_OFF");
        glass.DisableKeyword("_ALPHAPREMULTIPLY_ON");
        glass.SetFloat("_SrcBlend", 5);
        Mat("Net", 0.1f, 0, true, Color.white, true);
        // garde la variante « lumineuse » (lampes, lampe de but) dans la version web
        var glow = Mat("Glow", 0.2f, 0, false, Color.white);
        glow.EnableKeyword("_EMISSION");
        glow.globalIlluminationFlags = MaterialGlobalIlluminationFlags.None;
        glow.SetColor("_EmissionColor", Color.white);

        var look = AssetDatabase.LoadAssetAtPath<VolumeProfile>("Assets/Resources/Look.asset");
        if (look && look.TryGet<ColorAdjustments>(out var tone)) { tone.postExposure.value = 0.28f; tone.contrast.value = 12; EditorUtility.SetDirty(tone); }
        if (!look)
        {
            look = ScriptableObject.CreateInstance<VolumeProfile>();
            AssetDatabase.CreateAsset(look, "Assets/Resources/Look.asset");
            T Fx<T>() where T : VolumeComponent { var c = look.Add<T>(true); AssetDatabase.AddObjectToAsset(c, look); return c; }
            Fx<Tonemapping>().mode.value = TonemappingMode.Neutral;
            var b = Fx<Bloom>(); b.intensity.value = 0.3f; b.threshold.value = 1.1f; b.scatter.value = 0.6f;
            Fx<Vignette>().intensity.value = 0.22f;
            var ca = Fx<ColorAdjustments>(); ca.saturation.value = 10; ca.contrast.value = 12; ca.postExposure.value = 0.28f;
            EditorUtility.SetDirty(look);
        }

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

    /// Captures de contrôle, sans ouvrir de fenêtre.
    public static void Shots()
    {
        EditorSceneManager.OpenScene(ScenePath);
        Directory.CreateDirectory("Captures");
        var g = Object.FindFirstObjectByType<Game>();
        g.Build();
        g.Demo();
        void Snap(string name, int w, int h)
        {
            var rt = new RenderTexture(w, h, 24, RenderTextureFormat.ARGB32) { antiAliasing = 4 };
            g.cam.targetTexture = rt;
            g.cam.aspect = w / (float)h;
            for (int i = 0; i < 40; i++) g.Tick(0, 0.05f, Vector2.zero);
            g.cam.Render();
            RenderTexture.active = rt;
            var t = new Texture2D(w, h, TextureFormat.RGB24, false);
            t.ReadPixels(new Rect(0, 0, w, h), 0, 0);
            t.Apply();
            File.WriteAllBytes($"Captures/{name}.jpg", t.EncodeToJPG(88));
            RenderTexture.active = null;
        }
        Snap("menu", 390, 700);
        Snap("menu", 390, 700); // la première image part avant les textures
        g.Play(0);
        for (int i = 0; i < 80; i++) g.Tick(1 / 60f, 1 / 60f, new Vector2(0.2f, 1));
        Snap("patine", 390, 700);
        for (int i = 0; i < 600 && g.state != Game.State.Aim; i++) g.Tick(1 / 60f, 1 / 60f, new Vector2(0, 1));
        for (int i = 0; i < 20; i++) g.Tick(1 / 200f, 1 / 200f, Vector2.zero);
        Snap("vise", 390, 700);
        Debug.Log($"HOCKEY: état {g.state}, ouverture {g.Openness(0):0.0} {g.Openness(1):0.0} {g.Openness(2):0.0} {g.Openness(3):0.0} {g.Openness(4):0.0}");
        // vue de près, pour juger la tenue de crosse et les visages
        void Close(string name, string who, Vector3 from, float h)
        {
            var t = GameObject.Find(who).transform;
            var rt = new RenderTexture(390, 520, 24, RenderTextureFormat.ARGB32) { antiAliasing = 4 };
            g.cam.targetTexture = rt;
            g.cam.aspect = 0.75f;
            g.cam.fieldOfView = 38;
            g.cam.transform.position = t.TransformPoint(from);
            g.cam.transform.LookAt(t.position + Vector3.up * h);
            g.cam.Render();
            RenderTexture.active = rt;
            var tx = new Texture2D(390, 520, TextureFormat.RGB24, false);
            tx.ReadPixels(new Rect(0, 0, 390, 520), 0, 0);
            tx.Apply();
            File.WriteAllBytes($"Captures/{name}.jpg", tx.EncodeToJPG(88));
            RenderTexture.active = null;
        }
        Close("joueur-face", "Joueur", new Vector3(0.5f, 1.3f, 3.3f), 0.8f);
        Close("joueur-cote", "Joueur", new Vector3(3.2f, 1.2f, 0.6f), 0.8f);
        Close("gardien-face", "Gardien", new Vector3(0.2f, 1.2f, 3), 0.7f);
        g.cam.aspect = 0.56f;
        for (int hole = 0; hole < 5; hole += 1)
        {
            g.Play(1);
            for (int i = 0; i < 900 && g.state != Game.State.Aim; i++) g.Tick(1 / 60f, 1 / 60f, new Vector2(0, 1));
            for (int i = 0; i < 30; i++) g.Tick(1 / 200f, 1 / 200f, Vector2.zero);
            bool wide = g.Openness(hole) > 0.45f;
            g.Shoot(hole);
            for (int i = 0; i < 25; i++) g.Tick(1 / 60f, 1 / 60f, Vector2.zero);
            if (hole == 3) Close("tir", "Joueur", new Vector3(2.4f, 1.4f, 2.6f), 0.8f);
            for (int i = 0; i < 90 && g.state == Game.State.Shot; i++) g.Tick(1 / 60f, 1 / 60f, Vector2.zero);
            Debug.Log($"HOCKEY: cible {hole} ouverte={wide} -> buts {g.goals}, état {g.state}");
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
