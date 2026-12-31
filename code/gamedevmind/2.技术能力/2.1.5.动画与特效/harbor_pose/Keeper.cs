// Editor-only, one manual PlayableGraph per trial. XY plane, metres, local +X along each bone.
using System;
using System.Globalization;
using System.IO;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Animations;
using UnityEngine.Playables;
using UnityEditor.SceneManagement;

public static class Keeper
{
    static Transform Joint(string name, Transform parent, float x)
    {
        var t = new GameObject(name).transform;
        t.SetParent(parent, false);
        t.localPosition = Vector3.right * x;
        return t;
    }

    static Vector2 Handle(float t)
    {
        float angle = Mathf.PI * t;
        return new Vector2(.455f + .105f * Mathf.Sin(angle), .105f * Mathf.Cos(angle));
    }

    // Select the elbow below the target ray. Clamp reach, never change the bone lengths.
    static Vector2 Solve(Vector2 h, float a, float b)
    {
        float d = Mathf.Clamp(h.magnitude, Mathf.Abs(a-b), a+b);
        float elbow = Mathf.Acos(Mathf.Clamp((d*d-a*a-b*b)/(2*a*b), -1, 1));
        float shoulder = Mathf.Atan2(h.y,h.x) - Mathf.Atan2(b*Mathf.Sin(elbow), a+b*Mathf.Cos(elbow));
        return new Vector2(shoulder, elbow) * Mathf.Rad2Deg;
    }

    static void Key(AnimationClip clip, string path, float degrees)
    {
        var q = Quaternion.AngleAxis(degrees, Vector3.forward);
        for (int i=0; i<4; i++)
            clip.SetCurve(path, typeof(Transform), "localRotation."+"xyzw"[i], AnimationCurve.Constant(0, 2, q[i]));
    }

    static AnimationClip Pose(Vector2 angles)
    {
        var clip = new AnimationClip {frameRate=30};
        Key(clip,"Upper",angles.x);
        Key(clip,"Upper/Fore",angles.y);
        clip.EnsureQuaternionContinuity();
        return clip;
    }

    static Mesh Marker(Transform root, Transform fore, float length)
    {
        // First vertex at the wrist. All three have weight 1 on the forearm.
        var m = new Mesh();
        var p = fore.localPosition + Vector3.right*length;
        m.vertices = new [] {p, p+Vector3.up*.01f, p+Vector3.right*.01f};
        m.triangles = new [] {0,1,2};
        m.bindposes = new [] {fore.worldToLocalMatrix * root.localToWorldMatrix};
        var w = new BoneWeight {boneIndex0=0,weight0=1};
        m.boneWeights = new [] {w,w,w};
        return m;
    }

    static void Trial(string mode, StreamWriter log)
    {
        float a = mode=="short" ? .245f : .34f, b = mode=="short" ? .235f : .30f;
        var root = new GameObject("Keeper");
        var upper = Joint("Upper", root.transform, 0);
        var fore = Joint("Fore", upper, a);
        var wrist = Joint("Wrist", fore, b);
        var skin = root.AddComponent<SkinnedMeshRenderer>();
        var marker = Marker(root.transform,fore,b);
        skin.sharedMesh = marker;
        skin.bones = new [] {fore};
        skin.rootBone = upper;
        skin.updateWhenOffscreen = true;
        var baked = new Mesh();
        var clips = new [] {Pose(new Vector2(-94,32)),Pose(Solve(Handle(0),a,b)),Pose(Solve(Handle(1),a,b))};
        var animator = root.AddComponent<Animator>();
        animator.cullingMode = AnimatorCullingMode.AlwaysAnimate;
        var graph = PlayableGraph.Create(mode);
        try
        {
            graph.SetTimeUpdateMode(DirectorUpdateMode.Manual);
            var mixer = AnimationMixerPlayable.Create(graph,3);
            for (int i=0;i<3;i++)
                graph.Connect(AnimationClipPlayable.Create(graph,clips[i]),0,mixer,i);
            AnimationPlayableOutput.Create(graph,"Pose",animator).SetSourcePlayable(mixer);
            graph.Play();
            Quaternion lastUpper = Quaternion.identity, lastFore = Quaternion.identity;
            Quaternion stopUpper = Quaternion.identity, stopFore = Quaternion.identity;
            for (int f=0; f<=60; f++)
            {
                bool stopped = mode=="cancel" && f>=30;
                bool grip = f>=15 && f<=45 && !stopped;
                float t = Mathf.Clamp01(((stopped ? 29 : f)-15)/30f);
                float weight = stopped ? 0 : Mathf.SmoothStep(0,1, Mathf.Min(f,60-f)/15f);
                var h = Handle(t);
                mixer.SetInputWeight(0,1-weight);
                mixer.SetInputWeight(1,weight*(1-t));
                mixer.SetInputWeight(2,weight*t);
                graph.Evaluate(f==0 ? 0 : 1f/30);
                Vector3 before = wrist.position;
                bool solve = grip && mode!="blend" && (mode!="slow" || f%5==0);
                if (solve)
                {
                    var q = Solve(h,a,b);
                    upper.localRotation = Quaternion.AngleAxis(q.x, Vector3.forward);
                    fore.localRotation = Quaternion.AngleAxis(q.y, Vector3.forward);
                }
                else if (grip && mode=="slow")
                {
                    upper.localRotation = lastUpper;
                    fore.localRotation = lastFore;
                }
                if (stopped)
                {
                    if (f==30) {stopUpper=lastUpper; stopFore=lastFore;}
                    float u = Mathf.SmoothStep(0,1,(f-29)/15f);
                    upper.localRotation = Quaternion.Slerp(stopUpper,upper.localRotation,u);
                    fore.localRotation = Quaternion.Slerp(stopFore,fore.localRotation,u);
                }
                lastUpper=upper.localRotation;
                lastFore=fore.localRotation;
                skin.BakeMesh(baked);
                Vector3 v=baked.vertices[0];
                if (Vector3.Distance(v,wrist.position)>.00001f || (f==15 && Vector3.Distance(before,h)>.00001f))
                    throw new Exception($"Pose mismatch {mode} {f} {v} {wrist.position} {before}");
                string state = stopped ? (f<44?"abort":"idle") :
                    f==0 || f==60 ? "idle" : f<15 ? "reach" : grip ? "turn" : "return";
                var data = new List<string>{mode,f.ToString(),state,solve?"1":"0",!stopped && f==45?"1":"0"};
                foreach (float x in new [] {h.x,h.y,before.x,before.y,fore.position.x,fore.position.y,
                                           wrist.position.x,wrist.position.y,v.x,v.y})
                    data.Add(x.ToString("F7", CultureInfo.InvariantCulture));
                log.WriteLine(string.Join(",",data));
            }
            Debug.Log("POSE "+mode+" 61");
        }
        finally
        {
            graph.Destroy();
            foreach (var clip in clips) UnityEngine.Object.DestroyImmediate(clip);
            foreach (var obj in new UnityEngine.Object[] {root,marker,baked}) UnityEngine.Object.DestroyImmediate(obj);
        }
    }

    public static void Run()
    {
        EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
        Debug.Log("POSE "+Application.unityVersion+" "+Application.platform);
        using(var log = new StreamWriter(Path.Combine(Application.dataPath,"../poses.csv")))
        {
            log.WriteLine("mode,frame,state,solve,end,tx,ty,fx,fy,ex,ey,wx,wy,vx,vy");
            foreach(var mode in new [] {"blend","ik","slow","short","cancel"}) Trial(mode,log);
        }
    }
}
