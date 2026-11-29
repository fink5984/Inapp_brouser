package com.mybrowser.tlslab;

import android.app.Activity;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.content.ClipData;
import android.content.ClipboardManager;
import android.graphics.Color;
import android.net.Uri;
import android.net.http.SslError;
import android.webkit.*;
import android.widget.*;

public class MainActivity extends Activity {
    private final Handler handler = new Handler(Looper.getMainLooper());
    private final String[] names = {"Trusted lab CA", "Unknown lab CA", "Expired certificate", "Wrong hostname"};
    private final int[] expected = {-1, SslError.SSL_UNTRUSTED, SslError.SSL_EXPIRED, SslError.SSL_IDMISMATCH};
    private final String[] results = {"Not run", "Not run", "Not run", "Not run"};
    private TextView report;
    private LinearLayout webHolder;
    private WebView web;
    private int token = 0;
    private boolean completed;
    private LocalTlsServer[] servers;
    private final Button[] buttons = new Button[4];
    private boolean destroyed;
    private String serverStatus = "Starting embedded lab servers...";
    private String url(int i) { return "https://localhost:" + servers[i].port() + "/"; }

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        ScrollView scroll = new ScrollView(this);
        LinearLayout layout = new LinearLayout(this);
        layout.setOrientation(LinearLayout.VERTICAL);
        layout.setPadding(24,48,24,32);
        scroll.addView(layout);
        TextView intro = new TextView(this);
        intro.setText("TLS Lab 1.6\nPhone-only local lab. Use on an unmanaged test phone. No computer, USB, or public websites. Wait for Ready, then run the four tests.");
        intro.setTextSize(18);
        layout.addView(intro);
        for (int i=0;i<names.length;i++) {
            final int test=i;
            Button b=new Button(this);
            b.setText(names[i]);
            b.setAllCaps(false);
            buttons[i]=b;
            b.setEnabled(false);
            b.setOnClickListener(v -> runTest(test));
            layout.addView(b);
        }
        webHolder=new LinearLayout(this);
        layout.addView(webHolder,new LinearLayout.LayoutParams(-1,160));
        report=new TextView(this);
        report.setTextIsSelectable(true);
        report.setTextColor(Color.BLACK);
        layout.addView(report);
        Button copy=new Button(this);
        copy.setText("Copy report");
        copy.setOnClickListener(v -> {
            ClipboardManager cb=(ClipboardManager)getSystemService(CLIPBOARD_SERVICE);
            cb.setPrimaryClip(ClipData.newPlainText("TLS lab",report.getText()));
        });
        layout.addView(copy);
        setContentView(scroll);
        refresh();
        startServers();
    }

    private void startServers() {
        Thread thread = new Thread(() -> {
            LocalTlsServer[] built = new LocalTlsServer[4];
            int[] resources = {R.raw.valid_leaf, R.raw.unknown_leaf, R.raw.expired_leaf, R.raw.wrong_host_leaf};
            try {
                for(int i=0;i<4;i++) built[i]=new LocalTlsServer(getResources(),resources[i]);
                handler.post(() -> {
                    if(destroyed){closeServers(built);return;}
                    servers=built;
                    serverStatus="Ready - loopback only";
                    for(Button b:buttons)b.setEnabled(true);
                    refresh();
                });
            } catch(Exception e) {
                closeServers(built);
                handler.post(() -> {
                    if(destroyed)return;
                    serverStatus="Setup failed: "+e.getClass().getSimpleName()+": "+e.getMessage();
                    refresh();
                });
            }
        },"lab-init");
        thread.setDaemon(true);
        thread.start();
    }
    private static void closeServers(LocalTlsServer[] list) {
        if(list!=null)for(LocalTlsServer s:list)if(s!=null)s.close();
    }

    private void refresh() {
        StringBuilder out=new StringBuilder("TLS Lab 1.6\nAndroid API: ").append(android.os.Build.VERSION.SDK_INT).append("\n");
        android.content.pm.PackageInfo p=WebView.getCurrentWebViewPackage();
        if(p!=null)out.append("WebView: ").append(p.versionName).append("\n");
        out.append("Local server: ").append(serverStatus).append("\n");
        for(int i=0;i<names.length;i++)out.append(names[i]).append(": ").append(results[i]).append("\n");
        report.setText(out.toString());
    }

    private void finish(int id,int test,String result) {
        if(id!=token || completed)return;
        completed=true;
        results[test]=result;
        refresh();
    }

    private void runTest(int test) {
        if(servers==null)return;
        final int id=++token;
        completed=false;
        if(web!=null) { webHolder.removeView(web); web.stopLoading(); web.destroy(); }
        final String target=url(test);
        results[test]="Running...";
        refresh();
        web=new WebView(this);
        webHolder.addView(web,new LinearLayout.LayoutParams(-1,-1));
        web.getSettings().setJavaScriptEnabled(false);
        web.getSettings().setAllowFileAccess(false);
        web.getSettings().setAllowContentAccess(false);
        web.getSettings().setCacheMode(WebSettings.LOAD_NO_CACHE);
        web.setWebViewClient(new WebViewClient(){
            @Override public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest r) {
                return !target.equals(r.getUrl().toString());
            }
            @Override public WebResourceResponse shouldInterceptRequest(WebView v, WebResourceRequest r) {
                if(target.equals(r.getUrl().toString()))return null;
                return new WebResourceResponse("text/plain","UTF-8",new java.io.ByteArrayInputStream(new byte[0]));
            }
            @Override public void onReceivedSslError(WebView v,SslErrorHandler h,SslError e) {
                h.cancel();
                int code=e.getPrimaryError();
                if(expected[test]>=0 && e.hasError(expected[test]))
                    finish(id,test,"PASS - rejected expected TLS error "+expected[test]);
                else finish(id,test,"UNEXPECTED - rejected TLS error "+code);
            }
            @Override public void onReceivedError(WebView v,WebResourceRequest r,WebResourceError e) {
                if(r.isForMainFrame())finish(id,test,"INCONCLUSIVE - network/WebView error "+e.getErrorCode()+" "+e.getDescription());
            }
            @Override public void onReceivedHttpError(WebView v,WebResourceRequest r,WebResourceResponse e) {
                if(r.isForMainFrame())finish(id,test,"INCONCLUSIVE - HTTP "+e.getStatusCode());
            }
            @Override public void onPageFinished(WebView v,String u) {
                if(target.equals(u) && "TLS LAB OK".equals(v.getTitle()))
                    finish(id,test,expected[test]<0?"PASS - authenticated page loaded":"FAIL - invalid certificate was accepted");
            }
        });
        web.setWebChromeClient(new WebChromeClient(){
            @Override public void onReceivedTitle(WebView v,String title) {
                if("TLS LAB OK".equals(title) && target.equals(v.getUrl()))
                    finish(id,test,expected[test]<0?"PASS - authenticated page loaded":"FAIL - invalid certificate was accepted");
            }
        });
        handler.postDelayed(() -> finish(id,test,"INCONCLUSIVE - timeout; check embedded server status"),15000);
        web.loadUrl(target);
    }
    @Override protected void onDestroy() {
        destroyed=true; token++; handler.removeCallbacksAndMessages(null);
        closeServers(servers);
        if(web!=null){webHolder.removeView(web);web.destroy();}
        super.onDestroy();
    }
}
