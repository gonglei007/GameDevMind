Shader "Harbor/Signal" {
    Properties {
        _Src ("Source", Float) = 1
        _Dst ("Destination", Float) = 0
    }
    SubShader {
        Pass {
            ZWrite Off ZTest Always Cull Off
            Blend [_Src] [_Dst]
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma target 3.0
            #include "UnityCG.cginc"
            float _Layer;
            struct Input {float4 pos:POSITION; float2 uv:TEXCOORD0;};
            struct Output {float4 clip:SV_POSITION; float2 p:TEXCOORD0; float2 uv:TEXCOORD1;};
            Output vert(Input v) {
                Output o;
                o.clip=UnityObjectToClipPos(v.pos);
                o.p=mul(unity_ObjectToWorld,v.pos).xy;
                o.uv=2*v.uv-1;
                return o;
            }
            float band(float d,float w) {return 1-smoothstep(w,w+.015,abs(d));}
            float hash(float2 p) {
                float3 q=frac(p.xyx*float3(.1031,.1030,.0973));
                q+=dot(q,q.yzx+33.33);
                return frac((q.x+q.y)*q.z);
            }
            float3 pier(float2 p) {
                float2 ap=abs(p);
                float d=max(ap.x-4.8,(ap.x+ap.y-7.65)*.707);
                float2 tile=float2(p.x*.58,p.y*2.35);
                tile.x+=.5*fmod(abs(floor(tile.y)),2);
                float2 f=frac(tile);
                float3 wood=lerp(float3(.078,.13,.18),float3(.23,.31,.35),hash(floor(tile)));
                wood+=.025*sin(68*p.y+sin(p.x*4))*sin(p.x*7);
                wood*=.56+.44*step(.016,min(f.x,f.y*.24));
                float2 wave=p*float2(.8,4);
                wave.x+=hash(floor(wave.y));
                float3 water=lerp(float3(.02,.18,.24),float3(.028,.36,.40),hash(floor(wave)));
                water+=float3(.08,.34,.32)*step(.84,hash(floor(wave)))*step(.82,frac(wave.y));
                water+=float3(.04,.3,.29)*band(d-.22-.05*sin(p.y*12),.02);
                float3 col=d>0?water:wood;
                col=lerp(col,float3(.49,.32,.18),band(d+.13,.14));
                col+=band(d+.065,.014)*float3(.35,.33,.19);
                float2 post=float2(ap.x-4.54,abs(ap.y-1.82));
                float r=length(post);
                if(r<.35) col=float3(.035,.095,.11);
                if(r<.26) col=float3(.68,.47,.26)*(.6+.4*band(r-.19,.024));
                float2 rope=float2(ap.x-4.51+.15*cos(1.4*p.y),ap.y);
                if(rope.y<1.55&&abs(rope.x)<.048) col=float3(.66,.48,.31)*(.9+.1*sin(50*p.y));
                float radius=length(p);
                float angle=atan2(p.y,p.x);
                float brass=band(radius-3.48,.016)+band(radius-3.4,.012);
                brass+=band(radius-3.26,.075)*step(.96,cos(angle*40));
                col+=brass*float3(.43,.31,.14);
                col*=.58+.42*saturate(1-length(p*float2(.11,.16))*.85);
                return col;
            }
            float4 frag(Output i):SV_Target {
                float2 p=i.p;
                if(_Layer<.5) return float4(pier(p),1);
                if(_Layer<1.5){
                    float r=length(p), a=atan2(p.y,p.x);
                    float d=r-2.7;
                    float k=abs(frac(a*4/UNITY_PI+.5)-.5);
                    float core=band(d,.036);
                    float ticks=band(d+.21,.012)*step(.11,k);
                    float arrow=step(k*4+abs(d-.24)*1.2,.23);
                    float spark=pow(saturate(cos(8*a)),38);
                    float glow=exp(-abs(d)*6)+.5*exp(-abs(d+.2)*7);
                    float star=band(r-.38,.02)+band(r-.18-.5*spark,.025)*step(.18,r);
                    float3 c=float3(1,.18,.025)*(.17*step(d,0)+.78*glow)+
                        float3(1,.8,.32)*(core+ticks+.81*star+arrow)+
                        float3(.7,.22,.04)*spark*exp(-abs(d)*2);
                    return float4(c,1);
                }
                if(_Layer<2.5){
                    float2 u=i.uv;
                    float r=length(u), a=atan2(u.y,u.x);
                    float spiral=sin(3*a+9*r);
                    float rim=band(r-.64-.09*spiral,.025);
                    float body=1-smoothstep(.25,1,r+.07*spiral);
                    float mote=exp(-14*length(u*float2(1,.3)));
                    float3 tint=lerp(float3(.035,.30,.48),float3(.15,.86,.83),body);
                    return float4(tint+.34*rim+.75*mote,saturate(.85*body+.36*rim+mote));
                }
                return float4(.49,.64,.72,.64);
            }
            ENDCG
        }
    }
}
