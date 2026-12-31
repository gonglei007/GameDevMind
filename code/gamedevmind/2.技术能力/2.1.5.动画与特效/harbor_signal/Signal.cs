using System;
using System.IO;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;

// XY plane, metres. Camera sees the pier, then transparent layers in queue order.
public static class Signal
{
    static Material Layer(int layer, int order, BlendMode src, BlendMode dst)
    {
        var shader=Shader.Find("Harbor/Signal");
        if (!shader || !shader.isSupported) throw new Exception("Missing Harbor/Signal shader");
        var m=new Material(shader) {renderQueue=order};
        m.SetFloat("_Layer",layer);
        m.SetFloat("_Src",(int)src);
        m.SetFloat("_Dst",(int)dst);
        return m;
    }

    static MeshRenderer Plane(Mesh quad, Material mat)
    {
        var go=new GameObject("Layer "+mat.renderQueue);
        go.AddComponent<MeshFilter>().sharedMesh=quad;
        var r=go.AddComponent<MeshRenderer>();
        r.sharedMaterial=mat;
        return r;
    }

    static void Cast(ParticleSystem ps, int count, float size)
    {
        ps.Stop(true,ParticleSystemStopBehavior.StopEmittingAndClear);
        if (ps.particleCount!=0) throw new Exception("Old particles survived reset");
        ps.randomSeed=423;
        ps.Play();
        for (int i=0;i<count;i++)
        {
            // First 24 are distributed around the whole circle. No RNG-dependent positions.
            float a=2*Mathf.PI*i*.381966f;
            var dir=new Vector3(Mathf.Cos(a),Mathf.Sin(a),0);
            var spawn=new ParticleSystem.EmitParams {
                position=dir*(1.95f+.43f*Mathf.Sin(7*a)+.21f*Mathf.Cos(3*a)),
                velocity=dir*1.5f, startLifetime=1f, startSize=size, startColor=Color.white
            };
            ps.Emit(spawn,1);
        }
        ps.Simulate(.5f,false,false,false);
        if (ps.particleCount!=count) throw new Exception("Unexpected live count");
    }

    static byte[] Shot(Camera cam, RenderTexture rt, Texture2D image)
    {
        cam.Render();
        RenderTexture.active=rt;
        image.ReadPixels(new Rect(0,0,rt.width,rt.height),0,0);
        image.Apply();
        return image.EncodeToPNG();
    }

    public static void Run()
    {
        EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
        string dir=Path.GetFullPath(Path.Combine(Application.dataPath,"../frames"));
        Directory.CreateDirectory(dir);
        var cam=new GameObject("Lens").AddComponent<Camera>();
        cam.enabled=false;
        cam.transform.position=new Vector3(0,0,-10);
        cam.orthographic=true;
        cam.allowMSAA=false;
        cam.allowHDR=false;
        cam.clearFlags=CameraClearFlags.SolidColor;
        cam.backgroundColor=Color.black;
        cam.aspect=16f/9;
        var quad=new Mesh();
        quad.vertices=new [] {new Vector3(-9,-5),new Vector3(-9,5),new Vector3(9,5),new Vector3(9,-5)};
        quad.triangles=new [] {0,1,2,0,2,3};
        var pier=Plane(quad,Layer(0,2000,BlendMode.One,BlendMode.Zero));
        var ring=Plane(quad,Layer(1,3000,BlendMode.One,BlendMode.One));
        var veil=Plane(quad,Layer(3,3300,BlendMode.SrcAlpha,BlendMode.OneMinusSrcAlpha));
        var ps=new GameObject("Spray").AddComponent<ParticleSystem>();
        ps.Stop(true,ParticleSystemStopBehavior.StopEmittingAndClear);
        var main=ps.main;
        main.loop=false;
        main.maxParticles=128;
        main.playOnAwake=false;
        main.simulationSpace=ParticleSystemSimulationSpace.World;
        var emission=ps.emission;
        emission.enabled=false;
        var shape=ps.shape;
        shape.enabled=false;
        var pr=ps.GetComponent<ParticleSystemRenderer>();
        pr.renderMode=ParticleSystemRenderMode.Billboard;
        pr.maxParticleSize=1;
        pr.sharedMaterial=Layer(2,3100,BlendMode.SrcAlpha,BlendMode.OneMinusSrcAlpha);
        var old=RenderTexture.active;
        var rt=new RenderTexture(960,540,24,RenderTextureFormat.ARGB32,RenderTextureReadWrite.Linear);
        var image=new Texture2D(960,540,TextureFormat.RGB24,false,true);
        cam.targetTexture=rt;
        Debug.Log($"SIGNAL {Application.unityVersion} {SystemInfo.graphicsDeviceName} {SystemInfo.graphicsDeviceType} {QualitySettings.activeColorSpace}");
        try {
            void Pair(string id,int count,float size,int order,bool mist,float halfHeight)
            {
                cam.orthographicSize=halfHeight;
                ring.sharedMaterial.renderQueue=order;
                veil.enabled=mist;
                Cast(ps,count,size);
                ring.enabled=false;
                File.WriteAllBytes(Path.Combine(dir,id+"-off.png"),Shot(cam,rt,image));
                ring.enabled=true;
                File.WriteAllBytes(Path.Combine(dir,id+"-on.png"),Shot(cam,rt,image));
                Debug.Log($"SIGNAL {id} count={ps.particleCount} queue={order}");
            }
            Pair("clear",0,1.6f,3000,false,4.5f);
            Pair("crowd",96,1.6f,3000,false,4.5f);
            Pair("small",96,.8f,3000,false,4.5f);
            Pair("few",24,1.6f,3000,false,4.5f);
            Pair("front",96,1.6f,3200,false,4.5f);
            Pair("mist",96,1.6f,3200,true,4.5f);
            Pair("close",96,1.6f,3200,false,2.25f);
            ps.Stop(false,ParticleSystemStopBehavior.StopEmitting);
            int left=ps.particleCount;
            ps.Simulate(.6f,false,false,false);
            int drained=ps.particleCount;
            cam.orthographicSize=4.5f;
            ring.sharedMaterial.renderQueue=3000;
            Cast(ps,96,1.6f);
            byte[] replay=Shot(cam,rt,image);
            ps.Stop(true,ParticleSystemStopBehavior.StopEmittingAndClear);
            if (left!=96 || drained!=0 || ps.particleCount!=0 ||
                !System.Linq.Enumerable.SequenceEqual(replay,File.ReadAllBytes(Path.Combine(dir,"crowd-on.png"))))
                throw new Exception($"Lifecycle mismatch {left} {drained} {ps.particleCount}");
            Debug.Log("SIGNAL stopped=96 drained=0 replay=identical cleared=0");
        } finally {
            cam.targetTexture=null;
            RenderTexture.active=old;
            rt.Release();
            foreach(var r in new Renderer[]{pr,ring,veil,pier}) {
                UnityEngine.Object.DestroyImmediate(r.sharedMaterial);
                UnityEngine.Object.DestroyImmediate(r.gameObject);
            }
            foreach(var o in new UnityEngine.Object[]{cam.gameObject,rt,image,quad})
                UnityEngine.Object.DestroyImmediate(o);
        }
    }
}
