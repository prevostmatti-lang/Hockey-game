// Décor de la patinoire. Sa lumière est calculée d'avance par tracé de rayons (Cycles, tools/unity_art/arene) et rangée dans chaque sommet :
// lumière directe, rebonds sur la glace, ombres des sièges. Ici : matière, reflets et usure.
Shader "Hockey/Arene"
{
    Properties
    {
        _BaseMap("Couleur (alpha : rugosité)", 2D) = "gray" {}
        [Normal] _BumpMap("Relief", 2D) = "bump" {}
        _Usure("Marques de palets", 2D) = "black" {}
        _Bump("Force du relief", Float) = 1
        _Tex("Avec texture", Float) = 0
        _Glow("Lumière propre", Float) = 0
        _Cull("Faces cachées", Float) = 2
    }
    SubShader
    {
        Tags { "RenderType" = "Opaque" "Queue" = "Geometry" "RenderPipeline" = "UniversalPipeline" }
        Pass
        {
            Tags { "LightMode" = "UniversalForward" }
            Cull [_Cull]
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_fog
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
            #include "Patinoire.hlsl"
            TEXTURE2D(_BaseMap); SAMPLER(sampler_BaseMap);
            TEXTURE2D(_BumpMap); SAMPLER(sampler_BumpMap);
            TEXTURE2D(_Usure); SAMPLER(sampler_Usure);
            CBUFFER_START(UnityPerMaterial)
                float _Bump, _Tex, _Glow, _Cull;
            CBUFFER_END
            struct Attributes { float4 pos : POSITION; float3 n : NORMAL; float2 uv : TEXCOORD0; float4 light : COLOR; float4 mat : TEXCOORD1; };
            struct Varyings { float4 pos : SV_POSITION; float2 uv : TEXCOORD0; float3 ws : TEXCOORD1; half4 n : TEXCOORD2; half4 light : TEXCOORD3; half4 mat : TEXCOORD4; };

            Varyings vert(Attributes i)
            {
                Varyings o;
                o.ws = TransformObjectToWorld(Place(i.pos));
                o.pos = TransformWorldToHClip(o.ws);
                float m = i.mat.a * 255;
                o.n = half4(TransformObjectToWorldNormal(i.n), step(127.5, m));
                o.uv = i.uv;
                o.light = half4(Recue(i.light, o.ws.y), ComputeFogFactor(o.pos.z));
                o.mat = half4(SRGBToLinear(i.mat.rgb), (m - o.n.w * 128) / 100);
                return o;
            }

            half4 frag(Varyings i, bool front : SV_IsFrontFace) : SV_Target
            {
                half3 n = normalize(i.n.xyz) * (_Cull < 1 && dot(i.n.xyz, _WorldSpaceCameraPos - i.ws) < 0 ? -1 : 1);
                float3 v = GetWorldSpaceNormalizeViewDir(i.ws);
                half3 c = i.mat.rgb;
                half metal = i.n.w, rough = i.mat.a;
                if (_Tex > 0.5)
                {
                    half4 t = SAMPLE_TEXTURE2D(_BaseMap, sampler_BaseMap, i.uv);
                    c *= _Tex > 1.5 ? t.rgb : t.rgb * 2;
                    if (_Tex < 1.5)
                    {
                        rough = saturate(rough * (0.5 + t.a));
                        half3 b = UnpackNormalScale(SAMPLE_TEXTURE2D(_BumpMap, sampler_BumpMap, i.uv), _Bump);
                        float3 p1 = ddx(i.ws), p2 = ddy(i.ws); float2 u1 = ddx(i.uv), u2 = ddy(i.uv);
                        float3 T = p1 * u2.y - p2 * u1.y, B = p2 * u1.x - p1 * u2.x; // repère de la texture, tiré de l'image elle-même
                        half l = 1 / sqrt(max(max(dot(T, T), dot(B, B)), 1e-12)) * (u1.x * u2.y - u1.y * u2.x < 0 ? -1 : 1);
                        n = normalize(T * l * b.x + B * l * b.y + n * b.z);
                    }
                }
                // bandes et plinthe : marques noires des palets et des crosses, plastique rayé
                half near = saturate(1.6 - i.ws.y) * step(max(abs(i.ws.x) - 13.2, abs(i.ws.z) - 30.2), 0);
                if (near > 0 && _Glow <= 0)
                {
                    float s = abs(n.x) > abs(n.z) ? i.ws.z : i.ws.x;
                    half3 u = SAMPLE_TEXTURE2D(_Usure, sampler_Usure, float2(s / 3.2, i.ws.y / 1.6)).rgb;
                    c = lerp(c, half3(0.03, 0.03, 0.035), u.r * 0.8 * near);
                    c *= 1 - 0.25 * u.b * near;
                    rough = saturate(rough + u.g * 0.35);
                }
                half3 e = i.light.rgb;
                half3 r = reflect(-v, n);
                half nv = saturate(dot(n, v)), f0 = 0.04;
                half3 spec = lerp(f0.xxx, c, metal), F = spec + (max(1 - rough, spec) - spec) * pow(1 - nv, 5);
                half open = saturate(dot(e, 0.333) * 2.2); // un coin sombre ne reflète pas la salle éclairée
                half3 col = c * (1 - 0.6 * metal) * e + Salle(r, i.ws, rough) * F * open;
                col += c * _Glow;
                return half4(MixFog(col, i.light.a), Hauteur(i.ws.y));
            }
            ENDHLSL
        }
        Pass // profondeur, pour les contacts entre objets
        {
            Name "DepthNormals"
            Tags { "LightMode" = "DepthNormals" }
            Cull [_Cull]
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
            #include "Patinoire.hlsl"
            struct A { float4 pos : POSITION; float3 n : NORMAL; };
            struct V { float4 pos : SV_POSITION; half3 n : TEXCOORD0; };
            V vert(A i) { V o; o.pos = TransformObjectToHClip(Place(i.pos)); o.n = TransformObjectToWorldNormal(i.n); return o; }
            half4 frag(V i) : SV_Target { return half4(normalize(i.n), 0); }
            ENDHLSL
        }
        Pass
        {
            Name "DepthOnly"
            Tags { "LightMode" = "DepthOnly" }
            Cull [_Cull]
            ColorMask R
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
            #include "Patinoire.hlsl"
            float4 vert(float4 pos : POSITION) : SV_POSITION { return TransformObjectToHClip(Place(pos)); }
            half4 frag() : SV_Target { return 0; }
            ENDHLSL
        }
    }
}
