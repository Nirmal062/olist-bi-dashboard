package com.smartmarketing.util;

import java.text.SimpleDateFormat;
import java.util.Date;
import java.util.LinkedList;

/**
 * ActivityFeed — stores recent admin actions in memory (no DB or ServletContext dependency).
 * Each entry is String[3]: { icon, message, timestamp }
 */
public class ActivityFeed {

    private static final int MAX = 12;
    private static final LinkedList<String[]> FEED = new LinkedList<>();

    private ActivityFeed() {}

    public static void log(String icon, String message) {
        synchronized (FEED) {
            String ts = new SimpleDateFormat("HH:mm, dd MMM").format(new Date());
            FEED.addFirst(new String[]{ icon, message, ts });
            while (FEED.size() > MAX) FEED.removeLast();
        }
    }

    public static void log(Object ignoredCtx, String icon, String message) {
        log(icon, message);
    }

    public static LinkedList<String[]> getList() {
        synchronized (FEED) {
            return new LinkedList<>(FEED);
        }
    }

    public static LinkedList<String[]> getList(Object ignoredCtx) {
        return getList();
    }
}

