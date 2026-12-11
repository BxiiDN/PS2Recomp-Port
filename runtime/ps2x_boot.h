// PS2Recomp-Port boot helper, included by ps2xRuntime/src/main.cpp (see
// scripts/apply_runtime_patches.py). MIT licensed.
//
// Finds the guest ELF without a command line, so a double-click on Windows and
// a tap on Android both work, and shows a readable error screen instead of
// closing silently when nothing is found.
//
// Order:
//   1. argv[1]                                   (desktop command line)
//   2. Android: copy APK assets "disc/*" into the app's files folder if missing
//   3. PS2X_DEFAULT_BOOT_ELF if that file exists (Android build-time path)
//   4. SYSTEM.CNF (BOOT2) in: <exe>/game, <exe>, Android files folder
//   5. otherwise: error screen listing every place that was searched
#pragma once

#include "raylib.h"

#include <algorithm>
#include <cctype>
#include <cstdio>
#include <filesystem>
#include <fstream>
#include <sstream>
#include <string>
#include <vector>

#if defined(__ANDROID__)
#include <android/asset_manager.h>
#include <android/native_activity.h>
#include <android_native_app_glue.h>
extern "C" struct android_app *GetAndroidApp(void);
#endif

namespace ps2x_boot
{
    namespace fs = std::filesystem;

    inline std::string lower(std::string s)
    {
        std::transform(s.begin(), s.end(), s.begin(), [](unsigned char c) { return static_cast<char>(std::tolower(c)); });
        return s;
    }

    // argv[0] is the full path when started from Explorer or a shortcut.
    inline fs::path exeDir(const char *argv0)
    {
        std::error_code ec;
        if (argv0 && *argv0)
            return fs::absolute(fs::path(argv0), ec).parent_path();
        return fs::current_path(ec);
    }

    // Case-insensitive lookup of a file name inside a folder.
    inline fs::path findIn(const fs::path &dir, const std::string &name)
    {
        std::error_code ec;
        if (fs::exists(dir / name, ec))
            return dir / name;
        const std::string want = lower(name);
        for (const auto &e : fs::directory_iterator(dir, ec))
            if (lower(e.path().filename().string()) == want)
                return e.path();
        return {};
    }

    // BOOT2 = cdrom0:\SLUS_203.12;1  ->  SLUS_203.12
    inline std::string boot2Name(const fs::path &cnf)
    {
        std::ifstream in(cnf);
        std::string line;
        while (std::getline(in, line))
        {
            std::string l = lower(line);
            if (l.find("boot2") == std::string::npos)
                continue;
            auto eq = line.find('=');
            if (eq == std::string::npos)
                continue;
            std::string v = line.substr(eq + 1);
            auto colon = v.find(':');
            if (colon != std::string::npos)
                v = v.substr(colon + 1);
            v.erase(std::remove_if(v.begin(), v.end(), [](unsigned char c) { return std::isspace(c); }), v.end());
            while (!v.empty() && (v.front() == '\\' || v.front() == '/'))
                v.erase(v.begin());
            auto semi = v.find(';');
            if (semi != std::string::npos)
                v = v.substr(0, semi);
            auto slash = v.find_last_of("\\/");
            if (slash != std::string::npos)
                v = v.substr(slash + 1);
            return v;
        }
        return {};
    }

    inline fs::path fromSystemCnf(const fs::path &dir)
    {
        std::error_code ec;
        if (!fs::is_directory(dir, ec))
            return {};
        const fs::path cnf = findIn(dir, "SYSTEM.CNF");
        if (cnf.empty())
            return {};
        const std::string name = boot2Name(cnf);
        return name.empty() ? fs::path{} : findIn(dir, name);
    }

#if defined(__ANDROID__)
    inline fs::path androidFilesDir()
    {
        android_app *app = GetAndroidApp();
        if (app && app->activity && app->activity->externalDataPath)
            return fs::path(app->activity->externalDataPath);
        return {};
    }

    // Copies APK assets under "disc/" into the files folder (only missing files).
    inline void installBundledDisc(const fs::path &dest)
    {
        android_app *app = GetAndroidApp();
        if (!app || !app->activity || !app->activity->assetManager || dest.empty())
            return;
        AAssetManager *am = app->activity->assetManager;
        AAssetDir *dir = AAssetManager_openDir(am, "disc");
        if (!dir)
            return;
        std::error_code ec;
        fs::create_directories(dest, ec);
        while (const char *name = AAssetDir_getNextFileName(dir))
        {
            const fs::path out = dest / name;
            if (fs::exists(out, ec))
                continue;
            AAsset *a = AAssetManager_open(am, (std::string("disc/") + name).c_str(), AASSET_MODE_STREAMING);
            if (!a)
                continue;
            std::ofstream f(out, std::ios::binary);
            char buf[65536];
            int n;
            while ((n = AAsset_read(a, buf, sizeof(buf))) > 0)
                f.write(buf, n);
            AAsset_close(a);
        }
        AAssetDir_close(dir);
    }
#endif

    [[noreturn]] inline void fatalScreen(const std::string &message)
    {
        // A window with the message, so the app never "just closes".
        SetTraceLogLevel(LOG_WARNING);
        InitWindow(960, 540, "PS2Recomp-Port");
        SetTargetFPS(30);
        const double until = GetTime() + 60.0;
        while (!WindowShouldClose() && GetTime() < until)
        {
            BeginDrawing();
            ClearBackground(Color{18, 18, 24, 255});
            const int fs = std::max(16, GetScreenHeight() / 30);
            int y = fs;
            std::istringstream lines(message);
            std::string line;
            while (std::getline(lines, line))
            {
                DrawText(line.c_str(), fs, y, fs, RAYWHITE);
                y += fs + fs / 2;
            }
            EndDrawing();
        }
        // no CloseWindow(): on Windows the name collides with user32's CloseWindow at link
        // time (lld-link "CloseWindow was replaced"); process exit releases the window.
        std::_Exit(2);
    }

    inline fs::path found(const fs::path &p, const char *how)
    {
        std::printf("ps2x_boot: %s -> %s\n", how, p.string().c_str());
        std::fflush(stdout);
        return p;
    }

    inline fs::path resolve(int argc, char *argv[])
    {
        if (argc >= 2 && argv[1] && argv[1][0] != '\0')
            return found(fs::path(argv[1]), "command line");

        std::vector<fs::path> dirs;
        std::error_code ec;
#if defined(__ANDROID__)
        const fs::path files = androidFilesDir();
        installBundledDisc(files);
#endif
#if defined(PS2X_DEFAULT_BOOT_ELF)
        {
            const fs::path configured(PS2X_DEFAULT_BOOT_ELF);
            if (fs::exists(configured, ec))
                return found(configured, "build-time path");
            dirs.push_back(configured.parent_path());
        }
#endif
#if defined(__ANDROID__)
        if (!files.empty())
            dirs.push_back(files);
#else
        const fs::path here = exeDir(argc > 0 ? argv[0] : nullptr);
        dirs.push_back(here / "game");
        dirs.push_back(here);
#endif
        for (const fs::path &d : dirs)
        {
            const fs::path elf = fromSystemCnf(d);
            if (!elf.empty())
                return found(elf, "SYSTEM.CNF");
        }

        std::string msg = "PS2Recomp-Port: no game found.\n\n"
                          "Copy the extracted disc (SYSTEM.CNF + the boot ELF + all other files)\n"
                          "into one of these folders, then start again:\n";
        for (const fs::path &d : dirs)
            msg += "  " + d.string() + "\n";
        msg += "\nOn Windows you can also drag the ELF onto ps2EntryRunner.exe.";
        std::printf("ps2x_boot: no game found\n%s\n", msg.c_str());
        std::fflush(stdout);
        fatalScreen(msg);
    }
}
