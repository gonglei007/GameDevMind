using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.LowLevel;

// Run once in a disposable Editor project. The clock and devices are synthetic.
public static class Pilot
{
    static readonly int[] Events = {40,82,105,114,233,264,404,409,413,419,627,680,800,810,911,962};
    static readonly CultureInfo Inv = CultureInfo.InvariantCulture;
    static string F(float v) => v.ToString("F6", Inv);

    static void Take(int hz, Keyboard keyboard, StreamWriter csv)
    {
        var times = new Queue<int>();
        var batch = new List<int>();
        // Separate synthetic takes by two seconds on a monotone event clock.
        double start = InputState.currentTime + (hz==30 ? 0 : hz==60 ? 2 : 4);
        using (var flash = new InputAction("Flash", InputActionType.Button, "<Keyboard>/space"))
        {
            flash.performed += ctx => {
                if (ctx.control.device != keyboard) return;
                int ms = (int)Math.Round((ctx.time-start)*1000);
                times.Enqueue(ms);
                batch.Add(ms);
            };
            flash.Enable();
            int index=0, tick=0, total=0;
            bool last=false;
            for(int frame=1;frame<=hz;frame++)
            {
                batch.Clear();
                while(index<Events.Length && Events[index]*hz<=frame*1000)
                {
                    var state = index%2==0 ? new KeyboardState(Key.Space) : new KeyboardState();
                    InputSystem.QueueStateEvent(keyboard,state,start+Events[index]/1000.0);
                    index++;
                }
                InputSystem.Update();
                total+=batch.Count;
                bool held = keyboard.spaceKey.isPressed;
                int previous=tick, until=frame*50/hz;
                var assigned = new List<string>();
                while(tick<until)
                {
                    tick++;
                    while(times.Count>0 && times.Peek()<=tick*20)
                        assigned.Add(times.Dequeue()+"@"+tick);
                }
                csv.WriteLine(string.Join(",",hz,frame,held?1:0,held&&!last?1:0,
                    previous,until,batch.Count>0?until-previous:0,string.Join("|",batch),
                    string.Join("|",assigned),times.Count));
                last=held;
            }
            if(total!=Events.Length/2 || index!=Events.Length || times.Count!=0 || last) throw new Exception("unfinished input");
        }
    }

    static void Devices(Keyboard keys, Gamepad pad, Touchscreen screen, Mouse mouse, StreamWriter csv)
    {
        int hits=0;
        using (var flash = new InputAction("Flash", InputActionType.Button,"<Keyboard>/space"))
        {
            flash.AddBinding("<Gamepad>/buttonSouth");
            flash.AddBinding("<Touchscreen>/primaryTouch/press");
            flash.ApplyBindingOverride(0,"<Keyboard>/e");
            flash.performed += ctx => {
                var device=ctx.control.device;
                if(device==keys || device==pad || device==screen) hits++;
            };
            flash.Enable();
            void Flush(string label)
            {
                InputSystem.Update();
                csv.WriteLine(label+","+hits);
                hits=0;
            }
            foreach(var key in new[]{Key.Space, Key.E})
            {
                InputSystem.QueueStateEvent(keys,new KeyboardState(key),InputState.currentTime+6);
                InputSystem.QueueStateEvent(keys,new KeyboardState(),InputState.currentTime+6);
                Flush(key.ToString());
            }
            InputSystem.QueueStateEvent(pad,new GamepadState().WithButton(GamepadButton.South));
            InputSystem.QueueStateEvent(pad,new GamepadState());
            Flush("South");
            foreach(var phase in new[]{UnityEngine.InputSystem.TouchPhase.Began,UnityEngine.InputSystem.TouchPhase.Ended})
            {
                InputSystem.QueueStateEvent(screen,new TouchState { touchId=1,phase=phase,position=new Vector2(20,30) });
                Flush(phase.ToString());
            }
        }
        InputSystem.QueueStateEvent(mouse,new MouseState {delta=new Vector2(9,0)});
        InputSystem.QueueStateEvent(mouse,new MouseState {delta=new Vector2(15,0)});
        InputSystem.Update();
        csv.WriteLine("Mouse,"+F(mouse.delta.x.ReadValue()));
        InputSystem.Update();
        csv.WriteLine("Idle,"+F(mouse.delta.x.ReadValue()));

        var avatar = new GameObject("Pilot");
        var controller = avatar.AddComponent<CharacterController>();
        controller.minMoveDistance=0;
        void Walk(string name,Vector2 move)
        {
            Vector3 before=avatar.transform.position;
            for(int i=0;i<50;i++) controller.Move(new Vector3(move.x,0,move.y)*.08f);
            var d=avatar.transform.position-before;
            csv.WriteLine(name+","+F(d.magnitude));
        }
        try
        {
            foreach(var v in new[]{new Vector2(.09f,.12f),new Vector2(.36f,.48f),Vector2.one})
            {
                InputSystem.QueueStateEvent(pad,new GamepadState {leftStick=v});
                InputSystem.Update();
                var move=pad.leftStick.ReadValue();
                string name=v.x<.1f?"Drift":v.x<.5f?"Half":"Full";
                csv.WriteLine(name+"X,"+F(move.x));
                csv.WriteLine(name+"Y,"+F(move.y));
                Walk(name,move);
            }
            Walk("Diagonal",Vector2.one);
            Walk("Clamped",Vector2.ClampMagnitude(Vector2.one,1));
        }
        finally { UnityEngine.Object.DestroyImmediate(avatar); }
    }

    public static void Run()
    {
        EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
        SessionState.SetBool("Harbor.Capture",true);
        EditorApplication.EnterPlaymode();
    }

    [InitializeOnLoadMethod]
    static void Register()
    {
        EditorApplication.playModeStateChanged += state => {
            if(state!=PlayModeStateChange.EnteredPlayMode || !SessionState.GetBool("Harbor.Capture",false)) return;
            SessionState.EraseBool("Harbor.Capture");
            EditorApplication.delayCall += () => {
                try { Record(); EditorApplication.Exit(0); }
                catch(Exception ex) { Debug.LogException(ex); EditorApplication.Exit(1); }
            };
        };
    }

    static void Record()
    {
        if(!Application.isPlaying) throw new Exception("Play Mode required");
        // No focused Game view in batch mode. Confine this policy to the disposable test project.
        InputSystem.settings.backgroundBehavior=InputSettings.BackgroundBehavior.IgnoreFocus;
        InputSystem.settings.editorInputBehaviorInPlayMode=InputSettings.EditorInputBehaviorInPlayMode.AllDeviceInputAlwaysGoesToGameView;
        InputSystem.settings.updateMode=InputSettings.UpdateMode.ProcessEventsManually;
        InputSystem.settings.defaultDeadzoneMin=.2f;
        InputSystem.settings.defaultDeadzoneMax=1;
        var keys=InputSystem.AddDevice<Keyboard>();
        var pad=InputSystem.AddDevice<Gamepad>();
        var screen=InputSystem.AddDevice<Touchscreen>();
        var mouse=InputSystem.AddDevice<Mouse>();
        var dir=Path.GetFullPath(Path.Combine(Application.dataPath,"../records"));
        Directory.CreateDirectory(dir);
        try
        {
            using(var csv=new StreamWriter(Path.Combine(dir,"track.csv")))
            {
                csv.WriteLine("hz,frame,held,rise,previous,until,copies,pressed,assigned,pending");
                foreach(int hz in new[]{30,60,120}) Take(hz,keys,csv);
            }
            using(var csv=new StreamWriter(Path.Combine(dir,"devices.csv")))
            {
                csv.WriteLine("sample,value");
                Devices(keys,pad,screen,mouse,csv);
            }
            Debug.Log("PILOT PlayMode "+Application.unityVersion+" InputSystem "+InputSystem.version);
        }
        finally
        {
            foreach(var device in new InputDevice[]{keys,pad,screen,mouse})
                InputSystem.RemoveDevice(device);
        }
    }
}
