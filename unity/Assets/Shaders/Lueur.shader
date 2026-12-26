// Neige, traces de patins et faisceaux des projecteurs : une forme douce, teintée par la couleur des sommets, sans éclairage.
Shader "Hockey/Lueur"
{
    Properties
    {
        _Shape("0 : trait, 1 : flocon rond, 2 : faisceau", Float) = 0
        _Add("Lumière ajoutée", Float) = 10
    }
    SubShader
    {
        Tags { "RenderType" = "Transparent" "Queue" = "Transparent" "RenderPipeline" = "UniversalPipeline" }
        Pass
        {
            Tags { "LightMode" = "UniversalForward" }
            Blend SrcAlpha [_Add]
            ZWrite Off
            Cull Off
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            CBUFFER_START(UnityPerMaterial)
                float _Shape, _Add;
            CBUFFER_END
            struct Attributes { float4 pos : POSITION; float2 uv : TEXCOORD0; half4 color : COLOR; };
            struct Varyings { float4 pos : SV_POSITION; float2 uv : TEXCOORD0; half4 color : COLOR; };
            Varyings vert(Attributes i)
            {
                Varyings o;
                o.pos = TransformObjectToHClip(i.pos.xyz);
                o.uv = i.uv;
                o.color = i.color;
                return o;
            }
            half4 frag(Varyings i) : SV_Target
            {
                half4 c = half4(i.color.rgb * (_Shape > 1.5 ? 1 : 1.7), i.color.a); // plus blanc que la glace, sinon la neige ne s'y voit pas
                half2 k = i.uv * 2 - 1;
                if (_Shape > 1.5) { half e = saturate(1 - k.x * k.x); c.a *= e * e * i.uv.y * i.uv.y; } // net en haut, éteint en bas et sur les côtés
                else if (_Shape > 0.5) { half e = saturate(1 - dot(k, k)); c.a *= e * e; }
                return c;
            }
            ENDHLSL
        }
    }
}
