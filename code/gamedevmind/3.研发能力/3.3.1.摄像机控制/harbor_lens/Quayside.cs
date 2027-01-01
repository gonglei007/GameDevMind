using System;
using System.Collections.Generic;
using UnityEngine;

// Flat-shaded meshes in metres. No scene assets or external packages.
public class Quayside
{
    const int Dark=0x193346, White=0xfff1cb, Gold=0xffbc31, Red=0xe55136, Wood=0xa25a35;
    readonly List<Vector3> vertices = new List<Vector3>();
    readonly List<Color> colors = new List<Color>();

    void Face(Vector3 a, Vector3 b, Vector3 c, Vector3 d, int tint, float light)
    {
        Color color=new Color((tint>>16)/255f*light, ((tint>>8)&255)/255f*light, (tint&255)/255f*light);
        vertices.AddRange(new []{a,b,c,a,c,d});
        for(int i=0;i<6;i++) colors.Add(color);
    }

    void Box(float x,float y,float z,float w,float h,float depth,int tint)
    {
        var a=new Vector3(x-w/2,y-h/2,z-depth/2);
        Vector3 u=Vector3.right*w,v=Vector3.up*h,t=Vector3.forward*depth;
        Face(a,a+u,a+u+v,a+v,tint,.88f);
        Face(a+t,a+u+t,a+u+v+t,a+v+t,tint,.72f);
        Face(a,a+t,a+v+t,a+v,tint,1);
        Face(a+u,a+u+t,a+u+v+t,a+u+v,tint,.65f);
        Face(a+v,a+v+t,a+v+u+t,a+v+u,tint,1.06f);
        Face(a,a+t,a+u+t,a+u,tint,.58f);
    }

    void Drum(float x,float y,float z,float r,float top,float h,int tint,int sides=12)
    {
        var o=new Vector3(x,y,z);
        var up=o+Vector3.up*h;
        Vector3 Rim(int k) {
            float a=2*Mathf.PI*k/sides;
            return new Vector3(Mathf.Cos(a),0,Mathf.Sin(a));
        }
        for(int i=0;i<sides;i++){
            var a=Rim(i);var b=Rim(i+1);
            Face(o+r*a,o+r*b,up+top*b,up+top*a,tint,.83f-.16f*a.x);
            Face(up,up+top*a,up+top*b,up,tint,1.07f);
        }
    }

    public MeshRenderer Build(string name)
    {
        if(name=="Keeper"){
            foreach(float x in new []{-.125f,.125f}){
                Box(x,.34f,0,.19f,.58f,.23f,Dark);
                Box(x,.085f,.05f,.21f,.17f,.34f,0x13212f);
                Box(x*2.42f,.93f,0,.155f,.51f,.25f,0xed8825);
                Box(x*2.42f,.67f,0,.15f,.17f,.21f,Dark);
            }
            Drum(0,.52f,0,.325f,.27f,.72f,Gold);
            Drum(0,.69f,0,.32f,.317f,.055f,White);
            Drum(0,1.2f,0,.29f,.24f,.12f,Red);
            Box(-.137f,1.07f,-.29f,.105f,.39f,.04f,Red);
            Box(0,.959f,-.29f,.28f,.27f,.14f,0x315363);
            Box(0,1.02f,-.37f,.28f,.057f,.036f,0x568d8c);
            Box(0,.99f,-.395f,.048f,.066f,.018f,Gold);
            Drum(0,1.31f,0,.19f,.225f,.31f,0xbc7142);
            Drum(0,1.37f,-.03f,.20f,.225f,.2f,0x402f2a);
            Drum(0,1.535f,0,.26f,.198f,.18f,Dark);
            Drum(0,1.54f,0,.27f,.268f,.06f,Gold);
            Drum(0,1.71f,0,.075f,.045f,.06f,Red);
        } else if(name=="Shadow"){
            Drum(.055f,0,.063f,.33f,.33f,.004f,0x784635);
        } else if(name=="Screen"){
            // All trim lies inside the collider. Front plane faces the approaching camera.
            Box(0,2,0,1.4f,4,.26f,0x9a3833);
            for(int i=-3;i<=3;i++) Box(.19f*i,2,-.138f,.18f,4,.015f,0xbb4839);
            foreach(float x in new []{-.66f,.66f})Box(x,2,-.143f,.08f,4,.012f,Dark);
            foreach(float y in new []{.92f,1.06f,2.86f,3f})Box(0,y,-.146f,1.4f,.054f,.007f,Gold);
            for(int i=0;i<4;i++){
                float a=i*Mathf.PI/2;
                Vector3 D(float angle)=>new Vector3(Mathf.Cos(angle),Mathf.Sin(angle),0);
                var o=new Vector3(0,1.96f,-.149f);
                Face(o+.36f*D(a),o+.36f*D(a+1.570796f),o+.46f*D(a+1.570796f),o+.46f*D(a),White,1);
            }
        } else {
            var rng=new System.Random(137);
            float R(float span)=>(float)rng.NextDouble()*span;
            Box(0,-.75f,8,96,.1f,65,0x168799);
            for(int i=0;i<590;i++) Box(R(54)-27,-.69f,R(26)-6,.24f+R(1.7f),.01f,.045f+R(.12f),i%4==0?0x9ce4d0:0x31b7ba);
            for(int i=0;i<30;i++)Box(0,-.14f,i*.43f-6.4f,4.75f,.28f,.414f,i%2==0?0xc7824e:0xd59157);
            foreach(float x in new []{-2.2f,2.2f})for(int i=0;i<5;i++){
                float z=i*2.7f-5;
                Drum(x,-.9f,z,.158f,.158f,1.57f,Wood,8);
                Drum(x,.44f,z,.166f,.166f,.094f,White,8);
                Drum(x,.58f,z,.17f,.17f,.125f,Dark,8);
                if(i>0)Box(x,.33f,z-1.35f,.055f,.06f,2.7f,0xf0b36c);
            }
            for(int i=0;i<4;i++){
                float x=i<2?-1.6f:1.56f,z=i<2?2.8f:4.9f;
                float y=i%2*.71f+.36f;
                Box(x+.065f,.003f,z+.045f,.88f,.006f,.88f,0x804334);
                Box(x,y,z,.75f,.7f,.73f,Wood);
                foreach(float u in new []{-.3f,.3f})Box(x+u,y,z,.07f,.72f,.76f,0x693f31);
                foreach(float v in new []{-.3f,.3f})Box(x,y+v,z,.79f,.064f,.77f,0xefad63);
            }
            float tx=-5.7f,tz=18;
            Drum(tx,-.9f,tz,3.3f,2,.99f,0x334759);
            Drum(tx,0,tz,1.2f,.68f,4.8f,White);
            Drum(tx,1.9f,tz,1.04f,.93f,1.03f,Red);
            Drum(tx,4.55f,tz,1.1f,1.1f,.24f,Dark);
            Drum(tx,4.79f,tz,.65f,.65f,1.08f,0xffdf5a);
            for(int i=0;i<8;i++)Box(tx+.67f*Mathf.Cos(.7854f*i),5.29f,tz+.67f*Mathf.Sin(.7854f*i),.094f,1.13f,.092f,Dark);
            Drum(tx,5.8f,tz,1.05f,.12f,.88f,Red);
            Drum(tx,6.65f,tz,.05f,.05f,1.02f,Dark);
            Box(tx+.52f,7.35f,tz,1.02f,.49f,.045f,Red);
            for(int i=0;i<4;i++){
                float x=i*7-9.6f,z=7+i%2*6;
                Box(x,-.53f,z,2.86f,.48f,1,Dark);
                Box(x,-.27f,z,2.93f,.14f,1.08f,Red);
                Box(x,1.43f,z,.074f,3.56f,.09f,Wood);
                for(int j=0;j<2;j++){
                    float w=j==0?1.32f:-1f;
                    var a=new Vector3(x,.043f,z);
                    Face(a,a+Vector3.right*w,a+Vector3.up*(j==0?3:2.35f),a,j==0?White:Gold,1);
                }
            }
            for(int i=0;i<16;i++) Drum(i*4-31,-1,28+R(5),6,1,2+R(4),0x43848a,7);
            for(int i=0;i<32;i++)Box(R(50)-25,4.8f+R(4),21+R(6),1+R(5),.25f+R(.62f),1,0xfff9e2);
        }
        var mesh=new Mesh();
        mesh.SetVertices(vertices);
        mesh.SetColors(colors);
        int[] ids=new int[vertices.Count];
        for(int i=0;i<ids.Length;i++)ids[i]=i;
        mesh.triangles=ids;
        var go=new GameObject(name);
        go.AddComponent<MeshFilter>().sharedMesh=mesh;
        var renderer=go.AddComponent<MeshRenderer>();
        renderer.sharedMaterial=new Material(Shader.Find("Harbor/Lens"));
        renderer.sharedMaterial.SetFloat("_Actor",name=="Keeper"?1:0);
        return renderer;
    }
}
