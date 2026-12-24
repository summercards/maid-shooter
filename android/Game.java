package com.summercards.maidshooter;

import android.app.Activity;
import android.os.Bundle;
import android.view.*;
import android.webkit.*;
import java.io.IOException;

public final class Game extends Activity {
    private WebView game;
    private static final String ROOT = "https://appassets.androidplatform.net/";

    private static String mime(String name) {
        if (name.endsWith(".js")) return "application/javascript";
        if (name.endsWith(".css")) return "text/css";
        if (name.endsWith(".html")) return "text/html";
        if (name.endsWith(".json")) return "application/json";
        if (name.endsWith(".woff2")) return "font/woff2";
        if (name.endsWith(".svg")) return "image/svg+xml";
        if (name.endsWith(".png")) return "image/png";
        if (name.endsWith(".ogg")) return "audio/ogg";
        if (name.endsWith(".webp")) return "image/webp";
        return "application/octet-stream";
    }

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        game = new WebView(this);
        setContentView(game);
        game.setBackgroundColor(0xff20152f);
        game.setKeepScreenOn(true);
        WebSettings prefs = game.getSettings();
        prefs.setJavaScriptEnabled(true);
        prefs.setDomStorageEnabled(true);
        prefs.setAllowFileAccess(false);
        prefs.setAllowContentAccess(false);
        game.setWebViewClient(new WebViewClient() {
            @Override public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest req) {
                return !req.getUrl().toString().equals(ROOT+"index.html");
            }
            @Override public WebResourceResponse shouldInterceptRequest(WebView view, WebResourceRequest req) {
                if (!req.getUrl().toString().startsWith(ROOT)) return null;
                String name = req.getUrl().getPath().substring(1);
                if (!name.contains("..")) try {
                    return new WebResourceResponse(mime(name), null, getAssets().open(name));
                } catch (IOException ignored) {}
                return new WebResourceResponse("text/plain","UTF-8",404,"Not Found",null,null);
            }
        });
        game.loadUrl(ROOT+"index.html");
    }

    @Override public void onWindowFocusChanged(boolean focus) {
        super.onWindowFocusChanged(focus);
        if (focus) getWindow().getDecorView().setSystemUiVisibility(
            View.SYSTEM_UI_FLAG_FULLSCREEN | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION |
            View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN |
            View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION | View.SYSTEM_UI_FLAG_LAYOUT_STABLE);
    }
    @Override protected void onPause() { game.onPause(); super.onPause(); }
    @Override protected void onResume() { super.onResume(); game.onResume(); }
    @Override protected void onDestroy() { game.destroy(); super.onDestroy(); }
}
