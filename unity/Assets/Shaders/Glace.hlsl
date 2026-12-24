// Traces de patins et neige (Art/glace.png, tools/unity_art/glace.py), à deux échelles tournées pour que la répétition ne se voie pas.
#ifndef HOCKEY_GLACE
#define HOCKEY_GLACE
#include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
#include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
TEXTURE2D(_Marks); SAMPLER(sampler_Marks);

struct Attributes { float4 pos : POSITION; };
struct Varyings { float4 pos : SV_POSITION; float3 ws : TEXCOORD0; half fog : TEXCOORD1; };
Varyings vert(Attributes i)
{
    Varyings o;
    o.ws = TransformObjectToWorld(i.pos.xyz);
    o.pos = TransformWorldToHClip(o.ws);
    o.fog = ComputeFogFactor(o.pos.z);
    return o;
}

/// xy : pente de la surface ; z : blanc de la neige et des rayures.
half3 Marks(float2 p)
{
    half3 a = SAMPLE_TEXTURE2D(_Marks, sampler_Marks, p / 4).xyz;
    half3 b = SAMPLE_TEXTURE2D(_Marks, sampler_Marks, float2(p.x * 0.819 - p.y * 0.574, p.x * 0.574 + p.y * 0.819) / 9.7).xyz;
    half2 n = (a.xy * 2 - 1) + 0.6 * (b.xy * 2 - 1); // la pente de la 2e couche n'est pas retournée : trop faible pour se voir
    return half3(n, saturate(a.z * 0.6 + b.z * 0.7));
}
#endif
