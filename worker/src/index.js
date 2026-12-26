const REPO_URL = "https://github.com/kinetic-dhruv/Omni3D";
const GIT_URL = "https://github.com/kinetic-dhruv/Omni3D.git";
const RAW_PROMPT_URL =
  "https://raw.githubusercontent.com/kinetic-dhruv/Omni3D/main/animation-pipeline/UNIVERSAL_AI_PROMPT.md";
const ZIP_URL = "https://github.com/kinetic-dhruv/Omni3D/archive/refs/heads/main.zip";

const INSTALL_SH = `#!/usr/bin/env bash
set -euo pipefail

INSTALL_DIR="\${OMNI3D_DIR:-\$HOME/Omni3D}"
REPO_URL="${GIT_URL}"
ZIP_URL="${ZIP_URL}"

echo ""
echo "  ╔══════════════════════════════════════════════╗"
echo "  ║           Omni3D One-Command Setup           ║"
echo "  ║  Model + Animation + VFX Pipeline for Blender║"
echo "  ╚══════════════════════════════════════════════╝"
echo ""

if [ -d "\$INSTALL_DIR/.git" ]; then
  echo "[omni3d] Updating existing repo at \$INSTALL_DIR..."
  git -C "\$INSTALL_DIR" pull --ff-only
elif command -v git >/dev/null 2>&1; then
  echo "[omni3d] Cloning \$REPO_URL -> \$INSTALL_DIR..."
  git clone --depth 1 "\$REPO_URL" "\$INSTALL_DIR"
else
  echo "[omni3d] 'git' not found; downloading archive..."
  TMP_ZIP="\$(mktemp -t omni3d-XXXXXX.zip)"
  TMP_DIR="\$(mktemp -d -t omni3d-extract-XXXXXX)"
  curl -fsSL "\$ZIP_URL" -o "\$TMP_ZIP"
  unzip -q "\$TMP_ZIP" -d "\$TMP_DIR"
  mkdir -p "\$INSTALL_DIR"
  cp -R "\$TMP_DIR"/Omni3D-main/* "\$INSTALL_DIR"/
  rm -rf "\$TMP_ZIP" "\$TMP_DIR"
fi

echo "[omni3d] Running animation-pipeline/setup.sh..."
bash "\$INSTALL_DIR/animation-pipeline/setup.sh"
`;

const INSTALL_PS1 = `$ErrorActionPreference = "Stop"

$InstallDir = if ($env:OMNI3D_DIR) { $env:OMNI3D_DIR } else { Join-Path $HOME "Omni3D" }
$RepoUrl = "${GIT_URL}"
$ZipUrl = "${ZIP_URL}"

Write-Host ""
Write-Host "  =============================================="
Write-Host "          Omni3D One-Command Setup"
Write-Host "  Model + Animation + VFX Pipeline for Blender"
Write-Host "  =============================================="
Write-Host ""

if (Test-Path (Join-Path $InstallDir ".git")) {
    Write-Host "[omni3d] Updating existing repo at $InstallDir..."
    git -C $InstallDir pull --ff-only
} elseif (Get-Command git -ErrorAction SilentlyContinue) {
    Write-Host "[omni3d] Cloning $RepoUrl -> $InstallDir..."
    git clone --depth 1 $RepoUrl $InstallDir
} else {
    Write-Host "[omni3d] 'git' not found; downloading ZIP archive..."
    $TmpZip = Join-Path $env:TEMP "omni3d-main.zip"
    $TmpExtract = Join-Path $env:TEMP "omni3d-extract"
    Invoke-WebRequest -Uri $ZipUrl -OutFile $TmpZip
    if (Test-Path $TmpExtract) { Remove-Item $TmpExtract -Recurse -Force }
    Expand-Archive -Path $TmpZip -DestinationPath $TmpExtract -Force
    New-Item -ItemType Directory -Path $InstallDir -Force | Out-Null
    Copy-Item -Path (Join-Path $TmpExtract "Omni3D-main\\*") -Destination $InstallDir -Recurse -Force
    Remove-Item $TmpZip -Force
    Remove-Item $TmpExtract -Recurse -Force
}

Write-Host "[omni3d] Running animation-pipeline\\setup.ps1..."
& (Join-Path $InstallDir "animation-pipeline\\setup.ps1")
`;

const FALLBACK_PROMPT = `# Omni3D Universal AI Prompt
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
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Omni3D — One-Command Setup</title>
  <style>
    :root {
      color-scheme: dark;
      --bg: #080b12;
      --card: #101624;
      --border: #1e293b;
      --text: #e2e8f0;
      --muted: #94a3b8;
      --accent: #38bdf8;
      --accent-2: #f97316;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: ui-sans-serif, system-ui, -apple-system, Segoe UI, Roboto, sans-serif;
      background:
        radial-gradient(circle at 20% 0%, rgba(56, 189, 248, 0.14), transparent 40%),
        radial-gradient(circle at 85% 15%, rgba(249, 115, 22, 0.10), transparent 36%),
        var(--bg);
      color: var(--text);
      min-height: 100vh;
      line-height: 1.55;
    }
    .wrap {
      max-width: 780px;
      margin: 0 auto;
      padding: 56px 20px 64px;
    }
    .badge {
      display: inline-block;
      font-size: 12px;
      letter-spacing: 0.08em;
      text-transform: uppercase;
      color: var(--accent);
      border: 1px solid rgba(56, 189, 248, 0.35);
      background: rgba(56, 189, 248, 0.08);
      padding: 4px 10px;
      border-radius: 999px;
      margin-bottom: 16px;
    }
    h1 {
      font-size: clamp(32px, 6vw, 48px);
      line-height: 1.1;
      margin: 0 0 12px;
      letter-spacing: -0.02em;
    }
    p.lead {
      font-size: 17px;
      color: var(--muted);
      margin: 0 0 32px;
      max-width: 640px;
    }
    .card {
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 14px;
      padding: 20px 22px;
      margin-bottom: 16px;
    }
    .label {
      font-size: 12px;
      font-weight: 600;
      text-transform: uppercase;
      letter-spacing: 0.06em;
      color: var(--muted);
      margin-bottom: 10px;
    }
    .cmd-row {
      display: flex;
      gap: 10px;
      align-items: center;
      background: #060910;
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 12px 14px;
    }
    code {
      font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
      font-size: 13.5px;
      color: #f8fafc;
      overflow-x: auto;
      white-space: nowrap;
      flex: 1;
    }
    button.copy {
      background: #1e293b;
      color: var(--text);
      border: 1px solid #334155;
      border-radius: 7px;
      padding: 6px 12px;
      font-size: 12px;
      font-weight: 600;
      cursor: pointer;
      flex-shrink: 0;
    }
    button.copy:hover {
      border-color: var(--accent);
      color: var(--accent);
    }
    .steps {
      margin: 8px 0 0;
      padding-left: 20px;
      color: var(--muted);
      font-size: 14.5px;
    }
    .steps li { margin-bottom: 6px; }
    .links {
      display: flex;
      flex-wrap: wrap;
      gap: 12px;
      margin-top: 24px;
    }
    a.btn {
      display: inline-flex;
      align-items: center;
      gap: 8px;
      text-decoration: none;
      font-size: 14px;
      font-weight: 600;
      padding: 10px 16px;
      border-radius: 10px;
      border: 1px solid var(--border);
      color: var(--text);
      background: var(--card);
    }
    a.btn.primary {
      background: var(--accent);
      color: #061018;
      border-color: var(--accent);
    }
    a.btn:hover { opacity: 0.92; }
    footer {
      margin-top: 36px;
      font-size: 13px;
      color: #64748b;
    }
  </style>
</head>
<body>
  <main class="wrap">
    <span class="badge">Blender 4.0+ · MCP · Any AI</span>
    <h1>Omni3D</h1>
    <p class="lead">
      One-command setup for the AI-driven 3D <strong>Model Pipeline</strong> and <strong>Animation &amp; VFX Pipeline</strong> for Blender over MCP.
    </p>

    <div class="card">
      <div class="label">macOS / Linux — One Command</div>
      <div class="cmd-row">
        <code id="cmd-sh">curl -fsSL https://omni3d.dgps.dev/install.sh | bash</code>
        <button class="copy" data-target="cmd-sh">Copy</button>
      </div>
    </div>

    <div class="card">
      <div class="label">Windows (PowerShell) — One Command</div>
      <div class="cmd-row">
        <code id="cmd-ps">irm https://omni3d.dgps.dev/install.ps1 | iex</code>
        <button class="copy" data-target="cmd-ps">Copy</button>
      </div>
    </div>

    <div class="card">
      <div class="label">After Running</div>
      <ol class="steps">
        <li>In Blender 4.0+: <strong>Edit → Preferences → Add-ons → Install from Disk</strong> → pick <code>~/Omni3D/animation-pipeline/dist/blender_vfx_mcp_addon.zip</code>.</li>
        <li>Enable <strong>Interface: Blender VFX &amp; Animation MCP Bridge</strong>, press <strong>N</strong> → <strong>VFX MCP</strong> tab → <strong>Start VFX MCP Bridge</strong>.</li>
        <li>Paste the MCP JSON printed by the installer into Claude, Cursor, Windsurf, Cline, Antigravity, or any MCP client, and paste <a href="/prompt" style="color: var(--accent);">/prompt</a> into your AI's system instructions.</li>
      </ol>
    </div>

    <div class="links">
      <a class="btn primary" href="${REPO_URL}" target="_blank" rel="noreferrer">View on GitHub</a>
      <a class="btn" href="/prompt">Universal AI Prompt</a>
      <a class="btn" href="/install.sh">install.sh</a>
      <a class="btn" href="/install.ps1">install.ps1</a>
    </div>

    <footer>Hosted at <code>omni3d.dgps.dev</code> · Source: <a href="${REPO_URL}" style="color: var(--muted);">kinetic-dhruv/Omni3D</a></footer>
  </main>

  <script>
    for (const btn of document.querySelectorAll("button.copy")) {
      btn.addEventListener("click", async () => {
        const text = document.getElementById(btn.dataset.target).textContent.trim();
        await navigator.clipboard.writeText(text);
        const orig = btn.textContent;
        btn.textContent = "Copied!";
        setTimeout(() => { btn.textContent = orig; }, 1400);
      });
    }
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
    const { pathname } = url;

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
