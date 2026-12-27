// Ce que tous les shaders de la patinoire partagent : la salle vue en reflet, et la hauteur rangée dans l'alpha (la glace en déduit le flou de ses reflets).
#ifndef HOCKEY_PATINOIRE
#define HOCKEY_PATINOIRE

/// Reflet de la salle (Art/reflet.hdr, photo à 360° prise à (0, 1.1, 17) par Cycles), corrigé de l'endroit où l'on est : la patinoire est traitée comme une boîte.
half3 Salle(float3 r, float3 ws, half rough)
{
    const float3 lo = float3(-15, 0, -32), hi = float3(15, 14, 32), from = float3(0, 1.1, 17);
    float3 k = max((lo - ws) / (r + 1e-5), (hi - ws) / (r + 1e-5));
    float t = min(min(k.x, k.y), k.z);
    float3 d = t > 0 ? ws + r * t - from : r;
    half mip = rough * (1.7 - 0.7 * rough) * 6;
    return DecodeHDREnvironment(SAMPLE_TEXTURECUBE_LOD(unity_SpecCube0, samplerunity_SpecCube0, d, mip), unity_SpecCube0_HDR);
}

/// Part de lumière qui arrive ici depuis les cinq projecteurs qui font les ombres (Game.Build) : 1 en plein jour, 0 dans l'ombre de tous.
half Projecteurs(float3 ws, float2 screen)
{
    Light sun = GetMainLight(TransformWorldToShadowCoord(ws));
    half lit = dot(sun.color, 0.333) * saturate(sun.direction.y), sum = lit * sun.shadowAttenuation, all_ = lit;
#if defined(_ADDITIONAL_LIGHTS) || defined(_CLUSTER_LIGHT_LOOP)
    InputData inputData = (InputData)0;
    inputData.positionWS = ws;
    inputData.normalizedScreenSpaceUV = screen;
    uint n = GetAdditionalLightsCount();
    LIGHT_LOOP_BEGIN(n)
        Light a = GetAdditionalLight(lightIndex, ws, half4(1, 1, 1, 1));
        half k = dot(a.color, 0.333) * a.distanceAttenuation * saturate(a.direction.y);
        sum += k * a.shadowAttenuation;
        all_ += k;
    LIGHT_LOOP_END
#endif
    return sum / max(all_, 1e-3);
}

/// Lumière reçue par un joueur : les cinq projecteurs avec leurs ombres, et tout ce que la glace, les bandes et la salle renvoient (sondes de Cycles).
half3 Eclairage(float3 ws, half3 n, half wrap, float2 screen, half ao)
{
    Light sun = GetMainLight(TransformWorldToShadowCoord(ws));
    half3 e = SampleSH(n) * ao + lerp(1, ao, 0.4) * sun.color * (sun.shadowAttenuation * saturate((dot(n, sun.direction) + wrap) / (1 + wrap)));
#if defined(_ADDITIONAL_LIGHTS) || defined(_CLUSTER_LIGHT_LOOP)
    InputData inputData = (InputData)0;
    inputData.positionWS = ws;
    inputData.normalizedScreenSpaceUV = screen;
    uint count = GetAdditionalLightsCount();
    LIGHT_LOOP_BEGIN(count)
        Light a = GetAdditionalLight(lightIndex, ws, half4(1, 1, 1, 1));
        e += lerp(1, ao, 0.4) * a.color * (a.distanceAttenuation * a.shadowAttenuation * saturate((dot(n, a.direction) + wrap) / (1 + wrap)));
    LIGHT_LOOP_END
#endif
    return e;
}

// Sommets du décor (sortie.py) : position de 0 à 1 dans une boîte, lumière en racine carrée, couleur sRGB, rugosité x100 (+128 : métal).
float4 _ArLo; // w : lumière la plus forte
float3 _ArTaille;
float3 Place(float4 p) { return _ArLo.xyz + p.xyz * _ArTaille; }
// Le balcon a ses propres veilleuses (même calcul pour le public dans Rink.cs).
half3 Recue(float4 light, float y) { return light.rgb * light.rgb * _ArLo.w + half3(0.055, 0.05, 0.045) * smoothstep(6.5, 9, y) * (1 - 0.7 * smoothstep(11, 14, y)); }

half Hauteur(float y) { return saturate(y / 16) * 0.98 + 0.01; }
#endif
