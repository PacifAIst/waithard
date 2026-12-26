package io.github.pacifaist.waithard;

import java.io.IOException;
import java.io.InputStream;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.util.List;
import java.util.Objects;
import java.util.stream.Collectors;
import java.util.stream.Stream;

/** Tests the parts of the app that know nothing about Android. build.sh runs it before every build. */
public final class Checks {
    private static int count;

    private static void same(Object real, Object expected) {
        count++;
        if (!Objects.equals(real, expected)) throw new AssertionError("got " + real + ", expected " + expected);
    }

    public static void main(String[] arguments) throws IOException {
        links();
        names();
        page(Paths.get(arguments[0]));
        System.out.println(count + " checks passed");
    }

    private static void links() {
        String server = "waithard.com", link = "https://waithard.com/#KRM4T9XWP";
        same(Link.code(link, server), "KRM4T9XWP");
        same(Link.code("Come in: https://waithard.com/#krm-4t9-xwp now!", server), "KRM4T9XWP");
        same(Link.code("(https://WaitHard.com#KRM4T9XWP).", server), "KRM4T9XWP");
        same(Link.code("See https://example.org/page#top and\n" + link, server), "KRM4T9XWP");
        for (String wrong : new String[] {null, "", "hello", "KRM-4T9-XWP", "https://waithard.com/", "http://waithard.com/#KRM4T9XWP",
            "https://waithard.com.example.org/#KRM4T9XWP", "https://me@waithard.com/#KRM4T9XWP", "https://waithard.com/x/#KRM4T9XWP",
            "https://waithard.com/#KRM4T9XW", "https://waithard.com/#KRM4T9XWPP"}) {
            same(Link.code(wrong, server), null);
        }
        same(Link.address(server, null), "https://waithard.com/");
        same(Link.address(server, "KRM4T9XWP"), link);
    }

    private static void names() {
        same(Site.name("/"), "index.html");
        same(Site.name(""), "index.html");
        same(Site.name(null), "index.html");
        same(Site.name("/game.js"), "game.js");
        same(Site.name("/fonts/a-b_c.woff2"), "fonts/a-b_c.woff2");
        for (String wrong : new String[] {"/../secret", "/a/../b", "//a", "/a//b", "/_headers", "/.git", "/a/.b", "/a/", "x", "/a b", "/a%20b"}) {
            same(Site.name(wrong), null);
        }
    }

    /** Everything that the page needs is there, and says what it is. */
    private static void page(Path folder) throws IOException {
        Site site = new Site(name -> Files.newInputStream(folder.resolve(name)));
        same(site.headers.get("Content-Security-Policy").startsWith("default-src 'none'"), true);
        same(site.headers.get("X-Content-Type-Options"), "nosniff");
        same(site.headers.containsKey("Strict-Transport-Security"), false);
        List<Path> files;
        try (Stream<Path> all = Files.walk(folder)) {
            files = all.filter(Files::isRegularFile).collect(Collectors.toList());
        }
        for (Path file : files) {
            String name = folder.relativize(file).toString().replace('\\', '/');
            if (name.equals("_headers") || name.startsWith(".")) continue;
            same(Site.name("/" + name), name);
            same(name + " " + (Site.kind(name).equals("text/plain") == name.endsWith(".txt")), name + " true");
            try (InputStream content = site.open(name)) {
                same(content != null, true);
            }
        }
        same(site.open("nothing.js"), null);
        same(site.open(null), null);
        same(Site.kind("hatch_net_bg.wasm"), "application/wasm");
        same(Site.isText("text/javascript") && !Site.isText("application/wasm"), true);
    }
}
