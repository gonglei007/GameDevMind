using System;
using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

[InitializeOnLoad]
public static class BeaconProbe
{
    const string Pending = "BeaconProbe.Start";
    static readonly List<string> rows = new List<string>();
    static BeaconProbe() { EditorApplication.playModeStateChanged += OnChange; }

    public static void Run()
    {
        EditorSceneManager.NewScene(NewSceneSetup.EmptyScene);
        SessionState.SetBool(Pending, true);
        EditorApplication.EnterPlaymode();
    }

    // One copy per attempt. An unaffordable order leaves the state untouched.
    struct Boat
    {
        public int leg, oil, bank;
        public string Step(char action, string route, int reef)
        {
            char stop = route[leg];
            int cost = action == 'D' ? 1 : stop == 'R' ? 3 : 2;
            if (cost > oil) return "refused";
            oil -= cost;
            if (action == 'L') bank += stop == 'R' ? reef : stop == 'W' ? 2 : 3;
            leg++;
            if (leg == route.Length) return "home";
            return oil == 0 ? "sunk" : "sailing";
        }
    }

    static void Walk(string map, string route, int fuel, int reef, int goal, string path, Boat boat)
    {
        foreach (char key in "DL")
        {
            var next = boat;
            string status = next.Step(key, route, reef);
            int score = status == "home" ? next.bank : 0;
            int pass = score >= goal ? 1 : 0;
            string keys = path + key;
            rows.Add($"{map},{fuel},{reef},{goal},{keys},{status},{next.leg},{next.oil},{next.bank},{score},{pass}");
            if (status == "sailing") Walk(map, route, fuel, reef, goal, keys, next);
        }
    }

    static void OnChange(PlayModeStateChange change)
    {
        if (change != PlayModeStateChange.EnteredPlayMode || !SessionState.GetBool(Pending, false)) return;
        SessionState.EraseBool(Pending);
        try
        {
            if (!Application.isPlaying) throw new InvalidOperationException("Play Mode required");
            rows.Clear();
            rows.Add("map,fuel,reef,goal,keys,status,leg,oil,bank,score,pass");
            Walk("dock", "WE", 3, 0, 3, "", new Boat { oil=3 });
            foreach (int reef in new[] { 4, 5, 6 })
                Walk("bay", "WRE", 5, reef, 5, "", new Boat { oil=5 });
            Walk("cape", "RWE", 5, 4, 5, "", new Boat { oil=5 });
            File.WriteAllLines(Path.Combine(Path.GetDirectoryName(Application.dataPath), "beacon.csv"), rows);
            Debug.Log($"BEACON PlayMode {Application.unityVersion} {Application.platform} rows={rows.Count-1}");
            EditorApplication.Exit(0);
        }
        catch (Exception error) { Debug.LogException(error); EditorApplication.Exit(1); }
    }
}
