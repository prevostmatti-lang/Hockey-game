// Public : silhouettes découpées, éclairées chacune par la lumière mesurée sur son siège (couleur des sommets).
Shader "Hockey/Public"
{
    Properties { _BaseMap("Planche", 2D) = "white" {} }
    SubShader
    {
        Tags { "RenderType" = "TransparentCutout" "Queue" = "AlphaTest" "RenderPipeline" = "UniversalPipeline" }
        Pass
        {
            Tags { "LightMode" = "UniversalForward" }
            AlphaToMask On
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_fog
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
            #include "Patinoire.hlsl"
            TEXTURE2D(_BaseMap); SAMPLER(sampler_BaseMap);
            CBUFFER_START(UnityPerMaterial)
                float4 _BaseMap_ST;
            CBUFFER_END
            struct Attributes { float4 pos : POSITION; float2 uv : TEXCOORD0; float4 light : COLOR; };
            struct Varyings { float4 pos : SV_POSITION; float2 uv : TEXCOORD0; half4 light : TEXCOORD1; float y : TEXCOORD2; };
            Varyings vert(Attributes i)
            {
                Varyings o;
                float3 w = TransformObjectToWorld(i.pos.xyz);
                o.y = w.y;
                o.pos = TransformWorldToHClip(w);
                o.uv = TRANSFORM_TEX(i.uv, _BaseMap);
                o.light = half4(i.light.rgb * (0.55 + 0.45 * i.light.a), ComputeFogFactor(o.pos.z)); // les jambes sont dans l'ombre du rang de devant
                return o;
            }
            half4 frag(Varyings i) : SV_Target
            {
                half4 t = SAMPLE_TEXTURE2D(_BaseMap, sampler_BaseMap, i.uv);
                half a = saturate((t.a - 0.5) / max(fwidth(t.a), 1e-3) + 0.5);
                clip(a - 0.02);
                return half4(MixFog(t.rgb * i.light.rgb, i.light.a), a);
            }
            ENDHLSL
        }
    }
}
