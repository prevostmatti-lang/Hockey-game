// Équipement et tissu : éclairage URP habituel + ombres fines calculées par Blender (rouge de la couleur des sommets, tools/unity_art/gardien/ombre.py)
// + léger velouté du tissu sur les bords. L'alpha de l'image porte la brillance.
Shader "Hockey/Tenue"
{
    Properties
    {
        _BaseMap("Image (alpha : brillance)", 2D) = "white" {}
        _BaseColor("Teinte", Color) = (1,1,1,1)
        [Normal] _BumpMap("Relief", 2D) = "bump" {}
        _Sheen("Velouté", Range(0, 1)) = 0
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
            #pragma multi_compile_fragment _ _SHADOWS_SOFT _SHADOWS_SOFT_LOW _SHADOWS_SOFT_MEDIUM _SHADOWS_SOFT_HIGH
            #pragma multi_compile_fog
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"

            TEXTURE2D(_BaseMap); SAMPLER(sampler_BaseMap);
            TEXTURE2D(_BumpMap); SAMPLER(sampler_BumpMap);
            CBUFFER_START(UnityPerMaterial)
                float4 _BaseMap_ST;
                half4 _BaseColor;
                half _Sheen, _Cull, _Cutoff;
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
                half3 n = normalize(TransformTangentToWorld(bump, half3x3(i.t.xyz, i.t.w * cross(i.n, i.t.xyz), i.n))) * (front ? 1 : -1);
                half ao = front ? i.fogAo.y : 0.35 * i.fogAo.y; // l'intérieur du col et des manches est sombre

                InputData d = (InputData)0;
                d.positionWS = i.ws;
                d.normalWS = n;
                d.viewDirectionWS = GetWorldSpaceNormalizeViewDir(i.ws);
                d.shadowCoord = TransformWorldToShadowCoord(i.ws);
                d.fogCoord = i.fogAo.x;
                d.bakedGI = SampleSH(n);
                d.normalizedScreenSpaceUV = GetNormalizedScreenSpaceUV(i.pos);
                d.shadowMask = half4(1, 1, 1, 1);

                SurfaceData s = (SurfaceData)0;
                s.albedo = tex.rgb * lerp(1, ao, 0.3);
                s.smoothness = tex.a;
                s.occlusion = ao;
                s.alpha = 1;
                half4 c = UniversalFragmentPBR(d, s);
                c.rgb += tex.rgb * d.bakedGI * (_Sheen * ao * pow(1 - saturate(dot(n, d.viewDirectionWS)), 3));
                half rim = pow(1 - saturate(dot(n, d.viewDirectionWS)), 3) * saturate(n.y * 0.6 + 0.4);
                c.rgb += half3(0.5, 0.66, 1) * (rim * ao * 0.45); // projecteurs de derrière : le joueur se détache du fond
                return half4(MixFog(c.rgb, d.fogCoord), 1);
            }
            ENDHLSL
        }
        UsePass "Universal Render Pipeline/Lit/ShadowCaster"
        UsePass "Universal Render Pipeline/Lit/DepthOnly"
    }
}
