// Isolated Unity 2022.3 Editor play-mode measurement. No microphone or system capture.
using System;
using System.IO;
using System.Text;
using System.Globalization;
using Unity.Collections;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

[InitializeOnLoad]
public static class HarborAudio
{
    const string Flag = "HarborAudio.Pending";
    static readonly string[] Cases = { "center", "left", "right", "far", "duck", "restore", "stop" };
    static AudioSource source;
    static readonly StringBuilder Table = new StringBuilder("stage,frames,left_rms,right_rms,peak\n");
    static int tick;
    static bool recording;

    static HarborAudio()
    {
        EditorApplication.playModeStateChanged += OnState;
    }

    public static void Run()
    {
        EditorSceneManager.NewScene(NewSceneSetup.EmptyScene);
        SessionState.SetBool(Flag, true);
        EditorApplication.EnterPlaymode();
    }

    static void OnState(PlayModeStateChange change)
    {
        if (!SessionState.GetBool(Flag, false) || change != PlayModeStateChange.EnteredPlayMode) return;
        SessionState.SetBool(Flag, false);
        try {
            var cfg = AudioSettings.GetConfiguration();
            Debug.Log($"HARBOR {Application.unityVersion} {cfg.sampleRate} Hz {cfg.speakerMode} dsp={cfg.dspBufferSize}");
            if (cfg.speakerMode != AudioSpeakerMode.Stereo) throw new Exception("Expected stereo");
            Time.captureFramerate = 50;
            recording = AudioRenderer.Start();
            if (!recording) throw new Exception("AudioRenderer.Start failed");
            new GameObject("Listener").AddComponent<AudioListener>();
            source = new GameObject("Probe").AddComponent<AudioSource>();
            var clip = AudioClip.Create("375Hz measurement", cfg.sampleRate, 1, cfg.sampleRate, false);
            var data = new float[cfg.sampleRate];
            for (int i = 0; i < data.Length; ++i)
                data[i] = .125f * (float)Math.Sin(2 * Math.PI * 375 * i / data.Length);
            if (!clip.SetData(data, 0)) throw new Exception("clip write failed");
            source.clip = clip;
            source.loop = true;
            source.dopplerLevel = 0;
            source.rolloffMode = AudioRolloffMode.Linear;
            source.minDistance = 1;
            source.maxDistance = 11;
            source.Play();
            EditorApplication.update += Sample;
        } catch (Exception e) { Finish(e); }
    }

    static void Configure(string key)
    {
        source.spatialBlend = key == "left" || key == "right" || key == "far" ? 1 : 0;
        source.transform.position = key == "left" ? Vector3.left : Vector3.right * (key == "far" ? 6 : 1);
        source.volume = key == "duck" ? .25f : 1;
        if (key == "stop") source.Stop();
    }

    static double l, r, peak;
    static int samples;
    static void Sample()
    {
        try {
            string key = Cases[tick / 40];
            int step = tick % 40;
            if (step == 0) {
                Configure(key);
                l = r = peak = 0;
                samples = 0;
            }
            int frames = AudioRenderer.GetSampleCountForCaptureFrame();
            using (var buffer = new NativeArray<float>(frames * 2, Allocator.Temp)) {
                if (!AudioRenderer.Render(buffer)) throw new Exception("Render failed");
                if (step >= 20) {
                    samples += frames;
                    for (int i = 0; i < buffer.Length; i += 2) {
                        double a = buffer[i], b = buffer[i + 1];
                        l += a * a;
                        r += b * b;
                        peak = Math.Max(peak, Math.Max(Math.Abs(a), Math.Abs(b)));
                    }
                }
            }
            if (step == 39) {
                if (samples == 0) throw new Exception("No samples");
                string row = string.Format(CultureInfo.InvariantCulture, "{0},{1},{2:F8},{3:F8},{4:F8}",
                    key, samples, Math.Sqrt(l / samples), Math.Sqrt(r / samples), peak);
                Table.Append(row).Append('\n');
                Debug.Log("HARBOR " + row);
            }
            if (++tick == Cases.Length * 40) {
                File.WriteAllText(Path.Combine(Application.dataPath, "../levels.csv"), Table.ToString());
                Finish(null);
            }
        } catch (Exception e) { Finish(e); }
    }

    static void Finish(Exception error)
    {
        EditorApplication.update -= Sample;
        if (source != null) source.Stop();
        if (recording) AudioRenderer.Stop();
        Time.captureFramerate = 0;
        if (error != null) Debug.LogException(error);
        EditorApplication.Exit(error == null ? 0 : 1);
    }
}
