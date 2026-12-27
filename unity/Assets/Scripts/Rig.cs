using System;
using UnityEngine;

/// Corps articulé commun au joueur et au gardien : squelette, bras et jambes qui atteignent un point.
public class Rig
{
    [Serializable] class Joints { public float[] shR, elR, haR, shL, elL, haL, hipR, knR, anR, hipL, knL, anL, waist, neck; }
    [Serializable] class Head { public Joints joints; }

    protected class Limb { public Transform a, b, c; public Vector3 dirA, dirB, pole; public float la, lb; }

    public readonly Transform root, body;
    protected readonly Transform pelvis, chest, head;
    protected readonly Vector3 waist;
    protected readonly Limb armL, armR, legL, legR;
    /// Cheville gauche (0) ou droite (1), dans le monde.
    public Vector3 Foot(int i) => (i == 0 ? legL : legR).c.position;
    /// Os de la peau du joueur, dans l'ordre du fichier (OS dans tools/unity_art/joueur/web.py), et leur place dans la pose d'origine.
    protected readonly Transform[] bones;
    protected readonly Vector3[] rest;

    static Vector3 V(float[] p) => new(-p[0], p[1], p[2]); // la version web a +x à gauche, Unity +x à droite

    /// `bulk` : épaisseur du buste, plus grande sous le plastron du gardien ; `arm` : longueur des bras.
    protected Rig(Transform parent, string label, Vector3 bulk, float arm = 1)
    {
        var data = Resources.Load<TextAsset>("Models/joueur").bytes;
        var J = JsonUtility.FromJson<Head>(System.Text.Encoding.UTF8.GetString(data, 4, BitConverter.ToInt32(data, 0))).joints;

        root = new GameObject(label).transform;
        root.SetParent(parent, false);
        body = new GameObject("Corps").transform;
        body.SetParent(root, false);

        // squelette dans la pose d'origine
        waist = V(J.waist);
        Transform Joint(string name, Transform p, Vector3 pos)
        {
            var b = new GameObject(name).transform;
            b.SetParent(p, false);
            b.position = body.TransformPoint(pos);
            return b;
        }
        pelvis = Joint("pelvis", body, waist);
        chest = Joint("chest", pelvis, waist);
        Vector3 Wide(float[] p) => waist + Vector3.Scale(V(p) - waist, bulk);
        head = Joint("head", chest, Wide(J.neck));
        Limb Make(string A, string B, string D, Transform p, float[] a, float[] b, float[] c)
        {
            float k = p == chest ? arm : 1;
            var l = new Limb { dirA = (V(b) - V(a)) * k, dirB = (V(c) - V(b)) * k };
            l.la = l.dirA.magnitude;
            l.lb = l.dirB.magnitude;
            var o = p == chest ? Wide(a) : V(a);
            l.a = Joint(A, p, o);
            l.b = Joint(B, l.a, o + l.dirA);
            l.c = Joint(D, l.b, o + l.dirA + l.dirB);
            return l;
        }
        armL = Make("upL", "foreL", "palmL", chest, J.shL, J.elL, J.haL);
        armR = Make("upR", "foreR", "palmR", chest, J.shR, J.elR, J.haR);
        legL = Make("thighL", "shinL", "footL", pelvis, J.hipL, J.knL, J.anL);
        legR = Make("thighR", "shinR", "footR", pelvis, J.hipR, J.knR, J.anR);
        bones = new[] { pelvis, chest, head, armL.a, armL.b, armL.c, armR.a, armR.b, armR.c, legL.a, legL.b, legL.c, legR.a, legR.b, legR.c };
        rest = Array.ConvertAll(new[] { J.waist, J.waist, J.neck, J.shL, J.elL, J.haL, J.shR, J.elR, J.haR, J.hipL, J.knL, J.anL, J.hipR, J.knR, J.anR }, V);
    }

    /// Pièce souple portée par ces os.
    protected void Skin(Mesh mesh, Material mat, Transform[] bones)
    {
        var r = new GameObject(mesh.name).AddComponent<SkinnedMeshRenderer>();
        r.transform.SetParent(body, false);
        r.sharedMesh = mesh;
        r.bones = bones;
        r.rootBone = bones[0];
        r.updateWhenOffscreen = true;
        r.sharedMaterial = mat;
    }

    protected Transform Bone(string name)
    {
        var t = new GameObject(name).transform;
        t.SetParent(body, false);
        return t;
    }

    /// Habits : « joueur » (bleu) ou « tenue » (rouge, le gardien).
    protected static Material Cloth(string name)
    {
        var m = Mats.Relief(name);
        m.SetTexture("_Maille", Resources.Load<Texture2D>("Art/maille"));
        m.SetFloat("_Cull", 0); // on voit l'intérieur du col et des manches
        m.SetFloat("_Sheen", 0.5f);
        return m;
    }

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

    /// `q` : dans le repère du corps. Passe par les os parents, pas par le monde : le joueur gaucher est un miroir, où les rotations du monde seraient inversées.
    protected void Rot(Transform t, Quaternion q)
    {
        var up = Quaternion.identity;
        for (var p = t.parent; p != body; p = p.parent) up = p.localRotation * up;
        t.localRotation = Quaternion.Inverse(up) * q;
    }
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
