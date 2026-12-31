const REPO_URL = "https://github.com/kategar777/Armature";
const GIT_URL = "https://github.com/kategar777/Armature.git";
const RAW_PROMPT_URL =
  "https://raw.githubusercontent.com/kategar777/Armature/main/animation-pipeline/UNIVERSAL_AI_PROMPT.md";
const ZIP_URL = "https://github.com/kategar777/Armature/archive/refs/heads/main.zip";

const INSTALL_SH = `#!/usr/bin/env bash
set -euo pipefail

INSTALL_DIR="\${OMNI3D_DIR:-\$HOME/Omni3D}"
REPO_URL="${GIT_URL}"
ZIP_URL="${ZIP_URL}"

echo ""
echo "  ╔══════════════════════════════════════════════╗"
echo "  ║           Armature One-Command Setup           ║"
echo "  ║  Model + Animation + VFX Pipeline for Blender║"
echo "  ╚══════════════════════════════════════════════╝"
echo ""

if [ -d "\$INSTALL_DIR/.git" ]; then
  echo "[armature] Updating existing repo at \$INSTALL_DIR..."
  git -C "\$INSTALL_DIR" pull --ff-only
elif command -v git >/dev/null 2>&1; then
  echo "[armature] Cloning \$REPO_URL -> \$INSTALL_DIR..."
  git clone --depth 1 "\$REPO_URL" "\$INSTALL_DIR"
else
  echo "[armature] 'git' not found; downloading archive..."
  TMP_ZIP="\$(mktemp -t omni3d-XXXXXX.zip)"
  TMP_DIR="\$(mktemp -d -t omni3d-extract-XXXXXX)"
  curl -fsSL "\$ZIP_URL" -o "\$TMP_ZIP"
  unzip -q "\$TMP_ZIP" -d "\$TMP_DIR"
  mkdir -p "\$INSTALL_DIR"
  cp -R "\$TMP_DIR"/Armature-main/* "\$INSTALL_DIR"/
  rm -rf "\$TMP_ZIP" "\$TMP_DIR"
fi

echo "[armature] Running animation-pipeline/setup.sh..."
bash "\$INSTALL_DIR/animation-pipeline/setup.sh"
`;

const INSTALL_PS1 = `$ErrorActionPreference = "Stop"

$InstallDir = if ($env:OMNI3D_DIR) { $env:OMNI3D_DIR } else { Join-Path $HOME "Omni3D" }
$RepoUrl = "${GIT_URL}"
$ZipUrl = "${ZIP_URL}"

Write-Host ""
Write-Host "  =============================================="
Write-Host "          Armature One-Command Setup"
Write-Host "  Model + Animation + VFX Pipeline for Blender"
Write-Host "  =============================================="
Write-Host ""

if (Test-Path (Join-Path $InstallDir ".git")) {
    Write-Host "[armature] Updating existing repo at $InstallDir..."
    git -C $InstallDir pull --ff-only
} elseif (Get-Command git -ErrorAction SilentlyContinue) {
    Write-Host "[armature] Cloning $RepoUrl -> $InstallDir..."
    git clone --depth 1 $RepoUrl $InstallDir
} else {
    Write-Host "[armature] 'git' not found; downloading ZIP archive..."
    $TmpZip = Join-Path $env:TEMP "omni3d-main.zip"
    $TmpExtract = Join-Path $env:TEMP "omni3d-extract"
    Invoke-WebRequest -Uri $ZipUrl -OutFile $TmpZip
    if (Test-Path $TmpExtract) { Remove-Item $TmpExtract -Recurse -Force }
    Expand-Archive -Path $TmpZip -DestinationPath $TmpExtract -Force
    New-Item -ItemType Directory -Path $InstallDir -Force | Out-Null
    Copy-Item -Path (Join-Path $TmpExtract "Armature-main\\*") -Destination $InstallDir -Recurse -Force
    Remove-Item $TmpZip -Force
    Remove-Item $TmpExtract -Recurse -Force
}

Write-Host "[armature] Running animation-pipeline\\setup.ps1..."
& (Join-Path $InstallDir "animation-pipeline\\setup.ps1")
`;

const FALLBACK_PROMPT = `# Armature Universal AI Prompt
Connect to Blender via the \`blender-vfx-mcp\` MCP server and follow the 7-stage loop:
1. ping_blender -> configure_scene -> create_grounded_arena_floor -> import_pipeline_model / create_block_combat_rig(preset="R15")
2. Fast asymmetric choreography + apply_combat_easing_profile + apply_overlapping_action + add_secondary_life_motion
3. solve_character_collisions (audit_passed == true) + drop_weapon_with_physics
4. verify_choreography_contacts(strict=True) with continuous frame_start..frame_end anti-clip ranges
5. Forward-only create_ribbon_trail + snappy 3-5f spawn_synced_impact_vfx + bake_simulations
6. Orbiting 3D camera + setup_compositor_vfx (FOG_GLOW + impact_frames)
7. render_preview visual inspection before final MP4/export.
Full prompt: ${RAW_PROMPT_URL}
`;

const LANDING_HTML = `<!doctype html>
<html lang="en" class="dark">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Armature — AI 3D Model, Animation &amp; VFX Pipeline</title>
  <meta name="description" content="One-command setup for the AI-driven 3D Model Pipeline and Animation &amp; VFX Pipeline for Blender 4.0+ via MCP." />
  <style>
    :root {
      color-scheme: dark;
      --bg: #0c0d0e;
      --bg-elev: #141517;
      --surface: #222325;
      --surface-soft: rgba(20, 21, 23, 0.72);
      --divider: #383a3e;
      --divider-soft: rgba(255, 255, 255, 0.11);
      --text: #f2f2f2;
      --text-bright: #ffffff;
      --muted: #8b8f97;
      --amber: #f5a83a;
      --radius-card: 16px;
      --radius-pill: 9999px;
      --nav-h: 68px;
      --ease-snap: cubic-bezier(0.16, 1.32, 0.28, 1);
      --ease-cut: cubic-bezier(0.19, 1, 0.22, 1);
    }

    *, *::before, *::after { box-sizing: border-box; }

    html {
      background: var(--bg);
      color: var(--text);
      scroll-behavior: smooth;
      scroll-padding-top: var(--nav-h);
      -webkit-font-smoothing: antialiased;
      -moz-osx-font-smoothing: grayscale;
    }

    /* Controlled snap scrolling (gentle on touch, mandatory on desktop) */
    @media (prefers-reduced-motion: no-preference) {
      html { scroll-snap-type: y proximity; }
      @media (pointer: fine) and (min-width: 1024px) {
        html { scroll-snap-type: y mandatory; }
      }
      main > section, footer.snap-section {
        scroll-snap-align: start;
        scroll-snap-stop: normal;
      }
    }

    body {
      margin: 0;
      background: var(--bg);
      color: var(--text);
      font-family: ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      overflow-x: hidden;
      line-height: 1.5;
    }

    ::selection {
      background: var(--text-bright);
      color: var(--bg);
    }

    /* Background pointer-repelling particle field */
    #particle-canvas {
      position: fixed;
      inset: 0;
      width: 100%;
      height: 100%;
      pointer-events: none;
      z-index: 0;
    }

    /* Fixed Navbar */
    .navbar {
      position: fixed;
      top: 0;
      left: 0;
      right: 0;
      height: var(--nav-h);
      z-index: 40;
      display: flex;
      align-items: center;
      justify-content: space-between;
      padding: 0 clamp(18px, 4vw, 48px);
      background: rgba(12, 13, 14, 0.72);
      backdrop-filter: blur(16px);
      -webkit-backdrop-filter: blur(16px);
      border-bottom: 1px solid var(--divider-soft);
    }

    .brand {
      display: inline-flex;
      align-items: center;
      gap: 10px;
      text-decoration: none;
      color: var(--text-bright);
      font-weight: 700;
      font-size: 16px;
      letter-spacing: -0.02em;
    }

    .brand-mark {
      width: 26px;
      height: 26px;
      display: block;
      transition: transform 240ms var(--ease-snap);
    }
    .brand:hover .brand-mark {
      transform: scale(1.06) rotate(4deg);
    }
    .brand-mark .crossbar {
      transition: transform 240ms var(--ease-snap);
      transform-origin: center;
    }
    .brand:hover .brand-mark .crossbar {
      transform: translateY(1.5px);
    }

    .nav-links {
      display: none;
      align-items: center;
      gap: 28px;
    }
    @media (min-width: 820px) {
      .nav-links { display: flex; }
    }
    .nav-links a {
      text-decoration: none;
      color: var(--muted);
      font-size: 13.5px;
      font-weight: 500;
      letter-spacing: 0.01em;
      transition: color 180ms ease;
    }
    .nav-links a:hover,
    .nav-links a[aria-current="location"] {
      color: var(--text-bright);
    }

    .nav-actions {
      display: flex;
      align-items: center;
      gap: 10px;
    }

    .pill-btn {
      display: inline-flex;
      align-items: center;
      justify-content: center;
      gap: 8px;
      border-radius: var(--radius-pill);
      font-size: 13px;
      font-weight: 600;
      letter-spacing: -0.01em;
      padding: 9px 18px;
      text-decoration: none;
      cursor: pointer;
      border: 1px solid var(--divider);
      background: var(--bg-elev);
      color: var(--text-bright);
      transition: transform 200ms var(--ease-snap), background-color 180ms ease, border-color 180ms ease;
      white-space: nowrap;
    }
    .pill-btn:hover {
      transform: translateY(-1px);
      border-color: rgba(255, 255, 255, 0.35);
      background: var(--surface);
    }
    .pill-btn:active { transform: scale(0.96); }
    .pill-btn.primary {
      background: var(--text-bright);
      color: var(--bg);
      border-color: var(--text-bright);
    }
    .pill-btn.primary:hover {
      background: #e2e2e2;
      border-color: #e2e2e2;
    }
    .pill-btn.ghost {
      padding: 8px 12px;
      font-size: 12px;
      color: var(--muted);
      background: transparent;
      border-color: var(--divider-soft);
    }
    .pill-btn.ghost:hover {
      color: var(--text-bright);
      border-color: var(--divider);
      background: rgba(255, 255, 255, 0.04);
    }

    /* Right-side controlled scroll chapter rail */
    .chapter-rail {
      position: fixed;
      right: clamp(14px, 2.2vw, 28px);
      top: 50%;
      transform: translateY(-50%);
      z-index: 35;
      display: none;
      flex-direction: column;
      gap: 10px;
    }
    @media (min-width: 1024px) {
      .chapter-rail { display: flex; }
    }
    .chapter-rail a {
      display: flex;
      align-items: center;
      justify-content: flex-end;
      gap: 8px;
      text-decoration: none;
      color: var(--muted);
      font-size: 10.5px;
      font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
      letter-spacing: 0.08em;
      transition: color 200ms ease;
    }
    .chapter-rail .dot {
      width: 6px;
      height: 6px;
      border-radius: 50%;
      background: var(--divider);
      transition: transform 240ms var(--ease-snap), background-color 200ms ease;
    }
    .chapter-rail .lbl {
      opacity: 0;
      transform: translateX(4px);
      transition: opacity 200ms ease, transform 200ms var(--ease-cut);
    }
    .chapter-rail a:hover .lbl,
    .chapter-rail a[aria-current="location"] .lbl {
      opacity: 1;
      transform: translateX(0);
    }
    .chapter-rail a[aria-current="location"] {
      color: var(--text-bright);
    }
    .chapter-rail a[aria-current="location"] .dot {
      background: var(--text-bright);
      transform: scale(1.7);
    }

    /* Main content sits above particles */
    main, footer {
      position: relative;
      z-index: 1;
    }

    section.stage {
      min-height: 100svh;
      display: flex;
      flex-direction: column;
      justify-content: center;
      padding: calc(var(--nav-h) + 40px) clamp(20px, 5vw, 72px) 56px;
      border-bottom: 1px solid var(--divider-soft);
    }
    section.stage.free-height {
      min-height: auto;
      padding-block: clamp(72px, 10vw, 120px);
    }

    .inner {
      width: 100%;
      max-width: 1200px;
      margin: 0 auto;
    }

    .eyebrow {
      display: inline-flex;
      align-items: center;
      gap: 8px;
      font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
      font-size: 11.5px;
      text-transform: uppercase;
      letter-spacing: 0.14em;
      color: var(--muted);
      margin-bottom: 20px;
    }
    .eyebrow::before {
      content: "";
      width: 18px;
      height: 1px;
      background: var(--divider);
    }

    /* Display typography with icon-for-letter swaps */
    .hero-title {
      font-size: clamp(44px, 8.8vw, 124px);
      font-weight: 600;
      line-height: 0.94;
      letter-spacing: -0.042em;
      color: var(--text-bright);
      margin: 0 0 24px;
      max-width: 13ch;
    }
    .display-xl {
      font-size: clamp(36px, 6.2vw, 88px);
      font-weight: 600;
      line-height: 0.98;
      letter-spacing: -0.038em;
      color: var(--text-bright);
      margin: 0 0 22px;
    }
    .display-md {
      font-size: clamp(28px, 3.8vw, 48px);
      font-weight: 600;
      line-height: 1.05;
      letter-spacing: -0.03em;
      color: var(--text-bright);
      margin: 0 0 14px;
    }

    .glyph-swap {
      display: inline-flex;
      align-items: center;
      justify-content: center;
      width: 0.82em;
      height: 0.82em;
      vertical-align: -0.07em;
      margin: 0 0.02em;
      transition: transform 260ms var(--ease-snap);
    }
    .glyph-swap svg {
      width: 100%;
      height: 100%;
      stroke: currentColor;
      fill: none;
    }
    .hero-title:hover .glyph-swap,
    .display-xl:hover .glyph-swap,
    .glyph-swap:hover {
      transform: rotate(14deg) scale(1.06);
    }

    .sr-only {
      position: absolute;
      width: 1px;
      height: 1px;
      padding: 0;
      margin: -1px;
      overflow: hidden;
      clip: rect(0, 0, 0, 0);
      white-space: nowrap;
      border: 0;
    }

    .lead {
      font-size: clamp(16px, 1.5vw, 20px);
      color: var(--muted);
      max-width: 58ch;
      margin: 0 0 32px;
      letter-spacing: -0.01em;
    }
    .lead strong { color: var(--text-bright); font-weight: 500; }

    /* Hero Layout */
    .hero-grid {
      display: grid;
      grid-template-columns: 1fr;
      gap: 32px;
      align-items: end;
    }
    @media (min-width: 960px) {
      .hero-grid {
        grid-template-columns: 1.15fr 0.85fr;
        gap: 48px;
      }
    }

    .cta-row {
      display: flex;
      flex-wrap: wrap;
      gap: 12px;
      align-items: center;
    }

    /* Quick one-command bar right in hero */
    .hero-cmd {
      margin-top: 28px;
      max-width: 620px;
      display: flex;
      align-items: center;
      gap: 10px;
      padding: 10px 10px 10px 18px;
      border-radius: var(--radius-pill);
      background: rgba(20, 21, 23, 0.88);
      border: 1px solid var(--divider);
    }
    .hero-cmd code {
      font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
      font-size: 13px;
      color: var(--text-bright);
      overflow-x: auto;
      white-space: nowrap;
      flex: 1;
    }

    /* Cinema Reels */
    .reel-frame {
      position: relative;
      width: 100%;
      aspect-ratio: 16 / 10;
      border-radius: var(--radius-card);
      overflow: hidden;
      background: #090a0b;
      border: 1px solid var(--divider-soft);
    }
    .reel-frame.tall { aspect-ratio: 4 / 3; }
    .reel-frame canvas {
      display: block;
      width: 100%;
      height: 100%;
    }
    .reel-tag {
      position: absolute;
      left: 14px;
      bottom: 14px;
      padding: 4px 10px;
      border-radius: var(--radius-pill);
      font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
      font-size: 10.5px;
      letter-spacing: 0.08em;
      text-transform: uppercase;
      color: var(--text-bright);
      background: rgba(12, 13, 14, 0.72);
      border: 1px solid rgba(255, 255, 255, 0.14);
      backdrop-filter: blur(8px);
      pointer-events: none;
    }

    /* Scroll reveal */
    .reveal {
      opacity: 1;
      transform: translateY(0);
    }
    @media (prefers-reduced-motion: no-preference) {
      .reveal {
        opacity: 0;
        transform: translateY(24px);
        transition: opacity 420ms var(--ease-cut), transform 420ms var(--ease-cut);
      }
      .reveal.in-view {
        opacity: 1;
        transform: translateY(0);
      }
    }

    /* Tilt Cards (Platform Grid) */
    .card-grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
      gap: 16px;
      margin-top: 32px;
    }
    .tilt-card {
      position: relative;
      border-radius: var(--radius-card);
      background: var(--surface-soft);
      border: 1px solid var(--divider-soft);
      padding: 18px;
      overflow: hidden;
      transform-style: preserve-3d;
      transition: transform 280ms var(--ease-snap), border-color 220ms ease;
      --mx: 50%;
      --my: 50%;
      --rx: 0deg;
      --ry: 0deg;
      transform: perspective(800px) rotateX(var(--rx)) rotateY(var(--ry));
    }
    .tilt-card::before {
      content: "";
      position: absolute;
      inset: 0;
      pointer-events: none;
      background: radial-gradient(360px circle at var(--mx) var(--my), rgba(255, 255, 255, 0.08), transparent 45%);
      opacity: 0;
      transition: opacity 220ms ease;
    }
    .tilt-card:hover {
      border-color: rgba(255, 255, 255, 0.28);
    }
    .tilt-card:hover::before { opacity: 1; }
    .tilt-card h3 {
      margin: 16px 0 6px;
      font-size: 18px;
      font-weight: 600;
      letter-spacing: -0.02em;
      color: var(--text-bright);
    }
    .tilt-card p {
      margin: 0;
      font-size: 13.5px;
      color: var(--muted);
    }
    .tilt-meta {
      margin-top: 14px;
      font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
      font-size: 11px;
      color: #c2c5cb;
      opacity: 0.85;
    }

    /* Interactive Accordion Showcase */
    .accordion {
      display: flex;
      flex-direction: column;
      gap: 12px;
      margin-top: 28px;
    }
    @media (min-width: 860px) {
      .accordion {
        flex-direction: row;
        height: 410px;
      }
    }
    .acc-panel {
      position: relative;
      flex: 1;
      min-height: 150px;
      border-radius: var(--radius-card);
      overflow: hidden;
      border: 1px solid var(--divider-soft);
      background: var(--bg-elev);
      cursor: pointer;
      transition: flex 420ms var(--ease-cut), border-color 220ms ease;
      display: flex;
      align-items: flex-end;
      text-align: left;
      padding: 0;
      color: inherit;
      font: inherit;
    }
    .acc-panel[aria-expanded="true"] {
      flex: 3.4;
      border-color: rgba(255, 255, 255, 0.3);
    }
    .acc-panel canvas {
      position: absolute;
      inset: 0;
      width: 100%;
      height: 100%;
      display: block;
    }
    .acc-scrim {
      position: absolute;
      inset: 0;
      background: linear-gradient(to top, rgba(12, 13, 14, 0.94) 8%, rgba(12, 13, 14, 0.25) 55%, rgba(12, 13, 14, 0.1) 100%);
      pointer-events: none;
    }
    .acc-body {
      position: relative;
      z-index: 2;
      padding: 22px;
      width: 100%;
    }
    .acc-num {
      font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
      font-size: 11px;
      letter-spacing: 0.12em;
      color: var(--muted);
      display: block;
      margin-bottom: 6px;
    }
    .acc-title {
      font-size: clamp(18px, 2vw, 24px);
      font-weight: 600;
      letter-spacing: -0.025em;
      color: var(--text-bright);
      margin: 0;
    }
    .acc-desc {
      margin: 8px 0 0;
      font-size: 13.5px;
      color: #c2c5cb;
      max-width: 42ch;
      opacity: 0;
      max-height: 0;
      overflow: hidden;
      transition: opacity 260ms ease, max-height 320ms var(--ease-cut);
    }
    .acc-panel[aria-expanded="true"] .acc-desc {
      opacity: 1;
      max-height: 120px;
    }

    /* Setup Terminal Cards */
    .install-grid {
      display: grid;
      grid-template-columns: 1fr;
      gap: 16px;
      margin-top: 28px;
    }
    @media (min-width: 820px) {
      .install-grid {
        grid-template-columns: 1fr 1fr;
      }
    }
    .cmd-card {
      background: var(--bg-elev);
      border: 1px solid var(--divider-soft);
      border-radius: var(--radius-card);
      padding: 20px;
    }
    .cmd-card.span-2 {
      grid-column: 1 / -1;
    }
    .cmd-label {
      display: flex;
      justify-content: space-between;
      align-items: center;
      font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
      font-size: 11px;
      text-transform: uppercase;
      letter-spacing: 0.1em;
      color: var(--muted);
      margin-bottom: 12px;
    }
    .cmd-box {
      display: flex;
      align-items: center;
      gap: 10px;
      background: #08090a;
      border: 1px solid var(--divider);
      border-radius: 10px;
      padding: 12px 14px;
    }
    .cmd-box code,
    .cmd-box pre {
      margin: 0;
      font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
      font-size: 12.5px;
      color: var(--text-bright);
      overflow-x: auto;
      white-space: pre;
      flex: 1;
      line-height: 1.5;
    }

    .steps-row {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
      gap: 14px;
      margin-top: 20px;
    }
    .step-chip {
      padding: 16px 18px;
      border-radius: 12px;
      background: rgba(20, 21, 23, 0.65);
      border: 1px solid var(--divider-soft);
      font-size: 13.5px;
      color: var(--muted);
    }
    .step-chip strong {
      display: block;
      color: var(--text-bright);
      margin-bottom: 4px;
      font-size: 14px;
    }

    /* Footer */
    footer.snap-section {
      padding: clamp(56px, 8vw, 96px) clamp(20px, 5vw, 72px) 48px;
      background: #090a0b;
    }
    .footer-grid {
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      align-items: flex-end;
      gap: 32px;
      padding-bottom: 32px;
      border-bottom: 1px solid var(--divider-soft);
    }
    .footer-emblem {
      display: inline-flex;
      align-items: center;
      gap: 16px;
      color: var(--text-bright);
      font-size: clamp(34px, 5vw, 60px);
      font-weight: 700;
      letter-spacing: -0.04em;
    }
    .footer-emblem svg { width: 0.9em; height: 0.9em; }
    .footer-links {
      display: flex;
      flex-wrap: wrap;
      gap: 20px;
    }
    .footer-links a {
      color: var(--muted);
      text-decoration: none;
      font-size: 13.5px;
      transition: color 180ms ease;
    }
    .footer-links a:hover { color: var(--text-bright); }
    .footer-bottom {
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      gap: 12px;
      margin-top: 22px;
      font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
      font-size: 11.5px;
      color: #6b7078;
    }

    /* Scroll hint */
    .scroll-hint {
      margin-top: 28px;
      display: inline-flex;
      align-items: center;
      gap: 10px;
      font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
      font-size: 11px;
      text-transform: uppercase;
      letter-spacing: 0.12em;
      color: var(--muted);
      text-decoration: none;
    }
    .scroll-hint span.bar {
      width: 34px;
      height: 1px;
      background: var(--divider);
      display: inline-block;
    }

    /* Focus rings */
    a:focus-visible, button:focus-visible, section:focus-visible {
      outline: 2px solid var(--text-bright);
      outline-offset: 3px;
    }
  </style>
</head>
<body>
  <canvas id="particle-canvas" aria-hidden="true"></canvas>

  <header class="navbar">
    <a class="brand" href="#hero" aria-label="Armature home">
      <svg class="brand-mark" viewBox="0 0 32 32" fill="none" aria-hidden="true">
        <defs>
          <linearGradient id="om-grad" x1="0" y1="0" x2="32" y2="32" gradientUnits="userSpaceOnUse">
            <stop offset="0%" stop-color="#ffffff" />
            <stop offset="100%" stop-color="#8b8f97" />
          </linearGradient>
        </defs>
        <path d="M16 4L5 26h4.2l6.8-14 6.8 14H27L16 4z" fill="url(#om-grad)" />
        <rect class="crossbar" x="11.5" y="18.2" width="3.4" height="2.4" rx="0.6" fill="#0c0d0e" />
        <rect class="crossbar" x="17.1" y="18.2" width="3.4" height="2.4" rx="0.6" fill="#0c0d0e" />
      </svg>
      <span>Armature</span>
    </a>

    <nav class="nav-links" aria-label="Primary">
      <a href="#hero" aria-current="location">Overview</a>
      <a href="#statement">Vision</a>
      <a href="#pipeline">Pipeline</a>
      <a href="#showcase">Reels</a>
      <a href="#setup">Install</a>
    </nav>

    <div class="nav-actions">
      <button type="button" class="pill-btn ghost" id="motion-toggle">Pause</button>
      <a class="pill-btn" href="${REPO_URL}" target="_blank" rel="noreferrer">GitHub</a>
      <a class="pill-btn primary" href="#setup">Install</a>
    </div>
  </header>

  <nav class="chapter-rail" aria-label="Page sections">
    <a href="#hero" aria-current="location"><span class="lbl">01</span><span class="dot"></span></a>
    <a href="#statement"><span class="lbl">02</span><span class="dot"></span></a>
    <a href="#pipeline"><span class="lbl">03</span><span class="dot"></span></a>
    <a href="#showcase"><span class="lbl">04</span><span class="dot"></span></a>
    <a href="#setup"><span class="lbl">05</span><span class="dot"></span></a>
  </nav>

  <main id="main">
    <!-- 01: HERO -->
    <section id="hero" class="stage" tabindex="-1">
      <div class="inner">
        <div class="hero-grid">
          <div class="reveal">
            <div class="eyebrow">Blender 4.0+ · MCP · Any AI</div>
            <h1 class="hero-title">
              <span class="sr-only">Armature</span>
              <span aria-hidden="true">
                <span class="glyph-swap">
                  <svg viewBox="0 0 40 40" stroke-width="3.2">
                    <circle cx="20" cy="20" r="15" />
                    <circle cx="20" cy="20" r="5" fill="currentColor" stroke="none" />
                  </svg>
                </span>mni3D
              </span>
            </h1>
            <p class="lead">
              <strong>Model pipeline + Animation &amp; VFX pipeline</strong> in one MCP server. Give any AI the power to rig, clash, ground, simulate, and render studio-grade 3D scenes inside Blender.
            </p>
            <div class="cta-row">
              <a class="pill-btn primary" href="#setup">One-Command Setup</a>
              <a class="pill-btn" href="https://armature.kategar.click/prompt">Universal AI Prompt</a>
              <a class="pill-btn" href="${REPO_URL}" target="_blank" rel="noreferrer">View Source</a>
            </div>
            <div class="hero-cmd" role="region" aria-label="Quick install command">
              <code id="hero-cmd-text">curl -fsSL https://armature.kategar.click/install.sh | bash</code>
              <button type="button" class="pill-btn" data-copy="hero-cmd-text">Copy</button>
            </div>
            <a href="#statement" class="scroll-hint"><span class="bar"></span>Scroll to lock sections</a>
          </div>

          <div class="reveal" style="transition-delay: 90ms;">
            <div class="reel-frame tall">
              <canvas data-scene="hero-arena" aria-label="Procedural animation of a dark grounded combat arena with energy clashes"></canvas>
              <span class="reel-tag">Live Arena Reel</span>
            </div>
          </div>
        </div>
      </div>
    </section>

    <!-- 02: DISPLAY STATEMENT (Night.co icon-for-letter) -->
    <section id="statement" class="stage" tabindex="-1">
      <div class="inner reveal">
        <div class="eyebrow">02 — Philosophy</div>
        <h2 class="display-xl">
          <span class="sr-only">Build. Rig. Clash. Render.</span>
          <span aria-hidden="true">
            BU<span class="glyph-swap"><svg viewBox="0 0 40 40" stroke-width="3"><polygon points="20,4 36,34 4,34"/></svg></span>LD.<br />
            R<span class="glyph-swap"><svg viewBox="0 0 40 40" stroke-width="3"><circle cx="20" cy="20" r="14"/><line x1="20" y1="6" x2="20" y2="34"/></svg></span>G.
            CL<span class="glyph-swap"><svg viewBox="0 0 40 40" stroke-width="3"><line x1="8" y1="8" x2="32" y2="32"/><line x1="32" y1="8" x2="8" y2="32"/></svg></span>SH.<br />
            RENDER.
          </span>
        </h2>
        <p class="lead">
          Forty-plus typed MCP tools bridge external <strong>.glb / .fbx / .obj / .usd</strong> model pipelines directly into articulated R6/R15 combat rigs, continuous anti-clip verification, real Bullet physics drops, and crisp 3–5 frame clash bursts.
        </p>
      </div>
    </section>

    <!-- 03: PIPELINE GRID (TiltCards + Procedural Canvas Reels) -->
    <section id="pipeline" class="stage free-height" tabindex="-1">
      <div class="inner">
        <div class="reveal">
          <div class="eyebrow">03 — Architecture</div>
          <h2 class="display-md">Two unified pipelines. One local bridge.</h2>
          <p class="lead" style="margin-bottom: 0;">Everything connects over stdio MCP to a main-thread-safe Blender bridge on <code>127.0.0.1:9876</code>.</p>
        </div>

        <div class="card-grid">
          <article class="tilt-card reveal">
            <div class="reel-frame">
              <canvas data-scene="card-model" aria-label="Procedural wireframe 3D model and socket nodes"></canvas>
            </div>
            <h3>Model Pipeline</h3>
            <p>Import external GLB, FBX, OBJ, USD, or .blend models under clean root transforms with named Socket Registry anchors.</p>
            <div class="tilt-meta">import_pipeline_model · register_socket</div>
          </article>

          <article class="tilt-card reveal" style="transition-delay: 60ms;">
            <div class="reel-frame">
              <canvas data-scene="card-rig" aria-label="Procedural articulated R15 combat rig with glowing joints"></canvas>
            </div>
            <h3>Articulated Rigs</h3>
            <p>Deep-nested Roblox R6/R15 fighters and IK humanoids with foot sole, chest, head, and sword grip sockets ready out of the box.</p>
            <div class="tilt-meta">create_block_combat_rig · bind_mesh_to_rig</div>
          </article>

          <article class="tilt-card reveal" style="transition-delay: 120ms;">
            <div class="reel-frame">
              <canvas data-scene="card-vfx" aria-label="Procedural crescent slash ribbon and clash spark burst"></canvas>
            </div>
            <h3>Stylized VFX</h3>
            <p>Sub-frame UV-masked slash ribbons, 3-frame razor clash flares, EEVEE + Cycles colored sparks, Fresnel rim aura, and impact frames.</p>
            <div class="tilt-meta">spawn_synced_impact_vfx · create_ribbon_trail</div>
          </article>

          <article class="tilt-card reveal" style="transition-delay: 180ms;">
            <div class="reel-frame">
              <canvas data-scene="card-physics" aria-label="Procedural rigid-body shards bouncing off a slate floor"></canvas>
            </div>
            <h3>Grounded Physics</h3>
            <p>Full-timeline floor anchoring, body capsule separation, skid/body-slam FX, and real Bullet rigid-body weapon drops.</p>
            <div class="tilt-meta">solve_character_collisions · drop_weapon_with_physics</div>
          </article>
        </div>
      </div>
    </section>

    <!-- 04: ACCORDION SHOWCASE -->
    <section id="showcase" class="stage" tabindex="-1">
      <div class="inner">
        <div class="reveal">
          <div class="eyebrow">04 — Production Loop</div>
          <h2 class="display-md">Controlled motion, verified every frame.</h2>
        </div>

        <div class="accordion reveal" role="group" aria-label="Pipeline stages">
          <button type="button" class="acc-panel" aria-expanded="true">
            <canvas data-scene="acc-choreo" aria-label="Choreography easing curve animation"></canvas>
            <div class="acc-scrim"></div>
            <div class="acc-body">
              <span class="acc-num">STAGE 01</span>
              <h3 class="acc-title">Snappy Easing &amp; Overlap</h3>
              <p class="acc-desc">QUINT windups, EXPO strikes, CONSTANT hitstops, BACK recoils, kinematic overlapping action, and breathing/struggle micro-tremors.</p>
            </div>
          </button>

          <button type="button" class="acc-panel" aria-expanded="false">
            <canvas data-scene="acc-gate" aria-label="3D contact and anti-clip verification visualization"></canvas>
            <div class="acc-scrim"></div>
            <div class="acc-body">
              <span class="acc-num">STAGE 02</span>
              <h3 class="acc-title">Strict Anti-Clip Gate</h3>
              <p class="acc-desc">Exact 3D segment-to-segment blade clash checks plus continuous frame-range body clearance verification before any VFX spawn.</p>
            </div>
          </button>

          <button type="button" class="acc-panel" aria-expanded="false">
            <canvas data-scene="acc-clash" aria-label="Impact clash burst and compositor animation"></canvas>
            <div class="acc-scrim"></div>
            <div class="acc-body">
              <span class="acc-num">STAGE 03</span>
              <h3 class="acc-title">Synced Impact VFX</h3>
              <p class="acc-desc">Multi-hit anime flash and monochrome compositor frames, hollow shock rings, directional spark sprays, and impact lights locked to contact points.</p>
            </div>
          </button>

          <button type="button" class="acc-panel" aria-expanded="false">
            <canvas data-scene="acc-camera" aria-label="Orbiting 3D camera frustum motion"></canvas>
            <div class="acc-scrim"></div>
            <div class="acc-body">
              <span class="acc-num">STAGE 04</span>
              <h3 class="acc-title">Orbiting 3D Camera</h3>
              <p class="acc-desc">Dynamic angle switching, trauma-decayed shake rigs, preview frame audits, and export to MP4, GLB, FBX, USD, Alembic, or .blend.</p>
            </div>
          </button>
        </div>
      </div>
    </section>

    <!-- 05: ONE-COMMAND SETUP -->
    <section id="setup" class="stage free-height" tabindex="-1">
      <div class="inner">
        <div class="reveal">
          <div class="eyebrow">05 — Deploy Locally</div>
          <h2 class="display-md">One command. Any AI.</h2>
          <p class="lead">Works with Claude Desktop, Claude Code, Cursor, Windsurf, Cline, Antigravity, Gemini CLI, and any MCP client.</p>
        </div>

        <div class="install-grid reveal">
          <div class="cmd-card">
            <div class="cmd-label"><span>macOS / Linux</span><button type="button" class="pill-btn ghost" data-copy="cmd-sh">Copy</button></div>
            <div class="cmd-box"><code id="cmd-sh">curl -fsSL https://armature.kategar.click/install.sh | bash</code></div>
          </div>

          <div class="cmd-card">
            <div class="cmd-label"><span>Windows PowerShell</span><button type="button" class="pill-btn ghost" data-copy="cmd-ps">Copy</button></div>
            <div class="cmd-box"><code id="cmd-ps">irm https://armature.kategar.click/install.ps1 | iex</code></div>
          </div>

          <div class="cmd-card span-2">
            <div class="cmd-label"><span>MCP Client Config (auto-printed with your path)</span><button type="button" class="pill-btn ghost" data-copy="cmd-json">Copy</button></div>
            <div class="cmd-box">
<pre id="cmd-json">{
  "mcpServers": {
    "blender-vfx-mcp": {
      "command": "uv",
      "args": ["--directory", "~/Omni3D/animation-pipeline", "run", "blender-vfx-mcp"],
      "env": {
        "BLENDER_MCP_HOST": "127.0.0.1",
        "BLENDER_MCP_PORT": "9876"
      }
    }
  }
}</pre>
            </div>
          </div>
        </div>

        <div class="steps-row reveal">
          <div class="step-chip"><strong>1. Run the installer</strong>Clones Armature to <code>~/Omni3D</code>, installs <code>uv</code> &amp; deps, and passes self-tests.</div>
          <div class="step-chip"><strong>2. Enable Blender addon</strong>Install <code>animation-pipeline/dist/blender_vfx_mcp_addon.zip</code> &amp; press <strong>N</strong> → <strong>VFX MCP</strong> → <strong>Start</strong>.</div>
          <div class="step-chip"><strong>3. Paste AI prompt</strong>Load <a href="https://armature.kategar.click/prompt" style="color: var(--text-bright);">/prompt</a> into your AI's system instructions and start directing shots.</div>
        </div>
      </div>
    </section>
  </main>

  <footer class="snap-section">
    <div class="inner">
      <div class="footer-grid">
        <div class="footer-emblem">
          <svg viewBox="0 0 32 32" fill="none" aria-hidden="true">
            <path d="M16 4L5 26h4.2l6.8-14 6.8 14H27L16 4z" fill="currentColor" />
            <rect x="11.5" y="18.2" width="3.4" height="2.4" rx="0.6" fill="#090a0b" />
            <rect x="17.1" y="18.2" width="3.4" height="2.4" rx="0.6" fill="#090a0b" />
          </svg>
          <span>Armature</span>
        </div>
        <div class="footer-links">
          <a href="${REPO_URL}" target="_blank" rel="noreferrer">GitHub</a>
          <a href="https://armature.kategar.click/prompt">Universal AI Prompt</a>
          <a href="https://armature.kategar.click/install.sh">install.sh</a>
          <a href="https://armature.kategar.click/install.ps1">install.ps1</a>
          <a href="https://armature.kategar.click/health">Health</a>
        </div>
      </div>
      <div class="footer-bottom">
        <span>armature.kategar.click · Cloudflare Workers</span>
        <span>kategar777/Armature · Blender 4.0+ MCP</span>
      </div>
    </div>
  </footer>

  <script>
    (() => {
      const reducedQuery = window.matchMedia("(prefers-reduced-motion: reduce)");
      let motionPaused = reducedQuery.matches;
      const isCoarse = window.matchMedia("(pointer: coarse)").matches;

      const motionBtn = document.getElementById("motion-toggle");
      function syncMotionLabel() {
        motionBtn.textContent = motionPaused ? "Play" : "Pause";
      }
      syncMotionLabel();
      motionBtn.addEventListener("click", () => {
        motionPaused = !motionPaused;
        syncMotionLabel();
      });
      reducedQuery.addEventListener("change", (e) => {
        motionPaused = e.matches;
        syncMotionLabel();
      });

      // Copy buttons
      for (const btn of document.querySelectorAll("[data-copy]")) {
        btn.addEventListener("click", async () => {
          const el = document.getElementById(btn.dataset.copy);
          if (!el) return;
          try {
            await navigator.clipboard.writeText(el.textContent.trim());
            const prev = btn.textContent;
            btn.textContent = "Copied";
            setTimeout(() => { btn.textContent = prev; }, 1300);
          } catch (_) {}
        });
      }

      // Scroll reveal (IntersectionObserver, threshold .12, immediate under reduced motion)
      const reveals = document.querySelectorAll(".reveal");
      if (reducedQuery.matches) {
        reveals.forEach((el) => el.classList.add("in-view"));
      } else {
        const revObs = new IntersectionObserver((entries, obs) => {
          for (const entry of entries) {
            if (entry.isIntersecting) {
              entry.target.classList.add("in-view");
              obs.unobserve(entry.target);
            }
          }
        }, { threshold: 0.12 });
        reveals.forEach((el) => revObs.observe(el));
      }

      // Sync active nav + right chapter rail with scroll snap / IntersectionObserver fallback
      const navLinks = [...document.querySelectorAll(".nav-links a, .chapter-rail a")];
      const sections = [...document.querySelectorAll("main > section")];
      function setActiveSection(id) {
        for (const a of navLinks) {
          if (a.getAttribute("href") === "#" + id) a.setAttribute("aria-current", "location");
          else a.removeAttribute("aria-current");
        }
      }
      if ("onscrollsnapchange" in HTMLElement.prototype) {
        window.addEventListener("scrollsnapchange", (e) => {
          if (e.snapTargetBlock && e.snapTargetBlock.id) setActiveSection(e.snapTargetBlock.id);
        });
      }
      const secObs = new IntersectionObserver((entries) => {
        for (const entry of entries) {
          if (entry.isIntersecting) setActiveSection(entry.target.id);
        }
      }, { threshold: 0.45 });
      sections.forEach((s) => secObs.observe(s));

      // Tilt cards (desktop fine pointer only)
      if (!isCoarse) {
        for (const card of document.querySelectorAll(".tilt-card")) {
          let rafId = 0;
          card.addEventListener("pointermove", (e) => {
            if (motionPaused) return;
            const r = card.getBoundingClientRect();
            const nx = (e.clientX - r.left) / r.width;
            const ny = (e.clientY - r.top) / r.height;
            cancelAnimationFrame(rafId);
            rafId = requestAnimationFrame(() => {
              card.style.setProperty("--mx", (nx * 100).toFixed(1) + "%");
              card.style.setProperty("--my", (ny * 100).toFixed(1) + "%");
              card.style.setProperty("--rx", ((0.5 - ny) * 9).toFixed(2) + "deg");
              card.style.setProperty("--ry", ((nx - 0.5) * 9).toFixed(2) + "deg");
            });
          });
          card.addEventListener("pointerleave", () => {
            cancelAnimationFrame(rafId);
            card.style.setProperty("--rx", "0deg");
            card.style.setProperty("--ry", "0deg");
          });
        }
      }

      // Accordion panels
      const accPanels = [...document.querySelectorAll(".acc-panel")];
      accPanels.forEach((panel) => {
        panel.addEventListener("click", () => {
          for (const p of accPanels) p.setAttribute("aria-expanded", String(p === panel));
        });
      });

      // Deterministic hash for procedural cinema reels
      function hash01(n) {
        const s = Math.sin(n * 127.1 + 311.7) * 43758.5453123;
        return s - Math.floor(s);
      }

      // ------------------------------------------------------------------
      // 1. Pointer-repelling monochrome ParticleField with scroll formations
      // ------------------------------------------------------------------
      const pCanvas = document.getElementById("particle-canvas");
      const pCtx = pCanvas.getContext("2d");
      let vw = window.innerWidth, vh = window.innerHeight;
      let particles = [];
      const pointer = { x: -9999, y: -9999, vx: 0, vy: 0, active: false, down: false };
      let lastScrollY = window.scrollY;
      let scrollVel = 0;

      function buildParticles() {
        const dpr = Math.min(window.devicePixelRatio || 1, 2);
        vw = window.innerWidth;
        vh = window.innerHeight;
        pCanvas.width = Math.round(vw * dpr);
        pCanvas.height = Math.round(vh * dpr);
        pCtx.setTransform(dpr, 0, 0, dpr, 0, 0);

        const count = vw < 768 ? 52 : vw < 1024 ? 84 : 120;
        const cols = Math.ceil(Math.sqrt(count * (vw / Math.max(vh, 1))));
        const rows = Math.ceil(count / cols);
        particles = Array.from({ length: count }, (_, i) => {
          const hx = hash01(i * 3.1) * vw;
          const hy = hash01(i * 7.3) * vh;
          const gx = ((i % cols) + 0.5) * (vw / cols);
          const gy = (Math.floor(i / cols) + 0.5) * (vh / rows);
          const ang = (i / count) * Math.PI * 2;
          const ringR = Math.min(vw, vh) * (0.28 + 0.1 * hash01(i * 5.7));
          return {
            x: hx, y: hy, vx: 0, vy: 0,
            hx, hy, gx, gy,
            rx: vw * 0.5 + Math.cos(ang) * ringR,
            ry: vh * 0.5 + Math.sin(ang) * ringR * 0.72,
            r: 1.0 + hash01(i * 11.3) * 1.4,
            depth: 0.45 + hash01(i * 13.7) * 0.85,
            phase: hash01(i * 17.9) * Math.PI * 2,
          };
        });
      }
      buildParticles();
      window.addEventListener("resize", buildParticles);

      window.addEventListener("pointermove", (e) => {
        if (pointer.active) {
          pointer.vx = e.clientX - pointer.x;
          pointer.vy = e.clientY - pointer.y;
        }
        pointer.x = e.clientX;
        pointer.y = e.clientY;
        pointer.active = true;
      }, { passive: true });
      window.addEventListener("pointerdown", () => { pointer.down = true; }, { passive: true });
      window.addEventListener("pointerup", () => {
        pointer.down = false;
        if (isCoarse) pointer.active = false;
      }, { passive: true });
      window.addEventListener("pointerleave", () => { pointer.active = false; });

      function drawParticles(t) {
        const maxScroll = Math.max(1, document.documentElement.scrollHeight - vh);
        const prog = Math.min(1, Math.max(0, window.scrollY / maxScroll));
        const curScroll = window.scrollY;
        scrollVel = scrollVel * 0.85 + (curScroll - lastScrollY) * 0.15;
        lastScrollY = curScroll;

        const wGrid = Math.max(0, 1 - Math.abs(prog - 0.42) / 0.30);
        const wRing = Math.max(0, (prog - 0.55) / 0.35);
        const wSum = 1 + wGrid * 1.6 + wRing * 1.8;

        const repelR = (vw < 768 ? 165 : 225) * (pointer.down ? 1.28 : 1);
        const pSpeed = Math.hypot(pointer.vx, pointer.vy);
        const speedBoost = 1 + Math.min(1.8, pSpeed * 0.035);

        pCtx.clearRect(0, 0, vw, vh);

        for (let i = 0; i < particles.length; i++) {
          const p = particles[i];
          const dxDrift = p.hx + Math.sin(t * 0.0005 + p.phase) * 26;
          const dyDrift = p.hy + Math.cos(t * 0.0004 + p.phase * 1.3) * 22;
          const tx = (dxDrift + p.gx * wGrid * 1.6 + p.rx * wRing * 1.8) / wSum;
          const ty = (dyDrift + p.gy * wGrid * 1.6 + p.ry * wRing * 1.8) / wSum;

          if (!motionPaused) {
            p.vx += (tx - p.x) * 0.065;
            p.vy += (ty - p.y) * 0.065 - scrollVel * p.depth * 0.025;

            if (pointer.active) {
              const rx = p.x - pointer.x;
              const ry = p.y - pointer.y;
              const d = Math.hypot(rx, ry);
              if (d > 0.5 && d < repelR) {
                const falloff = 1 - d / repelR;
                const force = falloff * falloff * (1.2 + p.depth * 0.6) * 7.8 * speedBoost;
                p.vx += (rx / d) * force + pointer.vx * falloff * 0.14;
                p.vy += (ry / d) * force + pointer.vy * falloff * 0.14;
              }
            }
            p.vx *= 0.80;
            p.vy *= 0.80;
            p.x += p.vx;
            p.y += p.vy;
          } else {
            p.x = tx;
            p.y = ty;
          }
        }
        pointer.vx *= 0.6;
        pointer.vy *= 0.6;

        // Hairline links
        const maxLink = 128;
        pCtx.lineWidth = 0.7;
        for (let i = 0; i < particles.length; i++) {
          const a = particles[i];
          for (let j = i + 1; j < particles.length; j++) {
            const b = particles[j];
            const dx = a.x - b.x;
            const dy = a.y - b.y;
            const d2 = dx * dx + dy * dy;
            if (d2 < maxLink * maxLink) {
              const alpha = (1 - d2 / (maxLink * maxLink)) * 0.14;
              pCtx.strokeStyle = "rgba(242,242,242," + alpha.toFixed(3) + ")";
              pCtx.beginPath();
              pCtx.moveTo(a.x, a.y);
              pCtx.lineTo(b.x, b.y);
              pCtx.stroke();
            }
          }
        }

        // Dots
        for (const p of particles) {
          const scale = 1 + Math.min(0.6, Math.abs(scrollVel) * 0.015);
          pCtx.fillStyle = "rgba(242,242,242," + (0.28 + p.depth * 0.36).toFixed(2) + ")";
          pCtx.beginPath();
          pCtx.arc(p.x, p.y, p.r * scale, 0, Math.PI * 2);
          pCtx.fill();
        }

        // Subtle pointer halo
        if (pointer.active && !motionPaused && !isCoarse) {
          pCtx.strokeStyle = "rgba(255,255,255,0.08)";
          pCtx.lineWidth = 1;
          pCtx.beginPath();
          pCtx.arc(pointer.x, pointer.y, 44, 0, Math.PI * 2);
          pCtx.stroke();
        }
      }

      // ------------------------------------------------------------------
      // 2. Procedural 2D Canvas Cinema Reels (zero external images)
      // ------------------------------------------------------------------
      function drawScene(ctx, w, h, scene, t) {
        const bg = ctx.createLinearGradient(0, 0, 0, h);
        bg.addColorStop(0, "#0a0b0d");
        bg.addColorStop(1, "#121316");
        ctx.fillStyle = bg;
        ctx.fillRect(0, 0, w, h);

        const cx = w * 0.5, cy = h * 0.5;
        const glow = (x, y, r, color, alpha) => {
          const g = ctx.createRadialGradient(x, y, 0, x, y, r);
          g.addColorStop(0, color.replace("ALPHA", alpha));
          g.addColorStop(1, "rgba(0,0,0,0)");
          ctx.fillStyle = g;
          ctx.fillRect(0, 0, w, h);
        };

        if (scene === "hero-arena" || scene === "acc-clash") {
          const pulse = 0.5 + 0.5 * Math.sin(t * 2.2);
          glow(cx, h * 0.52, Math.max(w, h) * 0.45, "rgba(245,168,58,ALPHA)", (0.16 + pulse * 0.09).toFixed(3));
          glow(cx - w * 0.16, h * 0.48, w * 0.28, "rgba(255,255,255,ALPHA)", "0.09");

          // Grounded perspective slate grid
          const hz = h * 0.56;
          ctx.strokeStyle = "rgba(255,255,255,0.12)";
          ctx.lineWidth = 1;
          for (let i = -8; i <= 8; i++) {
            ctx.beginPath();
            ctx.moveTo(cx + i * w * 0.03, hz);
            ctx.lineTo(cx + i * w * 0.16, h);
            ctx.stroke();
          }
          for (let j = 0; j < 7; j++) {
            const p = ((j / 7) + (t * 0.18) % (1 / 7));
            const y = hz + Math.pow(p, 1.8) * (h - hz);
            ctx.strokeStyle = "rgba(255,255,255," + (0.04 + p * 0.16).toFixed(3) + ")";
            ctx.beginPath();
            ctx.moveTo(0, y);
            ctx.lineTo(w, y);
            ctx.stroke();
          }
          // Glowing combat ring
          ctx.strokeStyle = "rgba(242,242,242,0.34)";
          ctx.lineWidth = 1.5;
          ctx.beginPath();
          ctx.ellipse(cx, h * 0.72, w * 0.34, h * 0.11, 0, 0, Math.PI * 2);
          ctx.stroke();

          // Crossed blades + razor clash burst
          const sway = Math.sin(t * 2.4) * 8;
          ctx.lineCap = "round";
          ctx.strokeStyle = "rgba(242,242,242,0.92)";
          ctx.lineWidth = 2.6;
          ctx.beginPath();
          ctx.moveTo(cx - w * 0.18, h * 0.66 + sway);
          ctx.lineTo(cx + w * 0.12, h * 0.30 - sway * 0.5);
          ctx.stroke();
          ctx.strokeStyle = "rgba(245,168,58,0.92)";
          ctx.beginPath();
          ctx.moveTo(cx + w * 0.18, h * 0.64 - sway);
          ctx.lineTo(cx - w * 0.11, h * 0.28 + sway * 0.5);
          ctx.stroke();

          // Hollow clash shock ring
          const rp = (t * 0.75) % 1;
          ctx.strokeStyle = "rgba(245,168,58," + ((1 - rp) * 0.68).toFixed(3) + ")";
          ctx.lineWidth = 1.8;
          ctx.beginPath();
          ctx.arc(cx, h * 0.48, 10 + rp * Math.min(w, h) * 0.28, 0, Math.PI * 2);
          ctx.stroke();

          // X-flare needles
          const flareR = Math.min(w, h) * (0.14 + pulse * 0.10);
          ctx.strokeStyle = "rgba(255,255,255,0.85)";
          ctx.lineWidth = 1.6;
          for (const a of [0, Math.PI / 2, 0.62, -0.62]) {
            ctx.beginPath();
            ctx.moveTo(cx - Math.cos(a) * flareR, h * 0.48 - Math.sin(a) * flareR);
            ctx.lineTo(cx + Math.cos(a) * flareR, h * 0.48 + Math.sin(a) * flareR);
            ctx.stroke();
          }
          // Sparks
          for (let i = 0; i < 20; i++) {
            const sp = (t * (0.7 + hash01(i) * 0.7) + hash01(i + 9)) % 1;
            const ang = hash01(i * 4.1) * Math.PI * 2;
            const dist = sp * Math.min(w, h) * 0.42;
            const sx = cx + Math.cos(ang) * dist;
            const sy = h * 0.48 + Math.sin(ang) * dist + sp * sp * 28;
            ctx.strokeStyle = i % 3 === 0 ? "rgba(255,255,255," + (1 - sp).toFixed(2) + ")" : "rgba(245,168,58," + (1 - sp).toFixed(2) + ")";
            ctx.lineWidth = 1.4;
            ctx.beginPath();
            ctx.moveTo(sx, sy);
            ctx.lineTo(sx - Math.cos(ang) * 9, sy - Math.sin(ang) * 9);
            ctx.stroke();
          }
        } else if (scene === "card-model" || scene === "acc-gate") {
          glow(cx, cy, w * 0.42, "rgba(242,242,242,ALPHA)", "0.08");
          const r = Math.min(w, h) * 0.28;
          const pts = [];
          for (let i = 0; i < 8; i++) {
            const a = (i / 8) * Math.PI * 2 + t * 0.45;
            const yOff = (i % 2 === 0 ? -0.45 : 0.45) * r;
            pts.push([cx + Math.cos(a) * r, cy + Math.sin(a) * r * 0.38 + yOff]);
          }
          ctx.strokeStyle = "rgba(242,242,242,0.55)";
          ctx.lineWidth = 1.1;
          for (let i = 0; i < pts.length; i++) {
            const a = pts[i], b = pts[(i + 1) % pts.length], c = pts[(i + 2) % pts.length];
            ctx.beginPath(); ctx.moveTo(a[0], a[1]); ctx.lineTo(b[0], b[1]); ctx.lineTo(c[0], c[1]); ctx.stroke();
          }
          // Glowing socket crosshairs
          for (let i = 0; i < pts.length; i += 2) {
            const p = pts[i];
            ctx.strokeStyle = "rgba(245,168,58,0.85)";
            ctx.beginPath(); ctx.arc(p[0], p[1], 4, 0, Math.PI * 2); ctx.stroke();
          }
        } else if (scene === "card-rig" || scene === "acc-camera") {
          glow(cx, h * 0.58, w * 0.36, "rgba(245,168,58,ALPHA)", "0.10");
          const b = Math.sin(t * 2.1) * 5;
          // Minimal R15 wireframe silhouette
          const joints = [
            [cx, h * 0.24 + b],
            [cx, h * 0.40 + b],
            [cx - 22, h * 0.44 + b],
            [cx - 34, h * 0.60 + b],
            [cx + 22, h * 0.44 + b],
            [cx + 42, h * 0.54 - b],
            [cx - 12, h * 0.62 + b * 0.4],
            [cx - 18, h * 0.84],
            [cx + 12, h * 0.62 + b * 0.4],
            [cx + 22, h * 0.84],
          ];
          const bones = [[0,1],[1,2],[2,3],[1,4],[4,5],[1,6],[6,7],[1,8],[8,9]];
          ctx.strokeStyle = "rgba(242,242,242,0.8)";
          ctx.lineWidth = 2;
          for (const [i, j] of bones) {
            ctx.beginPath(); ctx.moveTo(joints[i][0], joints[i][1]); ctx.lineTo(joints[j][0], joints[j][1]); ctx.stroke();
          }
          for (const [x, y] of joints) {
            ctx.fillStyle = "#f5a83a";
            ctx.beginPath(); ctx.arc(x, y, 3, 0, Math.PI * 2); ctx.fill();
          }
          // Ground contact shadow
          ctx.fillStyle = "rgba(255,255,255,0.12)";
          ctx.beginPath(); ctx.ellipse(cx + 2, h * 0.86, 36, 5, 0, 0, Math.PI * 2); ctx.fill();
        } else if (scene === "card-vfx" || scene === "acc-choreo") {
          glow(cx, cy, w * 0.42, "rgba(245,168,58,ALPHA)", "0.14");
          // Sweeping crescent arc
          const start = -2.2 + Math.sin(t * 1.8) * 0.35;
          ctx.strokeStyle = "rgba(255,255,255,0.9)";
          ctx.lineWidth = 5;
          ctx.lineCap = "round";
          ctx.beginPath();
          ctx.arc(cx, cy + 12, Math.min(w, h) * 0.34, start, start + 1.85);
          ctx.stroke();
          ctx.strokeStyle = "rgba(245,168,58,0.65)";
          ctx.lineWidth = 10;
          ctx.beginPath();
          ctx.arc(cx, cy + 12, Math.min(w, h) * 0.34, start + 0.1, start + 1.5);
          ctx.stroke();
        } else {
          // card-physics: bouncing shards on floor
          const fy = h * 0.8;
          ctx.strokeStyle = "rgba(255,255,255,0.22)";
          ctx.beginPath(); ctx.moveTo(0, fy); ctx.lineTo(w, fy); ctx.stroke();
          for (let i = 0; i < 12; i++) {
            const p = (t * 0.65 + hash01(i * 3.7)) % 1;
            const x = w * 0.16 + hash01(i * 9.1) * w * 0.68;
            const bounce = Math.abs(Math.sin(p * Math.PI * 2.5)) * (1 - p) * h * 0.56;
            const y = fy - 5 - bounce;
            ctx.fillStyle = i % 3 === 0 ? "#f5a83a" : "#e2e2e2";
            ctx.fillRect(x - 4, y - 4, 8, 8);
          }
        }

        // Subtle vignette
        const vig = ctx.createRadialGradient(cx, cy, Math.min(w, h) * 0.28, cx, cy, Math.max(w, h) * 0.72);
        vig.addColorStop(0, "rgba(0,0,0,0)");
        vig.addColorStop(1, "rgba(0,0,0,0.58)");
        ctx.fillStyle = vig;
        ctx.fillRect(0, 0, w, h);
      }

      const reelStates = [...document.querySelectorAll("canvas[data-scene]")].map((canvas, idx) => ({
        canvas,
        ctx: canvas.getContext("2d"),
        scene: canvas.dataset.scene,
        offset: idx * 2.1,
        visible: true,
        w: 0,
        h: 0,
      }));

      function sizeReel(s) {
        const rect = s.canvas.getBoundingClientRect();
        if (rect.width < 2 || rect.height < 2) return;
        const dpr = Math.min(window.devicePixelRatio || 1, 2);
        s.w = rect.width;
        s.h = rect.height;
        s.canvas.width = Math.round(rect.width * dpr);
        s.canvas.height = Math.round(rect.height * dpr);
        s.ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
        drawScene(s.ctx, s.w, s.h, s.scene, s.offset);
      }

      const ro = new ResizeObserver((entries) => {
        for (const e of entries) {
          const st = reelStates.find((x) => x.canvas === e.target);
          if (st) sizeReel(st);
        }
      });
      const io = new IntersectionObserver((entries) => {
        for (const e of entries) {
          const st = reelStates.find((x) => x.canvas === e.target);
          if (st) st.visible = e.isIntersecting;
        }
      }, { rootMargin: "120px" });
      reelStates.forEach((s) => { sizeReel(s); ro.observe(s.canvas); io.observe(s.canvas); });

      let lastReelMs = 0;
      function loop(now) {
        if (!document.hidden) {
          drawParticles(now);
          if (!motionPaused && now - lastReelMs >= 33) {
            lastReelMs = now;
            const sec = now * 0.001;
            for (const s of reelStates) {
              if (!s.visible || s.w < 2) continue;
              const panel = s.canvas.closest(".acc-panel");
              if (panel && panel.getAttribute("aria-expanded") === "false") continue;
              drawScene(s.ctx, s.w, s.h, s.scene, sec + s.offset);
            }
          }
        }
        requestAnimationFrame(loop);
      }
      requestAnimationFrame(loop);
    })();
  </script>
</body>
</html>
`;

const BASE_HEADERS = {
  "X-Content-Type-Options": "nosniff",
  "Referrer-Policy": "strict-origin-when-cross-origin",
};

export default {
  async fetch(request) {
    const url = new URL(request.url);
    const pathname = url.pathname.replace(/^\/armature(?=\/|$)/, "") || "/";

    console.log(
      JSON.stringify({
        event: "request",
        method: request.method,
        path: pathname,
      })
    );

    if (request.method !== "GET" && request.method !== "HEAD") {
      return new Response("Method Not Allowed", {
        status: 405,
        headers: { ...BASE_HEADERS, Allow: "GET, HEAD" },
      });
    }

    if (pathname === "/health") {
      return new Response(JSON.stringify({ ok: true, service: "omni3d" }), {
        headers: {
          ...BASE_HEADERS,
          "Content-Type": "application/json; charset=utf-8",
          "Cache-Control": "no-store",
        },
      });
    }

    if (pathname === "/install.sh" || pathname === "/sh") {
      return new Response(INSTALL_SH, {
        headers: {
          ...BASE_HEADERS,
          "Content-Type": "text/x-shellscript; charset=utf-8",
          "Content-Disposition": 'inline; filename="install.sh"',
          "Cache-Control": "public, max-age=300",
        },
      });
    }

    if (pathname === "/install.ps1" || pathname === "/ps1") {
      return new Response(INSTALL_PS1, {
        headers: {
          ...BASE_HEADERS,
          "Content-Type": "text/plain; charset=utf-8",
          "Content-Disposition": 'inline; filename="install.ps1"',
          "Cache-Control": "public, max-age=300",
        },
      });
    }

    if (pathname === "/prompt") {
      try {
        const upstream = await fetch(RAW_PROMPT_URL, {
          cf: { cacheTtl: 300, cacheEverything: true },
        });
        if (upstream.ok) {
          return new Response(upstream.body, {
            headers: {
              ...BASE_HEADERS,
              "Content-Type": "text/markdown; charset=utf-8",
              "Cache-Control": "public, max-age=300",
            },
          });
        }
      } catch (err) {
        console.log(
          JSON.stringify({
            event: "prompt_fetch_fallback",
            error: err instanceof Error ? err.message : String(err),
          })
        );
      }
      return new Response(FALLBACK_PROMPT, {
        headers: {
          ...BASE_HEADERS,
          "Content-Type": "text/markdown; charset=utf-8",
          "Cache-Control": "public, max-age=60",
        },
      });
    }

    if (pathname === "/repo") {
      return Response.redirect(REPO_URL, 302);
    }

    if (pathname === "/" || pathname === "/index.html") {
      return new Response(LANDING_HTML, {
        headers: {
          ...BASE_HEADERS,
          "Content-Type": "text/html; charset=utf-8",
          "Cache-Control": "public, max-age=300",
        },
      });
    }

    return new Response("Not Found", {
      status: 404,
      headers: { ...BASE_HEADERS, "Content-Type": "text/plain; charset=utf-8" },
    });
  },
};
