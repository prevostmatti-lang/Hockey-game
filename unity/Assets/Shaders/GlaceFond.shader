// Première couche de la glace : ce qui s'y reflète (bandes avec leurs annonces, vitres, public, rampes de lampes), calculé rayon par rayon.
// Les joueurs se dessinent ensuite à l'envers par-dessus (Reflet.shader), puis la glace peinte (Glace.shader).
// Les tailles sont celles de Rink.cs : les changer ensemble.
Shader "Hockey/Glace fond"
{
    Properties
    {
        _Marks("Traces", 2D) = "gray" {}
        _Signs("Annonces", 2D) = "white" {}
    }
    SubShader
    {
        Tags { "RenderType" = "Opaque" "Queue" = "Geometry+460" "RenderPipeline" = "UniversalPipeline" }
        Pass
        {
            Tags { "LightMode" = "UniversalForward" }
            ZWrite Off // sinon les reflets, dessinés sous la glace, seraient cachés
            Stencil { Ref 1 Pass Replace }
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "Glace.hlsl"
            TEXTURE2D(_Signs); SAMPLER(sampler_Signs);

            static const float2 C = float2(4.5, 21.5); // centres des arrondis
            static const float R = 8.5, ARC = 13.352, TOUR = 157.41;

            half3 Boards(float2 h, float y, float w)
            {
                // distance le long des bandes, dans le même ordre que Rink.Along
                bool other = h.x < -C.x || (h.y > 0 && h.x <= C.x);
                if (other) h = -h;
                float s = h.x <= C.x ? 2 * ARC + 43 + C.x - h.x
                        : h.y > C.y ? R * atan2(h.x - C.x, h.y - C.y)
                        : h.y > -C.y ? ARC + C.y - h.y
                        : ARC + 43 + R * atan2(-C.y - h.y, h.x - C.x);
                float q = fmod((s / TOUR + (other ? 0.5 : 0)) * 380, 36), v = saturate((y - 0.225) / 0.77) * 188;
                float2 uv = q < 20 ? float2(q / 20, 1 - (190 - v) / 1024) : float2((400 + (q - 20) * 102.5) / 2048, 1 - (920 - v) / 1024);
                return SAMPLE_TEXTURE2D_LOD(_Signs, sampler_Signs, uv, clamp(log2(w * 250), 0, 4)).rgb;
            }

            half4 frag(Varyings i) : SV_Target
            {
                float3 view = GetWorldSpaceNormalizeViewDir(i.ws);
                half3 m = Marks(i.ws.xz);
                float3 d = reflect(-view, normalize(float3(m.x * 0.16, 1, m.y * 0.16)));
                d.y = max(d.y, 0.02);

                // où le rayon touche-t-il les bandes ?
                float2 sgn = float2(d.x < 0 ? -1 : 1, d.z < 0 ? -1 : 1), o = i.ws.xz * sgn, a = abs(d.xz) + 1e-4;
                float2 k = (C + R - o) / a;
                float t = min(k.x, k.y);
                float2 h = o + a * t;
                if (h.x > C.x && h.y > C.y)
                {
                    float2 e = o - C;
                    float A = dot(a, a), B = dot(e, a);
                    t = (sqrt(max(0, B * B - A * (dot(e, e) - R * R))) - B) / A;
                    h = o + a * t;
                }
                float y = d.y * t, w = 0.012 + 0.03 * t; // plus c'est loin, plus c'est flou
                #define STEP(e) smoothstep((e) - w, (e) + w, y)

                float2 seat = float2(atan2(d.x, d.z) * 40, (y - 1.8) * 2);
                half crowd = frac(sin(dot(floor(seat), float2(12.9898, 78.233))) * 43758.5453);
                half3 c = half3(0.8, 0.52, 0.05);
                c = lerp(c, Boards(h * sgn, y, w) * 0.8, STEP(0.2));
                c = lerp(c, half3(0.03, 0.1, 0.5), STEP(1.02));
                c = lerp(c, half3(0.035, 0.045, 0.08) + crowd * 0.045, STEP(1.1));

                // rampes de lampes du plafond
                float up = 13.7 / d.y, b = 0.25 + 0.03 * up;
                float2 l = i.ws.xz + d.xz * up;
                float2 q = float2(abs(abs(abs(l.x) - 6) - 3), abs(frac((l.y + 28) / 8 + 0.5) - 0.5) * 8);
                float lamp = (1 - smoothstep(0.8 - b, 0.8 + b, q.x)) * (1 - smoothstep(0.35 - b, 0.35 + b, q.y)) * step(abs(l.y), 32) * step(abs(l.x), 13);
                c += half3(1, 0.97, 0.92) * (lamp * 5 / (1 + b * b));
                return half4(c, 1);
            }
            ENDHLSL
        }
    }
}
