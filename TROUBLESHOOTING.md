# Troubleshooting & Edge Cases Guide

Complete reference for every Windows, Android, Expo Go, Gradle, NDK, CI, and theming edge case discovered while building and running `rn-template` (Expo SDK 58 / React Native 0.88.2).

---

## 1. Windows `MAX_PATH` (260-char) Error in `react-native-reanimated`

**Symptom:**

```text
ninja: error: mkdir(CMakeFiles/reanimated.dir/D_/Dev/Production/<app>/node_modules/react-native-reanimated/Common/cpp/reanimated/CSS/interpolation/transforms/operations): No such file or directory
```

**Cause:** Windows caps standard file paths at **260 characters**. Older `cmake 3.22.1` / `ninja.exe` builds shipped by the Android SDK hit this limit inside `react-native-reanimated`'s deeply nested C++ directory tree.

**Fixes (pick any one — #1 or #2 work immediately):**

1. **Optional `setup.py` subproject fix (recommended permanent fix inside the repo):**
   Run `python3 setup.py` → Category **`7` (Android NDK)** and accept the prompt to add the short `.cxx` staging directory fix (or pass `--reanimated-cxx-dir D:/cxx/rnr`). This injects an idempotent block into `android/build.gradle`:
   ```groovy
   // BEGIN rn-template Reanimated CXX fix
   subprojects { proj ->
     proj.plugins.withId("com.android.library") {
       if (proj.name == "react-native-reanimated") {
         proj.android.externalNativeBuild.cmake.buildStagingDirectory = file("D:/cxx/rnr")
       }
     }
   }
   ```
   And for **`:app`**, put `buildStagingDirectory` **directly inside `android/app/build.gradle`** (setting it from root `android/build.gradle` throws `It is too late to set buildStagingDirectory` because `:app` has already read the property during evaluation):
   ```groovy
   android {
     // BEGIN rn-template App CXX fix
     externalNativeBuild {
       cmake {
         buildStagingDirectory file("D:/cxx/rnr_app")
         version "3.31.4" // auto-detected by setup.py
       }
     }
     defaultConfig {
       externalNativeBuild {
         cmake {
           arguments "-DCMAKE_OBJECT_PATH_MAX=128"
         }
       }
     }
     // END rn-template App CXX fix
   }
   // END rn-template Reanimated CXX fix
   ```
2. **Map a shorter drive letter with `subst` (zero config change):**
   ```powershell
   subst Z: D:\Dev\Production\your-app
   cd Z:\
   Remove-Item -Recurse -Force "Z:\node_modules\react-native-reanimated\android\.cxx"
   bun run android
   ```
   *(Remove later with `subst Z: /D`.)*
3. **Move the repository to a shorter folder** (for example, `D:\app`).
4. **Enable Windows Long Paths** (Admin PowerShell) and update CMake past `3.22.1` in Android Studio (**SDK Manager → SDK Tools → CMake**):
   ```powershell
   New-ItemProperty -Path "HKLM:\SYSTEM\CurrentControlSet\Control\FileSystem" -Name "LongPathsEnabled" -Value 1 -PropertyType DWORD -Force
   ```

**If it still fails:** Delete the partial CMake cache before retrying:

```powershell
Remove-Item -Recurse -Force "node_modules\react-native-reanimated\android\.cxx"
```

---



**Why `buildStagingDirectory` alone can still fail on `:app`:**
CMake embeds your project folder path inside the relative `.o` path (e.g., `.../D_/Dev/Production/your-app/node_modules/react-native-gesture-handler/.../RNGestureHandlerDetectorShadowNode.cpp.o` = **278 chars alone**). Older `cmake 3.22.1`'s bundled `ninja.exe` strictly enforces Windows's 260-char `Stat()` limit. `setup.py` now **auto-detects your newest installed CMake** (`<sdk>/cmake/*`) and pins `version "<latest>"` in both `android/build.gradle` and `android/app/build.gradle`. Install CMake `3.31.x+` (Android Studio → **SDK Manager → SDK Tools → Show Package Details → CMake**) or run from a short path (`subst Z: <repo>`).

**Common Gradle closure pitfall:** Never write `plugins.withId("com.android.library") { proj -> }` — `withId` passes the `LibraryPlugin` instance, not the `Project`, causing `No such property: name for class: com.android.build.gradle.LibraryPlugin`. Put `proj ->` on `subprojects { proj -> }` instead.

---

## 2. Very Slow Android Native Builds (`Hard link ... failed. Doing a slower copy instead`)

**Symptom:** Build takes 25–40 minutes with repeated warnings:

```text
C/C++: Hard link from 'C:\Users\<User>\.gradle\...' to 'D:\Dev\...\obj\arm64-v8a\libreactnative.so' failed. Doing a slower copy instead.
```

**Cause:** NTFS cannot hard-link files across different drives (`C:` Gradle cache → `D:` project).

**Fix:** Set `GRADLE_USER_HOME` to a folder on the **same drive** as your project (for example, `D:\Dev\.gradle`):

```powershell
setx GRADLE_USER_HOME "D:\Dev\.gradle"
```

Restart your terminal and rebuild.

---

## 3. `[CXX1101] NDK at <path> did not have a source.properties file`

**Symptom:**

```text
[CXX1101] NDK at D:\Dev\Android\ndk\27.1.12297006 did not have a source.properties file
```

**Cause:** Either the NDK download is corrupted/incomplete (missing `source.properties`), or React Native / `:react-native-worklets` is validating a hardcoded NDK version you don't have installed.

**Fixes:**

1. **Auto-detect & override with `setup.py`:**
   ```bash
   python3 setup.py --ndk-version auto --yes
   ```
   `setup.py` skips broken folders missing `source.properties`, selects the highest valid installed NDK, and patches **all three** places:
   - `android/build.gradle` — inserts `allprojects { ext { ndkVersion = "..." } }` and `subprojects { plugins.withId("com.android.library" | "com.android.application") { android { ndkVersion = "..."; ndkPath = "..." } } }` **before** `apply plugin:` so `:react-native-worklets` and every native C++ module pick it up before validation.
   - `android/app/build.gradle` (and `android/app/src/build.gradle` if present) — sets `ndkVersion` and `ndkPath` inside `android { ... }` using forward slashes (`D:/Dev/Android/ndk/...`).
   - `android/gradle.properties` — sets `android.ndkVersion=<version>`.
2. **Reinstall the corrupted NDK folder manually:**
   ```powershell
   Remove-Item -Recurse -Force "D:\Dev\Android\ndk\27.1.12297006"
   & "D:\Dev\Android\cmdline-tools\latest\bin\sdkmanager.bat" "ndk;27.1.12297006"
   ```

---

## 4. `adb connect <ip>:5555` Timeout (`10060`)

**Cause:** Modern Android Wireless Debugging uses a dynamic port unless you enable TCP `5555` over USB first, or the phone and PC are on isolated Wi-Fi subnets.

**Fixes:**

- **USB once → Wi-Fi:** Plug in via USB and run `adb tcpip 5555`, unplug, then run `adb connect <phone-ip>:5555`.
- **Wireless Pairing Code (Android 11+):** Enable **Developer Options → Wireless debugging → Pair device with pairing code**, then run:
  ```powershell
  adb pair <ip>:<pairing-port>
  adb connect <ip>:<connect-port>
  ```

---

## 5. Expo Go Warnings & Crashes

- **`Couldn't find a navigation object` (`useIsFocused`)**: Fixed in `src/components/ui/focus-aware-status-bar.tsx` by importing `useIsFocused` from `expo-router` instead of `@react-navigation/native`.
- **`'Splashscreen.setOptions' cannot be used in Expo Go`**: Fixed in `src/app/_layout.tsx` by guarding with `!isRunningInExpoGo()` from `'expo'`.
- **`[Reanimated] Dependencies should only be used on the web`**: Upstream third-party warning printed directly to Metro console; silenced via `configureReanimatedLogger({ level: ReanimatedLogLevel.error, strict: false })` in `src/app/_layout.tsx` while preserving real errors.
- **`SafeAreaView has been deprecated`**: App code already imports `SafeAreaView` from `react-native-safe-area-context` (`src/components/ui/index.tsx`); upstream warning suppressed via `LogBox.ignoreLogs`.
- **AGP 9/10 deprecation warnings** (`android.builtInKotlin=false`, `android.newDsl=false`, `applicationVariants`): Harmless warnings from Expo SDK 58's generated Gradle project — safe to ignore.

---

## 6. Dark Mode Text Contrast or Invisible Status Bar

**Fixed in template:**

- `ThemeProvider`, `DarkTheme`, and `DefaultTheme` are imported from **`expo-router`** (not `@react-navigation/native`) in `src/app/_layout.tsx` and `src/components/ui/use-theme-config.tsx`.
- Root `<StatusBar style={theme.dark ? 'light' : 'dark'} />` lives inside `<Providers>` in `src/app/_layout.tsx`.
- `SystemUI.setBackgroundColorAsync(theme.colors.background)` syncs the native window behind the status bar on Android and iOS so dark mode never renders light icons on a light window.

---

## 7. Expo Go vs Native Build Storage (`react-native-mmkv`)

`src/lib/storage.tsx` auto-detects the runtime using `expo-constants`:

- **Expo Go** (`ExecutionEnvironment.StoreClient`): Uses `@react-native-async-storage/async-storage` with an in-memory `Map` cache.
- **Dev / Preview / Production builds**: Lazily loads native `react-native-mmkv` + `react-native-nitro-modules` for full synchronous speed.

Always import from `@/lib/storage`. Switch modes anytime via `python3 setup.py` → Category **`6` (Runtime Mode)**.

---

## 8. Windows `PermissionError: [WinError 5]` When Resetting `.git`

Fixed in `setup.py` via `rmtree_force()`, which clears read-only file attributes on `.git/objects/*` before deleting (compatible with both Python 3.12+ `onexc` and older Python 3 `onerror`).

---

## 9. CI, TypeScript, Expo Doctor & Jest Gotchas

- **Missing `pnpm-lock.yaml` in CI**: `.github/actions/setup-node-pnpm-install/action.yml` checks for lockfile presence before caching, and `pnpm-lock.yaml` is committed.
- **Expo Doctor TypeScript mismatch**: Pinned to `~6.0.3` for Expo SDK 58; `tsconfig.json` removes deprecated `baseUrl`, uses `paths`, and includes `types: ["jest", "node"]`.
- **Jest ESM / RNTL v14**: `@react-navigation/native` is explicitly listed, `standard-navigation` is in `jest.config.js` `transformIgnorePatterns`, and all 5 test suites use async `await render(...)` / `await setup(...)`.
