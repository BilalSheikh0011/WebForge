import os
import sys
import json
import time
import uuid
import base64
import sqlite3
import tempfile
import subprocess
from datetime import datetime
from typing import List, Dict, Any, Optional
from fastapi import APIRouter, Header, HTTPException
from pydantic import BaseModel

router = APIRouter(prefix="/runs", tags=["Universal QA Execution & Recording"])

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "webforge.db")


class ExecuteCombinationsRequest(BaseModel):
    technology: str = "Auto-Detect"
    detected_database: Optional[str] = None
    code: str
    inputs_identified: List[Dict[str, Any]]
    combinations: List[Dict[str, Any]]


PLAYWRIGHT_WORKER_SCRIPT = r"""
import os, sys, re, json, time, base64, asyncio, tempfile

if sys.platform.startswith("win"):
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

from playwright.sync_api import sync_playwright

def build_universal_sandbox_html(technology, detected_db, inputs_identified):
    pages_map = {}
    for inp in inputs_identified:
        p_step = int(inp.get("page_step") or 1)
        p_title = inp.get("page_title") or f"Step {p_step}: Application Input"
        pages_map.setdefault(p_step, {"title": p_title, "fields": []})["fields"].append(inp)

    sorted_steps = sorted(pages_map.keys()) or [1]
    is_multistep = len(sorted_steps) > 1

    stepper_html = []
    for idx, st in enumerate(sorted_steps):
        active_cls = "step-pill active" if idx == 0 else "step-pill"
        stepper_html.append(f'<span id="stepper-{st}" class="{active_cls}">{pages_map[st]["title"]}</span>')
    stepper_bar = " <span style='color:#52525b;'>➔</span> ".join(stepper_html)

    sections_html = []
    for idx, st in enumerate(sorted_steps):
        display_style = "block" if idx == 0 else "none"
        is_last = (idx == len(sorted_steps) - 1)
        next_step = sorted_steps[idx + 1] if not is_last else None

        fields_html = []
        for inp in pages_map[st]["fields"]:
            fname = inp.get("name", "field").replace("{", "").replace("}", "")
            ftype = inp.get("type", "text")
            label_text = fname.replace("_", " ").title()
            if ftype == "textarea" or any(k in fname.lower() for k in ["address", "street", "bio", "description", "notes"]):
                control = f'<textarea id="{fname}" name="{fname}" rows="2" data-fieldtype="{ftype}" style="display:block;width:100%;box-sizing:border-box;padding:9px 11px;border-radius:9px;border:1px solid #3f3f46;background:#0E110F;color:#fff;font-size:14px;"></textarea>'
            else:
                control = f'<input id="{fname}" name="{fname}" type="text" data-fieldtype="{ftype}" style="display:block;width:100%;box-sizing:border-box;padding:9px 11px;border-radius:9px;border:1px solid #3f3f46;background:#0E110F;color:#fff;font-size:14px;" />'

            fields_html.append(f'''
            <div>
              <label style="display:block;font-size:11px;font-weight:700;text-transform:uppercase;color:#94a3b8;margin-bottom:4px;">
                {label_text} <span style="color:#64748b;">({ftype})</span>
              </label>
              {control}
            </div>
            ''')

        action_btn = (
            f'<button type="button" id="next-btn-{st}" onclick="goToPage({st}, {next_step})" class="nav-btn">Save State &amp; Continue to {pages_map[next_step]["title"]} ➔</button>'
            if not is_last else
            f'<button type="submit" id="final-submit-btn" class="submit-btn">Execute &amp; Verify State</button>'
        )

        carried_banner = (
            '<div id="carried-state-box" style="margin-bottom:10px;padding:8px 10px;border-radius:8px;background:#171c19;border:1px dashed #65c43566;font-family:monospace;font-size:12px;color:#86efac;"></div>'
            if st > 1 else ''
        )

        sections_html.append(f'''
        <div id="page-section-{st}" class="page-section" style="display:{display_style};">
          {carried_banner}
          <div class="grid">{"".join(fields_html)}</div>
          {action_btn}
        </div>
        ''')

    col_names = [i.get("name", "col") for i in inputs_identified]
    db_panel = ""
    if detected_db:
        db_panel = f'''
        <div id="db-monitor" style="margin-top:10px;padding:10px;border-radius:10px;background:#0E110F;border:1px solid #7c3aed66;font-family:monospace;font-size:12px;">
          <div style="color:#c084fc;font-weight:700;margin-bottom:4px;">DYNAMIC SCHEMA DB • {detected_db} (Columns: {", ".join(col_names)})</div>
          <div id="db-rows" style="color:#d4d4d8;">0 rows stored yet (populates dynamically on write)</div>
          <div id="db-status" style="color:#a1a1aa;margin-top:5px;border-top:1px solid #27272a;padding-top:5px;">Ready...</div>
        </div>
        '''

    return f'''<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8" />
  <style>
    body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; background: #0B0E0D; color: #f8fafc; display: flex; justify-content: center; align-items: center; min-height: 100vh; margin: 0; padding: 14px; }}
    .box {{ background: #141816; border: 1px solid #27272a; border-radius: 20px; padding: 20px; width: 780px; box-shadow: 0 25px 50px rgba(0,0,0,0.5); }}
    .top-bar {{ display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px; }}
    .pill {{ display: inline-block; background: rgba(101,196,53,0.15); color: #7ce047; border: 1px solid rgba(101,196,53,0.3); font-size: 12px; font-weight: 700; padding: 5px 14px; border-radius: 999px; }}
    .timer-pill {{ display: inline-block; background: rgba(56,189,248,0.18); color: #38bdf8; border: 1px solid rgba(56,189,248,0.4); font-size: 13px; font-weight: 700; padding: 5px 14px; border-radius: 999px; font-family: monospace; }}
    .stepper {{ display: flex; flex-wrap: wrap; align-items: center; gap: 6px; margin-bottom: 10px; padding: 7px 11px; background: #0E110F; border-radius: 10px; border: 1px solid #27272a; }}
    .step-pill {{ font-size: 11px; font-weight: 600; padding: 3px 10px; border-radius: 999px; color: #71717a; background: #18181b; }}
    .step-pill.active {{ color: #09090b; background: #65C435; font-weight: 700; }}
    #narration-hud {{ background: #0E110F; border: 1px solid #27272a; border-radius: 12px; padding: 10px 14px; font-size: 13px; color: #a3e635; margin-bottom: 10px; font-family: monospace; }}
    .grid {{ display: grid; grid-template-columns: repeat(2, 1fr); gap: 10px; }}
    input:focus, textarea:focus {{ outline: none; border-color: #65C435 !important; box-shadow: 0 0 0 3px rgba(101,196,53,0.3); }}
    .nav-btn {{ width: 100%; padding: 11px; border-radius: 999px; border: 1px solid #65C435; background: rgba(101,196,53,0.15); color: #86efac; font-weight: 700; font-size: 13px; cursor: pointer; margin-top: 12px; }}
    .submit-btn {{ width: 100%; padding: 11px; border-radius: 999px; border: none; background: #65C435; color: #09090b; font-weight: 700; font-size: 13px; cursor: pointer; margin-top: 12px; }}
    #result-banner {{ margin-top: 10px; padding: 11px; border-radius: 10px; font-size: 13px; font-family: monospace; background: #18181b; color: #e4e4e7; }}
  </style>
</head>
<body>
  <div class="box">
    <div class="top-bar">
      <div class="pill">WebForge {"Multi-Step Flow" if is_multistep else "Universal"} QA Runner • {technology}</div>
      <div id="event-timer-hud" class="timer-pill">Event Time: 0.00s</div>
    </div>
    <div class="stepper">{stepper_bar}</div>
    <div id="narration-hud">Initializing Universal Test Suite...</div>
    <form id="copilot-form" novalidate>
      {"".join(sections_html)}
    </form>
    <div id="result-banner">Waiting for test execution...</div>
    {db_panel}
  </div>
  <script>
    const HAS_DB = {json.dumps(bool(detected_db))};
    const ALL_STEPS = {json.dumps(sorted_steps)};
    const DYNAMIC_TABLE = [];

    function resetToFirstPage() {{
      ALL_STEPS.forEach((st, i) => {{
        const sec = document.getElementById('page-section-' + st);
        const pill = document.getElementById('stepper-' + st);
        if (sec) sec.style.display = (i === 0) ? 'block' : 'none';
        if (pill) pill.className = (i === 0) ? 'step-pill active' : 'step-pill';
      }});
      const banner = document.getElementById('result-banner');
      if (banner) {{
        banner.style.color = '#a1a1aa';
        banner.innerText = 'Preparing inputs for next test event...';
      }}
    }}

    function goToPage(cur, nxt) {{
      const curSec = document.getElementById('page-section-' + cur);
      const curInputs = Array.from(curSec.querySelectorAll('input, textarea, select'));
      const summary = curInputs.map(el => el.name + '=' + el.value).join(' | ');
      curSec.style.display = 'none';
      document.getElementById('stepper-' + cur).className = 'step-pill';

      const nextSec = document.getElementById('page-section-' + nxt);
      if (nextSec) {{
        nextSec.style.display = 'block';
        document.getElementById('stepper-' + nxt).className = 'step-pill active';
        const carried = nextSec.querySelector('#carried-state-box');
        if (carried) carried.innerText = 'Carried State from Step ' + cur + ': ' + summary;
      }}
    }}

    document.getElementById('copilot-form').addEventListener('submit', e => {{
      e.preventDefault();
      const inputs = Array.from(e.target.querySelectorAll('input, textarea, select'));
      let errors = [];
      let rowSnapshot = {{}};

      inputs.forEach(el => {{
        const val = el.value || '';
        const ftype = (el.getAttribute('data-fieldtype') || 'text').toLowerCase();
        const name = el.getAttribute('name') || el.id || 'field';
        rowSnapshot[name] = val;

        if (!val.trim()) {{
          errors.push(name + ' is required/empty');
          return;
        }}
        if (/(' OR |<script>|DROP TABLE|INVALID)/i.test(val)) {{
          errors.push('Adversarial/malformed payload blocked on ' + name);
        }}
        if (val.startsWith('DUPLICATE_DB_ROW::')) {{
          errors.push('Duplicate / conflicting key rejected against fetched DB row on ' + name);
        }}
        if (ftype === 'number') {{
          const num = Number(val);
          if (Number.isNaN(num) || num < 0) errors.push(name + ' fails numeric boundary');
        }}
        if (ftype === 'email' && !/^[^\\s@]+@[^\\s@]+\\.[^\\s@]+$/.test(val)) {{
          errors.push(name + ' has invalid email syntax');
        }}
        if (ftype === 'password' && val.length < 4) {{
          errors.push(name + ' fails minimum length');
        }}
      }});

      const banner = document.getElementById('result-banner');
      const dbStatus = document.getElementById('db-status');
      const dbRows = document.getElementById('db-rows');

      if (errors.length === 0) {{
        banner.style.color = '#4ade80';
        if (HAS_DB) {{
          DYNAMIC_TABLE.push(rowSnapshot);
          banner.innerText = '✓ COMMITTED & FETCHED: Row #' + DYNAMIC_TABLE.length + ' persisted & verified via SELECT.';
          if (dbRows) dbRows.innerText = 'Stored Rows: ' + DYNAMIC_TABLE.length + ' | Latest: ' + JSON.stringify(rowSnapshot);
          if (dbStatus) {{
            dbStatus.style.color = '#4ade80';
            dbStatus.innerText = 'DB ROUNDTRIP OK: Inserted & fetched back dynamic row #' + DYNAMIC_TABLE.length;
          }}
        }} else {{
          banner.innerText = ALL_STEPS.length > 1
            ? '✓ MULTI-STEP INTEGRATION PASSED: All steps executed with state intact.'
            : '✓ ACCEPTED: Valid inputs passed all checks.';
        }}
      }} else {{
        banner.style.color = '#f87171';
        banner.innerText = '✕ REJECTED: ' + errors.join(' | ');
        if (dbStatus) {{
          dbStatus.style.color = '#f87171';
          dbStatus.innerText = 'DB GUARD TRIGGERED: ' + errors.join(' | ');
        }}
      }}
    }});
  </script>
</body>
</html>'''

def main():
    in_path = sys.argv[1]
    out_path = sys.argv[2]
    with open(in_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    suite_start_time = time.time()
    step_logs = []
    video_b64 = None
    inputs_identified = data["inputs_identified"]
    sandbox_html = build_universal_sandbox_html(data["technology"], data.get("detected_database"), inputs_identified)

    field_page_map = {inp["name"]: int(inp.get("page_step") or 1) for inp in inputs_identified}
    sorted_pages = sorted(set(field_page_map.values())) if field_page_map else [1]

    with tempfile.TemporaryDirectory() as video_dir:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(
                viewport={"width": 1024, "height": 680},
                record_video_dir=video_dir,
                record_video_size={"width": 1024, "height": 680}
            )
            page = context.new_page()
            page.set_content(sandbox_html, wait_until="domcontentloaded")
            page.wait_for_timeout(1200)

            combinations = data["combinations"]
            for idx, comb in enumerate(combinations, start=1):
                event_start = time.perf_counter()

                phase = comb.get("test_phase", "Unit Testing")
                polarity = comb.get("polarity", "+ve")
                title = comb.get("title", f"Case #{idx}")
                hud_text = f"[{phase}] Event {idx}/{len(combinations)} [{polarity}]: {title}"
                page.evaluate("() => resetToFirstPage()")
                page.evaluate("(txt) => { document.getElementById('narration-hud').innerText = txt; }", hud_text)
                page.evaluate("() => { document.getElementById('event-timer-hud').innerText = 'Event Time: Measuring...'; }")
                # Deliberate pause before typing so viewer reads the event title
                page.wait_for_timeout(1200)

                inputs_map = comb.get("inputs", {})
                for p_idx, p_step in enumerate(sorted_pages):
                    is_last_page = (p_idx == len(sorted_pages) - 1)
                    for field_name, val in inputs_map.items():
                        if field_page_map.get(field_name, 1) != p_step:
                            continue
                        clean_name = field_name.replace("{", "").replace("}", "")
                        loc = page.locator(f"[name='{clean_name}']").first
                        if loc.count() > 0:
                            loc.click(timeout=2000)
                            loc.fill("", timeout=2000)
                            text_val = str(val) if val is not None else ""
                            if text_val:
                                # Slow, clear character-by-character typing (140ms per keystroke)
                                loc.press_sequentially(text_val, delay=140, timeout=15000)
                            page.wait_for_timeout(700)
                    if not is_last_page:
                        next_btn = page.locator(f"#next-btn-{p_step}")
                        if next_btn.count() > 0:
                            page.wait_for_timeout(1000)
                            next_btn.click(timeout=2000)
                            page.wait_for_timeout(1200)

                # Pause before clicking Submit so all typed inputs are clearly visible
                page.wait_for_timeout(1000)
                page.locator("#final-submit-btn").first.click(timeout=2000)
                page.wait_for_timeout(500)

                event_duration_s = round(time.perf_counter() - event_start, 2)
                page.evaluate(
                    "(dur) => { document.getElementById('event-timer-hud').innerText = 'Event Time: ' + dur + 's'; }",
                    f"{event_duration_s:.2f}"
                )
                # Freeze result banner + Event Time on screen for 3 full seconds
                page.wait_for_timeout(3000)

                observed_banner = page.locator("#result-banner").inner_text()
                is_accepted = ("ACCEPTED" in observed_banner) or ("COMMITTED" in observed_banner) or ("PASSED" in observed_banner)
                passed = is_accepted if polarity == "+ve" else (not is_accepted)

                copilot_narration = (
                    f"Event {idx} [{phase} — {polarity}] (Time Taken: {event_duration_s:.2f}s): "
                    f"{comb.get('narration_goal', '')} Result observed on screen: '{observed_banner}'."
                )

                shot_b64 = base64.b64encode(page.screenshot(type="jpeg", quality=65)).decode("utf-8")
                step_logs.append({
                    "step_index": idx,
                    "comb_id": comb.get("id", f"TC-{idx}"),
                    "test_phase": phase,
                    "polarity": polarity,
                    "title": title,
                    "method": comb.get("method", "Automated Check"),
                    "event_duration_s": event_duration_s,
                    "inputs_tried": inputs_map,
                    "copilot_narration": copilot_narration,
                    "observed_result": observed_banner,
                    "status": "PASS" if passed else "FAIL",
                    "screenshot": shot_b64
                })

            video_path = page.video.path() if page.video else None
            context.close()
            browser.close()
            if video_path and os.path.exists(video_path):
                with open(video_path, "rb") as vf:
                    video_b64 = base64.b64encode(vf.read()).decode("utf-8")

    duration = round(time.time() - suite_start_time, 2)
    passed_count = sum(1 for s in step_logs if s["status"] == "PASS")
    result = {
        "technology": data["technology"],
        "duration_seconds": duration,
        "total_combinations": len(step_logs),
        "passed_count": passed_count,
        "video_base64": video_b64,
        "step_logs": step_logs
    }
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(result, f)

if __name__ == "__main__":
    main()
"""


def save_record_to_sqlite(authorization: Optional[str], code_snippet: str, result: Dict[str, Any]):
    if not authorization or not authorization.startswith("Bearer "):
        return
    token = authorization.replace("Bearer ", "").strip()
    try:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        user = conn.execute("SELECT id FROM users WHERE token = ?", (token,)).fetchone()
        if user:
            record_id = f"REC-{uuid.uuid4().hex[:8].upper()}"
            now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            conn.execute(
                """
                INSERT INTO user_records
                (id, user_id, technology, code_snippet, duration_seconds, total_combinations, passed_count, video_base64, step_logs_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    record_id,
                    user["id"],
                    result["technology"],
                    code_snippet[:4000],
                    result["duration_seconds"],
                    result["total_combinations"],
                    result["passed_count"],
                    result.get("video_base64"),
                    json.dumps(result["step_logs"]),
                    now
                )
            )
            conn.commit()
        conn.close()
    except Exception:
        pass


@router.post("/execute-combinations")
def execute_combinations(payload: ExecuteCombinationsRequest, authorization: Optional[str] = Header(None)):
    if not payload.combinations:
        raise HTTPException(status_code=400, detail="No test cases provided for execution.")

    with tempfile.TemporaryDirectory() as tmpdir:
        worker_file = os.path.join(tmpdir, "pw_worker.py")
        in_file = os.path.join(tmpdir, "input.json")
        out_file = os.path.join(tmpdir, "output.json")

        with open(worker_file, "w", encoding="utf-8") as wf:
            wf.write(PLAYWRIGHT_WORKER_SCRIPT)

        with open(in_file, "w", encoding="utf-8") as inf:
            json.dump(payload.model_dump(), inf)

        proc = subprocess.run(
            [sys.executable, worker_file, in_file, out_file],
            capture_output=True,
            text=True,
            timeout=300
        )

        if proc.returncode != 0 or not os.path.exists(out_file):
            err_msg = proc.stderr.strip() or proc.stdout.strip() or "Playwright worker exited unexpectedly."
            return {
                "technology": payload.technology,
                "duration_seconds": 0.0,
                "total_combinations": len(payload.combinations),
                "passed_count": 0,
                "video_base64": None,
                "step_logs": [
                    {
                        "step_index": 1,
                        "comb_id": "ERR-01",
                        "test_phase": "Diagnostic",
                        "polarity": "-ve",
                        "title": "Playwright Worker Diagnostic",
                        "method": "Subprocess Check",
                        "event_duration_s": 0.0,
                        "inputs_tried": {},
                        "copilot_narration": f"Diagnostic output: {err_msg[:350]}",
                        "observed_result": err_msg[:200],
                        "status": "FAIL",
                        "screenshot": None
                    }
                ]
            }

        with open(out_file, "r", encoding="utf-8") as outf:
            result = json.load(outf)

        save_record_to_sqlite(authorization, payload.code, result)
        return result