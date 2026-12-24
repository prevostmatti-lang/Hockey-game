using System;
using UnityEngine;

/// Corps articulé commun au joueur et au gardien : squelette, peau, bras et jambes qui atteignent un point.
public class Rig
{
    [Serializable] class Parts { public int[] position, uv, normal, skinIndex, skinWeight, index; }
    [Serializable] class Joints { public float[] shR, elR, haR, shL, elL, haL, hipR, knR, anR, hipL, knL, anL, waist, neck; }
    [Serializable] class Head { public string[] bones; public Parts parts; public Joints joints; }

    protected class Limb { public Transform a, b, c; public Vector3 dirA, dirB; public float la, lb; }

    public readonly Transform root, body;
    protected readonly Transform pelvis, chest, head;
    protected readonly Vector3 waist;
    protected readonly Limb armL, armR, legL, legR;
    protected readonly Vector3 restAnL;

    static Vector3 V(float[] p) => new(-p[0], p[1], p[2]); // la version web a +x à gauche, Unity +x à droite

    protected Rig(Transform parent, string kind, string team, string label, bool rigidFeet)
    {
        var data = Resources.Load<TextAsset>("Models/" + kind).bytes;
        int n = BitConverter.ToInt32(data, 0), at = 4 + n;
        var h = JsonUtility.FromJson<Head>(System.Text.Encoding.UTF8.GetString(data, 4, n));
        var J = h.joints;

        root = new GameObject(label).transform;
        root.SetParent(parent, false);
        body = new GameObject("Corps").transform;
        body.SetParent(root, false);

        // squelette dans la pose d'origine
        waist = V(J.waist);
        Transform Bone(string name, Transform p, Vector3 pos)
        {
            var b = new GameObject(name).transform;
            b.SetParent(p, false);
            b.position = body.TransformPoint(pos);
            return b;
        }
        pelvis = Bone("pelvis", body, waist);
        chest = Bone("chest", pelvis, waist);
        head = Bone("head", chest, V(J.neck));
        Limb Make(string A, string B, string D, Transform p, float[] a, float[] b, float[] c)
        {
            var l = new Limb { dirA = V(b) - V(a), dirB = V(c) - V(b) };
            l.la = l.dirA.magnitude;
            l.lb = l.dirB.magnitude;
            l.a = Bone(A, p, V(a));
            l.b = Bone(B, l.a, V(b));
            l.c = Bone(D, l.b, V(c));
            return l;
        }
        armL = Make("upL", "foreL", "palmL", chest, J.shL, J.elL, J.haL);
        armR = Make("upR", "foreR", "palmR", chest, J.shR, J.elR, J.haR);
        legL = Make("thighL", "shinL", "footL", pelvis, J.hipL, J.knL, J.anL);
        legR = Make("thighR", "shinR", "footR", pelvis, J.hipR, J.knR, J.anR);
        restAnL = V(J.anL);

        if (team == null) return; // le gardien a son propre maillot (Goalie)
        // peau
        int count = h.parts.position[1] / 3;
        var v = new Vector3[count];
        var nn = new Vector3[count];
        var uv = new Vector2[count];
        var bw = new BoneWeight[count];
        float F(int o) => BitConverter.ToSingle(data, o);
        for (int i = 0; i < count; i++)
        {
            int p = at + h.parts.position[0] + i * 12, q = at + h.parts.normal[0] + i * 4, u = at + h.parts.uv[0] + i * 8, s = at + h.parts.skinIndex[0] + i * 4, w = at + h.parts.skinWeight[0] + i * 4;
            v[i] = new Vector3(-F(p), F(p + 4), F(p + 8));
            nn[i] = new Vector3(-(sbyte)data[q], (sbyte)data[q + 1], (sbyte)data[q + 2]).normalized;
            uv[i] = new Vector2(F(u), 1 - F(u + 4));
            bw[i] = new BoneWeight { boneIndex0 = data[s], boneIndex1 = data[s + 1], boneIndex2 = data[s + 2], boneIndex3 = data[s + 3], weight0 = data[w] / 255f, weight1 = data[w + 1] / 255f, weight2 = data[w + 2] / 255f, weight3 = data[w + 3] / 255f };
            // chaussure rigide : sinon elle glisse hors de la lame quand le tibia s'incline
            if (rigidFeet && v[i].y < restAnL.y - 0.02f) bw[i] = new BoneWeight { boneIndex0 = Array.IndexOf(h.bones, v[i].x < 0 ? "footL" : "footR"), weight0 = 1 };
        }
        int tc = h.parts.index[1];
        var tri = new int[tc];
        for (int i = 0; i < tc; i += 3)
        {
            int o = at + h.parts.index[0] + i * 2;
            tri[i] = BitConverter.ToUInt16(data, o);
            tri[i + 1] = BitConverter.ToUInt16(data, o + 4); // miroir : on inverse le sens des faces
            tri[i + 2] = BitConverter.ToUInt16(data, o + 2);
        }
        var bones = Array.ConvertAll(h.bones, Find);
        var mesh = new Mesh { name = kind, vertices = v, normals = nn, uv = uv, triangles = tri, boneWeights = bw, bindposes = Array.ConvertAll(bones, b => b.worldToLocalMatrix * body.localToWorldMatrix) };
        mesh.RecalculateBounds();
        var skin = new GameObject("Peau").AddComponent<SkinnedMeshRenderer>();
        skin.transform.SetParent(body, false);
        skin.sharedMesh = mesh;
        skin.bones = bones;
        skin.rootBone = pelvis;
        skin.updateWhenOffscreen = true;
        skin.sharedMaterial = Mats.Cloth(Resources.Load<Texture2D>($"Models/{kind}-{team}"));
    }

    Transform Find(string name) => name switch
    {
        "pelvis" => pelvis, "chest" => chest, "head" => head,
        "upL" => armL.a, "foreL" => armL.b, "palmL" => armL.c, "upR" => armR.a, "foreR" => armR.b, "palmR" => armR.c,
        "thighL" => legL.a, "shinL" => legL.b, "footL" => legL.c, "thighR" => legR.a, "shinR" => legR.b, "footR" => legR.c,
        _ => throw new Exception("Os inconnu : " + name),
    };

    Renderer[] parts;
    bool shown = true;
    /// Vue « dans tes yeux » pendant la visée : on ne dessine pas son propre corps.
    public void Show(bool on)
    {
        if (on == shown) return;
        shown = on;
        parts ??= root.GetComponentsInChildren<Renderer>();
        foreach (var r in parts) r.enabled = on;
    }

    protected static float Ease(float x) => x * x * (3 - 2 * x);
    protected static float Follow(float a, float b, float w, float dt) => dt <= 0 ? b : Mathf.Lerp(a, b, 1 - Mathf.Exp(-w * dt));
    protected static Vector3 Follow(Vector3 a, Vector3 b, float w, float dt) => dt <= 0 ? b : Vector3.Lerp(a, b, 1 - Mathf.Exp(-w * dt));

    protected void Rot(Transform t, Quaternion q) => t.rotation = body.rotation * q;
    protected Vector3 At(Transform t) => body.InverseTransformPoint(t.position);

    /// Place un membre à deux segments : l'extrémité va vers `target`, l'articulation du milieu vers `pole`.
    protected void Reach(Limb l, Vector3 target, Vector3 pole)
    {
        Vector3 o = At(l.a), d = target - o;
        float len = Mathf.Clamp(d.magnitude, 0.08f, (l.la + l.lb) * 0.995f);
        d = d.normalized;
        float c = Mathf.Clamp((l.la * l.la + len * len - l.lb * l.lb) / (2 * l.la * len), -1, 1);
        var side = Vector3.ProjectOnPlane(pole, d).normalized;
        var mid = o + d * (l.la * c) + side * (l.la * Mathf.Sqrt(1 - c * c));
        Rot(l.a, Quaternion.FromToRotation(l.dirA, mid - o));
        Rot(l.b, Quaternion.FromToRotation(l.dirB, o + d * len - mid));
    }
}
