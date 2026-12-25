"""Interactive wizard, 11-category Configuration Menu, CLI flags, and JSON orchestrator."""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

from . import ui
from .ai_docs import apply_ai_docs, get_ai_docs_status
from .android import (
    _default_cxx_dir,
    apply_ndk_version,
    detect_current_ndk_setting,
    detect_installed_cmakes,
    detect_installed_ndks,
)
from .auth import (
    AUTH_PROVIDERS,
    apply_auth_provider,
    detect_current_auth_provider,
    parse_oauth_list,
    sync_auth_dependencies,
)
from .config import CONFIG_SCHEMA, apply_config, detect_current_values
from .pm import PM_CONFIG, apply_package_manager, detect_current_pm, run_orchestrator_actions
from .storage import (
    _mode_package_specs,
    apply_runtime_mode,
    detect_current_mode,
    missing_mode_packages,
    sync_mode_dependencies,
)
from .ui import (
    _installed_in_project,
    bold,
    cyan,
    dim,
    green,
    load_state,
    prompt,
    prompt_bool,
    red,
    run_step,
    save_state,
    schemify,
    slugify,
    validate_hex_color,
    validate_package_id,
    validate_scheme,
    validate_semver,
    validate_slug,
    validate_url_or_empty,
    validate_uuid_or_empty,
    yellow,
)


def run_reset_project(dry_run: bool, yes: bool = True) -> dict[str, object]:
    """Run scripts/reset-project.js to minimize the app to 2 tabs (Home + Settings)."""
    script = ui.ROOT / "scripts" / "reset-project.js"
    if not script.exists():
        return {"step": "reset_project", "command": "node scripts/reset-project.js", "ok": False, "returncode": 1, "stderr_tail": "scripts/reset-project.js not found"}
    cmd = ["node", str(script.relative_to(ui.ROOT))]
    if dry_run:
        cmd.append("--dry-run")
    elif yes:
        cmd.append("--yes")
    return run_step(cmd, "reset_project")

def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Interactively configure this Expo SDK 58 React Native template."
    )
    parser.add_argument("--name", help="App display name (e.g. MyAwesomeApp)")
    parser.add_argument("--slug", help="Expo slug & package.json name (kebab-case)")
    parser.add_argument("--package", help="Android package name (e.g. com.acme.myapp)")
    parser.add_argument("--bundle-id", help="iOS bundle identifier (defaults to Android package)")
    parser.add_argument("--scheme", help="URL scheme for deep linking")
    parser.add_argument("--owner", help="Expo account owner / organization")
    parser.add_argument("--eas-project-id", help="EAS Project ID UUID (empty to clear)")
    parser.add_argument("--version", help="Initial app version (semver, e.g. 1.0.0)")
    parser.add_argument("--api-url", help="EXPO_PUBLIC_API_URL for .env")
    parser.add_argument("--repo-url", help="GitHub repository URL (empty to remove)")
    parser.add_argument("--bg-color", help="Splash & adaptive icon background hex color")
    parser.add_argument("--reset-git", action="store_true", help="Reset .git history and run git init")
    parser.add_argument("--remove-cli-docs", action="store_true", help="Remove template cli/ and docs/ folders")
    parser.add_argument("--replace-readme", action="store_true", help="Replace README.md with README-project.md")
    parser.add_argument("--pm", choices=["pnpm", "npm", "yarn", "bun"], help="Preferred package manager")
    parser.add_argument("--delete-other-pm-files", action="store_true", help="Remove lockfiles/configs for other package managers")
    parser.add_argument("--mode", choices=["dev-build", "expo-go"], help="Runtime mode: dev-build (MMKV, default) or expo-go (AsyncStorage)")
    parser.add_argument("--ndk-version", help="Android NDK version (e.g. 27.1.12297006) or 'auto' to use latest valid installed NDK")
    parser.add_argument("--reanimated-cxx-dir", help="Short CMake .cxx staging dir for react-native-reanimated (fixes Windows 260-char MAX_PATH failure, e.g. D:/cxx/rnr)")
    parser.add_argument("--full", action="store_true", help="Force full first-time wizard even if already initialized")
    parser.add_argument("--status", action="store_true", help="Inspect current configuration and state without modifying files")
    parser.add_argument("--schema", action="store_true", help="Print JSON schema for --config files and exit")
    parser.add_argument("--config", help="Path to a JSON config file to apply non-interactively")
    parser.add_argument("--preset", choices=["minimal", "standard", "full"], help="Orchestrator preset (full enables --install and --verify)")
    parser.add_argument("--install", action="store_true", help="Run package manager install after applying changes")
    parser.add_argument("--verify", action="store_true", help="Run type-check, lint, lint:translations, and test after applying changes")
    parser.add_argument("--oauth", type=str, help="Comma-separated OAuth providers for useSocialAuth (google,microsoft,apple,github or none)")
    parser.add_argument("--auth", choices=["custom", "supabase", "firebase", "clerk"], help="Configure auth provider boilerplate (custom, supabase, firebase, clerk)")
    parser.add_argument("--reset-project", action="store_true", help="Minimize app to 2 tabs (blank Home + Settings) with backup")
    parser.add_argument("--ai-docs", choices=["keep", "init", "bootstrap", "reset"], help="Manage two-tier .ai/ docs (bootstrap drafts unset human docs & updates live agent docs)")
    parser.add_argument("--json", action="store_true", help="Emit machine-readable JSON output for agents and CI")
    parser.add_argument("--dry-run", action="store_true", help="Preview changes without modifying files")
    parser.add_argument("-y", "--yes", action="store_true", help="Skip confirmation prompt")
    return parser.parse_args()





def run_category_menu(args: argparse.Namespace) -> None:
    """Interactive categorized menu shown on subsequent launches after first-time setup."""
    while True:
        current = detect_current_values()
        current_pm = detect_current_pm()
        current_mode = detect_current_mode()

        print()
        print(bold(cyan("╔══════════════════════════════════════════════════════╗")))
        print(bold(cyan("║         rn-template Configuration Menu               ║")))
        print(bold(cyan("╚══════════════════════════════════════════════════════╝")))
        print(dim(f"Project already initialized ({ui.get_state_file().name} found). Pick a category:\n"))

        id_info = f"({current['name']}, {current['slug']}, v{current['version']}, {current['scheme']}://)"
        pkg_info = f"({current['package']} / {current['bundle_id']})"
        eas_info = f"(owner: {current['owner'] or 'none'}, project: {current['eas_project_id'] or 'unset'})"
        env_info = f"(API: {current['api_url']}, bg: {current['bg_color']})"
        print(f"  {cyan('1')} {bold('App Identity')}        {dim(id_info)}")
        print(f"  {cyan('2')} {bold('Store & Bundle IDs')}  {dim(pkg_info)}")
        print(f"  {cyan('3')} {bold('Expo / EAS Config')}   {dim(eas_info)}")
        print(f"  {cyan('4')} {bold('Env & Branding')}      {dim(env_info)}")
        print(f"  {cyan('5')} {bold('Package Manager')}     {dim(f'(current: {current_pm})')}")
        mode_label = "dev-build (MMKV)" if current_mode == "dev-build" else "expo-go (AsyncStorage)"
        ai_st = get_ai_docs_status()
        ai_info = f"(rules: {ai_st['human_rules_status']}, goals: {ai_st['human_goals_status']})"
        ndk_setting = detect_current_ndk_setting()
        ndk_info = detect_installed_ndks()
        valid_ndks = ndk_info["installed_valid"]
        assert isinstance(valid_ndks, list)
        ndk_summary = f"(setting: {ndk_setting}, valid: {', '.join(valid_ndks) if valid_ndks else 'none'})"
        print(f"  {cyan('6')} {bold('Runtime Mode')}        {dim(f'(current: {mode_label})')}")
        print(f"  {cyan('7')} {bold('Android NDK')}         {dim(ndk_summary)}")
        print(f"  {cyan('8')} {bold('Template Cleanup')}    {dim('(reset .git, remove cli/docs, swap README)')}")
        print(f"  {cyan('9')} {bold('AI Agent Docs')}       {dim(ai_info)}")
        print(f"  {cyan('10')} {bold('Auth Provider')}      {yellow('[EXPERIMENTAL]')} {dim(f'(current: {detect_current_auth_provider()})')}")
        print(f"  {cyan('11')} {bold('Run Full Wizard')}    {dim('(show all options in sequence)')}")
        print(f"  {cyan('0')} {bold('Exit')}")
        print()

        choice = prompt("Select a category (0-10)", "0")
        if choice == "0":
            print(dim("Goodbye!"))
            return
        if choice == "11":
            run_full_wizard(args)
            return

        cfg: dict[str, object] = {
            **current,
            "mode": current_mode,
            "pm": current_pm,
            "ndk_version": ndk_setting,
            "delete_other_pm": False,
            "reset_git": False,
            "remove_cli_docs": False,
            "replace_readme": False,
        }

        if choice == "1":
            print(f"\n{bold('App Identity')}")
            name = prompt("App display name", current["name"])
            slug = prompt("Expo slug / package.json name", slugify(name), validate_slug)
            scheme = prompt("Deep-link URL scheme", schemify(name), validate_scheme)
            version = prompt("App version", current["version"], validate_semver)
            cfg.update({"name": name, "slug": slug, "scheme": scheme, "version": version})
        elif choice == "2":
            print(f"\n{bold('Store & Bundle IDs')}")
            package = prompt("Android package name", current["package"], validate_package_id)
            bundle_id = prompt("iOS bundle identifier", package, validate_package_id)
            cfg.update({"package": package, "bundle_id": bundle_id})
        elif choice == "3":
            print(f"\n{bold('Expo / EAS Config')}")
            owner = prompt("Expo account owner (username or org)", current["owner"], allow_empty=True)
            eas_project_id = prompt(
                "EAS Project ID (leave blank to run `eas init` later)",
                current["eas_project_id"],
                validate_uuid_or_empty,
                allow_empty=True,
            )
            cfg.update({"owner": owner, "eas_project_id": eas_project_id})
        elif choice == "4":
            print(f"\n{bold('Environment & Branding')}")
            api_url = prompt("API base URL (.env EXPO_PUBLIC_API_URL)", current["api_url"], validate_url_or_empty, allow_empty=True)
            repo_url = prompt("GitHub repository URL (optional)", current["repo_url"], validate_url_or_empty, allow_empty=True)
            bg_color = prompt("Splash & adaptive icon background color", current["bg_color"], validate_hex_color)
            cfg.update({"api_url": api_url, "repo_url": repo_url, "bg_color": bg_color})
        elif choice == "5":
            print(f"\n{bold('Package Manager')}")
            pm_map = {"1": "pnpm", "2": "npm", "3": "yarn", "4": "bun"}
            default_idx = {"pnpm": "1", "npm": "2", "yarn": "3", "bun": "4"}.get(current_pm, "1")
            print(f"  {cyan('1')} pnpm  {cyan('2')} npm  {cyan('3')} yarn  {cyan('4')} bun")
            pm_pick = prompt("Choose package manager (1-4)", default_idx)
            pm = pm_map.get(pm_pick.strip(), current_pm)
            delete_others = prompt_bool(f"Delete config/lock files for package managers other than {pm}?", False)
            cfg.update({"pm": pm, "delete_other_pm": delete_others})
        elif choice == "6":
            print(f"\n{bold('Runtime Mode (Expo Go vs Native Build)')}")
            default_mode_idx = "2" if current_mode == "expo-go" else "1"
            print(f"  {cyan('1')} Development / Native Build {dim('(react-native-mmkv + Nitro — fastest, full native)')}")
            print(f"  {cyan('2')} Expo Go                    {dim('(AsyncStorage adapter — instant preview, no rebuild)')}")
            mode_pick = prompt("Choose runtime mode (1 or 2)", default_mode_idx)
            chosen_mode = "expo-go" if mode_pick.strip() == "2" else "dev-build"
            cfg["mode"] = chosen_mode
            _, other_candidates = _mode_package_specs(chosen_mode)
            other_installed = _installed_in_project(other_candidates)
            if other_installed:
                other_list = ", ".join(other_installed)
                cfg["remove_inactive_mode_pkgs"] = prompt_bool(
                    f"Remove inactive package(s) ({other_list})? (No keeps them installed)",
                    True,
                )
            else:
                cfg["remove_inactive_mode_pkgs"] = True
        elif choice == "7":
            print(f"\n{bold('Android NDK Configuration')}")
            broken_ndks = ndk_info["installed_broken"]
            assert isinstance(broken_ndks, list)
            print(f"  SDK path:    {ndk_info['sdk_path'] or '(not detected)'}")
            print(f"  Valid NDKs:  {', '.join(valid_ndks) if valid_ndks else '(none with source.properties)'}")
            if broken_ndks:
                print(yellow(f"  Broken NDKs (missing source.properties): {', '.join(broken_ndks)}"))
            default_pick = valid_ndks[0] if (ndk_setting == "auto" and valid_ndks) else ndk_setting
            entered = prompt("NDK version or 'auto' (uses latest valid installed)", default_pick)
            cfg["ndk_version"] = entered.strip() or "auto"
            if not (ui.ROOT / "android").exists():
                cfg["run_prebuild"] = prompt_bool("android/ folder not found. Run prebuild:development first to inject ndkVersion & ndkPath?", True)
            print()
            print(yellow("  ⚠ Windows MAX_PATH Warning: react-native-reanimated CMake/Ninja builds can fail with"))
            print(yellow("    `ninja: error: mkdir(...): No such file or directory` if your project path exceeds 260 chars."))
            if prompt_bool("Add optional Reanimated short .cxx staging dir fix to android/build.gradle?", os.name == "nt"):
                cfg["reanimated_cxx_dir"] = prompt("Short .cxx staging directory", _default_cxx_dir())
            else:
                cfg["reanimated_cxx_dir"] = ""
                print(yellow("  ! Skipped. If Ninja fails on Windows, re-run Category 7, use `subst Z: <repo>`, or see TROUBLESHOOTING.md."))
        elif choice == "8":
            print(f"\n{bold('Template Cleanup')}")
            cfg["reset_git"] = prompt_bool("Reset .git history and initialize a fresh repo?", False)
            cfg["remove_cli_docs"] = prompt_bool("Remove template cli/ and docs/ directories?", False)
            cfg["replace_readme"] = prompt_bool("Replace README.md with README-project.md?", False)
            cfg["run_reset_project"] = prompt_bool("Minimize app to 2-tab starter (blank Home + Settings)?", False)
        elif choice == "9":
            print(f"\n{bold('AI Agent Docs (.ai/)')}")
            print(f"  {cyan('1')} bootstrap {dim('(update live .ai/agent/ + draft unset .ai/human/ docs)')}")
            print(f"  {cyan('2')} init      {dim('(ensure .ai/ folders exist without overwriting)')}")
            print(f"  {cyan('3')} reset     {dim('(reset .ai/agent/ while protecting .ai/human/)')}")
            print(f"  {cyan('4')} keep      {dim('(do nothing)')}")
            pick = prompt("Choose AI docs action (1-4)", "1")
            cfg["ai_docs"] = {"1": "bootstrap", "2": "init", "3": "reset", "4": "keep"}.get(pick.strip(), "bootstrap")
        elif choice == "10":
            print(f"\n{bold('Auth Provider')} {yellow('[EXPERIMENTAL]')}")
            print(f"  {yellow('⚠ Warning:')} Experimental feature — may introduce breaking changes (overwrites login-screen.tsx & layout auth markers).")
            cur_auth = detect_current_auth_provider()
            auth_map = {"1": "custom", "2": "supabase", "3": "firebase", "4": "clerk"}
            def_idx = {"custom": "1", "supabase": "2", "firebase": "3", "clerk": "4"}.get(cur_auth, "1")
            print(f"  {cyan('1')} Custom REST / JWT  {dim('(zero extra deps, uses EXPO_PUBLIC_API_URL)')}")
            print(f"  {cyan('2')} Supabase Auth      {dim('(@supabase/supabase-js + MMKV/AsyncStorage adapter)')}")
            print(f"  {cyan('3')} Firebase Auth      {dim('(firebase modular SDK + EXPO_PUBLIC_FIREBASE_*)')}")
            print(f"  {cyan('4')} Clerk Auth (Expo)  {dim('(@clerk/expo + tokenCache helper)')}")
            auth_pick = prompt("Choose auth provider (1-4)", def_idx)
            chosen_auth = auth_map.get(auth_pick.strip(), cur_auth)
            cfg["auth_provider"] = chosen_auth
            print(f"\n  {bold('OAuth providers (for useSocialAuth hook):')}")
            print(f"    {cyan('1')} google  {cyan('2')} microsoft  {cyan('3')} apple  {cyan('4')} github  {dim('(or none)')}")
            oauth_raw = prompt("Select OAuth providers (comma-separated)", "google,microsoft")
            cfg["oauth_providers"] = parse_oauth_list(oauth_raw)
            auth_pkgs = AUTH_PROVIDERS[chosen_auth]["packages"]
            assert isinstance(auth_pkgs, list)
            if auth_pkgs:
                cfg["install_auth_sdk"] = prompt_bool(
                    f"Install {', '.join(auth_pkgs)} with {cfg['pm']}?", True
                )
            else:
                cfg["install_auth_sdk"] = False
            other_auth_pkgs = [
                pkg for pid, pdata in AUTH_PROVIDERS.items() if pid != chosen_auth for pkg in pdata["packages"]
            ]
            other_auth_inst = _installed_in_project(other_auth_pkgs)
            if other_auth_inst:
                cfg["remove_inactive_auth_pkgs"] = prompt_bool(
                    f"Remove inactive auth package(s) ({', '.join(other_auth_inst)})?", False
                )
            else:
                cfg["remove_inactive_auth_pkgs"] = False
        else:
            print(red("  ✗ Please enter a number from 0 to 11."))
            continue

        if args.dry_run:
            changed = apply_config(cfg, dry_run=True)
            if choice == "5":
                changed.extend(apply_package_manager(str(cfg["pm"]), bool(cfg["delete_other_pm"]), dry_run=True))
            if choice == "6":
                target_mode = str(cfg["mode"])
                remove_inactive = bool(cfg.get("remove_inactive_mode_pkgs", True))
                changed.extend(apply_runtime_mode(target_mode, dry_run=True, remove_inactive=remove_inactive))
                if target_mode != current_mode or missing_mode_packages(target_mode):
                    pm_cmd = str(
                        sync_mode_dependencies(
                            target_mode, str(cfg["pm"]), dry_run=True, remove_inactive=remove_inactive
                        )["command"]
                    )
                    changed.append(f"would run: {pm_cmd} (sync {target_mode} dependencies)")
            if choice == "7":
                changed.extend(apply_ndk_version(str(cfg["ndk_version"]), dry_run=True, reanimated_cxx_dir=str(cfg.get("reanimated_cxx_dir", ""))))
            if choice == "8" and cfg.get("run_reset_project"):
                changed.append("would run: node scripts/reset-project.js --yes (Home + Settings)")
            if choice == "9":
                changed.extend(apply_ai_docs(str(cfg.get("ai_docs", "bootstrap")), cfg, dry_run=True))
            if choice == "10":
                ap = str(cfg.get("auth_provider", "custom"))
                changed.extend(apply_auth_provider(ap, dry_run=True, oauth_providers=list(cfg.get("oauth_providers", ["google", "microsoft"]))))
                preview_a = sync_auth_dependencies(
                    ap,
                    str(cfg["pm"]),
                    dry_run=True,
                    install_sdk=bool(cfg.get("install_auth_sdk", False)),
                    remove_inactive=bool(cfg.get("remove_inactive_auth_pkgs", False)),
                )
                if preview_a["command"] != "(no SDK changes needed)":
                    changed.append(f"would run: {preview_a['command']}")
            print(yellow("\nDRY RUN — would update:"))
            for item in changed or ["(no changes)"]:
                print(f"  • {item}")
            continue

        if not prompt_bool("Apply these changes?", True):
            print(yellow("Skipped."))
            continue

        changed = apply_config(cfg, dry_run=False)
        if choice == "5":
            changed.extend(apply_package_manager(str(cfg["pm"]), bool(cfg["delete_other_pm"]), dry_run=False))
        mode_install_result: dict[str, object] | None = None
        if choice == "6":
            target_mode = str(cfg["mode"])
            target_pm = str(cfg["pm"])
            remove_inactive = bool(cfg.get("remove_inactive_mode_pkgs", True))
            mode_changed = target_mode != current_mode
            _, rem_candidates = _mode_package_specs(target_mode)
            pkgs_to_remove = _installed_in_project(rem_candidates) if remove_inactive else []
            changed.extend(apply_runtime_mode(target_mode, dry_run=False, remove_inactive=remove_inactive))
            missing_before = missing_mode_packages(target_mode)
            if mode_changed or missing_before or pkgs_to_remove:
                preview = sync_mode_dependencies(
                    target_mode,
                    target_pm,
                    dry_run=True,
                    previous_remove_pkgs=pkgs_to_remove,
                    remove_inactive=remove_inactive,
                )
                reason = "mode changed" if mode_changed else (
                    f"removing {', '.join(pkgs_to_remove)}" if pkgs_to_remove else f"missing {', '.join(missing_before)}"
                )
                print(cyan(f"\n→ Running `{preview['command']}` ({reason})..."))
                mode_install_result = sync_mode_dependencies(
                    target_mode,
                    target_pm,
                    dry_run=False,
                    previous_remove_pkgs=pkgs_to_remove,
                    remove_inactive=remove_inactive,
                )
                if mode_install_result["ok"]:
                    changed.append(f"ran: {mode_install_result['command']}")
                    if mode_install_result.get("warning"):
                        print(yellow(f"  ⚠ {mode_install_result['warning']}"))
                else:
                    err_tail = str(mode_install_result.get("stderr_tail", "")).strip()
                    print(red(f"  ✗ `{mode_install_result['command']}` failed (exit {mode_install_result.get('returncode')})."))
                    if err_tail:
                        print(dim(f"    {err_tail.splitlines()[-1]}"))
                    print(yellow(f"  ! Run `{mode_install_result['command']}` manually to finish syncing dependencies."))
        if choice == "7":
            changed.extend(apply_ndk_version(str(cfg["ndk_version"]), dry_run=False, run_prebuild=bool(cfg.get("run_prebuild", False)), pm=str(cfg["pm"]), reanimated_cxx_dir=str(cfg.get("reanimated_cxx_dir", ""))))
        if choice == "8" and cfg.get("run_reset_project"):
            rp_res = run_reset_project(dry_run=False, yes=True)
            changed.append("ran: scripts/reset-project.js (Home + Settings)" if rp_res["ok"] else f"reset-project failed: {rp_res.get('stderr_tail', '')}")
        if choice == "9":
            changed.extend(apply_ai_docs(str(cfg.get("ai_docs", "bootstrap")), cfg, dry_run=False))
        if choice == "10":
            ap = str(cfg.get("auth_provider", "custom"))
            changed.extend(apply_auth_provider(ap, dry_run=False, oauth_providers=list(cfg.get("oauth_providers", ["google", "microsoft"]))))
            a_res = sync_auth_dependencies(
                ap,
                str(cfg["pm"]),
                dry_run=False,
                install_sdk=bool(cfg.get("install_auth_sdk", False)),
                remove_inactive=bool(cfg.get("remove_inactive_auth_pkgs", False)),
            )
            if a_res["command"] != "(no SDK changes needed)":
                if a_res["ok"]:
                    changed.append(f"ran: {a_res['command']}")
                else:
                    print(red(f"  ✗ `{a_res['command']}` failed (exit {a_res.get('returncode')})."))
                    print(yellow(f"  ! Run `{a_res['command']}` manually."))
        save_state(cfg, dry_run=False)
        print(green("\n✓ Updated!"))
        for item in changed:
            print(f"  {green('•')} {item}")
        if choice == "6":
            pm_info = PM_CONFIG.get(str(cfg["pm"]), PM_CONFIG["pnpm"])
            print(bold("\nNext steps:"))
            print(f"  • Clear Metro cache: {cyan(pm_info['run_prefix'] + 'start --clear')}")
            if cfg["mode"] == "dev-build":
                print(f"  • Rebuild native app: {cyan(pm_info['run_prefix'] + 'android')} (or {cyan(pm_info['run_prefix'] + 'ios')})")
            else:
                print(f"  • {dim('Expo Go works directly without a native rebuild.')}")
        if not prompt_bool("Configure another category?", False):
            break


def run_full_wizard(args: argparse.Namespace) -> None:
    current = detect_current_values()

    if not args.json:
        print()
        print(bold(cyan("╔══════════════════════════════════════════════════════╗")))
        print(bold(cyan("║   React Native (Expo SDK 58) Template Setup Wizard   ║")))
        print(bold(cyan("╚══════════════════════════════════════════════════════╝")))
        print(dim("Press Enter to accept the default shown in brackets.\n"))

    interactive = not args.yes

    if args.name is not None:
        name = args.name
    elif interactive:
        name = prompt("App display name", current["name"])
    else:
        name = current["name"]

    default_slug = slugify(name)
    if args.slug is not None:
        slug = args.slug
    elif interactive:
        slug = prompt("Expo slug / package.json name", default_slug, validate_slug)
    else:
        slug = default_slug

    default_pkg = f"com.example.{re.sub(r'[^a-z0-9]', '', slug)}"
    if args.package is not None:
        package = args.package
    elif interactive:
        package = prompt("Android package name", default_pkg, validate_package_id)
    else:
        package = default_pkg

    if args.bundle_id is not None:
        bundle_id = args.bundle_id
    elif interactive:
        bundle_id = prompt("iOS bundle identifier", package, validate_package_id)
    else:
        bundle_id = package

    default_scheme = schemify(name)
    if args.scheme is not None:
        scheme = args.scheme
    elif interactive:
        scheme = prompt("Deep-link URL scheme", default_scheme, validate_scheme)
    else:
        scheme = default_scheme

    if args.owner is not None:
        owner = args.owner
    elif interactive:
        owner = prompt("Expo account owner (username or org)", "", allow_empty=True)
    else:
        owner = current["owner"]

    if args.eas_project_id is not None:
        eas_project_id = args.eas_project_id
    elif interactive:
        eas_project_id = prompt(
            "EAS Project ID (leave blank to run `eas init` later)",
            "",
            validate_uuid_or_empty,
            allow_empty=True,
        )
    else:
        eas_project_id = ""

    if args.version is not None:
        version = args.version
    elif interactive:
        version = prompt("Initial app version", "1.0.0", validate_semver)
    else:
        version = "1.0.0"

    if args.api_url is not None:
        api_url = args.api_url
    elif interactive:
        api_url = prompt(
            "API base URL (.env EXPO_PUBLIC_API_URL)",
            current["api_url"],
            validate_url_or_empty,
            allow_empty=True,
        )
    else:
        api_url = current["api_url"]

    if args.repo_url is not None:
        repo_url = args.repo_url
    elif interactive:
        repo_url = prompt(
            "GitHub repository URL (optional)",
            "",
            validate_url_or_empty,
            allow_empty=True,
        )
    else:
        repo_url = ""

    if args.bg_color is not None:
        bg_color = args.bg_color
    elif interactive:
        bg_color = prompt(
            "Splash & Android adaptive icon background color",
            current["bg_color"],
            validate_hex_color,
        )
    else:
        bg_color = current["bg_color"]

    # Validate any CLI-supplied values
    for field_name, val, fn in [
        ("--slug", slug, validate_slug),
        ("--package", package, validate_package_id),
        ("--bundle-id", bundle_id, validate_package_id),
        ("--scheme", scheme, validate_scheme),
        ("--eas-project-id", eas_project_id, validate_uuid_or_empty),
        ("--version", version, validate_semver),
        ("--api-url", api_url, validate_url_or_empty),
        ("--repo-url", repo_url, validate_url_or_empty),
        ("--bg-color", bg_color, validate_hex_color),
    ]:
        err = fn(val)
        if err:
            print(red(f"Invalid {field_name}: {err}"))
            sys.exit(1)



    pm_map = {"1": "pnpm", "2": "npm", "3": "yarn", "4": "bun"}
    if args.pm is not None:
        pm = args.pm
    elif interactive:
        print()
        print(bold("Preferred package manager:"))
        print(f"  {cyan('1')} pnpm {dim('[default — fastest with strict lockfile]')}")
        print(f"  {cyan('2')} npm  {dim('(built into Node.js)')}")
        print(f"  {cyan('3')} yarn {dim('(Berry config with nodeLinker: node-modules)')}")
        print(f"  {cyan('4')} bun  {dim('(ultra-fast runtime & package manager)')}")
        pm_choice = prompt("Choose package manager (1-4)", "1")
        pm = pm_map.get(pm_choice.strip(), "pnpm")
    else:
        pm = "pnpm"

    if args.delete_other_pm_files:
        delete_other_pm = True
    elif interactive:
        delete_other_pm = prompt_bool(
            f"Delete config/lock files for package managers other than {pm}?",
            False,
        )
    else:
        delete_other_pm = False

    if args.mode is not None:
        runtime_mode = args.mode
    elif interactive:
        print()
        print(bold("Runtime mode:"))
        print(f"  {cyan('1')} Development Build {dim('(pure MMKV + Nitro — fastest, full native support) [default]')}")
        print(f"  {cyan('2')} Expo Go           {dim('(pure AsyncStorage — instant preview, no native rebuild)')}")
        choice = prompt("Choose runtime mode (1 or 2)", "1")
        runtime_mode = "expo-go" if choice.strip() == "2" else "dev-build"
    else:
        runtime_mode = "dev-build"

    _, wiz_other_candidates = _mode_package_specs(runtime_mode)
    wiz_other_installed = _installed_in_project(wiz_other_candidates)
    if interactive and wiz_other_installed:
        other_list = ", ".join(wiz_other_installed)
        remove_inactive_mode_pkgs = prompt_bool(
            f"Remove inactive package(s) ({other_list})? (No keeps them installed)",
            True,
        )
    else:
        remove_inactive_mode_pkgs = True

    if interactive:
        print()
        print(bold("Optional template cleanup:"))
        reset_git = args.reset_git or prompt_bool("Reset .git history and initialize a fresh repo?", False)
        remove_cli_docs = args.remove_cli_docs or prompt_bool("Remove template cli/ and docs/ directories?", False)
        replace_readme = args.replace_readme or prompt_bool("Replace README.md with README-project.md?", False)
    else:
        reset_git = args.reset_git
        remove_cli_docs = args.remove_cli_docs
        replace_readme = args.replace_readme

    cfg: dict[str, object] = {
        "name": name,
        "slug": slug,
        "package": package,
        "bundle_id": bundle_id,
        "scheme": scheme,
        "owner": owner,
        "eas_project_id": eas_project_id,
        "version": version,
        "api_url": api_url,
        "repo_url": repo_url,
        "bg_color": bg_color,
        "mode": runtime_mode,
        "remove_inactive_mode_pkgs": remove_inactive_mode_pkgs,
        "pm": pm,
        "delete_other_pm": delete_other_pm,
        "reset_git": reset_git,
        "remove_cli_docs": remove_cli_docs,
        "replace_readme": replace_readme,
    }

    if not args.json:
        print()
        print(bold("Summary of changes:"))
    rows = [
        ("App Name", name),
        ("Slug / pkg name", slug),
        ("Android Package", f"{package} (.development / .preview)"),
        ("iOS Bundle ID", f"{bundle_id} (.development / .preview)"),
        ("URL Scheme", f"{scheme} ({scheme}.preview)"),
        ("Expo Owner", owner or "(empty)"),
        ("EAS Project ID", eas_project_id or "(empty — run `eas init` later)"),
        ("Version", version),
        ("API URL", api_url or "(unchanged)"),
        ("Repo URL", repo_url or "(removed)"),
        ("Package Manager", f"{pm} (delete others: {'Yes' if delete_other_pm else 'No'})"),
        ("Runtime Mode", "Development Build (pure MMKV + Nitro)" if runtime_mode == "dev-build" else "Expo Go (pure AsyncStorage)"),
        ("Brand BG Color", bg_color),
        ("Reset Git", "Yes" if reset_git else "No"),
        ("Remove cli/ & docs/", "Yes" if remove_cli_docs else "No"),
        ("Swap README.md", "Yes" if replace_readme else "No"),
    ]
    if not args.json:
        for k, v in rows:
            print(f"  {cyan(k.ljust(20))} {v}")
        print()

    prev_mode = detect_current_mode()
    wiz_mode = str(cfg["mode"])
    wiz_pm = str(cfg["pm"])
    wiz_remove_inactive = bool(cfg.get("remove_inactive_mode_pkgs", True))
    wiz_pkgs_to_remove = wiz_other_installed if wiz_remove_inactive else []
    if args.dry_run:
        changed = apply_config(cfg, dry_run=True)
        changed.extend(apply_runtime_mode(wiz_mode, dry_run=True, remove_inactive=wiz_remove_inactive))
        changed.extend(apply_package_manager(wiz_pm, bool(cfg["delete_other_pm"]), dry_run=True))
        if wiz_mode != prev_mode or wiz_pkgs_to_remove or ((ui.ROOT / "node_modules").exists() and missing_mode_packages(wiz_mode)):
            preview_sync = sync_mode_dependencies(
                wiz_mode,
                wiz_pm,
                dry_run=True,
                previous_remove_pkgs=wiz_pkgs_to_remove,
                remove_inactive=wiz_remove_inactive,
            )
            changed.append(f"would run: {preview_sync['command']} (sync {wiz_mode} dependencies)")
        print(yellow("DRY RUN — no files were modified."))
        print("Would update:")
        for item in changed:
            print(f"  • {item}")
        return

    if not args.yes and not prompt_bool("Apply these changes?", True):
        print(yellow("Aborted — no files were modified."))
        return

    changed = apply_config(cfg, dry_run=False)
    changed.extend(apply_runtime_mode(wiz_mode, dry_run=False, remove_inactive=wiz_remove_inactive))
    changed.extend(apply_package_manager(wiz_pm, bool(cfg["delete_other_pm"]), dry_run=False))
    ndk_version = args.ndk_version or detect_current_ndk_setting()
    cfg["ndk_version"] = ndk_version
    reanimated_cxx_dir = args.reanimated_cxx_dir or ""
    cfg["reanimated_cxx_dir"] = reanimated_cxx_dir
    changed.extend(apply_ndk_version(ndk_version, dry_run=False, reanimated_cxx_dir=reanimated_cxx_dir))
    ai_docs_mode = args.ai_docs or "init"
    changed.extend(apply_ai_docs(ai_docs_mode, cfg, dry_run=False))
    save_state(cfg, dry_run=False)
    do_install = bool(args.install or args.preset == "full")
    do_verify = bool(args.verify or args.preset == "full")
    actions = run_orchestrator_actions(wiz_pm, do_install, do_verify, dry_run=False)
    mode_needs_sync = wiz_mode != prev_mode or bool(wiz_pkgs_to_remove) or (
        (ui.ROOT / "node_modules").exists() and bool(missing_mode_packages(wiz_mode))
    )
    if mode_needs_sync:
        if not args.json:
            preview_sync = sync_mode_dependencies(
                wiz_mode,
                wiz_pm,
                dry_run=True,
                previous_remove_pkgs=wiz_pkgs_to_remove,
                remove_inactive=wiz_remove_inactive,
            )
            print(cyan(f"\n→ Running `{preview_sync['command']}` (syncing {wiz_mode} dependencies)..."))
        mode_res = sync_mode_dependencies(
            wiz_mode,
            wiz_pm,
            dry_run=False,
            previous_remove_pkgs=wiz_pkgs_to_remove,
            remove_inactive=wiz_remove_inactive,
        )
        actions.append(mode_res)
        if mode_res["ok"]:
            changed.append(f"ran: {mode_res['command']}")
            if not args.json and mode_res.get("warning"):
                print(yellow(f"  ⚠ {mode_res['warning']}"))
        elif not args.json:
            err_tail = str(mode_res.get("stderr_tail", "")).strip()
            print(red(f"  ✗ `{mode_res['command']}` failed (exit {mode_res.get('returncode')})."))
            if err_tail:
                print(dim(f"    {err_tail.splitlines()[-1]}"))
            print(yellow(f"  ! Run `{mode_res['command']}` manually to finish syncing dependencies."))
    if args.json:
        all_ok = all(a["ok"] for a in actions)
        print(json.dumps({"ok": all_ok, "dry_run": False, "changed": changed, "actions": actions, "config": cfg}, indent=2))
        if not all_ok:
            sys.exit(1)
        return
    print()
    print(green("✓ Setup complete!"))
    if changed:
        print(bold("Updated:"))
        for item in changed:
            print(f"  {green('•')} {item}")
    else:
        print(dim("No files needed modification."))

    print()
    print(bold("Next steps:"))
    pm_info = PM_CONFIG[str(cfg["pm"])]
    install_cmd = pm_info["install_cmd"]
    prebuild_cmd = f"{pm_info['run_prefix']}prebuild:development"
    start_cmd = f"{pm_info['run_prefix']}start"
    print(f"  1. {cyan(install_cmd.ljust(32))} {dim('# requires Node >= 22.13.0')}")
    if not eas_project_id:
        print(f"  2. {cyan('npx eas-cli init'.ljust(32))} {dim('# link your EAS project ID')}")
    print(f"  {'3' if not eas_project_id else '2'}. {cyan(prebuild_cmd.ljust(32))} {dim('# optional: native dev build (Expo Go works directly!)')}")
    print(f"  {'4' if not eas_project_id else '3'}. {cyan(start_cmd.ljust(32))} {dim('# start Metro bundler')}")
    print()
    print(bold("Tip — Re-run anytime for all features:"))
    print(f"  Run {cyan('python setup.py')} again to open the full Configuration Menu:")
    print(f"  {dim('• App Identity, Store/Bundle IDs, Expo/EAS, Env & Branding')}")
    print(f"  {dim('• Package Manager & Runtime Mode (MMKV ↔ Expo Go with keep/remove control)')}")
    print(f"  {dim('• Android NDK auto-detection & Windows MAX_PATH CMake fix')}")
    print(f"  {dim('• Template Cleanup & two-tier AI Agent Docs (.ai/human + .ai/agent)')}")
    print()




def get_status_payload() -> dict[str, object]:
    current = detect_current_values()
    state = load_state()
    pm = detect_current_pm()
    return {
        "initialized": bool(state),
        "state_file": str(ui.get_state_file().name),
        "package_manager": pm,
        "runtime_mode": detect_current_mode(),
        "auth_provider": detect_current_auth_provider(),
        "android_ndk": {"configured": detect_current_ndk_setting(), **detect_installed_ndks()},
        "android_cmake": detect_installed_cmakes(),
        "runtime_storage": "auto (Expo Go: AsyncStorage, Native/Prod: MMKV)",
        "ai_docs": get_ai_docs_status(),
        "config": current,
        "node_version": subprocess.run(
            ["node", "-v"], cwd=ui.ROOT, text=True, capture_output=True, check=False
        ).stdout.strip()
        if shutil.which("node")
        else None,
    }




def apply_config_file(args: argparse.Namespace) -> None:
    cfg_path = Path(args.config)
    if not cfg_path.exists():
        msg = f"Config file not found: {cfg_path}"
        if args.json:
            print(json.dumps({"ok": False, "error": msg}))
        else:
            print(red(msg))
        sys.exit(1)

    raw = json.loads(cfg_path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        msg = "Config JSON must be an object."
        if args.json:
            print(json.dumps({"ok": False, "error": msg}))
        else:
            print(red(msg))
        sys.exit(1)

    current = detect_current_values()
    name = str(raw.get("name", args.name if args.name is not None else current["name"]))
    slug = str(raw.get("slug", args.slug if args.slug is not None else slugify(name)))
    package = str(raw.get("package", args.package if args.package is not None else current["package"]))
    bundle_id = str(raw.get("bundle_id", args.bundle_id if args.bundle_id is not None else package))
    scheme = str(raw.get("scheme", args.scheme if args.scheme is not None else schemify(name)))
    owner = str(raw.get("owner", args.owner if args.owner is not None else current["owner"]))
    eas_project_id = str(raw.get("eas_project_id", args.eas_project_id if args.eas_project_id is not None else current["eas_project_id"]))
    version = str(raw.get("version", args.version if args.version is not None else current["version"]))
    api_url = str(raw.get("api_url", args.api_url if args.api_url is not None else current["api_url"]))
    repo_url = str(raw.get("repo_url", args.repo_url if args.repo_url is not None else current["repo_url"]))
    bg_color = str(raw.get("bg_color", args.bg_color if args.bg_color is not None else current["bg_color"]))
    pm = str(raw.get("pm", args.pm if args.pm is not None else detect_current_pm()))
    mode = str(raw.get("mode", args.mode if args.mode is not None else "dev-build"))
    delete_other_pm = bool(raw.get("delete_other_pm_files", args.delete_other_pm_files))
    reset_git = bool(raw.get("reset_git", args.reset_git))
    remove_cli_docs = bool(raw.get("remove_cli_docs", args.remove_cli_docs))
    replace_readme = bool(raw.get("replace_readme", args.replace_readme))
    do_install = bool(raw.get("install", args.install or args.preset == "full"))
    do_verify = bool(raw.get("verify", args.verify or args.preset == "full"))

    for field_name, val, fn in [
        ("slug", slug, validate_slug),
        ("package", package, validate_package_id),
        ("bundle_id", bundle_id, validate_package_id),
        ("scheme", scheme, validate_scheme),
        ("eas_project_id", eas_project_id, validate_uuid_or_empty),
        ("version", version, validate_semver),
        ("api_url", api_url, validate_url_or_empty),
        ("repo_url", repo_url, validate_url_or_empty),
        ("bg_color", bg_color, validate_hex_color),
    ]:
        err = fn(val)
        if err:
            if args.json:
                print(json.dumps({"ok": False, "error": f"Invalid {field_name}: {err}"}))
            else:
                print(red(f"Invalid {field_name}: {err}"))
            sys.exit(1)

    if pm not in PM_CONFIG:
        msg = f"Invalid pm: {pm}"
        if args.json:
            print(json.dumps({"ok": False, "error": msg}))
        else:
            print(red(msg))
        sys.exit(1)

    cfg: dict[str, object] = {
        "name": name,
        "slug": slug,
        "package": package,
        "bundle_id": bundle_id,
        "scheme": scheme,
        "owner": owner,
        "eas_project_id": eas_project_id,
        "version": version,
        "api_url": api_url,
        "repo_url": repo_url,
        "bg_color": bg_color,
        "mode": mode,
        "pm": pm,
        "delete_other_pm": delete_other_pm,
        "reset_git": reset_git,
        "remove_cli_docs": remove_cli_docs,
        "replace_readme": replace_readme,
    }

    prev_mode = detect_current_mode()
    mode_needs_install = mode != prev_mode or (
        (ui.ROOT / "node_modules").exists() and bool(missing_mode_packages(mode))
    )
    if mode_needs_install and not do_install:
        do_install = True
    changed = apply_config(cfg, dry_run=args.dry_run)
    changed.extend(apply_runtime_mode(mode, dry_run=args.dry_run))
    changed.extend(apply_package_manager(pm, delete_other_pm, dry_run=args.dry_run))
    ndk_version = str(raw.get("ndk_version", args.ndk_version if args.ndk_version is not None else detect_current_ndk_setting()))
    cfg["ndk_version"] = ndk_version
    reanimated_cxx_dir = str(raw.get("reanimated_cxx_dir", args.reanimated_cxx_dir or ""))
    cfg["reanimated_cxx_dir"] = reanimated_cxx_dir
    changed.extend(apply_ndk_version(ndk_version, dry_run=args.dry_run, reanimated_cxx_dir=reanimated_cxx_dir))
    ai_docs_mode = str(raw.get("ai_docs", args.ai_docs if args.ai_docs is not None else "init"))
    changed.extend(apply_ai_docs(ai_docs_mode, cfg, dry_run=args.dry_run))
    save_state(cfg, dry_run=args.dry_run)
    actions = run_orchestrator_actions(pm, do_install, do_verify, args.dry_run)
    all_ok = all(a["ok"] for a in actions)

    if args.json:
        print(json.dumps({
            "ok": all_ok,
            "dry_run": args.dry_run,
            "changed": changed,
            "actions": actions,
            "config": cfg,
        }, indent=2))
    else:
        print(yellow("DRY RUN — no files were modified.") if args.dry_run else green("✓ Orchestrator setup complete!"))
        for item in changed:
            print(f"  • {item}")
        for act in actions:
            status = green("OK") if act["ok"] else red("FAILED")
            print(f"  [{status}] {act['step']}: {act['command']}")
    if not all_ok:
        sys.exit(1)


def main() -> None:
    args = parse_args()
    if args.schema:
        print(json.dumps(CONFIG_SCHEMA, indent=2))
        return
    if args.auth and not args.config and not args.name and not args.mode:
        pm = args.pm or detect_current_pm()
        oauth_list = parse_oauth_list(args.oauth) if args.oauth is not None else None
        changed = apply_auth_provider(args.auth, dry_run=args.dry_run, oauth_providers=oauth_list)
        a_res = sync_auth_dependencies(args.auth, pm, dry_run=args.dry_run, install_sdk=bool(args.install))
        state = load_state() or {}
        state["auth_provider"] = args.auth
        if oauth_list is not None:
            state["oauth_providers"] = oauth_list
        if not args.dry_run:
            save_state(state, dry_run=False)
        if args.json:
            print(json.dumps({"ok": bool(a_res["ok"]), "dry_run": args.dry_run, "auth_provider": args.auth, "changed": changed, "action": a_res}, indent=2))
        else:
            print(green(f"✓ Auth provider set to {args.auth}") if a_res["ok"] else red("✗ Auth SDK install failed"))
            for item in changed:
                print(f"  • {item}")
            if a_res["command"] != "(no SDK changes needed)":
                print(f"  → {a_res['command']}")
        if not a_res["ok"]:
            sys.exit(1)
        return
    if args.reset_project and not args.config and not args.name:
        rp = run_reset_project(dry_run=args.dry_run, yes=args.yes)
        if args.json:
            print(json.dumps({"ok": bool(rp["ok"]), "dry_run": args.dry_run, "action": rp}, indent=2))
        else:
            print(rp.get("stdout_tail", "").strip() or (green("✓ Project reset complete.") if rp["ok"] else red("✗ Reset failed.")))
            if not rp["ok"] and rp.get("stderr_tail"):
                print(red(str(rp["stderr_tail"]).strip()))
        if not rp["ok"]:
            sys.exit(1)
        return
    if args.status:
        payload = get_status_payload()
        if args.json:
            print(json.dumps(payload, indent=2))
        else:
            print(bold("rn-template status"))
            print(f"  Initialized:      {payload['initialized']}")
            print(f"  Package manager:  {payload['package_manager']}")
            print(f"  Node.js:          {payload['node_version'] or 'not found'}")
            print(f"  Storage:          {payload['runtime_storage']}")
            cfg = payload["config"]
            assert isinstance(cfg, dict)
            for k, v in cfg.items():
                print(f"  {k.ljust(17)} {v}")
        return
    if args.config:
        apply_config_file(args)
        return
    has_cli_overrides = any(
        getattr(args, attr, None) not in (None, False)
        for attr in (
            "name",
            "slug",
            "package",
            "bundle_id",
            "scheme",
            "owner",
            "eas_project_id",
            "version",
            "api_url",
            "repo_url",
            "bg_color",
            "pm",
            "mode",
            "delete_other_pm_files",
            "reset_git",
            "remove_cli_docs",
            "replace_readme",
            "ndk_version",
            "reanimated_cxx_dir",
            "ai_docs",
            "yes",
            "full",
        )
    )
    if load_state() and not has_cli_overrides:
        run_category_menu(args)
    else:
        run_full_wizard(args)


if __name__ == "__main__":
    main()
