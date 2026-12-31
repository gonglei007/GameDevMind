Shader "Pier/Display" {
    Properties { _MainTex ("Scene", 2D) = "black" {} }
    SubShader {
        Pass {
            Cull Off ZWrite Off ZTest Always
            CGPROGRAM
            #pragma vertex vert_img
            #pragma fragment frag
            #include "UnityCG.cginc"
            sampler2D _MainTex;
            float _Map, _Normals;
            float4 frag(v2f_img i):SV_Target {
                float3 c = max(tex2D(_MainTex,i.uv).rgb,0);
                if (_Map > 0) c = c / (1+c);
                if (_Normals < 1) c = pow(saturate(c),1.0/2.2);
                return float4(c,1);
            }
            ENDCG
        }
    }
}
