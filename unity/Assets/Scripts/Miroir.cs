using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

/// Reflet de la scène dans la glace : une deuxième caméra, symétrique de la première sous la glace. Son image, plus ou moins floue, est lue par Glace.shader.
public class Miroir
{
    readonly Camera main;
    public readonly Camera cam;
    readonly float scale;
    RenderTexture rt;

    public Miroir(Camera main, float scale)
    {
        this.main = main;
        this.scale = scale;
        cam = new GameObject("Miroir").AddComponent<Camera>();
        cam.depth = -5;
        cam.clearFlags = CameraClearFlags.SolidColor;
        var far = RenderSettings.fogColor;
        far.a = 1; // l'alpha est la hauteur (Patinoire.hlsl)
        cam.backgroundColor = far;
        cam.cullingMask = ~(1 << Rink.IceLayer);
        cam.farClipPlane = 90;
        cam.nearClipPlane = 0.05f;
        cam.allowMSAA = false;
        var d = cam.GetUniversalAdditionalCameraData();
        d.renderPostProcessing = false;
        d.requiresColorOption = d.requiresDepthOption = CameraOverrideOption.Off;
        RenderPipelineManager.endCameraRendering += (_, c) => { if (c == cam && rt) rt.GenerateMips(); };
    }

    public void Place()
    {
        int w = Mathf.Max(64, Mathf.RoundToInt(main.pixelWidth * scale)), h = Mathf.Max(64, Mathf.RoundToInt(main.pixelHeight * scale));
        if (!rt || rt.width != w || rt.height != h)
        {
            if (rt) rt.Release();
            rt = new RenderTexture(w, h, 24, RenderTextureFormat.ARGBHalf) { name = "Miroir", useMipMap = true, autoGenerateMips = false, filterMode = FilterMode.Trilinear, wrapMode = TextureWrapMode.Clamp };
            cam.targetTexture = rt;
        }
        Transform a = main.transform, b = cam.transform;
        Vector3 Flip(Vector3 v) => new(v.x, -v.y, v.z);
        b.SetPositionAndRotation(Flip(a.position), Quaternion.LookRotation(Flip(a.forward), Flip(a.up))); // l'image est retournée de gauche à droite : le shader la remet à l'endroit
        cam.fieldOfView = main.fieldOfView;
        cam.aspect = main.aspect;
        Shader.SetGlobalTexture("_Miroir", rt);
        Shader.SetGlobalVector("_MiroirTaille", new Vector4(w, h, 1 / Mathf.Tan(main.fieldOfView * Mathf.Deg2Rad / 2), 1));
    }
}
