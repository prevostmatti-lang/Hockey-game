// Vitres de la patinoire : presque invisibles de face, elles reflètent la glace et les projecteurs de côté ; rayures, traces de palets et buée.
Shader "Hockey/Vitre"
{
    Properties { _Usure("Rayures", 2D) = "black" {} }
    SubShader
    {
        Tags { "RenderType" = "Transparent" "Queue" = "Transparent-20" "RenderPipeline" = "UniversalPipeline" }
        Pass
        {
            Tags { "LightMode" = "UniversalForward" }
            Blend One OneMinusSrcAlpha
            ColorMask RGB
            ZWrite Off
            Cull Off
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
            #include "Patinoire.hlsl"
            TEXTURE2D(_Usure); SAMPLER(sampler_Usure);
            struct Attributes { float4 pos : POSITION; float3 n : NORMAL; float2 uv : TEXCOORD0; float4 light : COLOR; };
            struct Varyings { float4 pos : SV_POSITION; float2 uv : TEXCOORD0; float3 ws : TEXCOORD1; half3 n : TEXCOORD2; half3 light : TEXCOORD3; };
            Varyings vert(Attributes i)
            {
                Varyings o;
                o.ws = TransformObjectToWorld(Place(i.pos));
                o.pos = TransformWorldToHClip(o.ws);
                o.n = TransformObjectToWorldNormal(i.n);
                o.uv = i.uv;
                o.light = Recue(i.light, 0);
                return o;
            }
            half4 frag(Varyings i) : SV_Target
            {
                float3 v = GetWorldSpaceNormalizeViewDir(i.ws);
                half3 n = normalize(i.n);
                float pane = floor(i.uv.x / 1.6);
                n = normalize(n + 0.006 * half3(sin(i.uv.x * 2.1 + pane * 5), sin(i.uv.y * 2.7 + pane * 3), sin(i.uv.x * 1.3 + pane))); // jamais parfaitement plate
                n *= dot(n, v) < 0 ? -1 : 1;
                half nv = saturate(dot(n, v)), F = saturate(0.06 + 0.94 * pow(1 - nv, 5)); // deux faces
                half3 u = SAMPLE_TEXTURE2D(_Usure, sampler_Usure, float2(i.uv.x / 2.9 + pane * 0.37, i.uv.y / 1.9)).rgb;
                half3 e = i.light;
                half veil = 0.004 + u.g * 0.09 + u.b * 0.03 + 0.05 * saturate(0.35 - i.uv.y); // rayures blanches, plus sale en bas
                half3 c = Salle(reflect(-v, n), i.ws, 0.04 + u.g * 0.3) * F + e * veil * 0.8;
                half a = saturate(0.03 + F + veil + u.r * 0.45);
                return half4(c * (1 - u.r * 0.4), a);
            }
            ENDHLSL
        }
    }
}
