Shader "Harbor/Facets" {
    SubShader {
        Pass {
            Cull Off
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "UnityCG.cginc"
            struct Vertex { float4 pos : POSITION; float4 tint : COLOR; };
            struct Output { float4 pos : SV_POSITION; float4 tint : COLOR; };
            Output vert(Vertex v) {
                Output o;
                o.pos = UnityObjectToClipPos(v.pos);
                o.tint = v.tint;
                return o;
            }
            fixed4 frag(Output i) : SV_Target { return i.tint; }
            ENDCG
        }
    }
}
