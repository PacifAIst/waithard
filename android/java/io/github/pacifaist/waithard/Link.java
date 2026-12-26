package io.github.pacifaist.waithard;

import java.util.Locale;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/** The links that lead to a friend. This class knows nothing about Android, so that it can be tested anywhere. */
final class Link {
    /** Nine letters, as net.ts makes them. The page finds out by itself whether they are the right ones. */
    private static final Pattern LINK = Pattern.compile("https://([^\\s/?#<>\"]+)/?#([A-Za-z0-9]{3}-?[A-Za-z0-9]{3}-?[A-Za-z0-9]{3})(?![A-Za-z0-9-])");

    private Link() { }

    /** Finds the code in the first link to our server. Returns null if there is none. */
    static String code(String text, String server) {
        if (text == null) return null;
        Matcher found = LINK.matcher(text);
        while (found.find()) {
            if (found.group(1).toLowerCase(Locale.ROOT).equals(server)) return found.group(2).replace("-", "").toUpperCase(Locale.ROOT);
        }
        return null;
    }

    /** What the page shows: its address, and the code after the "#". */
    static String address(String server, String code) {
        return "https://" + server + "/" + (code == null ? "" : "#" + code);
    }
}
