from pathlib import Path
import shutil
import re

root = Path("MyBrowser/app/src/main")
lab = Path("tls-lab/app/src/main")
activity = root / "java/com/mybrowser/app/MainActivity.kt"
menu = root / "res/menu/main_menu.xml"
gradle = Path("MyBrowser/app/build.gradle.kts")
manifest = root / "AndroidManifest.xml"

def replace_once(s, old, new):
    if s.count(old) != 1:
        raise RuntimeError("Expected exactly one match: " + old[:100])
    return s.replace(old, new, 1)

def edit(path, fn):
    path.write_text(fn(path.read_text(encoding="utf-8")), encoding="utf-8")

def patch_gradle(s):
    s, count = re.subn(r'applicationId\s*=\s*"[^"]+"', 'applicationId = "com.mybrowser.app"', s)
    if count != 1:
        raise RuntimeError("Unexpected applicationId")
    s = replace_once(s, "versionCode = 5", "versionCode = 7")
    return replace_once(s, 'versionName = "1.4"', 'versionName = "1.7"')
edit(gradle, patch_gradle)

def patch_activity(s):
    s = replace_once(s, "MyBrowser 1.4 - Network Diagnostics", "MyBrowser 1.7 - Network Diagnostics")
    return replace_once(s, "                R.id.action_diagnostics -> showDiagnostics()", """                R.id.action_diagnostics -> showDiagnostics()
                R.id.action_tls_lab -> startActivity(Intent(this, com.mybrowser.app.lab.TlsLabActivity::class.java))""")
edit(activity, patch_activity)
edit(menu, lambda s: replace_once(s, "</menu>", '    <item android:id="@+id/action_tls_lab" android:title="מעבדת TLS מקומית" />\n</menu>'))
def patch_manifest(s):
    s = replace_once(s, 'android:theme="@style/Theme.MyBrowser">', 'android:theme="@style/Theme.MyBrowser"\n        android:networkSecurityConfig="@xml/lab_network_security_config">')
    return replace_once(s, "</application>", '<activity android:name=".lab.TlsLabActivity" android:exported="false" android:theme="@android:style/Theme.Material.Light.NoActionBar" />\n    </application>')
edit(manifest, patch_manifest)

dest = root / "java/com/mybrowser/app/lab"
dest.mkdir(parents=True, exist_ok=True)
src = lab / "java/com/mybrowser/tlslab"
s = (src / "MainActivity.java").read_text(encoding="utf-8")
s = replace_once(s, "package com.mybrowser.tlslab;", "package com.mybrowser.app.lab;\n\nimport com.mybrowser.app.R;")
s = replace_once(s, "public class MainActivity extends Activity", "public class TlsLabActivity extends Activity")
s = s.replace("TLS Lab 1.6", "TLS Lab 1.7")
s = replace_once(s, "        startServers();", """        if (canRunLab()) {
            startServers();
        } else {
            serverStatus = "Local lab is for unmanaged, non-VPN test devices only.";
            refresh();
        }""")
s = replace_once(s, "    private void startServers() {", """    private boolean canRunLab() {
        try {
            android.app.admin.DevicePolicyManager dpm =
                (android.app.admin.DevicePolicyManager)getSystemService(DEVICE_POLICY_SERVICE);
            android.net.ConnectivityManager cm =
                (android.net.ConnectivityManager)getSystemService(CONNECTIVITY_SERVICE);
            android.net.Network n = cm.getActiveNetwork();
            android.net.NetworkCapabilities caps = n == null ? null : cm.getNetworkCapabilities(n);
            android.os.UserManager um = (android.os.UserManager)getSystemService(USER_SERVICE);
            return (dpm.getActiveAdmins() == null || dpm.getActiveAdmins().isEmpty())
                && !um.isManagedProfile()
                && (caps == null || !caps.hasTransport(android.net.NetworkCapabilities.TRANSPORT_VPN));
        } catch (Exception e) { return false; }
    }

    private void startServers() {""")
s = replace_once(s, "        if(servers==null)return;", """        if(servers==null)return;
        if(!canRunLab()) {
            closeServers(servers);
            servers=null;
            serverStatus="Local lab stopped: device is managed or VPN active.";
            for(Button b:buttons)b.setEnabled(false);
            refresh();
            return;
        }""")
(dest / "TlsLabActivity.java").write_text(s,encoding="utf-8")
s = (src / "LocalTlsServer.java").read_text(encoding="utf-8")
(dest / "LocalTlsServer.java").write_text(replace_once(s, "package com.mybrowser.tlslab;", "package com.mybrowser.app.lab;"),encoding="utf-8")
raw = root / "res/raw"
raw.mkdir(parents=True, exist_ok=True)
for name in ("lab_ca.pem", "valid_leaf.p12", "unknown_leaf.p12", "expired_leaf.p12", "wrong_host_leaf.p12"):
    shutil.copyfile(lab / "res/raw" / name, raw / name)
xml = root / "res/xml"
xml.mkdir(parents=True, exist_ok=True)
# Preserve original browser cleartext policy and system-only trust for non-lab hosts.
# The only additional trust anchor is for localhost, using a short-lived lab CA.
s = (lab / "res/xml/network_security_config.xml").read_text(encoding="utf-8")
s = replace_once(s, '<base-config cleartextTrafficPermitted="false">', '<base-config cleartextTrafficPermitted="true">')
(xml / "lab_network_security_config.xml").write_text(s,encoding="utf-8")
print("Merged MyBrowser 1.7 with local-only TLS lab")
