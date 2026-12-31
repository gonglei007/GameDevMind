Shader "Pier/Quay" {
    SubShader {
        Pass {
            Cull Off
            ZWrite On
            ZTest LEqual
            CGPROGRAM
            #pragma target 3.0
            #pragma vertex vert
            #pragma fragment frag
            #include "UnityCG.cginc"
            float3 _Sun, _Across, _Up;
            float _Stage;
            sampler2D _Blockers;
            struct Vertex { float4 pos:POSITION; float3 normal:NORMAL; float4 tint:COLOR; };
            struct Out { float4 clip:SV_POSITION; float3 world:TEXCOORD0; float3 n:TEXCOORD1; float4 tint:COLOR; };
            Out vert(Vertex v) {
                Out o;
                o.clip = UnityObjectToClipPos(v.pos);
                o.world = mul(unity_ObjectToWorld,v.pos).xyz;
                o.n = UnityObjectToWorldNormal(v.normal);
                o.tint = v.tint;
                return o;
            }
            float4 frag(Out i):SV_Target {
                float h = dot(i.world,_Sun);
                if (_Stage < 0) return float4(h + 40,0,0,1);
                float3 n = normalize(i.n);
                if (_Stage == 0) return float4(i.tint.rgb,1);
                if (_Stage == 1) return float4(n*.5+.5,1);
                float2 uv = float2(dot(i.world,_Across),dot(i.world,_Up))/28+.5;
                float blocker = tex2D(_Blockers,uv).r;
                float facing = saturate(dot(n,_Sun));
                float bias = (_Stage == 4) ? .035 : clamp(.011 / max(facing,.05), .015, .15);
                float visible = (blocker <= h + 40 + bias) ? 1 : 0;
                if (_Stage == 2) visible = 1;
                float3 fill = float3(.22,.29,.44);
                float3 direct = float3(2.6,2.16,1.54) * facing * visible;
                return float4(i.tint.rgb * (fill + direct) + i.tint.a * float3(5,2,.35),1);
            }
            ENDCG
        }
    }
}
