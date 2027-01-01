using System;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

[InitializeOnLoad]
public static class HarborStory
{
    [Serializable] class Option { public string key; }
    [Serializable] class Node { public string path, line, known, task; public Option[] choices; }
    [Serializable] class Script { public int version; public Node[] nodes; }
    [Serializable] class Save { public int version; public string path; public bool read; }

    const string Key = "HarborStory.Pending";
    static Script story;
    static Save state;
    static GameObject actor;
    static int generation, cues, checks;
    static string Root => Path.GetDirectoryName(Application.dataPath);
    static string FilePath => Path.Combine(Root, "checkpoint.json");
    static Node Current => Array.Find(story.nodes, n => n.path == state.path);

    static HarborStory() { EditorApplication.playModeStateChanged += Enter; }

    public static void Run()
    {
        EditorSceneManager.NewScene(NewSceneSetup.EmptyScene);
        SessionState.SetBool(Key, true);
        EditorApplication.EnterPlaymode();
    }

    static void Enter(PlayModeStateChange change)
    {
        if (change != PlayModeStateChange.EnteredPlayMode || !SessionState.GetBool(Key, false)) return;
        SessionState.SetBool(Key, false);
        try
        {
            story = JsonUtility.FromJson<Script>(File.ReadAllText(Path.Combine(Root, "story.json")));
            var rows = new System.Collections.Generic.List<string> { "path,read,mode,task,line,cues" };
            foreach (var path in new[] { "LL", "LDL", "LDD" })
                foreach (var read in new[] { false, true })
                    foreach (var mode in new[] { "play", "skip", "reload" })
                        rows.Add(Play(path, read, mode));
            File.WriteAllLines(Path.Combine(Root, "results.csv"), rows);
            Debug.Log($"HARBOR {Application.unityVersion} rows={rows.Count - 1} steps={checks}");
            EditorApplication.Exit(0);
        }
        catch (Exception e) { Debug.LogException(e); EditorApplication.Exit(1); }
    }

    static string Play(string path, bool read, string mode)
    {
        state = new Save { version = story.version, path = "L", read = read };
        cues = 0;
        var scene = SceneManager.CreateScene("Voyage" + generation);
        Spawn(scene);
        foreach (char key in path.Substring(1))
        {
            string from = state.path;
            if (!Commit(from, key.ToString()) || Commit(from, key.ToString()))
                throw new Exception("Expected one accepted choice");
            int ticket = ++generation;
            File.WriteAllText(FilePath, JsonUtility.ToJson(state));
            if (mode == "reload")
            {
                UnityEngine.Object.DestroyImmediate(actor);
                state = JsonUtility.FromJson<Save>(File.ReadAllText(FilePath));
                if (state.version != story.version) throw new Exception("Wrong script");
                Spawn(scene);
            }
            else if (mode == "skip") ++generation;
            else FinishBeat(ticket);
            FinishBeat(ticket); // duplicate completion or stale callback from the previous binding
            if (state.path != from + key || state.read != read || actor.name != Current.task)
                throw new Exception("Wrong checkpoint or task binding");
            checks++;
        }
        string line = state.read ? Current.known : Current.line;
        if (Current.choices.Length != 0 || cues != (mode == "play" ? path.Length - 1 : 0))
            throw new Exception("Unexpected ending or cue count");
        SceneManager.UnloadSceneAsync(scene);
        return $"{state.path},{(read ? 1 : 0)},{mode},{Current.task},{line},{cues}";
    }

    static void Spawn(Scene scene)
    {
        ++generation;
        actor = new GameObject(Current.task);
        SceneManager.MoveGameObjectToScene(actor, scene);
    }

    static bool Commit(string from, string key)
    {
        if (from != state.path || !Array.Exists(Current.choices, o => o.key == key)) return false;
        state.path += key;
        actor.name = Current.task;
        return true;
    }

    static void FinishBeat(int ticket)
    {
        if (ticket != generation) return;
        ++generation;
        ++cues;
    }
}
