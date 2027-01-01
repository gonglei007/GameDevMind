using System;
using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;

[InitializeOnLoad]
public static class HarborUI
{
    const string Key = "HarborUI.Pending";
    static readonly List<string> Rows = new List<string> { "stage,hit,focus,launches,cancels" };
    static EventSystem events;
    static GraphicRaycaster raycaster;
    static Button launch, cancel;
    static CanvasGroup modal;
    static int launches, cancels, step;

    static HarborUI() { EditorApplication.playModeStateChanged += Enter; }

    public static void Run()
    {
        EditorSceneManager.NewScene(NewSceneSetup.EmptyScene);
        SessionState.SetBool(Key, true);
        EditorApplication.EnterPlaymode();
    }

    static Button Control(string name)
    {
        var go = new GameObject(name, typeof(RectTransform), typeof(Image), typeof(Button));
        go.transform.SetParent(raycaster.transform, false);
        var rect = (RectTransform)go.transform;
        rect.anchorMin = Vector2.zero;
        rect.anchorMax = Vector2.one;
        rect.offsetMin = rect.offsetMax = Vector2.zero;
        return go.GetComponent<Button>();
    }

    static void Enter(PlayModeStateChange state)
    {
        if (state != PlayModeStateChange.EnteredPlayMode || !SessionState.GetBool(Key, false)) return;
        SessionState.SetBool(Key, false);
        try
        {
            events = new GameObject("Events").AddComponent<EventSystem>();
            var canvas = new GameObject("Root", typeof(Canvas)).GetComponent<Canvas>();
            canvas.renderMode = RenderMode.ScreenSpaceOverlay;
            raycaster = canvas.gameObject.AddComponent<GraphicRaycaster>();
            launch = Control("Launch");
            cancel = Control("Cancel");
            modal = cancel.gameObject.AddComponent<CanvasGroup>();
            launch.onClick.AddListener(() => launches++);
            cancel.onClick.AddListener(() => cancels++);
            Show(false);
            EditorApplication.update += Tick;
        }
        catch (Exception error) { Finish(error); }
    }

    static void Show(bool visible)
    {
        modal.gameObject.SetActive(visible);
        launch.interactable = !visible;
        events.SetSelectedGameObject((visible ? cancel : launch).gameObject);
    }

    static void Probe(string stage, Button top, int a, int b)
    {
        Canvas.ForceUpdateCanvases();
        var pointer = new PointerEventData(events) {
            position = new Vector2(Screen.width * .5f, Screen.height * .5f)
        };
        var hits = new List<RaycastResult>();
        raycaster.Raycast(pointer, hits);
        if (hits.Count == 0) throw new Exception(stage + " no hit");
        var target = hits[0].gameObject;
        ExecuteEvents.Execute(target, pointer, ExecuteEvents.pointerClickHandler);
        var focus = events.currentSelectedGameObject;
        string row = $"{stage},{target.name},{focus?.name},{launches},{cancels}";
        Debug.Log("HARBOR " + row);
        if (target != top.gameObject || focus != top.gameObject || launches != a || cancels != b)
            throw new Exception(row);
        Rows.Add(row);
    }

    static void Tick()
    {
        try
        {
            switch (++step)
            {
                case 6:
                    Probe("base", launch, 1, 0);
                    Show(true);
                    break;
                case 12:
                    Probe("open", cancel, 1, 1);
                    // Deliberately keep the hit surface during the closing transition.
                    modal.alpha = 0;
                    modal.interactable = false;
                    break;
                case 18:
                    Probe("fading", cancel, 1, 1);
                    Show(false);
                    break;
                case 24:
                    Probe("returned", launch, 2, 1);
                    File.WriteAllLines(Path.Combine(Application.dataPath, "../hits.csv"), Rows);
                    Finish(null);
                    break;
            }
        }
        catch (Exception error) { Finish(error); }
    }

    static void Finish(Exception error)
    {
        EditorApplication.update -= Tick;
        if (error != null) Debug.LogException(error);
        EditorApplication.Exit(error == null ? 0 : 1);
    }
}
