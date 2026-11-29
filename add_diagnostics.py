from pathlib import Path

root = Path("MyBrowser/app/src/main")
activity = root / "java/com/mybrowser/app/MainActivity.kt"
menu = root / "res/menu/main_menu.xml"
gradle = Path("MyBrowser/app/build.gradle.kts")

def replace_once(s, old, new):
    if s.count(old) != 1:
        raise RuntimeError("Expected exactly one match: " + old[:100])
    return s.replace(old, new, 1)

s = activity.read_text(encoding="utf-8")
s = replace_once(s, "import android.annotation.SuppressLint", """import android.annotation.SuppressLint
import android.content.ClipData
import android.content.ClipboardManager
import android.net.ConnectivityManager
import android.net.NetworkCapabilities
import android.net.http.SslError
import android.webkit.SslErrorHandler
import android.webkit.WebResourceError
import android.webkit.WebResourceResponse
import androidx.appcompat.app.AlertDialog
import androidx.webkit.WebViewCompat
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale""")
s = replace_once(s, "    private var lastBackPress = 0L", """    private var lastBackPress = 0L
    private val diagnosticEvents = ArrayDeque<String>()
    private val rejectedCertificates = linkedMapOf<String, String>()
    private var latestLoad = "Not started"
    private var latestMainHttp = "None reported"
    private var latestMainError = "None reported"
    private var lastCommittedHost = "(none)"
    private var requestedPageUrl: String? = null
    private val tlsErrorCounts = linkedMapOf<String, Int>()

    private fun recordDiagnostic(message: String) {
        val stamp = SimpleDateFormat("HH:mm:ss", Locale.US).format(Date())
        if (diagnosticEvents.size >= 100) diagnosticEvents.removeFirst()
        diagnosticEvents.addLast("$stamp  $message")
    }

    private fun safeHost(url: String?): String {
        return url?.let { Uri.parse(it).host } ?: "(no host)"
    }

    private fun deviceManagementReport(): String {
        val um = getSystemService(USER_SERVICE) as android.os.UserManager
        val dpm = getSystemService(DEVICE_POLICY_SERVICE) as android.app.admin.DevicePolicyManager
        fun read(block: () -> Any?): String = try {
            block()?.toString() ?: "Unavailable"
        } catch (_: Exception) { "Unavailable" }
        return buildString {
            appendLine("Device management (read-only):")
            appendLine("Android release: ${android.os.Build.VERSION.RELEASE}")
            appendLine("Security patch: ${android.os.Build.VERSION.SECURITY_PATCH}")
            appendLine("Current user is a managed profile: " + read {
                if (android.os.Build.VERSION.SDK_INT >= 30) um.isManagedProfile else null
            })
            appendLine("Organization-owned device with managed profile: " + read {
                if (android.os.Build.VERSION.SDK_INT >= 30) dpm.isOrganizationOwnedDeviceWithManagedProfile else null
            })
            appendLine("Active administrator count: " + read { dpm.activeAdmins?.size ?: 0 })
            appendLine("Visible user restriction count: " + read {
                val restrictions = um.userRestrictions
                restrictions.keySet().count { restrictions.getBoolean(it, false) }
            })
            appendLine("These indicators do not rule out management when false or unavailable.")
        }
    }

    private fun diagnosticReport(): String {
        val cm = getSystemService(CONNECTIVITY_SERVICE) as ConnectivityManager
        val network = cm.activeNetwork
        val caps = network?.let { cm.getNetworkCapabilities(it) }
        val transport = if (caps == null) "Unknown" else listOfNotNull(
            "Wi-Fi".takeIf { caps.hasTransport(NetworkCapabilities.TRANSPORT_WIFI) },
            "Cellular".takeIf { caps.hasTransport(NetworkCapabilities.TRANSPORT_CELLULAR) },
            "Ethernet".takeIf { caps.hasTransport(NetworkCapabilities.TRANSPORT_ETHERNET) },
            "VPN".takeIf { caps.hasTransport(NetworkCapabilities.TRANSPORT_VPN) }
        ).joinToString(", ").ifEmpty { "Other" }
        val vpn = caps?.hasTransport(NetworkCapabilities.TRANSPORT_VPN)?.toString() ?: "Unknown"
        val validated = caps?.hasCapability(NetworkCapabilities.NET_CAPABILITY_VALIDATED)?.toString() ?: "Unknown"
        val proxy = try { if (cm.defaultProxy != null) "Configured" else "Not reported" }
            catch (_: Exception) { "Unknown" }
        val provider = WebViewCompat.getCurrentWebViewPackage(this)?.versionName ?: "Unknown"
        return buildString {
            appendLine("MyBrowser 1.4 - Network Diagnostics")
            appendLine(deviceManagementReport())
            appendLine("Android API: ${android.os.Build.VERSION.SDK_INT}")
            appendLine("WebView version: $provider")
            appendLine("Active transport: $transport")
            appendLine("VPN on active network: $vpn")
            appendLine("Network validated: $validated")
            appendLine("Default proxy: $proxy")
            appendLine("Current host: ${safeHost(webView.url)}")
            appendLine("Latest page: $latestLoad")
            appendLine("Target SDK: ${applicationInfo.targetSdkVersion}")
            appendLine("TLS verification: Android default; rejected certificates canceled")
            appendLine("Last main-frame HTTP error: $latestMainHttp")
            appendLine("Last main-frame network error: $latestMainError")
            appendLine("Last visibly committed page: $lastCommittedHost")
            appendLine("TLS error counts by host:")
            if (tlsErrorCounts.isEmpty()) appendLine("(none)")
            tlsErrorCounts.forEach { (host, count) -> appendLine("$host: $count") }
            appendLine()
            appendLine("Rejected TLS certificates:")
            if (rejectedCertificates.isEmpty()) appendLine("(none recorded)")
            rejectedCertificates.values.forEach { appendLine(it); appendLine() }
            appendLine("Recent navigation events:")
            if (diagnosticEvents.isEmpty()) appendLine("(none yet)")
            diagnosticEvents.forEach { appendLine(it) }
            appendLine()
            appendLine("Passive observations only. A network can be validated while a specific site fails.")
        }
    }

    private fun showDiagnostics() {
        val report = diagnosticReport()
        AlertDialog.Builder(this)
            .setTitle("אבחון תקשורת")
            .setMessage(report)
            .setPositiveButton("העתק דוח") { _, _ ->
                val clipboard = getSystemService(CLIPBOARD_SERVICE) as ClipboardManager
                clipboard.setPrimaryClip(ClipData.newPlainText("Network diagnostics", report))
                Toast.makeText(this, "הדוח הועתק", Toast.LENGTH_SHORT).show()
            }
            .setNeutralButton("נקה דוח") { _, _ -> diagnosticEvents.clear(); rejectedCertificates.clear(); tlsErrorCounts.clear(); latestMainHttp = "None reported"; latestMainError = "None reported"; lastCommittedHost = "(none)" }
            .setNegativeButton("סגור", null)
            .show()
    }""")
s = replace_once(s, """                if (!binding.addressBar.hasFocus()) binding.addressBar.setText(url)
            }

            override fun onPageFinished""", """                latestLoad = "Loading"
                requestedPageUrl = url
                recordDiagnostic("START ${safeHost(url)}")
                if (!binding.addressBar.hasFocus()) binding.addressBar.setText(url)
            }

            override fun onReceivedError(view: WebView, request: WebResourceRequest, error: WebResourceError) {
                if (request.isForMainFrame) {
                    latestLoad = "WebView error ${error.errorCode}"
                    val label = error.description.toString()
                    val code = Regex("ERR_[A-Z0-9_]+").find(label)?.value ?: "WebView error"
                    latestMainError = "${safeHost(request.url.toString())}: ${error.errorCode} $code"
                    recordDiagnostic("MAIN ERROR $latestMainError")
                }
                super.onReceivedError(view, request, error)
            }

            override fun onReceivedHttpError(view: WebView, request: WebResourceRequest, errorResponse: WebResourceResponse) {
                if (request.isForMainFrame) {
                    latestLoad = "HTTP error ${errorResponse.statusCode}"
                    latestMainHttp = "${safeHost(request.url.toString())}: ${errorResponse.statusCode}"
                    recordDiagnostic("MAIN HTTP $latestMainHttp")
                }
                super.onReceivedHttpError(view, request, errorResponse)
            }

            override fun onReceivedSslError(view: WebView, handler: SslErrorHandler, error: SslError) {
                val tlsHost = safeHost(error.url)
                val tlsCount = (tlsErrorCounts[tlsHost] ?: 0) + 1
                if (tlsHost in tlsErrorCounts || tlsErrorCounts.size < 100) tlsErrorCounts[tlsHost] = tlsCount
                val tlsLabel = when (error.primaryError) {
                    SslError.SSL_UNTRUSTED -> "UNTRUSTED"
                    SslError.SSL_EXPIRED -> "EXPIRED"
                    SslError.SSL_IDMISMATCH -> "HOSTNAME_MISMATCH"
                    SslError.SSL_NOTYETVALID -> "NOT_YET_VALID"
                    else -> "OTHER"
                }
                val scope = if (error.url == requestedPageUrl) "matches page URL (heuristic)" else "resource or other URL"
                if (tlsCount == 1) recordDiagnostic("TLS $tlsHost: $tlsLabel ($scope)")
                try {
                    val host = safeHost(error.url)
                    val cert = error.certificate
                    val fingerprint = if (android.os.Build.VERSION.SDK_INT >= 29) {
                        cert?.x509Certificate?.encoded?.let { bytes ->
                            java.security.MessageDigest.getInstance("SHA-256").digest(bytes)
                                .joinToString(":") { "%02X".format(it.toInt() and 0xff) }
                        } ?: "Unavailable"
                    } else "Unavailable"
                    val details = buildString {
                        appendLine("Host: $host | SSL error: ${error.primaryError}")
                        appendLine("Issuer: ${cert?.issuedBy?.dName ?: "Unknown"}")
                        appendLine("Subject: ${cert?.issuedTo?.dName ?: "Unknown"}")
                        appendLine("Valid from: ${cert?.validNotBeforeDate}")
                        appendLine("Valid until: ${cert?.validNotAfterDate}")
                        appendLine("SHA-256: $fingerprint")
                    }
                    if (host !in rejectedCertificates && rejectedCertificates.size >= 40) {
                        rejectedCertificates.remove(rejectedCertificates.keys.first())
                    }
                    rejectedCertificates[host] = details
                } catch (_: Exception) {
                    recordDiagnostic("Certificate details unavailable")
                }
                if (error.url == requestedPageUrl) latestLoad = "TLS certificate error (page URL match)"
                handler.cancel()
            }

            override fun onPageCommitVisible(view: WebView, url: String) {
                lastCommittedHost = safeHost(url)
                recordDiagnostic("VISIBLE $lastCommittedHost (not proof of HTTP 200)")
                super.onPageCommitVisible(view, url)
            }

            override fun onPageFinished""")
s = replace_once(s, """                binding.swipeRefresh.isRefreshing = false
                if (!binding.addressBar.hasFocus())""", """                if (latestLoad == "Loading") latestLoad = "Finished callback (not proof of HTTP 200)"
                recordDiagnostic("FINISH ${safeHost(url)}: $latestLoad")
                binding.swipeRefresh.isRefreshing = false
                if (!binding.addressBar.hasFocus())""")
s = replace_once(s, "                R.id.action_clear -> clearData()", """                R.id.action_clear -> clearData()
                R.id.action_diagnostics -> showDiagnostics()""")
activity.write_text(s, encoding="utf-8")

s = menu.read_text(encoding="utf-8")
s = replace_once(s, "</menu>", """    <item android:id="@+id/action_diagnostics" android:title="אבחון תקשורת" />
</menu>""")
menu.write_text(s, encoding="utf-8")

s = gradle.read_text(encoding="utf-8")
s = replace_once(s, "versionCode = 1", "versionCode = 5")
s = replace_once(s, 'versionName = "1.0"', 'versionName = "1.4"')
gradle.write_text(s, encoding="utf-8")
print("Passive diagnostics applied")
