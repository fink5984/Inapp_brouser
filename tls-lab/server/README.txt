TLS Lab 1.5 - local lab only

Use an unmanaged Android test phone or emulator. Do not use a filtered or managed device.
This server listens only on the computer's loopback interface. It serves a fixed test page.
Never use its ephemeral certificates for real browsing or login.

1. Extract the matching GitHub artifact.
2. Run: python server/server.py
3. Connect your unmanaged test phone by USB with developer debugging authorized.
4. Run these commands on the computer:
   adb reverse tcp:8443 tcp:8443
   adb reverse tcp:8444 tcp:8444
   adb reverse tcp:8445 tcp:8445
   adb reverse tcp:8446 tcp:8446
5. Install the matching tls-lab.apk on the unmanaged test device.
6. Open MyBrowser TLS Lab and press each of the four buttons.
7. Copy the report. Expected: PASS for trusted, untrusted, expired, wrong hostname.
   A generic network failure is inconclusive, not proof of correct certificate rejection.
8. When done, remove only the four lab mappings and stop the server:
   adb reverse --remove tcp:8443
   adb reverse --remove tcp:8444
   adb reverse --remove tcp:8445
   adb reverse --remove tcp:8446
   Ctrl+C in the server terminal.
The lab CA is scoped to localhost inside this separate app, never installed globally.
Use the APK and server from the SAME build. Certificate dates are generated at build time.
