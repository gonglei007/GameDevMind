// Disposable Unity 2022.3 Built-in project. One mesh, an orthographic light and a display pass.
using System;
using System.IO;
using System.Collections.Generic;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

public static class Quay
{
    static readonly List<Vector3> points = new List<Vector3>();
    static readonly List<Color> colors = new List<Color>();
    static readonly List<int> indices = new List<int>();
    const int Ink = 0x24334a, Red = 0xd94d39, Chalk = 0xffe4b4, Wood = 0x985332;
    static readonly Vector3 Sun = new Vector3(-.8f, .84f, -.4f).normalized;

    static void Triangle(Vector3 a, Vector3 b, Vector3 c, int tint, bool glow)
    {
        Color color = new Color(Mathf.Pow((tint >> 16)/255f, 2.2f),
            Mathf.Pow(((tint >> 8)&255)/255f, 2.2f), Mathf.Pow((tint&255)/255f, 2.2f), glow ? 1 : 0);
        foreach (var p in new[]{a,b,c}) { indices.Add(points.Count); points.Add(p); colors.Add(color); }
    }

    static void Prism(float x, float y, float z, float radius, float top, float height, int tint,
                      int sides=12, float depth=1, float yaw=0, bool glow=false)
    {
        Vector3 centre = new Vector3(x,y,z), end = centre + Vector3.up*height;
        Vector3 Ring(int i) {
            float angle = 2*Mathf.PI*(i+.5f)/sides;
            return Quaternion.Euler(0,yaw,0) * new Vector3(Mathf.Sin(angle),0,depth*Mathf.Cos(angle));
        }
        for (int i=0;i<sides;i++) {
            Vector3 u=Ring(i), v=Ring(i+1);
            Vector3 a=centre+radius*u, b=centre+radius*v, c=end+top*v, d=end+top*u;
            Triangle(a,b,d,tint,glow);
            Triangle(b,c,d,tint,glow);
            Triangle(end,d,c,tint,glow);
            Triangle(centre,b,a,tint,glow);
        }
    }
    static void Box(float x, float y, float z, float width, float height, float depth, int tint, float yaw=0)
    {
        float r = width/Mathf.Sqrt(2);
        Prism(x,y,z,r,r,height,tint,4,depth/width,yaw);
    }

    static void Build()
    {
        var rng=new System.Random(42);
        float Rand(float lo,float hi) => lo+(float)rng.NextDouble()*(hi-lo);
        Box(0,-.64f,0,50,.5f,50,0x19738a);
        for(int i=0;i<410;i++) {
            float x=Rand(-10,10), z=Rand(-9,9);
            Box(x,-.139f+i*.00001f,z,Rand(.08f,.81f),.01f,Rand(.016f,.085f),
                i%9==0 ? 0x91d8d1 : i%3==0 ? 0x3399a4 : 0x156682,-27);
        }
        Box(0,-.6f,0,8.4f,1,4.6f,0x596271);
        for(int i=0;i<10;i++) for(int j=0;j<6;j++)
            Box(-3.78f+i*.84f,.39f,-1.92f+j*.768f,.828f,.12f,.755f,
                rng.Next(3)==0 ? 0xd6b48f : 0xe2c49d);
        for(int i=0;i<10;i++)
            Box(-3.78f+i*.84f,-.05f,-2.31f,.82f,.36f,.07f,i%2==0?0x354b5b:0x455666);
        // Lighthouse, gallery, lantern, copper roof, pennant.
        void Stack(float y,float r,float t,float h,int color,bool glow=false) =>
            Prism(-1.8f,y,.36f,r,t,h,color,12,1,0,glow);
        Stack(.51f,1.27f,1.21f,.26f,Ink);
        Stack(.77f,1.10f,.92f,.95f,Chalk);
        Stack(1.72f,.92f,.78f,.74f,Red);
        Stack(2.46f,.78f,.62f,.91f,Chalk);
        Stack(3.37f,.62f,.59f,.2f,Red);
        Stack(3.57f,.68f,.95f,.18f,Ink);
        Stack(3.75f,.95f,.95f,.1f,Red);
        Stack(3.85f,.56f,.56f,.72f,0xe89c38,true);
        for(int i=0;i<8;i++) {
            float a=i*Mathf.PI/4;
            Box(-1.8f+.56f*Mathf.Sin(a),3.85f,.36f+.56f*Mathf.Cos(a),.065f,.74f,.065f,Ink);
        }
        Stack(4.57f,.83f,.12f,.56f,Ink);
        Stack(5.13f,.05f,.05f,.65f,Wood);
        Box(-1.41f,5.43f,.36f,.74f,.29f,.045f,Red);
        Box(-1.8f,.77f,-.61f,.46f,.78f,.22f,Ink);
        Box(-1.8f,2.68f,-.33f,.23f,.39f,.15f,Ink);
        Box(-1.08f,2.68f,.36f,.13f,.39f,.23f,Ink);
        for(int i=0;i<3;i++) Box(-1.8f,.51f,-1.27f+i*.22f,.85f,.08f*(i+1),.225f,0xad8d71);
        // Timber fenders and striped mooring posts.
        for(int i=0;i<6;i++) {
            float x=-3.85f+i*1.54f;
            Prism(x,-.2f,-2.42f,.14f,.14f,.96f,Wood,8);
            Prism(x,.76f,-2.42f,.15f,.15f,.09f,Chalk,8);
            Prism(x,.85f,-2.42f,.14f,.14f,.07f,Red,8);
        }
        void Crate(float x,float y,float z) {
            Box(x,y,z,.84f,.83f,.84f,0xca7538);
            foreach(float s in new[]{-.29f,.29f}) Box(x+s,y,z,.072f,.845f,.86f,0x603427);
        }
        Crate(2.3f,.51f,-.88f); Crate(3.22f,.51f,-.88f); Crate(3.22f,1.36f,-.88f);
        for(int i=0;i<4;i++) {
            float x=-.38f+i*1.32f;
            Box(x,.51f,1.94f,.12f,.81f,.12f,Ink);
            Box(x,1.32f,1.94f,.17f,.1f,.17f,Chalk);
        }
        Box(1.60f,1.16f,1.94f,4.08f,.09f,.08f,Ink);
        // A skiff with a mast and two thwarts.
        Prism(6.1f,-.19f,.6f,.48f,.76f,.47f,Red,8,2.4f);
        Prism(6.1f,.28f,.775f,.68f,.61f,.04f,Ink,8,2.31f);
        for(int i=-1;i<=1;i++) Box(6.1f,.32f,.78f+i*.77f,1.18f,.08f,.19f,Chalk);
        Box(6.1f,.4f,.76f,.07f,1.95f,.07f,Wood);
        Box(6.42f,1.91f,.76f,.62f,.39f,.04f,0xf6ad35);
    }

    static RenderTexture Target(int w,int h,RenderTextureFormat format)
    {
        var rt=new RenderTexture(w,h,24,format,RenderTextureReadWrite.Linear);
        rt.filterMode=FilterMode.Point;
        rt.wrapMode=TextureWrapMode.Clamp;
        rt.Create();
        return rt;
    }
    public static void Run()
    {
        EditorSceneManager.NewScene(NewSceneSetup.EmptyScene);
        string dir=Path.GetFullPath(Path.Combine(Application.dataPath,"../frames"));
        Directory.CreateDirectory(dir);
        Build();
        var mesh=new Mesh();
        mesh.SetVertices(points); mesh.SetColors(colors); mesh.SetTriangles(indices,0); mesh.RecalculateNormals();
        var go=new GameObject("Quay");
        go.AddComponent<MeshFilter>().sharedMesh=mesh;
        var surface=new Material(Shader.Find("Pier/Quay"));
        var display=new Material(Shader.Find("Pier/Display"));
        go.AddComponent<MeshRenderer>().sharedMaterial=surface;
        var cam=new GameObject("Lens").AddComponent<Camera>();
        cam.enabled=false;
        cam.orthographic=true;
        cam.clearFlags=CameraClearFlags.SolidColor;
        cam.backgroundColor=Color.black;
        cam.allowMSAA=false;
        cam.allowHDR=true;
        var shadow=Target(2048,2048,RenderTextureFormat.RFloat);
        var old=RenderTexture.active;
        try {
            cam.transform.position=Sun*30;
            cam.transform.LookAt(Vector3.zero);
            cam.orthographicSize=14;
            cam.aspect=1;
            surface.SetVector("_Sun",Sun);
            surface.SetVector("_Across",cam.transform.right);
            surface.SetVector("_Up",cam.transform.up);
            surface.SetFloat("_Stage",-1);
            cam.targetTexture=shadow;
            cam.Render();
            surface.SetTexture("_Blockers",shadow);
            var centre=new Vector3(.42f,1.93f,0);
            cam.transform.position=centre+new Vector3(7,8,-14);
            cam.transform.LookAt(centre);
            cam.orthographicSize=4.45f;
            cam.aspect=16f/9;
            Debug.Log($"QUAY {Application.unityVersion} {SystemInfo.graphicsDeviceName} {SystemInfo.graphicsDeviceType} {QualitySettings.activeColorSpace} triangles={indices.Count/3}");
            void Shot(string name,int stage,bool map,int w=960) {
                int h=w*9/16;
                var src=Target(w,h,RenderTextureFormat.ARGBHalf);
                var dst=Target(w,h,RenderTextureFormat.ARGB32);
                var image=new Texture2D(w,h,TextureFormat.RGB24,false,true);
                try {
                    surface.SetFloat("_Stage",stage);
                    cam.targetTexture=src;
                    cam.Render();
                    display.SetFloat("_Map",map?1:0);
                    display.SetFloat("_Normals",stage==1?1:0);
                    Graphics.Blit(src,dst,display);
                    RenderTexture.active=dst;
                    image.ReadPixels(new Rect(0,0,w,h),0,0);
                    image.Apply();
                    File.WriteAllBytes(Path.Combine(dir,name+".png"),image.EncodeToPNG());
                    Debug.Log($"QUAY {name} {w}x{h}");
                } finally {
                    cam.targetTexture=null;
                    RenderTexture.active=old;
                    src.Release(); dst.Release();
                    foreach(var o in new UnityEngine.Object[]{image,src,dst}) UnityEngine.Object.DestroyImmediate(o);
                }
            }
            Shot("base",0,false);
            Shot("normals",1,false);
            Shot("sun",2,false);
            Shot("stripe",4,false);
            Shot("shadow",3,false);
            Shot("mapped",3,true);
            Shot("half",3,true,480);
        } finally {
            cam.targetTexture=null;
            RenderTexture.active=old;
            shadow.Release();
            foreach(var o in new UnityEngine.Object[]{cam.gameObject,go,mesh,surface,display,shadow})
                UnityEngine.Object.DestroyImmediate(o);
        }
    }
}
