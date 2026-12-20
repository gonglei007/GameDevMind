using System;

sealed class Feed
{
    public event Action? Update;
    public void Emit() => Update?.Invoke();
}

// Events and completions run serially on the UI thread in this sample.
sealed class Panel(Feed feed)
{
    private object? session;
    public int? Score { get; private set; }
    public int Events { get; private set; }
    private void OnUpdate() => Events++;

    public Action<int> Open()
    {
        Close();
        var ticket = new object();
        session = ticket;
        feed.Update += OnUpdate;
        return score => { if (session == ticket) Score = score; };
    }

    public void Close()
    {
        session = null;
        Score = null;
        feed.Update -= OnUpdate;
    }
}

static class Program
{
    static void Check(bool ok)
    {
        if (!ok) throw new InvalidOperationException("Panel lifetime");
    }

    static void Main()
    {
        var feed = new Feed();
        var panel = new Panel(feed);
        var old = panel.Open();
        var current = panel.Open();
        feed.Emit();
        Check(panel.Events == 1);
        current(8);
        old(80);
        Check(panel.Score == 8);
        panel.Close();
        panel.Close();
        current(9);
        feed.Emit();
        Check(panel.Score == null && panel.Events == 1);
        panel.Open()(12);
        feed.Emit();
        Check(panel.Score == 12 && panel.Events == 2);
        Console.WriteLine("panel 4 passed: 8 closed 12 events=2");
    }
}
