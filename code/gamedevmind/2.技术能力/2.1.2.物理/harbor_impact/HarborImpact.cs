using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

[InitializeOnLoad]
public static class HarborImpact
{
    [Serializable] class Trial { public string id; public int ms, count; }
    [Serializable] class Suite { public Trial[] trials; }
    const string Flag = "HarborImpact.Pending";

    static HarborImpact() { EditorApplication.playModeStateChanged += Probe; }

    public static void Run()
    {
        EditorSceneManager.NewScene(NewSceneSetup.EmptyScene);
        SessionState.SetBool(Flag, true);
        EditorApplication.EnterPlaymode();
    }

    static void Record(List<string> rows, Trial t, int step, Vector3 p, Vector3 v, int side, float sweep)
    {
        rows.Add(string.Format(CultureInfo.InvariantCulture,
            "{0},{1},{2},{3:F6},{4:F6},{5:F6},{6:F6},{7},{8:F6}",
            t.id, step, step * t.ms, p.x, p.z, v.x, v.z, side, sweep));
    }

    static void Play(Trial t, List<string> rows)
    {
        var wall = new GameObject("Pier");
        wall.transform.position = new Vector3(1.05f, 0, 0);
        var face = wall.AddComponent<BoxCollider>();
        face.size = new Vector3(.1f, 6, 10);
        var mat = new PhysicMaterial {
            staticFriction = 0, dynamicFriction = 0, bounciness = t.id == "bounce" ? .5f : 0
        };
        face.sharedMaterial = mat;
        var actor = new GameObject(t.id);
        if (t.id == "controller")
        {
            var c = actor.AddComponent<CharacterController>();
            c.radius = .2f;
            c.height = 1.8f;
            c.skinWidth = .02f;
            c.stepOffset = 0;
            Physics.SyncTransforms();
            var flags = c.Move(new Vector3(2, 0, 1));
            Record(rows, t, 1, actor.transform.position, Vector3.zero,
                (flags & CollisionFlags.Sides) != 0 ? 1 : 0, -1);
        }
        else
        {
            bool fast = t.id == "discrete" || t.id == "continuous" || t.id == "substeps";
            bool oblique = t.id == "slide" || t.id == "bounce";
            if (oblique) actor.transform.position = new Vector3(.8f, 0, 0);
            Physics.SyncTransforms();
            float sweep = -1;
            if (fast && Physics.SphereCast(Vector3.zero, .2f, Vector3.right, out var hit, 2))
                sweep = hit.distance;
            var sphere = actor.AddComponent<SphereCollider>();
            sphere.radius = .2f;
            sphere.sharedMaterial = mat;
            var body = actor.AddComponent<Rigidbody>();
            body.useGravity = false;
            body.mass = t.id == "heavy" ? 4 : 2;
            if (t.id == "continuous") body.collisionDetectionMode = CollisionDetectionMode.Continuous;
            if (fast) body.velocity = Vector3.right * 100;
            if (oblique) body.velocity = new Vector3(4, 0, 3);
            Physics.SyncTransforms();
            if (t.id == "light" || t.id == "heavy") body.AddForce(Vector3.right * 8, ForceMode.Impulse);
            for (int step = 1; step <= t.count; ++step)
            {
                if (t.id == "push" || t.id == "fine") body.AddForce(Vector3.right * 20, ForceMode.Force);
                Physics.Simulate(t.ms / 1000f);
                Record(rows, t, step, body.position, body.velocity, -1, sweep);
            }
        }
        actor.SetActive(false);
        wall.SetActive(false);
    }

    static void Probe(PlayModeStateChange change)
    {
        if (change != PlayModeStateChange.EnteredPlayMode || !SessionState.GetBool(Flag, false)) return;
        SessionState.SetBool(Flag, false);
        try
        {
            var root = Path.GetDirectoryName(Application.dataPath);
            var suite = JsonUtility.FromJson<Suite>(File.ReadAllText(Path.Combine(root, "trials.json")));
            Physics.simulationMode = SimulationMode.Script;
            var rows = new List<string> { "trial,step,ms,x,z,vx,vz,side,sweep" };
            foreach (var t in suite.trials) Play(t, rows);
            File.WriteAllLines(Path.Combine(root, "results.csv"), rows);
            Debug.Log($"IMPACT Unity {Application.unityVersion} trials={suite.trials.Length} rows={rows.Count-1}");
            EditorApplication.Exit(0);
        }
        catch (Exception err) { Debug.LogException(err); EditorApplication.Exit(1); }
    }
}
