using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using UnityEngine;
using UnityEditor.SceneManagement;

public static class Lens
{
    const int W=480,H=270;
    const float Step=1f/30;
    static readonly CultureInfo Inv=CultureInfo.InvariantCulture;

    static float Kick(int age)
    {
        if(age<0 || age>11)return 0;
        return .8f*Mathf.Pow(1-age/12f,2)*Mathf.Cos(age*1.21f);
    }

    static void Trial(string mode,Camera cam,MeshRenderer[] scene,Texture2D photo,
                      string dir,StreamWriter log,float radius)
    {
        var atlas=new Texture2D(W*7,H*7,TextureFormat.RGB24,false,true);
        var shadow=scene[3];var actor=scene[1];var screen=scene[2];
        float arm=0,free=0,focus=0;
        int White(bool enabled)
        {
            screen.enabled=enabled;
            cam.Render();
            RenderTexture.active=cam.targetTexture;
            photo.ReadPixels(new Rect(0,0,W,H),0,0,false);
            int count=0;
            foreach(var c in photo.GetPixels32())if(c.r>128) count++;
            return count;
        }
        try {
            for(int f=0; f<49; f++)
            {
                bool cut=f==40, reset=f==0||cut;
                float x=f>=40?-1f:Mathf.Lerp(-.6f,.6f,f/32f);
                actor.transform.position=Vector3.right*x;
                shadow.transform.position=actor.transform.position;
                focus=reset?x:Mathf.Lerp(focus,x,1-Mathf.Pow(.5f,Step/.10f));
                var pivot=new Vector3(focus,1.14f,0);
                float side=f>=40?-2.6f:Mathf.SmoothStep(-2.6f,2.6f,f/32f);
                float kick=f>=40?0:Kick(f-7)-Kick(f-27)+Kick(f-38);
                var goal=new Vector3(side,1.28f,-5);
                bool late=mode=="late";
                if(!late)goal.x+=kick;
                float desired=goal.magnitude;
                Vector3 direction=goal.normalized;
                if(Physics.CheckSphere(pivot,radius,1<<8,QueryTriggerInteraction.Ignore))
                    throw new Exception("Start overlap requires another pivot");
                bool ray=Physics.Raycast(pivot,direction,out RaycastHit a,desired,1<<8,QueryTriggerInteraction.Ignore);
                bool ball=Physics.SphereCast(pivot,radius,direction,out RaycastHit b,desired,1<<8,QueryTriggerInteraction.Ignore);
                float allowed=desired;
                if(mode=="ray" && ray)allowed=a.distance-.05f;
                if((mode=="safe" || late) && ball)allowed=b.distance-.05f;
                if(mode=="blend" || reset || allowed<=arm){
                    arm=allowed;free=0;
                } else {
                    float wait=Mathf.Max(0,.1f-free);
                    free+=Step;
                    arm=Mathf.Min(allowed,arm+4*Mathf.Max(0,Step-wait));
                }
                var pos=pivot+direction*arm;
                if(late)pos.x+=kick;
                cam.transform.position=pos;
                cam.transform.LookAt(pivot);
                var vp=cam.WorldToViewportPoint(new Vector3(x,1.14f,0));
                bool overlap=Physics.CheckSphere(pos,radius,1<<8,QueryTriggerInteraction.Ignore);
                // Test a 2 mm slab at the actual near plane, separate from the conservative lens sphere.
                float hh=cam.nearClipPlane*Mathf.Tan(cam.fieldOfView*Mathf.Deg2Rad*.5f);
                bool plane=Physics.CheckBox(pos+cam.transform.forward*cam.nearClipPlane,
                    new Vector3(hh*cam.aspect,hh,.001f),cam.transform.rotation,1<<8,QueryTriggerInteraction.Ignore);
                screen.enabled=true;
                foreach(var m in scene)m.sharedMaterial.SetFloat("_Mask",0);
                cam.backgroundColor=new Color(.41f,.775f,.86f);
                cam.Render();
                RenderTexture.active=cam.targetTexture;
                photo.ReadPixels(new Rect(0,0,W,H),0,0,false);
                atlas.SetPixels32(f%7*W,(6-f/7)*H,W,H,photo.GetPixels32());
                if(f==16)File.WriteAllBytes(Path.Combine(dir,mode+"-16.png"),photo.EncodeToPNG());
                cam.backgroundColor=Color.black;
                foreach(var m in scene)m.sharedMaterial.SetFloat("_Mask",1);
                int shown=White(true),total=White(false);
                if(total==0||shown>total)throw new Exception("Invalid mask");
                var data=new List<string>{mode,f.ToString(),cut?"1":"0"};
                foreach(float v in new[]{x,focus,side,kick,ray?a.distance:-1,ball?b.distance:-1,
                        arm,pos.x,pos.y,pos.z,vp.x,vp.y,vp.z})
                    data.Add(v.ToString("F6",Inv));
                data.AddRange(new[]{overlap?"1":"0",plane?"1":"0",shown.ToString(),total.ToString()});
                log.WriteLine(string.Join(",",data));
            }
            atlas.Apply();
            File.WriteAllBytes(Path.Combine(dir,mode+".png"),atlas.EncodeToPNG());
            Debug.Log("LENS "+mode+" 49");
        } finally {UnityEngine.Object.DestroyImmediate(atlas);}
    }

    public static void Run()
    {
        EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
        var scene=new[]{new Quayside().Build("Pier"),new Quayside().Build("Keeper"),new Quayside().Build("Screen"),new Quayside().Build("Shadow")};
        var wall=scene[2].gameObject;
        wall.layer=8;
        wall.transform.position=new Vector3(0,0,-3.65f);
        var box=wall.AddComponent<BoxCollider>();
        box.center=new Vector3(0,2,0);box.size=new Vector3(1.4f,4,.3f);
        Physics.SyncTransforms();
        var cam=new GameObject("Rig").AddComponent<Camera>();
        cam.enabled=false;cam.fieldOfView=60;cam.nearClipPlane=.3f;cam.farClipPlane=70;
        cam.clearFlags=CameraClearFlags.SolidColor;
        cam.allowMSAA=false;cam.allowHDR=false;cam.aspect=16f/9;
        var old=RenderTexture.active;
        var rt=new RenderTexture(W,H,24,RenderTextureFormat.ARGB32,RenderTextureReadWrite.Linear);
        cam.targetTexture=rt;
        var photo=new Texture2D(W,H,TextureFormat.RGB24,false,true);
        string dir=Path.GetFullPath(Path.Combine(Application.dataPath,"../frames"));
        Directory.CreateDirectory(dir);
        try {
            var corners=new Vector3[4];
            cam.CalculateFrustumCorners(new Rect(0,0,1,1),cam.nearClipPlane,Camera.MonoOrStereoscopicEye.Mono,corners);
            float radius=corners[0].magnitude;
            Debug.Log($"LENS {Application.unityVersion} {SystemInfo.graphicsDeviceName} {SystemInfo.graphicsDeviceType} {QualitySettings.activeColorSpace} radius={radius.ToString("F6",Inv)}");
            using(var log=new StreamWriter(Path.Combine(dir,"track.csv"))){
                log.WriteLine("mode,frame,cut,actor,focus,side,kick,ray,ball,arm,x,y,z,u,v,depth,overlap,plane,shown,total");
                foreach(string mode in new[]{"blend","ray","safe","late"})Trial(mode,cam,scene,photo,dir,log,radius);
            }
        } finally {
            cam.targetTexture=null;RenderTexture.active=old;rt.Release();
            foreach(var obj in new UnityEngine.Object[]{rt,photo,cam.gameObject})UnityEngine.Object.DestroyImmediate(obj);
            foreach(var m in scene){
                UnityEngine.Object.DestroyImmediate(m.sharedMaterial);
                UnityEngine.Object.DestroyImmediate(m.GetComponent<MeshFilter>().sharedMesh);
                UnityEngine.Object.DestroyImmediate(m.gameObject);
            }
        }
    }
}
