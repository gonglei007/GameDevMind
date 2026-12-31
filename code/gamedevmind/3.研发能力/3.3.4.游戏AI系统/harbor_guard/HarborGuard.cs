using System;
using System.IO;
using System.Collections.Generic;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

[InitializeOnLoad]
public static class HarborGuard
{
    [Serializable] class Scenario { public string id, keys; public int delay; }
    [Serializable] class Suite { public Scenario[] runs; }
    const string Flag = "HarborGuard.Pending";
    static readonly Vector2Int Crate = new Vector2Int(4, 2);
    static readonly Vector2Int[] Moves = { Vector2Int.right, Vector2Int.down, Vector2Int.up, Vector2Int.left };
    static HarborGuard() { EditorApplication.playModeStateChanged += Probe; }

    public static void Run()
    {
        EditorSceneManager.NewScene(NewSceneSetup.EmptyScene);
        SessionState.SetBool(Flag, true);
        EditorApplication.EnterPlaymode();
    }

    static Vector3 At(Vector2Int p, float height) => new Vector3(p.x, height, -p.y);

    static Vector2Int Step(Vector2Int start, int lane)
    {
        var queue = new Queue<(Vector2Int cell, Vector2Int first)>();
        var seen = new HashSet<Vector2Int> { start };
        queue.Enqueue((start, start));
        while (queue.Count > 0)
        {
            var (cell, first) = queue.Dequeue();
            if (cell.x == 5 && cell.y == lane) return first;
            foreach (var d in Moves)
            {
                var p = cell + d;
                if (p.x < 1 || p.x > 5 || p.y < 1 || p.y > 3 || !seen.Add(p)) continue;
                if (Physics.CheckSphere(At(p, .4f), .3f)) continue;
                queue.Enqueue((p, cell == start ? p : first));
            }
        }
        return start;
    }

    static void Play(Scenario run, List<string> rows, GameObject shutter, GameObject box)
    {
        var guard = new Vector2Int(2, 2);
        int player = 2, known = 0, age = 0, aim = 0, tick = 0;
        shutter.SetActive(false);
        box.SetActive(false);
        foreach (char key in run.keys)
        {
            tick++;
            if (key == 'U') player = Math.Max(1, player - 1);
            if (key == 'D') player = Math.Min(3, player + 1);
            if (key == 'H') shutter.SetActive(!shutter.activeSelf);
            if (key == 'B' && guard != Crate) box.SetActive(!box.activeSelf);
            Physics.SyncTransforms();
            bool seen = !Physics.Linecast(At(guard, 1.5f), At(new Vector2Int(6, player), 1.5f));
            if (seen) { known = player; age = 0; }
            else if (known != 0 && ++age > 2) known = 0;
            string mode = seen ? "track" : known != 0 ? "search" : "idle";
            bool ready = seen && guard.y == known && guard.x >= 4;
            string action;
            // Priority selector. Each tick commits exactly one leaf.
            if (aim > 0 && !ready) { aim = 0; action = "cancel"; }
            else if (aim > 0) action = --aim == 0 ? "hit" : "hold";
            else if (ready) { aim = run.delay; action = "aim"; }
            else if (known != 0)
            {
                var next = Step(guard, known);
                action = next == guard ? "wait" : "move";
                guard = next;
            }
            else action = "wait";
            rows.Add($"{run.id},{tick},{key},{player},{(box.activeSelf ? 1 : 0)},{(seen ? 1 : 0)},{known},{mode},{action},{guard.x},{guard.y},{aim}");
            if (action == "hit") break;
        }
    }

    static void Probe(PlayModeStateChange change)
    {
        if (change != PlayModeStateChange.EnteredPlayMode || !SessionState.GetBool(Flag, false)) return;
        SessionState.SetBool(Flag, false);
        try
        {
            var root = Path.GetDirectoryName(Application.dataPath);
            var suite = JsonUtility.FromJson<Suite>(File.ReadAllText(Path.Combine(root, "encounters.json")));
            var shutter = new GameObject("Shutter");
            shutter.transform.position = new Vector3(5.5f, 1.5f, -2);
            shutter.AddComponent<BoxCollider>().size = new Vector3(.1f, 1, 3);
            var box = new GameObject("Crate");
            box.transform.position = At(Crate, .4f);
            box.AddComponent<BoxCollider>().size = new Vector3(.8f, .8f, .8f);
            var rows = new List<string> { "run,tick,key,player,box,seen,known,mode,action,x,y,aim" };
            foreach (var run in suite.runs) Play(run, rows, shutter, box);
            File.WriteAllLines(Path.Combine(root, "results.csv"), rows);
            Debug.Log($"GUARD Unity {Application.unityVersion} runs={suite.runs.Length} ticks={rows.Count - 1}");
            EditorApplication.Exit(0);
        }
        catch (Exception err) { Debug.LogException(err); EditorApplication.Exit(1); }
    }
}
