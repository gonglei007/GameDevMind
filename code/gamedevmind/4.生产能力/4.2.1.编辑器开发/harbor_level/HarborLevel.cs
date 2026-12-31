using System;
using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

[InitializeOnLoad]
public static class HarborLevel
{
    [Serializable] class Profile { public string id; public float gap; public bool curtain; }
    [Serializable] class Map { public string[] grid; public float radius; public Profile[] profiles; }
    const string Flag = "HarborLevel.Pending";
    static readonly Vector2Int[] Moves = { Vector2Int.up, Vector2Int.down, Vector2Int.left, Vector2Int.right };
    static Map map;
    static Vector2Int start, fork, gate, lamp, port;

    static HarborLevel() { EditorApplication.playModeStateChanged += RunProbes; }

    public static void Run()
    {
        EditorSceneManager.NewScene(NewSceneSetup.EmptyScene);
        SessionState.SetBool(Flag, true);
        EditorApplication.EnterPlaymode();
    }

    static Vector3 At(Vector2Int p, float y = .5f) => new Vector3(p.x, y, -p.y);

    static void Box(Vector3 center, Vector3 size)
    {
        var go = new GameObject("Block");
        go.transform.position = center;
        go.AddComponent<BoxCollider>().size = size;
    }

    static bool CanMove(Vector2Int a, Vector2Int b)
    {
        var from = At(a);
        var to = At(b);
        return !Physics.CheckSphere(from, map.radius) && !Physics.CheckSphere(to, map.radius)
            && !Physics.SphereCast(from, map.radius, to - from, out _, 1f);
    }

    static int Solve()
    {
        var queue = new Queue<(Vector2Int p, bool lit, int steps)>();
        var seen = new HashSet<(Vector2Int, bool)> { (start, false) };
        queue.Enqueue((start, false, 0));
        while (queue.Count > 0)
        {
            var state = queue.Dequeue();
            if (state.p == port && state.lit) return state.steps;
            foreach (var delta in Moves)
            {
                var next = state.p + delta;
                if (next.x < 0 || next.x >= map.grid[0].Length || next.y < 0 || next.y >= map.grid.Length)
                    continue;
                bool lit = state.lit || next == lamp;
                if (CanMove(state.p, next) && seen.Add((next, lit)))
                    queue.Enqueue((next, lit, state.steps + 1));
            }
        }
        return -1;
    }

    static void RunProbes(PlayModeStateChange change)
    {
        if (change != PlayModeStateChange.EnteredPlayMode || !SessionState.GetBool(Flag, false)) return;
        SessionState.SetBool(Flag, false);
        try
        {
            var root = Path.GetDirectoryName(Application.dataPath);
            map = JsonUtility.FromJson<Map>(File.ReadAllText(Path.Combine(root, "level.json")));
            for (int y = 0; y < map.grid.Length; ++y)
            for (int x = 0; x < map.grid[y].Length; ++x)
            {
                var p = new Vector2Int(x, y);
                switch (map.grid[y][x])
                {
                    case '#': Box(At(p, 1), new Vector3(1, 2, 1)); break;
                    case 'S': start = p; break;
                    case 'G': port = p; break;
                    case 'B': lamp = p; break;
                    case 'F': fork = p; break;
                    case 'X': gate = p; break;
                }
            }
            var rows = new List<string> { "profile,pass,visible,steps" };
            foreach (var profile in map.profiles)
            {
                float width = (1 - profile.gap) / 2;
                var barriers = new List<GameObject>();
                foreach (int sign in new[] { -1, 1 })
                {
                    var pillar = new GameObject("Pillar");
                    pillar.transform.position = At(gate) + Vector3.right * (sign * (1 - width) / 2);
                    pillar.AddComponent<BoxCollider>().size = new Vector3(width, 1, 1);
                    barriers.Add(pillar);
                }
                if (profile.curtain)
                {
                    var screen = new GameObject("Curtain");
                    screen.transform.position = At(gate, 1.6f);
                    screen.AddComponent<BoxCollider>().size = new Vector3(1, .6f, .1f);
                    barriers.Add(screen);
                }
                Physics.SyncTransforms();
                bool pass = CanMove(fork, gate) && CanMove(gate, lamp);
                bool visible = !Physics.Linecast(At(fork, 1.6f), At(lamp, 1.6f));
                string row = $"{profile.id},{(pass ? 1 : 0)},{(visible ? 1 : 0)},{Solve()}";
                Debug.Log("TIDE " + row);
                rows.Add(row);
                foreach (var obj in barriers) obj.SetActive(false);
            }
            File.WriteAllLines(Path.Combine(root, "results.csv"), rows);
            Debug.Log($"TIDE Unity {Application.unityVersion} profiles={map.profiles.Length}");
            EditorApplication.Exit(0);
        }
        catch (Exception err) { Debug.LogException(err); EditorApplication.Exit(1); }
    }
}
