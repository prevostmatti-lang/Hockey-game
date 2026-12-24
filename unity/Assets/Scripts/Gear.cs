using System;
using System.Collections.Generic;
using UnityEngine;

/// Pièces fabriquées sous Blender (tools/unity_art/gardien et joueur, format décrit dans gardien/export.py).
/// Nom d'une pièce : « jambiere » (gardien) ou « joueur/casque ».
public static class Gear
{
    [Serializable] class Part { public string name; public int nv, nt, at; public bool skin; }
    [Serializable] class Head { public Part[] parts; }

    class File { public byte[] data; public int start; public Head head; }
    static readonly Dictionary<string, File> files = new();
    static readonly Dictionary<string, Mesh> made = new();

    public static Mesh Mesh(string name)
    {
        if (made.TryGetValue(name, out var m) && m) return m;
        int cut = name.IndexOf('/');
        string who = cut < 0 ? "gardien" : name[..cut], piece = name[(cut + 1)..];
        if (!files.TryGetValue(who, out var f))
        {
            f = files[who] = new File { data = Resources.Load<TextAsset>("Models/" + who).bytes };
            int n = BitConverter.ToInt32(f.data, 0);
            f.start = 4 + n;
            f.head = JsonUtility.FromJson<Head>(System.Text.Encoding.UTF8.GetString(f.data, 4, n));
        }
        var data = f.data;
        var p = Array.Find(f.head.parts, q => q.name == piece) ?? throw new Exception("Pièce inconnue : " + name);
        int at = f.start + p.at;
        var v = new Vector3[p.nv];
        var nn = new Vector3[p.nv];
        var uv = new Vector2[p.nv];
        float S() { at += 2; return BitConverter.ToInt16(data, at - 2) / 16000f; }
        float U() { at += 2; return BitConverter.ToUInt16(data, at - 2) / 65535f; }
        for (int i = 0; i < p.nv; i++) v[i] = new Vector3(S(), S(), S());
        for (int i = 0; i < p.nv; i++, at += 3) nn[i] = new Vector3((sbyte)data[at], (sbyte)data[at + 1], (sbyte)data[at + 2]).normalized;
        for (int i = 0; i < p.nv; i++) uv[i] = new Vector2(U(), U());
        var shade = new Color32[p.nv];
        for (int i = 0; i < p.nv; i++) shade[i] = new Color32(data[at++], 0, 0, 255); // ombres fines, lues par Tenue.shader
        BoneWeight[] bw = null;
        if (p.skin)
        {
            bw = new BoneWeight[p.nv];
            var order = new int[6];
            var w = new float[6];
            for (int i = 0; i < p.nv; i++, at += 6)
            {
                for (int k = 0; k < 6; k++) { order[k] = data[at + k] > 0 ? k : 0; w[k] = -data[at + k]; }
                Array.Sort(w, order); // les quatre os les plus forts
                float sum = -(w[0] + w[1] + w[2] + w[3]);
                bw[i] = new BoneWeight { boneIndex0 = order[0], boneIndex1 = order[1], boneIndex2 = order[2], boneIndex3 = order[3], weight0 = -w[0] / sum, weight1 = -w[1] / sum, weight2 = -w[2] / sum, weight3 = -w[3] / sum };
            }
        }
        var t = new int[p.nt * 3];
        for (int i = 0; i < t.Length; i++, at += 2) t[i] = BitConverter.ToUInt16(data, at);
        m = new Mesh { name = name, vertices = v, normals = nn, uv = uv, colors32 = shade, triangles = t };
        if (bw != null) m.boneWeights = bw;
        m.RecalculateTangents();
        m.RecalculateBounds();
        return made[name] = m;
    }

    /// Pose une pièce sous `parent` ; `flip` : version pour l'autre côté du corps.
    public static Transform Spawn(string name, Transform parent, Material mat, bool flip = false, bool shadows = true)
    {
        var at = new GameObject(name).transform; // ce repère-ci bouge, le miroir reste en dessous
        at.SetParent(parent, false);
        var go = new GameObject("Maillage");
        go.transform.SetParent(at, false);
        go.transform.localScale = new Vector3(flip ? -1 : 1, 1, 1);
        go.AddComponent<MeshFilter>().sharedMesh = Mesh(name);
        var r = go.AddComponent<MeshRenderer>();
        r.sharedMaterial = mat;
        r.shadowCastingMode = shadows ? UnityEngine.Rendering.ShadowCastingMode.On : UnityEngine.Rendering.ShadowCastingMode.Off;
        return at;
    }
}
