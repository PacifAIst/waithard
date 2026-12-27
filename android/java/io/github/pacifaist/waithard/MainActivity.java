package io.github.pacifaist.waithard;

import android.Manifest;
import android.annotation.SuppressLint;
import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.ClipData;
import android.content.ClipDescription;
import android.content.ClipboardManager;
import android.content.Intent;
import android.content.pm.ActivityInfo;
import android.content.pm.ApplicationInfo;
import android.content.pm.PackageManager;
import android.graphics.Bitmap;
import android.graphics.Insets;
import android.media.AudioManager;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.PersistableBundle;
import android.os.VibrationEffect;
import android.os.Vibrator;
import android.view.View;
import android.view.ViewGroup.LayoutParams;
import android.view.Window;
import android.view.WindowInsets;
import android.view.WindowInsetsController;
import android.view.WindowManager;
import android.webkit.JavascriptInterface;
import android.webkit.PermissionRequest;
import android.webkit.RenderProcessGoneDetail;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.FrameLayout;
import android.widget.Toast;
import android.window.OnBackInvokedCallback;
import android.window.OnBackInvokedDispatcher;

import java.io.ByteArrayInputStream;
import java.io.IOException;
import java.io.InputStream;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

/**
 * The whole app: a window that shows the page of Wait Hard, and lets it use what a phone has.
 *
 * <p>The page believes that it comes from the server that introduces the two people. But every file of
 * it comes from inside the app, and nothing else gets in. Only the handshake goes to the server.
 */
@SuppressWarnings("deprecation") // Android 10 and 11 only know the old names of some things.
public final class MainActivity extends Activity {
    private static final int DEVICES = 1;

    /** What goes on with a friend. The page has the same numbers, in phone.ts. */
    private static final int NOTHING = 0;
    /** Someone speaks or is seen. */
    private static final int CALL = 2;

    private Site site;
    private Saver saver;
    private Sound sound;
    private FrameLayout frame;
    private WebView page;
    /** The server that introduces the two people. */
    private String server;
    private int busy = NOTHING;
    /** Whether the person looks at something else. */
    private boolean away;
    /** The page waits for an answer about the camera. */
    private PermissionRequest asking;
    // ---- The window -------------------------------------------------------------------------------

    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        useWholeScreen(getWindow());
        frame = new FrameLayout(this);
        frame.setBackgroundColor(getColor(R.color.field));
        frame.setOnApplyWindowInsetsListener(new View.OnApplyWindowInsetsListener() {
            @Override
            public WindowInsets onApplyWindowInsets(View view, WindowInsets insets) {
                makeRoom(insets);
                return Build.VERSION.SDK_INT >= 30 ? WindowInsets.CONSUMED : insets.consumeSystemWindowInsets();
            }
        });
        setContentView(frame);
        if (Build.VERSION.SDK_INT >= 33) {
            OnBackInvokedCallback back = new OnBackInvokedCallback() {
                @Override
                public void onBackInvoked() {
                    back();
                }
            };
            getOnBackInvokedDispatcher().registerOnBackInvokedCallback(OnBackInvokedDispatcher.PRIORITY_DEFAULT, back);
        }
        server = getString(R.string.server);
        saver = new Saver(getContentResolver());
        sound = new Sound(this, new Sound.Listener() {
            @Override
            public void changed(int way, int stream) {
                setVolumeControlStream(stream);
            }
        });
        try {
            site = new Site(new Site.Files() {
                @Override
                public InputStream open(String name) throws IOException {
                    return getAssets().open("web/" + name);
                }
            });
            page = browser();
        } catch (IOException | RuntimeException error) {
            // Android is just updating the part that shows pages, or someone has switched it off.
            Toast.makeText(this, R.string.no_browser, Toast.LENGTH_LONG).show();
            finish();
            return;
        }
        frame.addView(page, LayoutParams.MATCH_PARENT, LayoutParams.MATCH_PARENT);
        if (!open(getIntent())) show(null);
    }

    private static void useWholeScreen(Window window) {
        if (Build.VERSION.SDK_INT >= 30) {
            window.setDecorFitsSystemWindows(false);
        } else {
            window.getDecorView().setSystemUiVisibility(View.SYSTEM_UI_FLAG_LAYOUT_STABLE
                    | View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN);
        }
    }

    /** Hides the bars of the phone, or shows them again. Without them, the phone has to be held sideways. */
    private void fill(boolean all) {
        if (Build.VERSION.SDK_INT >= 30) {
            WindowInsetsController bars = getWindow().getInsetsController();
            if (bars != null) {
                bars.setSystemBarsBehavior(WindowInsetsController.BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE);
                if (all) bars.hide(WindowInsets.Type.systemBars());
                else bars.show(WindowInsets.Type.systemBars());
            }
        } else {
            int hidden = View.SYSTEM_UI_FLAG_HIDE_NAVIGATION | View.SYSTEM_UI_FLAG_FULLSCREEN | View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY;
            getWindow().getDecorView().setSystemUiVisibility(View.SYSTEM_UI_FLAG_LAYOUT_STABLE
                    | View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN | (all ? hidden : 0));
        }
        setRequestedOrientation(all ? ActivityInfo.SCREEN_ORIENTATION_SENSOR_LANDSCAPE
                : ActivityInfo.SCREEN_ORIENTATION_UNSPECIFIED);
    }

    /** The page stays away from the bars of the phone, from its camera and from the keyboard. */
    private void makeRoom(WindowInsets insets) {
        int left, top, right, bottom, keyboard;
        if (Build.VERSION.SDK_INT >= 30) {
            Insets all = insets.getInsets(WindowInsets.Type.systemBars() | WindowInsets.Type.displayCutout());
            left = all.left;
            top = all.top;
            right = all.right;
            bottom = all.bottom;
            keyboard = insets.getInsets(WindowInsets.Type.ime()).bottom;
        } else {
            left = insets.getSystemWindowInsetLeft();
            top = insets.getSystemWindowInsetTop();
            right = insets.getSystemWindowInsetRight();
            bottom = insets.getStableInsetBottom();
            keyboard = Math.max(0, insets.getSystemWindowInsetBottom() - bottom);
            if (keyboard > 0) keyboard += bottom;
        }
        frame.setPadding(left, top, right, Math.max(bottom, keyboard));
    }

    @Override
    protected void onStart() {
        super.onStart();
        away = false;
    }

    @Override
    protected void onStop() {
        super.onStop();
        away = true;
    }

    @Override
    protected void onDestroy() {
        if (sound != null) sound.stop();
        frame.removeAllViews();
        if (page != null) page.destroy();
        page = null;
        stopService(new Intent(this, CallService.class));
        super.onDestroy();
    }

    @Override
    public void onBackPressed() {
        back();
    }

    /** The page goes back one step. If there is none, the app goes to the background. */
    private void back() {
        if (page == null) {
            finish();
            return;
        }
        page.evaluateJavascript("!!(window.shack && shack.back())", new ValueCallback<String>() {
            @Override
            public void onReceiveValue(String done) {
                if (!"true".equals(done)) moveTaskToBack(true);
            }
        });
    }

    // ---- Links --------------------------------------------------------------------------------------

    @Override
    protected void onNewIntent(Intent intent) {
        super.onNewIntent(intent);
        open(intent);
    }

    /** Opens the link that another app has handed over. Returns whether there was one. */
    private boolean open(Intent intent) {
        if (intent == null || page == null) return false;
        // Android shows the app again after a long time, with the link to a room that is long gone.
        if ((intent.getFlags() & Intent.FLAG_ACTIVITY_LAUNCHED_FROM_HISTORY) != 0) return false;
        boolean shared = Intent.ACTION_SEND.equals(intent.getAction());
        String code = Link.code(shared ? intent.getStringExtra(Intent.EXTRA_TEXT) : intent.getDataString(), server);
        if (code == null) {
            if (shared) Toast.makeText(this, R.string.no_link, Toast.LENGTH_LONG).show();
            return false;
        }
        show(code);
        return true;
    }

    private void show(String code) {
        page.loadUrl(Link.address(server, code));
    }

    private boolean isOurs(Uri address) {
        return "https".equals(address.getScheme()) && server.equals(address.getAuthority());
    }

    /** Opens another page, in the person's browser. */
    private void leaveTo(Uri address) {
        // The button for feedback opens the person's own mail program.
        if ("mailto".equals(address.getScheme())) { go(new Intent(Intent.ACTION_SENDTO, address)); return; }
        if (!"https".equals(address.getScheme()) && !"http".equals(address.getScheme())) return;
        go(new Intent(Intent.ACTION_VIEW, address).addCategory(Intent.CATEGORY_BROWSABLE));
    }

    private void go(Intent intent) {
        try {
            startActivity(intent);
        } catch (ActivityNotFoundException nobody) {
            Toast.makeText(this, R.string.no_app, Toast.LENGTH_LONG).show();
        }
    }

    // ---- The page -----------------------------------------------------------------------------------

    @SuppressLint({"SetJavaScriptEnabled", "AddJavascriptInterface"})
    private WebView browser() {
        WebView browser = new WebView(this);
        browser.setBackgroundColor(getColor(R.color.field));
        browser.setOverScrollMode(View.OVER_SCROLL_NEVER);
        WebSettings settings = browser.getSettings();
        settings.setJavaScriptEnabled(true);
        settings.setDomStorageEnabled(true);
        settings.setMediaPlaybackRequiresUserGesture(false);
        settings.setSupportMultipleWindows(false);
        settings.setAllowFileAccess(false);
        settings.setAllowContentAccess(false);
        settings.setGeolocationEnabled(false);
        settings.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
        // Large letters, but not so large that a button leaves the screen.
        settings.setTextZoom(Math.min(settings.getTextZoom(), 120));
        browser.setWebViewClient(new Guard());
        browser.setWebChromeClient(new Helper());
        browser.addJavascriptInterface(new Phone(), "waithardApp");
        WebView.setWebContentsDebuggingEnabled((getApplicationInfo().flags & ApplicationInfo.FLAG_DEBUGGABLE) != 0);
        return browser;
    }

    /** Decides what gets into the page, and what the page may open. */
    private final class Guard extends WebViewClient {
        /**
         * Every file comes from inside the app. Nothing else gets in, not even from the server.
         */
        @Override
        public WebResourceResponse shouldInterceptRequest(WebView view, WebResourceRequest request) {
            Uri address = request.getUrl();
            boolean ours = isOurs(address) && "GET".equals(request.getMethod());
            String name = ours ? Site.name(address.getPath()) : null;
            InputStream file = site.open(name);
            if (file == null) {
                return new WebResourceResponse("text/plain", "utf-8", 404, "Not Found",
                        Collections.emptyMap(), new ByteArrayInputStream(new byte[0]));
            }
            String kind = Site.kind(name);
            return new WebResourceResponse(kind, Site.isText(kind) ? "utf-8" : null, 200, "OK", site.headers, file);
        }

        @Override
        public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
            if (isOurs(request.getUrl()) && Site.isPage(request.getUrl().getPath())) return false;
            leaveTo(request.getUrl());
            return true;
        }

        /** The page has crashed, or Android needed its memory. A new one takes its place. */
        @Override
        public boolean onRenderProcessGone(WebView view, RenderProcessGoneDetail detail) {
            use(NOTHING);
            whole(false);
            frame.removeView(view);
            view.destroy();
            page = browser();
            frame.addView(page, LayoutParams.MATCH_PARENT, LayoutParams.MATCH_PARENT);
            show(null);
            return true;
        }
    }

    /** Asks the person when the page needs something. */
    private final class Helper extends WebChromeClient {
        @Override
        public void onPermissionRequest(PermissionRequest request) {
            List<String> missing = new ArrayList<>();
            boolean fine = isOurs(request.getOrigin());
            for (String device : request.getResources()) {
                String permission = permission(device);
                if (permission == null) fine = false;
                else if (!isAllowed(permission)) missing.add(permission);
            }
            if (!fine) {
                request.deny();
            } else if (missing.isEmpty()) {
                request.grant(request.getResources());
            } else {
                asking = request;
                requestPermissions(missing.toArray(new String[0]), DEVICES);
            }
        }

        @Override
        public void onPermissionRequestCanceled(PermissionRequest request) {
            asking = null;
        }

        /** Without this, Android shows a grey triangle in place of a picture that is still to come. */
        @Override
        public Bitmap getDefaultVideoPoster() {
            return Bitmap.createBitmap(1, 1, Bitmap.Config.ARGB_8888);
        }
    }

    private static String permission(String device) {
        switch (device) {
            case PermissionRequest.RESOURCE_VIDEO_CAPTURE: return Manifest.permission.CAMERA;
            case PermissionRequest.RESOURCE_AUDIO_CAPTURE: return Manifest.permission.RECORD_AUDIO;
            default: return null;
        }
    }

    private boolean isAllowed(String permission) {
        return checkSelfPermission(permission) == PackageManager.PERMISSION_GRANTED;
    }

    @Override
    public void onRequestPermissionsResult(int code, String[] permissions, int[] results) {
        PermissionRequest request = asking;
        asking = null;
        if (code != DEVICES || request == null) return;
        for (String device : request.getResources()) {
            if (!isAllowed(permission(device))) {
                request.deny();
                return;
            }
        }
        request.grant(request.getResources());
    }

    /** In a match, the screen stays on and is all there is. */
    private void whole(boolean on) {
        fill(on);
        if (on) getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        else getWindow().clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
    }

    /** With a friend, the app goes on in the background. While someone speaks, the voice comes out loud. */
    private void use(int now) {
        if (now == busy) return;
        busy = now;
        Intent service = new Intent(this, CallService.class);
        if (now == NOTHING) {
            stopService(service);
        } else {
            try {
                startService(service);
            } catch (IllegalStateException tooLate) {
                // The app is in the background already. Then the room only lasts while it can be seen.
            }
        }
        if (now == CALL) {
            sound.start();
        } else {
            sound.stop();
            setVolumeControlStream(AudioManager.USE_DEFAULT_STREAM_TYPE);
        }
    }

    /** Someone wants this person, who may look at something else. */
    private void call(int words) {
        Vibrator motor = getSystemService(Vibrator.class);
        if (motor != null) motor.vibrate(VibrationEffect.createWaveform(new long[] {0, 70, 60, 110, 60, 200}, -1));
        if (away) Toast.makeText(this, words, Toast.LENGTH_LONG).show();
    }

    /**
     * What the page may ask of the phone. It is the object "waithardApp" there. Android calls all of this
     * on a thread of its own, so most of it has to be handed over to the window's thread.
     */
    private final class Phone {
        @JavascriptInterface
        public void share(String text) {
            Intent message = new Intent(Intent.ACTION_SEND).setType("text/plain").putExtra(Intent.EXTRA_TEXT, text);
            goLater(Intent.createChooser(message, null));
        }

        private void goLater(final Intent intent) {
            runOnUiThread(new Runnable() {
                @Override
                public void run() {
                    go(intent);
                }
            });
        }

        /** What was copied last, for the buttons that paste a code. The page asks only when somebody presses one. */
        @JavascriptInterface
        public String paste() {
            ClipData clip = getSystemService(ClipboardManager.class).getPrimaryClip();
            return clip == null || clip.getItemCount() == 0 ? "" : clip.getItemAt(0).coerceToText(MainActivity.this).toString();
        }

        @JavascriptInterface
        public void copy(String text) {
            final ClipData clip = ClipData.newPlainText("Wait Hard", text);
            if (Build.VERSION.SDK_INT >= 33) {
                // Whoever has the link can come in, so Android should not show it on the screen.
                PersistableBundle extras = new PersistableBundle();
                extras.putBoolean(ClipDescription.EXTRA_IS_SENSITIVE, true);
                clip.getDescription().setExtras(extras);
            }
            runOnUiThread(new Runnable() {
                @Override
                public void run() {
                    getSystemService(ClipboardManager.class).setPrimaryClip(clip);
                }
            });
        }

        /** Uses the whole screen for a match, held sideways, or stops that. */
        @JavascriptInterface
        public void full(final boolean on) {
            runOnUiThread(new Runnable() {
                @Override
                public void run() {
                    whole(on);
                }
            });
        }

        /** See the numbers at the top. */
        @JavascriptInterface
        public void busy(final int now) {
            runOnUiThread(new Runnable() {
                @Override
                public void run() {
                    use(now);
                }
            });
        }

        /** Starts to save a clip. Returns its number, or -1 if that is not possible. */
        @JavascriptInterface
        public int begin(String name, String kind) {
            return saver.begin(name, kind);
        }

        @JavascriptInterface
        public boolean write(int file, String base64) {
            return saver.write(file, base64);
        }

        @JavascriptInterface
        public boolean end(int file) {
            return saver.end(file);
        }

        /** The friend has come, while this person may look at something else. */
        @JavascriptInterface
        public void came() {
            runOnUiThread(new Runnable() {
                @Override
                public void run() {
                    call(R.string.they_came);
                }
            });
        }
    }
}
