// Deuxième couche de la glace : peinture sous la glace, rayures, neige et ombres. Plus on regarde à plat, plus la première couche (les reflets) se voit.
Shader "Hockey/Glace"
{
    Properties
    {
        _BaseMap("Lignes (un quart de patinoire)", 2D) = "white" {}
        _Logo("Écusson du rond central", 2D) = "black" {}
        _Marks("Traces", 2D) = "gray" {}
    }
    SubShader
    {
        Tags { "RenderType" = "Opaque" "Queue" = "Geometry+480" "RenderPipeline" = "UniversalPipeline" }
        Pass
        {
            Tags { "LightMode" = "UniversalForward" }
            Blend SrcAlpha OneMinusSrcAlpha
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE
            #pragma multi_compile_fragment _ _SHADOWS_SOFT _SHADOWS_SOFT_LOW _SHADOWS_SOFT_MEDIUM _SHADOWS_SOFT_HIGH
            #pragma multi_compile_fog
            #include "Glace.hlsl"
            TEXTURE2D(_BaseMap); SAMPLER(sampler_BaseMap);
            TEXTURE2D(_Logo); SAMPLER(sampler_Logo);
            float4 _Under[2]; // joueur et gardien (Game.View) : la glace s'assombrit sous eux

            half4 frag(Varyings i) : SV_Target
            {
                float3 view = GetWorldSpaceNormalizeViewDir(i.ws);
                half3 m = Marks(i.ws.xz);
                // les lignes sont peintes 2 cm sous la surface : elles glissent un peu quand on bouge, et tremblent sous les rayures
                float2 p = i.ws.xz - view.xz / max(view.y, 0.3) * 0.015 + m.xy * 0.012;
                half3 c = SAMPLE_TEXTURE2D(_BaseMap, sampler_BaseMap, p / float2(13, 30)).rgb; // la texture se retourne toute seule de l'autre côté (Mirror)
                float2 l = p / 6.8 + 0.5;
                half4 logo = SAMPLE_TEXTURE2D(_Logo, sampler_Logo, l);
                c = lerp(c, logo.rgb, logo.a * all(abs(l - 0.5) < 0.495));
                c = lerp(c * half3(0.58, 0.65, 0.74), half3(0.84, 0.9, 1), m.z * 0.6); // plus claire, elle frôlerait le blanc pur : ombres et rayures disparaîtraient

                Light sun = GetMainLight(TransformWorldToShadowCoord(i.ws));
                half3 n = normalize(half3(m.x * 0.5, 1, m.y * 0.5));
                half3 lit = SampleSH(n) * 0.8 + sun.color * (sun.shadowAttenuation * saturate(dot(n, sun.direction)));
                half glint = pow(saturate(dot(n, normalize(sun.direction + view))), 90) * m.z * 1.5; // les rayures accrochent la lumière
                c = c * lit + sun.color * (glint * sun.shadowAttenuation);

                // projecteurs : des flaques de lumière au milieu, plus sombre vers les bandes
                half pool = exp(-i.ws.x * i.ws.x / 75) * (0.82 + 0.18 * cos(i.ws.z * 0.7));
                c *= lerp(0.5, 1.22, pool);
                for (int k = 0; k < 2; k++) { float2 e = i.ws.xz - _Under[k].xy; c *= 1 - 0.5 * exp(-dot(e, e) / _Under[k].z); }

                half f = 0.07 + 0.83 * pow(1 - saturate(view.y), 3.2);
                return half4(MixFog(c, i.fog), 1 - f * (1 - 0.7 * m.z));
            }
            ENDHLSL
        }
    }
}
