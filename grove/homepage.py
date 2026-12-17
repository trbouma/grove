"""Server-rendered public pages for a Grove Blossom server."""

from __future__ import annotations

from html import escape

from grove.store import StorageSummary


def _page_header(title: str) -> str:
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="description" content="Grove local-first Blossom blob storage">
  <meta name="color-scheme" content="light dark">
  <link rel="icon" href="assets/grove-logo.png" type="image/png">
  <title>Grove | {escape(title)}</title>
  <style>
    :root {{
      color-scheme: light;
      --page: #f7f7f1; --surface: #fff; --soft: #eef2e5;
      --ink: #1d2f22; --muted: #617064; --line: #dce2d5;
      --forest: #174d2c; --wood: #7a4a20; --green: #237a4b;
      --shadow: 0 18px 45px rgba(23, 77, 44, .09);
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0; min-height: 100vh; background: var(--page); color: var(--ink);
      font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont,
        "Segoe UI", sans-serif; letter-spacing: 0;
    }}
    a {{ color: var(--forest); }}
    .shell {{
      width: min(100% - 2rem, 68rem); margin: 0 auto; padding: 1.25rem 0 3rem;
    }}
    .topbar {{
      display: flex; min-height: 2.75rem; align-items: center;
      justify-content: space-between; gap: 1rem; margin-bottom: 1rem;
    }}
    .brand {{
      display: flex; align-items: center; gap: .7rem; color: var(--forest);
      font-size: .82rem; font-weight: 760; text-transform: uppercase;
    }}
    .brand img {{ width: 2rem; height: 2rem; flex: 0 0 auto; object-fit: contain; }}
    .online {{
      display: inline-flex; align-items: center; gap: .45rem;
      color: var(--green); font-size: .82rem; font-weight: 720;
    }}
    .online::before {{
      width: .55rem; height: .55rem; border-radius: 50%; background: var(--green);
      content: ""; box-shadow: 0 0 0 .22rem rgba(35, 122, 75, .12);
    }}
    .hero {{
      display: grid; grid-template-columns: minmax(0, 1.35fr) minmax(17rem, .65fr);
      gap: 1.5rem; align-items: stretch; padding: clamp(1.5rem, 5vw, 3.5rem);
      border: 1px solid var(--line); border-radius: 8px;
      background: var(--surface); box-shadow: var(--shadow);
    }}
    .eyebrow {{
      margin: 0 0 .8rem; color: var(--wood); font-size: .78rem;
      font-weight: 800; text-transform: uppercase;
    }}
    h1 {{
      margin: 0; color: var(--forest); font-size: clamp(3rem, 8vw, 5.4rem);
      line-height: .98; overflow-wrap: anywhere;
    }}
    .lede {{
      max-width: 39rem; margin: 1.2rem 0 1.5rem; color: var(--muted);
      font-size: clamp(1rem, 2vw, 1.18rem); line-height: 1.65;
    }}
    .server-address {{
      display: flex; max-width: 40rem; align-items: center; gap: .75rem;
      padding: .7rem .75rem .7rem 1rem; border: 1px solid var(--line);
      border-radius: 6px; background: var(--soft);
    }}
    .server-address code {{
      min-width: 0; flex: 1; overflow-wrap: anywhere;
      color: var(--forest); font-size: .86rem;
    }}
    button {{
      flex: 0 0 auto; min-height: 2.35rem; padding: .55rem .8rem; border: 0;
      border-radius: 5px; background: var(--forest); color: #fff; cursor: pointer;
      font: inherit; font-size: .78rem; font-weight: 720;
    }}
    button:focus-visible, a:focus-visible {{
      outline: 3px solid rgba(122, 74, 32, .42); outline-offset: 3px;
    }}
    .tree {{
      display: grid; min-height: 18rem; place-items: center; align-content: center;
      gap: 1rem; border-left: 1px solid var(--line); text-align: center;
    }}
    .tree img {{ width: min(13rem, 72%); height: auto; border-radius: 6px; }}
    .tree strong {{ display: block; color: var(--forest); font-size: 1.1rem; }}
    .tree span {{
      display: block; margin-top: .25rem; color: var(--muted); font-size: .84rem;
    }}
    .grid {{
      display: grid; grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 1rem; margin-top: 1rem;
    }}
    .panel {{
      padding: 1.35rem; border: 1px solid var(--line);
      border-radius: 8px; background: var(--surface);
    }}
    .panel h2 {{ margin: 0 0 1rem; color: var(--forest); font-size: 1rem; }}
    dl {{ margin: 0; }}
    .row {{
      display: grid; grid-template-columns: minmax(7.5rem, .4fr) minmax(0, 1fr);
      gap: 1rem; padding: .72rem 0; border-top: 1px solid var(--line);
    }}
    .row:first-child {{ padding-top: 0; border-top: 0; }}
    dt {{ color: var(--muted); font-size: .82rem; }}
    dd {{ margin: 0; overflow-wrap: anywhere; font-size: .86rem; font-weight: 650; }}
    .features {{
      display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: .7rem;
      margin: 0; padding: 0; list-style: none;
    }}
    .features li {{
      display: flex; align-items: flex-start; gap: .55rem; color: var(--muted);
      font-size: .84rem; line-height: 1.45;
    }}
    .features li::before {{ color: var(--green); content: "\\2713"; font-weight: 850; }}
    .about {{
      margin-top: 1rem; padding: 1.2rem 1.35rem; border-left: .28rem solid var(--wood);
      background: #fbf5ec; color: #5f4933; font-size: .9rem; line-height: 1.6;
    }}
    .links {{
      display: flex; flex-wrap: wrap; gap: .85rem 1.25rem;
      margin-top: 1rem; padding: 0 .2rem; font-size: .82rem;
    }}
    .links a {{ font-weight: 680; text-decoration-thickness: 1px; }}
    .links .version {{ margin-left: auto; color: var(--muted); }}
    .inventory h1 {{ font-size: clamp(2rem, 6vw, 3rem); }}
    .inventory .panel {{ padding: clamp(1.25rem, 4vw, 2.25rem); }}
    .inventory dt {{ color: var(--muted); font-size: 1rem; font-weight: 650; }}
    .inventory dd {{
      margin-top: .65rem; color: var(--forest); font-variant-numeric: tabular-nums;
      font-size: clamp(2rem, 5vw, 3.6rem); font-weight: 750; line-height: 1.15;
    }}
    .inventory small {{ font-size: .5em; }}
    .inventory p {{ color: var(--muted); font-size: .9rem; line-height: 1.6; }}
    .inventory .activity {{ grid-template-columns: repeat(3,minmax(0,1fr)); }}
    .inventory .activity .panel {{ padding: 1.25rem; }}
    .inventory .activity dd {{ font-size: clamp(1.35rem, 3vw, 2rem); }}
    .inventory .pending {{ font-size: 1rem; color: var(--muted); }}
    .inventory .breakdown {{ margin-top: 1rem; }}
    .inventory .breakdown .panel {{ padding: 1.35rem; }}
    .inventory h2 {{ font-size: 1.15rem; }}
    .stat-line {{
      display: grid; align-items: center; grid-template-columns: auto 1fr auto;
      gap: .8rem; margin: .9rem 0; font-size: .9rem;
      font-variant-numeric: tabular-nums;
    }}
    .stat-line span {{ min-width: 7.5rem; }}
    .stat-line b {{ min-width: 3rem; text-align: right; }}
    .stat-line meter {{ width: 100%; min-width: 0; height: 1rem; }}
    .stat-line meter::-webkit-meter-bar {{ background: var(--soft); border: 0; }}
    .stat-line meter::-webkit-meter-optimum-value {{ background: var(--green); }}
    .stat-line meter::-moz-meter-bar {{ background: var(--green); }}
    @media (max-width: 47rem) {{
      .inventory .activity {{ grid-template-columns: 1fr; }}
      .shell {{ width: min(100% - 1.2rem, 68rem); }}
      .hero, .grid {{ grid-template-columns: 1fr; }}
      .hero {{ padding: 1.4rem; }}
      .tree {{
        min-height: auto; padding-top: 1.5rem;
        border-top: 1px solid var(--line); border-left: 0;
      }}
      .tree img {{ width: 8rem; }}
      .server-address {{ align-items: stretch; flex-direction: column; }}
      button {{ width: 100%; }}
      .links .version {{ width: 100%; margin-left: 0; }}
    }}
    @media (prefers-color-scheme: dark) {{
      :root {{
        color-scheme: dark; --page: #111713; --surface: #19221c; --soft: #243027;
        --ink: #eff6ef; --muted: #b3c2b5; --line: #38463b;
        --forest: #9bc5a0; --wood: #d6a26b; --green: #76c794; --shadow: none;
      }}
      .about {{ background: #2a241d; color: #e4cfb5; }}
      button {{ background: #9bc5a0; color: #132319; }}
    }}
  </style>
</head>
<body>
  <main class="shell">
    <header class="topbar">
      <div class="brand">
        <img src="assets/grove-logo.png" alt="Grove">
        <span>Grove Blossom server</span>
      </div>
      <div class="online">Online</div>
    </header>"""


def render_homepage(
    *,
    version: str,
    public_url: str,
    server_name: str,
    max_blob_size: int,
    supported_buds: list[str],
    service_npub: str | None,
    service_fips_ipv6_address: str | None,
    service_management: str,
    service_state: str,
) -> str:
    """Render a browser-facing server overview with escaped configuration."""

    values = {
        "version": escape(version),
        "public_url": escape(public_url),
        "server_name": escape(server_name),
        "max_blob_size": escape(_format_size(max_blob_size)),
        "supported_buds": escape(", ".join(f"BUD-{bud}" for bud in supported_buds)),
        "service_npub": escape(service_npub or "Not configured"),
        "service_fips_ipv6_address": escape(
            service_fips_ipv6_address or "Not configured"
        ),
        "service_management": escape(service_management),
        "service_state": escape(service_state),
    }

    return (
        _page_header("Local-first Blossom storage")
        + f"""
    <section class="hero">
      <div>
        <p class="eyebrow">Local-first encrypted blob storage</p>
        <h1>Grove</h1>
        <p class="lede">
          A lean Blossom server that preserves opaque, content-addressed files
          without needing to understand their plaintext.
        </p>
        <div class="server-address">
          <code id="server-url">{values["public_url"]}</code>
          <button id="copy-server" type="button" aria-label="Copy server URL">
            Copy server URL
          </button>
        </div>
      </div>
      <div class="tree" aria-label="Server identity">
        <img src="assets/grove-logo.png" alt="Grove tree logo">
        <div>
          <strong>Blossom storage</strong>
          <span>Content-addressed blob service</span>
        </div>
      </div>
    </section>
    <div class="grid">
      <section class="panel">
        <h2>Server details</h2>
        <dl>
          <div class="row"><dt>Status</dt><dd>Online</dd></div>
          <div class="row"><dt>Server</dt><dd>{values["server_name"]}</dd></div>
          <div class="row">
            <dt>Service identity</dt><dd>{values["service_npub"]}</dd>
          </div>
          <div class="row">
            <dt>FIPS IPv6 address</dt><dd>{values["service_fips_ipv6_address"]}</dd>
          </div>
          <div class="row">
            <dt>Management</dt><dd>{values["service_management"]}</dd>
          </div>
          <div class="row">
            <dt>Identity state</dt><dd>{values["service_state"]}</dd>
          </div>
          <div class="row">
            <dt>Supported BUDs</dt><dd>{values["supported_buds"]}</dd>
          </div>
          <div class="row"><dt>Maximum blob</dt><dd>{values["max_blob_size"]}</dd></div>
        </dl>
      </section>
      <section class="panel">
        <h2>What this server provides</h2>
        <ul class="features">
          <li>Content-addressed storage</li><li>Exact byte preservation</li>
          <li>Nostr-authorized uploads</li><li>Owner-scoped deletion</li>
          <li>Range requests</li><li>Local continuity</li>
        </ul>
      </section>
    </div>
    <aside class="about">
      Grove stores encrypted blobs as opaque bytes and keeps ownership policy
      at the protocol boundary. Applications such as Acorn can preserve private
      records locally while retaining standard Blossom interoperability.
    </aside>
    <nav class="links" aria-label="Server resources">
      <a href="statistics">Statistics</a>
      <a href="health">Health</a>
      <a href="https://trbouma.github.io/grove/">Docs</a>
      <span class="version">Grove {values["version"]}</span>
    </nav>
  </main>
  <script>
    const button = document.getElementById("copy-server");
    button.addEventListener("click", async () => {{
      try {{
        const serverUrl = document.getElementById("server-url").textContent;
        await navigator.clipboard.writeText(serverUrl);
        button.textContent = "Copied";
      }} catch (_error) {{ button.textContent = "Select URL to copy"; }}
      window.setTimeout(() => {{ button.textContent = "Copy server URL"; }}, 1800);
    }});
  </script>
</body>
</html>"""
    )


def _format_size(size: int) -> str:
    mebibyte = 1024 * 1024
    if size % mebibyte == 0:
        return f"{size // mebibyte} MiB"
    return f"{size:,} bytes"


def _meter(label: str, value: float, maximum: int, text: str) -> str:
    return f"""<div class="stat-line"><span>{escape(label)}</span>
        <meter aria-label="{escape(label)}" min="0" max="{max(1, maximum)}"
               value="{value}"></meter><b>{text}</b></div>"""


def _growth(value: int | None) -> str:
    if value is None:
        return '<span class="pending">Awaiting baseline</span>'
    sign = "+" if value > 0 else "−" if value < 0 else ""
    amount = abs(value)
    if 0 < amount < 10_000:
        return f"{sign}{amount:,} <small>bytes</small>"
    return f"{sign}{amount / 1_000_000:,.2f} <small>MB</small>"


def render_statistics(snapshot: StorageSummary | None, *, overdue: bool) -> str:
    if snapshot is None:
        summary = "<p>Awaiting the first hourly storage summary.</p>"
    else:
        count, size, collected = snapshot.count, snapshot.size, snapshot.collected
        bands = ("Under 10 KB", "10–100 KB", "100 KB–1 MB", "1–10 MB", "10 MB and up")
        distribution = "".join(
            _meter(label, n, count, f"{n:,}")
            for label, n in zip(bands, snapshot.size_counts, strict=True)
        )
        shares = ""
        for label, total in (
            ("Largest uploader", snapshot.largest_bytes),
            ("Top five combined", snapshot.top_five_bytes),
        ):
            percent = f"{total / size:.1%}" if size else "—"
            shares += _meter(label, min(total, size), size, percent)
        cadence = "Hourly update overdue" if overdue else "Updated hourly"
        megabytes = "&lt;0.01" if 0 < size < 10_000 else f"{size / 1_000_000:,.2f}"
        summary = f"""
      <p>Updated <time datetime="{collected.isoformat()}">
        {collected:%Y-%m-%d %H:%M:%S} UTC</time> · {cadence}.</p>
      <dl class="grid">
        <div class="panel">
          <dt>Stored objects</dt>
          <dd>{count:,}</dd>
        </div>
        <div class="panel">
          <dt>Total storage</dt>
          <dd>{megabytes} <small>MB</small></dd>
        </div>
      </dl>
      <dl class="grid activity">
        <div class="panel">
          <dt>Distinct uploader keys</dt>
          <dd>{snapshot.uploaders:,}</dd>
        </div>
        <div class="panel">
          <dt>New objects · 24 hours</dt>
          <dd>{snapshot.uploads_day:,}</dd>
        </div>
        <div class="panel">
          <dt>Net storage change · 7 days</dt>
          <dd>{_growth(snapshot.growth_week)}</dd>
        </div>
      </dl>
      <div class="grid breakdown">
        <section class="panel">
          <h2>Objects by size</h2>
          {distribution}
        </section>
        <section class="panel">
          <h2>Share of stored bytes</h2>
          {shares}
          <p>Shared objects count once. Their bytes are split equally
            among current owners. One person may use several keys.</p>
        </section>
      </div>
      <p>1 MB = 1,000,000 bytes. New objects include subsequent deletions.
        Weekly change includes additions and removals.</p>"""
    return (
        _page_header("Statistics")
        + f"""
    <section class="inventory">
      <h1>Storage statistics</h1>
      {summary}
    </section>
    <nav class="links" aria-label="Server resources">
      <a href="./">Back to Grove</a>
    </nav>
  </main>
</body>
</html>"""
    )
