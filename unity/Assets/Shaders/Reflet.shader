// L'image d'un joueur, du palet ou de la cage dans la glace : le même objet dessiné à l'envers sous la surface, entre les deux couches de la glace.
Shader "Hockey/Reflet"
{
    Properties
    {
        _BaseMap("Image", 2D) = "white" {}
        _BaseColor("Teinte", Color) = (1,1,1,1)
    }
    SubShader
    {
        Tags { "RenderType" = "Opaque" "Queue" = "Geometry+470" "RenderPipeline" = "UniversalPipeline" }
        Pass
        {
            Tags { "LightMode" = "UniversalForward" }
            Cull Off
            Blend SrcAlpha OneMinusSrcAlpha
            Stencil { Ref 1 Comp Equal } // seulement là où l'on voit la glace
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
            TEXTURE2D(_BaseMap); SAMPLER(sampler_BaseMap);
            CBUFFER_START(UnityPerMaterial)
                float4 _BaseMap_ST;
                half4 _BaseColor;
            CBUFFER_END
            struct Attributes { float4 pos : POSITION; float3 n : NORMAL; float2 uv : TEXCOORD0; };
            struct Varyings { float4 pos : SV_POSITION; float2 uv : TEXCOORD0; half4 lit : TEXCOORD1; };
            Varyings vert(Attributes i)
            {
                Varyings o;
                float3 p = TransformObjectToWorld(i.pos.xyz);
                half3 n = TransformObjectToWorldNormal(i.n);
                Light sun = GetMainLight();
                o.lit = half4(SampleSH(n) + sun.color * saturate(dot(n, sun.direction)), saturate(1.05 - p.y * 0.55)); // le reflet s'efface en montant
                p.y = -p.y;
                o.pos = TransformWorldToHClip(p);
                o.uv = TRANSFORM_TEX(i.uv, _BaseMap);
                return o;
            }
            half4 frag(Varyings i) : SV_Target { return half4(SAMPLE_TEXTURE2D(_BaseMap, sampler_BaseMap, i.uv).rgb * _BaseColor.rgb * i.lit.rgb, i.lit.a); }
            ENDHLSL
        }
    }
}
