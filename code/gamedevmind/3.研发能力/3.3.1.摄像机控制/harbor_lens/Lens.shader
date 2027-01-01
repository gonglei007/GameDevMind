Shader "Harbor/Lens" {
    SubShader {
        Pass {
            Cull Off ZWrite On ZTest LEqual
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "UnityCG.cginc"
            float _Mask, _Actor;
            struct V { float4 pos:POSITION; float4 tint:COLOR; };
            struct O { float4 pos:SV_POSITION; float3 tint:COLOR; float distance:TEXCOORD0; };
            O vert(V v) {
                O o;
                o.pos=UnityObjectToClipPos(v.pos);
                o.tint=v.tint.rgb;
                o.distance=o.pos.w;
                return o;
            }
            float4 frag(O i):SV_Target {
                if(_Mask>.5) return float4(_Actor,_Actor,_Actor,1);
                return float4(lerp(i.tint,float3(.82,.93,.91),.65*saturate((i.distance-10)/36)),1);
            }
            ENDCG
        }
    }
}
