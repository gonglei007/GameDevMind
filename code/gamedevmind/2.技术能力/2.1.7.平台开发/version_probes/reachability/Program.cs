using System;
using System.Runtime.CompilerServices;

internal sealed class Panel
{
    private Panel? peer;
    private static event Action? Refresh;
    private static int calls;

    private void Draw()
    {
        if (peer?.peer != this) throw new InvalidOperationException("Broken cycle");
        calls++;
    }

    // Keep the creating frame and any temporary strong references out of the collection.
    [MethodImpl(MethodImplOptions.NoInlining)]
    private static WeakReference CreateCycle(bool subscribe)
    {
        var first = new Panel();
        first.peer = new Panel { peer = first };
        if (subscribe) Refresh += first.Draw;
        return new WeakReference(first.peer);
    }

    [MethodImpl(MethodImplOptions.NoInlining)]
    private static void RefreshAndUnsubscribe()
    {
        Refresh?.Invoke();
        if (Refresh?.Target is not Panel owner) throw new InvalidOperationException("No listener");
        Refresh -= owner.Draw;
    }

    private static void Expect(WeakReference reference, bool alive)
    {
        GC.Collect(GC.MaxGeneration, GCCollectionMode.Forced, blocking: true);
        if (reference.IsAlive != alive) throw new InvalidOperationException($"Expected alive={alive}");
    }

    public static void Main()
    {
        Expect(CreateCycle(false), false);
        var held = CreateCycle(true);
        Expect(held, true);
        RefreshAndUnsubscribe();
        if (calls != 1) throw new InvalidOperationException("Expected one refresh");
        Expect(held, false);
        if (Refresh != null) throw new InvalidOperationException("Unexpected subscription");
        Console.WriteLine($".NET {Environment.Version}: cycle collected, rooted cycle retained, unsubscribed cycle collected");
    }
}
