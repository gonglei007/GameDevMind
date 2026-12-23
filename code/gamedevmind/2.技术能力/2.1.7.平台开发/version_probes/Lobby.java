public final class Lobby {
    public static void main(String[] names) throws ReflectiveOperationException {
        // The host supplies the name at runtime, outside the shrinker's call graph.
        Class<?> callback = Class.forName(names[0]);
        System.out.println(callback.getMethod("onReady").invoke(null));
    }
}

final class ChannelCallback {
    public static String onReady() {
        return "lobby-ready";
    }
}
