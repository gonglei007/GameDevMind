// Unity 2022.3, Built-in RP. Run only in the disposable project created by render.py.
using System;
using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

public static class HarborCapture
{
    static readonly List<Vector3> Vertices = new List<Vector3>();
    static readonly List<Color> Colors = new List<Color>();
    static readonly List<int> Indices = new List<int>();
    const int Dark = 0x152e39, Stone = 0xe3d6b4, Amber = 0xffdf73, Slate = 0x315461;
    static System.Random rng;
    static float Rand(float lo, float hi) => lo + (hi - lo) * (float)rng.NextDouble();
    static Color Tint(int hex, float light = 1)
    {
        return new Color((hex >> 16) * light / 255, ((hex >> 8) & 255) * light / 255,
                         (hex & 255) * light / 255, 1);
    }

    // Independent faces allow different values on adjacent planes.
    static void Tri(Vector3 a, Vector3 b, Vector3 c, Color color)
    {
        foreach (var p in new[] {a, b, c}) {
            Indices.Add(Vertices.Count);
            Vertices.Add(p);
            Colors.Add(color);
        }
    }

    // Closed tapered prism. Top and base each use a centre fan.
    static void Form(float x, float y, float z, float radius, float top, float height,
                     int color, int sides = 8, float depth = 1, float yaw = 0, float shade = .22f)
    {
        var bottom = new Vector3(x, y, z);
        var end = bottom + Vector3.up * height;
        Vector3 Radial(int i) {
            float a = (i + .5f) * Mathf.PI * 2 / sides;
            return Quaternion.Euler(0, yaw, 0) * new Vector3(Mathf.Sin(a), 0, Mathf.Cos(a) * depth);
        }
        for (int i = 0; i < sides; i++) {
            var u = Radial(i);
            var v = Radial(i + 1);
            var a = bottom + u * radius;
            var b = bottom + v * radius;
            var c = end + v * top;
            var d = end + u * top;
            var normal = Vector3.Cross(b - a, d - a).normalized;
            float factor = Mathf.Clamp01(Vector3.Dot(normal, new Vector3(-.85f, .4f, -.25f)));
            var paint = Tint(color, 1 - shade * (1 - factor));
            Tri(a, b, d, paint);
            Tri(d, b, c, paint);
            Tri(end, d, c, Tint(color));
            Tri(bottom, b, a, Tint(color, .6f));
        }
    }

    static void Background(bool busy)
    {
        Form(0, -.22f, 0, 55, 55, .22f, 0x447781);
        for (int i = 0; i < 390; i++)
            Form(Rand(-9, 9), .002f, Rand(-9, 9), .01f, Rand(.06f, .56f), .003f,
                 i % 3 == 0 ? 0x588993 : 0x3d707c, 4, .12f);
        for (int i = 0; i < 24; i++)
            Form(Rand(-13, 13), 0, Rand(10, 13), Rand(2, 4), .25f, Rand(1.6f, 4.6f),
                 i % 2 == 0 ? 0x86a6b2 : 0x96b5bc, 6, 1, i * 13, .08f);
        for (int i = 0; i < 10; i++) {
            float x = -7.5f + i * .8f;
            float h = Rand(.65f, 1.4f);
            Form(x, 0, 7, .53f, .53f, h, 0x6d929c, 4, 1, 0, .1f);
            Form(x, h, 7, .65f, .08f, .45f, 0x557782, 4);
            for (int j = -1; j <= 1; j += 2)
                Form(x + .16f * j, h - .36f, 6.61f, .115f, .115f, .24f,
                     busy ? Amber : 0x93b4b9, 4, .16f, 0, 0);
        }
        for (int i = 0; i < 14; i++)
            Form(Rand(-9, -6), 0, Rand(2, 5), Rand(.8f, 1.6f), .32f, Rand(.4f, 3.4f), Slate, 5, 1, i * 13);
    }

    static void Tower(bool lit, bool low)
    {
        const float x = 3.65f, z = 2;
        Form(x, 0, z, 3.1f, 3.1f, .013f, 0xa3c9c4, 12, .65f);
        Form(x, 0, z, 2.8f, 1.45f, .68f, Slate, 9, .63f, 0, .48f);
        for (int i = 0; i < 25; i++) {
            float a = i * 2.4f;
            Form(x + Mathf.Sin(a) * 2.25f, 0, z + 1.22f * Mathf.Cos(a),
                 Rand(.34f, .9f), Rand(.12f, .4f), Rand(.14f, .8f), i % 2 == 0 ? Slate : 0x406473, 5, .8f, i * 41, .45f);
        }
        int n = low ? 6 : 8;
        Form(x, .6f, z, 1.06f, .74f, 2.25f, Stone, n, 1, 0, .42f);
        Form(x, .64f, z - .97f, .26f, .26f, .86f, Dark, 4, .6f);
        Form(x, 2.85f, z, .95f, .95f, .18f, Dark, n);
        Form(x, 3.03f, z, .78f, .78f, .68f, lit ? Amber : 0x5e8490, n, 1, 0, 0);
        if (!low)
            for (int i = -1; i <= 1; i += 2)
                Form(x + i * .31f, 3.03f, z - .72f, .035f, .035f, .68f, Dark, 4);
        Form(x, 3.71f, z, 1.02f, 1.02f, .13f, Dark, n);
        Form(x, 3.84f, z, 1.04f, .09f, .72f, 0x277277, n, 1, 0, .51f);
        Form(x, 4.56f, z, .085f, .02f, .32f, Dark, 6);
        if (lit && !low)
            for (int i = 0; i < 16; i++)
                Form(x + Rand(-.32f, .32f), .01f, -i * .28f - .12f,
                     .01f, Rand(.16f, .77f), .009f, i % 2 == 0 ? 0xc3aa69 : 0x969469, 4, .19f);
    }

    static void Pilot()
    {
        const float x = -3.3f, z = -3;
        Form(x, 0, z, 1.75f, 1.75f, .015f, 0x94bbba, 12, .53f, -38);
        Form(x, 0, z, 1.38f, 1.92f, .44f, 0x855442, 8, .38f, -38, .5f);
        Form(x, .44f, z, 1.95f, 1.95f, .09f, 0xc18657, 8, .38f, -38);
        Form(x, .53f, z, 1.77f, 1.77f, .01f, 0x453b36, 8, .34f, -38);
        foreach (int side in new[] {-1, 1})
            Form(x + side * .18f, .54f, z, .115f, .17f, .66f, Dark, 6);
        Form(x, 1.1f, z, .58f, .22f, .96f, 0xeb6a2f, 7, .76f, 8, .38f);
        Form(x, 1.76f, z, .48f, .17f, .36f, 0xff8a44, 7, .78f, 8, .32f);
        Form(x, 2.06f, z, .185f, .23f, .29f, 0x442f29);
        Form(x, 2.29f, z, .55f, .09f, .27f, Dark, 12);
        // A pole held to the right, clear of the coat.
        Vector3 grip = new Vector3(x + .43f, 1.76f, z);
        Vector3 foot = new Vector3(x + 1.16f, 0, z - .91f);
        Vector3 edge = Vector3.right * .047f;
        Tri(grip - edge, foot - edge, grip + edge, Tint(0x532f23));
        Tri(grip + edge, foot - edge, foot + edge, Tint(0x532f23));
        Form(grip.x, grip.y - .22f, grip.z, .125f, .09f, .21f, Dark);
    }

    static void Shot(string folder, string name, bool lit, bool busy, bool low)
    {
        Vertices.Clear(); Colors.Clear(); Indices.Clear();
        rng = new System.Random(17);
        Background(busy);
        Tower(lit, low);
        Pilot();
        var mesh = new Mesh {name = "Harbor"};
        mesh.SetVertices(Vertices);
        mesh.SetColors(Colors);
        mesh.SetTriangles(Indices, 0);
        var scene = new GameObject("Harbor");
        scene.AddComponent<MeshFilter>().sharedMesh = mesh;
        var material = new Material(Shader.Find("Harbor/Facets"));
        scene.AddComponent<MeshRenderer>().sharedMaterial = material;
        var camera = new GameObject("Camera").AddComponent<Camera>();
        camera.orthographic = true;
        camera.orthographicSize = 4.5f;
        camera.transform.rotation = Quaternion.Euler(21, 0, 0);
        camera.transform.position = Vector3.up * 1.7f - camera.transform.forward * 24;
        camera.clearFlags = CameraClearFlags.SolidColor;
        camera.backgroundColor = Tint(0xaac5cf);
        camera.allowHDR = false;
        int h = low ? 270 : 540;
        var target = new RenderTexture(h * 16 / 9, h, 24, RenderTextureFormat.ARGB32);
        var image = new Texture2D(target.width, h, TextureFormat.RGB24, false);
        var prev = RenderTexture.active;
        try {
            camera.targetTexture = target;
            camera.Render();
            RenderTexture.active = target;
            image.ReadPixels(new Rect(0, 0, target.width, h), 0, 0);
            image.Apply();
            File.WriteAllBytes(Path.Combine(folder, name + ".png"), image.EncodeToPNG());
            Debug.Log($"HARBOR {name} {target.width}x{h} triangles={Indices.Count / 3}");
        } finally {
            camera.targetTexture = null;
            RenderTexture.active = prev;
            target.Release();
            foreach (var o in new UnityEngine.Object[] {camera.gameObject, scene, material, mesh, target, image})
                UnityEngine.Object.DestroyImmediate(o);
        }
    }

    public static void Run()
    {
        EditorSceneManager.NewScene(NewSceneSetup.EmptyScene);
        string folder = Path.GetFullPath(Path.Combine(Application.dataPath, "../frames"));
        Directory.CreateDirectory(folder);
        Debug.Log($"HARBOR {Application.unityVersion} {SystemInfo.graphicsDeviceName} {SystemInfo.graphicsDeviceType} {QualitySettings.activeColorSpace}");
        Shot(folder, "unlit", false, false, false);
        Shot(folder, "busy", true, true, false);
        Shot(folder, "lit", true, false, false);
        Shot(folder, "low", true, false, true);
    }
}
