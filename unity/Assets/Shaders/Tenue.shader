// Joueurs, équipement, cage, palet : projecteurs avec ombres, lumière et reflets de la salle mesurés par Cycles (Patinoire.hlsl),
// ombres fines calculées par Blender (rouge de la couleur des sommets, tools/unity_art/gardien/ombre.py). L'alpha de l'image porte la brillance.
Shader "Hockey/Tenue"
{
    Properties
    {
        _BaseMap("Image (alpha : brillance)", 2D) = "white" {}
        _BaseColor("Teinte", Color) = (1,1,1,1)
        [Normal] _BumpMap("Relief", 2D) = "bump" {}
        _Maille("Maille du tissu (relief xy, trous)", 2D) = "gray" {}
        _Sheen("Velouté", Range(0, 1)) = 0
        _Metal("Métal", Range(0, 1)) = 0
        [HDR] _Glow("Lumière propre", Color) = (0,0,0,0)
        _Cull("Faces cachées", Float) = 2
        _Cutoff("Découpe", Float) = 0.5
    }
    SubShader
    {
        Tags { "RenderType" = "Opaque" "Queue" = "Geometry" "RenderPipeline" = "UniversalPipeline" }
        Pass
        {
            Name "ForwardLit"
            Tags { "LightMode" = "UniversalForward" }
            Cull [_Cull]
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE
            #pragma multi_compile _ _ADDITIONAL_LIGHTS
            #pragma multi_compile_fragment _ _ADDITIONAL_LIGHT_SHADOWS
            #pragma multi_compile_fragment _ _SHADOWS_SOFT _SHADOWS_SOFT_LOW _SHADOWS_SOFT_MEDIUM _SHADOWS_SOFT_HIGH
            #pragma multi_compile _ _CLUSTER_LIGHT_LOOP
            #pragma multi_compile_fog
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
            #include "Patinoire.hlsl"

            TEXTURE2D(_BaseMap); SAMPLER(sampler_BaseMap);
            TEXTURE2D(_BumpMap); SAMPLER(sampler_BumpMap);
            TEXTURE2D(_Maille); SAMPLER(sampler_Maille);
            CBUFFER_START(UnityPerMaterial)
                float4 _BaseMap_ST;
                half4 _BaseColor, _Glow;
                half _Sheen, _Metal, _Cull, _Cutoff;
            CBUFFER_END

            struct Attributes { float4 pos : POSITION; float3 n : NORMAL; float4 t : TANGENT; float2 uv : TEXCOORD0; half4 color : COLOR; };
            struct Varyings { float4 pos : SV_POSITION; float2 uv : TEXCOORD0; float3 ws : TEXCOORD1; half3 n : TEXCOORD2; half4 t : TEXCOORD3; half2 fogAo : TEXCOORD4; };

            Varyings vert(Attributes i)
            {
                Varyings o;
                o.ws = TransformObjectToWorld(i.pos.xyz);
                o.pos = TransformWorldToHClip(o.ws);
                VertexNormalInputs k = GetVertexNormalInputs(i.n, i.t);
                o.n = k.normalWS;
                o.t = half4(k.tangentWS, i.t.w * GetOddNegativeScale());
                o.uv = TRANSFORM_TEX(i.uv, _BaseMap);
                o.fogAo = half2(ComputeFogFactor(o.pos.z), i.color.r);
                return o;
            }

            half4 frag(Varyings i, bool front : SV_IsFrontFace) : SV_Target
            {
                half4 tex = SAMPLE_TEXTURE2D(_BaseMap, sampler_BaseMap, i.uv) * _BaseColor;
                half3 bump = UnpackNormal(SAMPLE_TEXTURE2D(_BumpMap, sampler_BumpMap, i.uv));
                half cloth = _Sheen > 0 ? saturate((0.31 - tex.a) * 12) : 0; // même image pour le tissu, le casque et les patins : le tissu est mat
                if (cloth > 0)
                {
                    half3 m = SAMPLE_TEXTURE2D(_Maille, sampler_Maille, i.uv * 88).rgb;
                    bump.xy += (m.xy * 2 - 1) * 0.55 * cloth;
                    tex.rgb *= lerp(1, m.b * 1.12, cloth);
                    half grey = dot(tex.rgb, half3(0.3, 0.6, 0.1));
                    tex.rgb = lerp(tex.rgb, grey, 0.26 * cloth); // une teinture n'est jamais une couleur pure
                }
                half3 n = normalize(TransformTangentToWorld(bump, half3x3(i.t.xyz, i.t.w * cross(i.n, i.t.xyz), i.n))) * (front ? 1 : -1);
                half ao = front ? i.fogAo.y : 0.35 * i.fogAo.y; // l'intérieur du col et des manches est sombre
                ao *= lerp(1, bump.z * bump.z, 0.75 * cloth); // le flanc d'un pli voit moins de lumière

                float3 v = GetWorldSpaceNormalizeViewDir(i.ws);
                half nv = saturate(dot(n, v)), rough = 1 - tex.a;
                half3 e = Eclairage(i.ws, n, 0.25 * _Sheen, GetNormalizedScreenSpaceUV(i.pos), ao);
                half3 spec = lerp(half3(0.04, 0.04, 0.04), tex.rgb, _Metal), F = spec + (max(1 - rough, spec) - spec) * pow(1 - nv, 5);
                half3 c = tex.rgb * (1 - _Metal) * (e + _Sheen * 0.35 * pow(1 - nv, 3) * SampleSH(-v) * ao); // fibres du tissu, sur les bords
                c += Salle(reflect(-v, n), i.ws, max(rough, 0.06)) * F * ao * saturate(dot(e, 0.6)) * (1 - 0.6 * _Sheen);
                c += _Glow.rgb;
                return half4(MixFog(c, i.fogAo.x), Hauteur(i.ws.y));
            }
            ENDHLSL
        }
        UsePass "Universal Render Pipeline/Lit/ShadowCaster"
        UsePass "Universal Render Pipeline/Lit/DepthOnly"
    }
}
