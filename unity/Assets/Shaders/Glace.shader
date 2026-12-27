// Glace de patinoire, couche par couche : reflet de la scène (Miroir.cs), rayures et neige en surface, bulles et nuances dans l'épaisseur, peinture 2,5 cm plus bas.
// La lumière reçue vient de Cycles ; les ombres des joueurs, de cinq projecteurs.
Shader "Hockey/Glace"
{
    Properties
    {
        _BaseMap("Peinture (un quart de patinoire)", 2D) = "white" {}
        _Logo("Écusson du rond central", 2D) = "black" {}
        _Givre("Relief xy, rugosité, neige", 2D) = "gray" {}
        _Coeur("Nuances, bulles, fêlures", 2D) = "gray" {}
        _Lumiere("Lumière reçue (un quart)", 2D) = "white" {}
    }
    SubShader
    {
        Tags { "RenderType" = "Opaque" "Queue" = "Geometry+480" "RenderPipeline" = "UniversalPipeline" }
        Pass
        {
            Tags { "LightMode" = "UniversalForward" }
            HLSLPROGRAM
            #pragma target 3.5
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
            TEXTURE2D(_Logo); SAMPLER(sampler_Logo);
            TEXTURE2D(_Givre); SAMPLER(sampler_Givre);
            TEXTURE2D(_Coeur); SAMPLER(sampler_Coeur);
            TEXTURE2D(_Lumiere); SAMPLER(sampler_Lumiere);
            TEXTURE2D(_Miroir); SAMPLER(sampler_Miroir);
            float4 _MiroirTaille; // largeur, hauteur, zoom vertical de la caméra, 1 si l'image existe
            float4 _Under[4];     // patins du joueur puis du gardien (Game.View) : place, étendue et force du contact

            struct Attributes { float4 pos : POSITION; };
            struct Varyings { float4 pos : SV_POSITION; float3 ws : TEXCOORD0; float4 screen : TEXCOORD1; half fog : TEXCOORD2; };
            Varyings vert(Attributes i)
            {
                Varyings o;
                o.ws = TransformObjectToWorld(i.pos.xyz);
                o.pos = TransformWorldToHClip(o.ws);
                o.screen = ComputeScreenPos(o.pos);
                o.fog = ComputeFogFactor(o.pos.z);
                return o;
            }

            half4 frag(Varyings i) : SV_Target
            {
                float3 v = _WorldSpaceCameraPos - i.ws;
                float D = length(v);
                v /= D;
                float2 p = i.ws.xz;

                // surface : deux échelles tournées pour que rien ne se répète, plus ou moins usées selon l'endroit
                half4 g1 = SAMPLE_TEXTURE2D(_Givre, sampler_Givre, p / 4);
                half4 g2 = SAMPLE_TEXTURE2D(_Givre, sampler_Givre, float2(p.x * 0.819 - p.y * 0.574, p.x * 0.574 + p.y * 0.819) / 6.7 + 0.31);
                half zone = SAMPLE_TEXTURE2D(_Coeur, sampler_Coeur, p / 27).r, zone2 = SAMPLE_TEXTURE2D(_Coeur, sampler_Coeur, p / 61 + 0.4).r;
                float2 cage = float2(p.x, abs(p.y) - 24.6);
                half worn = saturate(0.2 + (zone - 0.36) * 1.9 + (zone2 - 0.5) + 0.55 * exp(-dot(cage, cage) / 9)); // devant la cage, la glace est la plus labourée
                half2 b1 = g1.xy * 2 - 1, b2 = g2.xy * 2 - 1;
                b2 = half2(b2.x * 0.819 + b2.y * 0.574, -b2.x * 0.574 + b2.y * 0.819);
                half2 slope = b1 * lerp(0.35, 1, worn) + b2 * 0.7 * lerp(1, 0.4, worn);
                half far3 = SAMPLE_TEXTURE2D(_Givre, sampler_Givre, float2(p.x * 0.966 + p.y * 0.259, p.y * 0.966 - p.x * 0.259) / 11.3 + 0.17).a; // grandes courbes des patineurs, encore lisibles de loin
                half snow = saturate(1.7 * (g1.a * lerp(0.35, 1.15, worn) + g2.a * lerp(0.75, 0.3, worn)) + far3 * lerp(0.35, 0.9, worn));
                half rough = saturate(lerp(g2.b, g1.b, 0.35 + 0.4 * worn) * lerp(0.6, 1.25, worn));

                // sous la surface : le regard se casse en entrant dans la glace
                float3 t = refract(-v, float3(0, 1, 0), 0.763);
                float2 deep = t.xz / max(-t.y, 0.3);
                float2 q = p + deep * 0.026 + slope * 0.012;
                half3 c = SAMPLE_TEXTURE2D(_BaseMap, sampler_BaseMap, q / float2(13, 30)).rgb; // la texture se retourne toute seule de l'autre côté
                float2 l = q / 6.8 + 0.5;
                half4 logo = SAMPLE_TEXTURE2D(_Logo, sampler_Logo, l);
                c = lerp(c, logo.rgb, logo.a * 0.94 * all(abs(l - 0.5) < 0.495));
                half3 core = SAMPLE_TEXTURE2D(_Coeur, sampler_Coeur, (p + deep * 0.012) / 5.3).rgb;
                half long_ = length(float3(deep.x, 1, deep.y)); // chemin parcouru dans la glace : elle verdit et bleuit à peine
                c *= exp(-half3(0.15, 0.085, 0.06) * long_) * (0.80 + 0.14 * core.r) * half3(0.975, 1, 1.015);
                c = lerp(c, half3(0.88, 0.9, 0.92), 0.17 * smoothstep(0.35, 0.95, worn)); // voile de givre là où l'on patine le plus
                c = lerp(c, half3(0.86, 0.9, 0.93), saturate(core.g * 0.35 + core.b * 0.22));
                c = lerp(c, half3(0.9, 0.93, 0.96), snow * 0.85);

                // lumière : ce que Cycles a mesuré ici, moins ce que les joueurs cachent aux projecteurs
                half3 e = SAMPLE_TEXTURE2D_LOD(_Lumiere, sampler_Lumiere, (abs(p) / float2(13, 30)) * float2(39.0 / 40, 90.0 / 91) + float2(0.5 / 40, 0.5 / 91), 0).rgb;
                half shade = 1;
                float2 net = float2(p.x, abs(p.y) - 26.5), w0 = p - _Under[0].xy, w1 = p - _Under[2].xy;
                if (min(min(dot(w0, w0), dot(w1, w1)), dot(net, net)) < 10) shade = Projecteurs(i.ws, GetNormalizedScreenSpaceUV(i.pos)); // ailleurs, personne ne fait d'ombre
                e *= lerp(1, half3(0.17, 0.18, 0.2), 1 - shade);
                for (int k = 0; k < 4; k++) { float2 w = p - _Under[k].xy; float w2 = dot(w, w); e *= 1 - _Under[k].w * (0.2 * exp(-w2 / _Under[k].z) + 0.5 * exp(-w2 * 5 / _Under[k].z)); }
                half3 n = normalize(half3(slope.x * 0.55, 1, slope.y * 0.55));
                half3 col = c * e * (1 + 1.1 * dot(slope, normalize(half2(0.6, 0.8)))); // les bords des rayures prennent la lumière

                // reflet : net au pied des objets, de plus en plus flou et étiré vers le haut avec leur hauteur, comme sur de la vraie glace
                half nv = saturate(v.y), F = 0.018 + (max(1 - rough, 0.018) - 0.018) * pow(1 - nv, 5);
                float3 r = reflect(-v, n);
                r.y = max(r.y, 0.02);
                half3 env;
                if (_MiroirTaille.w > 0.5)
                {
                    float2 uv = i.screen.xy / i.screen.w;
                    uv.x = 1 - uv.x;
                    float h = SAMPLE_TEXTURE2D_LOD(_Miroir, sampler_Miroir, uv, 3).a * 16;
                    float far = min(h / max(v.y, 0.01), 60), reach = far / (far + D), zoom = 0.5 * _MiroirTaille.z;
                    float2 vh = normalize(v.xz + 1e-5), side = float2(vh.y, -vh.x);
                    float tall = _MiroirTaille.y / _MiroirTaille.x;
                    uv += float2(dot(slope, side) * nv * tall, dot(slope, vh)) * (0.22 * zoom * reach);
                    float a = rough * rough * 1.5 + 0.004, up = a * 2 * zoom * reach, wide = up * max(nv, 0.12);
                    float lod = clamp(log2(max(up * 0.42, wide) * _MiroirTaille.y + 1), 0, 7);
                    env = 0;
                    float sum = 0;
                    float shift = InterleavedGradientNoise(i.pos.xy, 0) - 0.5;
                    for (int s = -3; s <= 3; s++)
                    {
                        float o = (s + shift) / 3, w = exp(-o * o * 1.6);
                        half3 m = SAMPLE_TEXTURE2D_LOD(_Miroir, sampler_Miroir, uv + float2(0, o * up * 1.6), lod).rgb;
                        env += m * w;
                        sum += w;
                    }
                    env /= sum;
                }
                else env = Salle(r, i.ws, rough);
                col = col * (1 - F) + env * F * (1 - 0.75 * snow);
                return half4(MixFog(col, i.fog), 1);
            }
            ENDHLSL
        }
    }
}
