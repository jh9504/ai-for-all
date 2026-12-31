import java.util.Properties

plugins {
    alias(libs.plugins.android.application)
}

// 키는 git에 올리지 않는 local.properties에서만 읽는다. 없으면 빈 값이고, 앱이 알림으로 알려준다.
val seoulApiKey: String = providers
    .fileContents(rootProject.layout.projectDirectory.file("local.properties"))
    .asText
    .map { text -> Properties().apply { load(text.reader()) }.getProperty("SEOUL_API_KEY", "").trim() }
    .getOrElse("")

android {
    namespace = "com.jh9504.subwayalert"
    compileSdk = 37

    defaultConfig {
        applicationId = "com.jh9504.subwayalert"
        minSdk = 31
        targetSdk = 37
        versionCode = 2
        versionName = "1.1"
        buildConfigField("String", "SEOUL_API_KEY", "\"$seoulApiKey\"")
    }

    buildFeatures {
        buildConfig = true
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
}

dependencies {
    implementation(project(":core"))
    implementation(libs.androidx.activity)
    implementation(libs.androidx.core)
    implementation(libs.kotlinx.coroutines.android)
    implementation(libs.kotlinx.coroutines.play.services)
    implementation(libs.play.services.location)
    constraints {
        implementation(libs.androidx.fragment) {
            because("play-services-base가 권한 요청 API와 맞지 않는 1.1.0을 끌고 온다")
        }
    }
}
