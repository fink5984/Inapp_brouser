plugins { id("com.android.application") version "8.7.3" }
android {
    namespace = "com.mybrowser.tlslab"
    compileSdk = 35
    defaultConfig {
        applicationId = "com.mybrowser.tlslab"
        minSdk = 24
        targetSdk = 35
        versionCode = 2
        versionName = "1.6-lab"
    }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
}
