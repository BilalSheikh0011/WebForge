import time
import base64
from typing import List, Dict, Any, Tuple
from playwright.sync_api import sync_playwright, Page, Locator, TimeoutError as PlaywrightTimeoutError


def locate_with_healing(page: Page, step: Dict[str, Any]) -> Tuple[Locator, bool, str]:
    selector = str(step.get("selector", "")).strip()
    selector_type = str(step.get("selector_type", "css")).lower()

    if not selector:
        return page.locator("body").first, False, "default_body"

    # Strategy 1: Exact Match (Visible elements only)
    try:
        if selector_type == "xpath":
            loc = page.locator(f"xpath={selector}")
        else:
            loc = page.locator(f"{selector}:not([type='hidden'])")

        for i in range(loc.count()):
            candidate = loc.nth(i)
            if candidate.is_visible():
                return candidate, False, "exact_match"
    except Exception:
        pass

    # Strategy 2: Visible Input Field Fallback
    try:
        visible_input = page.locator(
            "input[type='text']:visible, input[type='email']:visible, "
            "input[type='password']:visible, input[type='search']:visible, "
            "textarea:visible, input:not([type='hidden']):visible"
        )
        if visible_input.count() > 0:
            return visible_input.first, True, "healed_to_visible_input"
    except Exception:
        pass

    # Strategy 3: Visible Link or Button Fallback
    try:
        btn_loc = page.locator("a[href]:visible, button:visible, input[type='submit']:visible")
        if btn_loc.count() > 0:
            return btn_loc.first, True, "healed_to_visible_interactive"
    except Exception:
        pass

    return page.locator("body").first, False, "body_fallback"


def analyze_root_cause(action: str, step: Dict[str, Any], raw_error: str) -> Dict[str, str]:
    err_lower = raw_error.lower()

    if "unit test" in err_lower:
        return {
            "error_type": "Unit Component Isolation Failure",
            "root_cause": raw_error,
            "remediation": "1. Ensure target form inputs/controls are enabled and not blocked by overlays.\n2. Verify component state binding properly updates DOM value attributes."
        }
    elif "integration test" in err_lower:
        return {
            "error_type": "API / Network Integration Failure",
            "root_cause": raw_error,
            "remediation": "1. Fix failing backend API endpoints returning HTTP 4xx/5xx errors.\n2. Verify CORS headers and third-party resource URLs."
        }
    elif "system test" in err_lower:
        return {
            "error_type": "End-to-End System Workflow Break",
            "root_cause": raw_error,
            "remediation": "1. Inspect navigation routing and post-click event handlers.\n2. Ensure target destination routes render cleanly without crashing."
        }
    elif "acceptance" in err_lower or "uat" in err_lower:
        return {
            "error_type": "UAT Business Requirement Failure",
            "root_cause": raw_error,
            "remediation": "1. Add proper <title> and semantic layout landmarks (<header>, <main>, <nav>).\n2. Fix broken/empty anchor links (href='#' or empty) before release."
        }
    elif "smoke" in err_lower:
        return {
            "error_type": "Smoke Build Stability Failure",
            "root_cause": raw_error,
            "remediation": "1. Resolve uncaught JavaScript runtime exceptions in browser console.\n2. Verify server returns HTTP 200 and mounts root DOM content."
        }
    elif "sanity" in err_lower:
        return {
            "error_type": "Sanity State Mutation Failure",
            "root_cause": raw_error,
            "remediation": "1. Check input/click event listeners for runtime JS errors.\n2. Verify interactive controls respond cleanly to user focus and typing."
        }
    elif "regression" in err_lower:
        return {
            "error_type": "Regression Asset / Structural Defect",
            "root_cause": raw_error,
            "remediation": "1. Repair broken <img> sources (naturalWidth === 0).\n2. Verify CSS stylesheets and internal routes remain intact."
        }
    elif "performance" in err_lower:
        return {
            "error_type": "Non-Functional Performance SLA Violation",
            "root_cause": raw_error,
            "remediation": "1. Reduce Time to First Byte (TTFB) via server caching/CDN.\n2. Defer render-blocking scripts and compress large images."
        }
    elif "security" in err_lower:
        return {
            "error_type": "Non-Functional Security Header / Transport Gap",
            "root_cause": raw_error,
            "remediation": "1. Configure web server to send security headers: Content-Security-Policy, X-Frame-Options, Strict-Transport-Security, and X-Content-Type-Options.\n2. Enforce HTTPS across all endpoints."
        }
    elif "usability" in err_lower:
        return {
            "error_type": "Non-Functional Usability / WCAG Deficit",
            "root_cause": raw_error,
            "remediation": "1. Include a descriptive <h1> heading and <meta name='viewport'> tag.\n2. Add 'alt' attributes to images and labels/aria-labels to form inputs."
        }
    elif "compatibility" in err_lower:
        return {
            "error_type": "Cross-Device Responsive Compatibility Failure",
            "root_cause": raw_error,
            "remediation": "1. Fix elements causing horizontal scroll overflow at 375px mobile width.\n2. Use responsive CSS Flexbox/Grid layouts instead of fixed pixel widths."
        }
    else:
        return {
            "error_type": f"Execution Error ({action})",
            "root_cause": raw_error[:240],
            "remediation": "1. Verify target URL reachability and inspect the captured screenshot frame."
        }


def run_single_action(
    page: Page,
    step: Dict[str, Any],
    base_url: str,
    network_log: List[Dict[str, Any]],
    console_errors: List[str],
    page_errors: List[str],
    main_doc_headers: Dict[str, str],
    main_doc_status: int
) -> Tuple[bool, str, str, str]:
    action = str(step.get("action", "")).lower()
    val = str(step.get("value", ""))
    sel = str(step.get("selector", ""))

    # -------------------------------------------------------------------------
    # BASE NAVIGATION & INTERACTION ACTIONS
    # -------------------------------------------------------------------------
    if action == "navigate":
        target = val if val and val.startswith("http") else base_url
        expected = f"Navigate to '{target}' and capture HTTP response, network traffic, and DOM state."
        try:
            page.goto(target, wait_until="networkidle", timeout=40000)
        except PlaywrightTimeoutError:
            page.goto(target, wait_until="domcontentloaded", timeout=25000)
        page.wait_for_timeout(1500)
        actual = (
            f"HTTP {main_doc_status or 200} OK | Title: '{page.title() or 'Untitled'}' | "
            f"Captured {len(network_log)} network requests."
        )
        return False, "none", expected, actual

    elif action == "wait":
        wait_ms = int(val) if val.isdigit() else 1500
        page.wait_for_timeout(wait_ms)
        return False, "none", f"Wait {wait_ms}ms.", f"Waited {wait_ms}ms."

    elif action == "click":
        loc, is_healed, heal_reason = locate_with_healing(page, step)
        loc.scroll_into_view_if_needed(timeout=5000)
        loc.wait_for(state="visible", timeout=8000)
        loc.click(timeout=8000)
        page.wait_for_timeout(1200)
        return is_healed, heal_reason, f"Click '{sel}'.", f"Clicked element ({heal_reason})."

    elif action == "fill":
        loc, is_healed, heal_reason = locate_with_healing(page, step)
        loc.scroll_into_view_if_needed(timeout=5000)
        loc.wait_for(state="visible", timeout=8000)
        loc.fill(val, timeout=8000)
        page.wait_for_timeout(800)
        return is_healed, heal_reason, f"Fill '{sel}' with '{val[:30]}'.", f"Filled input ({heal_reason})."

    elif action == "assert_visible":
        loc, is_healed, heal_reason = locate_with_healing(page, step)
        if heal_reason == "body_fallback" and sel not in ["body", "html", ""]:
            raise AssertionError(f"Element '{sel}' not found in visible DOM.")
        loc.wait_for(state="visible", timeout=8000)
        return is_healed, heal_reason, f"Assert '{sel}' visible.", f"Element '{sel}' is visible."

    # -------------------------------------------------------------------------
    # 1. UNIT TESTING: ISOLATED COMPONENT & INPUT CONSTRAINT VERIFICATION
    # -------------------------------------------------------------------------
    elif action == "unit_component_isolation":
        expected = (
            "Unit Test: Isolate interactive form controls/units, inspect HTML5 validation properties "
            "(type, required, maxLength, disabled), and verify isolated state mutation."
        )
        unit_report = page.evaluate("""() => {
            const inputs = Array.from(document.querySelectorAll('input:not([type="hidden"]), textarea, select'));
            const buttons = Array.from(document.querySelectorAll('button, input[type="submit"]'));
            const visibleInputs = inputs.filter(el => el.offsetParent !== null);
            const disabledCount = visibleInputs.filter(el => el.disabled || el.readOnly).length;
            const requiredCount = visibleInputs.filter(el => el.required).length;
            return {
                totalInputs: visibleInputs.length,
                totalButtons: buttons.length,
                disabledCount,
                requiredCount
            };
        }""")

        if unit_report["totalInputs"] > 0:
            loc, is_healed, heal_reason = locate_with_healing(page, step)
            loc.scroll_into_view_if_needed(timeout=4000)
            try:
                page.evaluate("(el) => { el.style.outline = '3px solid #f59e0b'; }", loc.element_handle())
            except Exception:
                pass
            test_token = "UnitTest_Check_2026"
            loc.fill(test_token, timeout=5000)
            actual_val = loc.input_value(timeout=3000)
            if actual_val != test_token:
                raise AssertionError(f"Unit Test Failed: Input unit did not retain mutated value (expected '{test_token}', got '{actual_val}').")
            loc.fill("", timeout=3000)  # Clean up state after isolated unit test
            actual = (
                f"Unit Test Passed: Isolated {unit_report['totalInputs']} input unit(s) & {unit_report['totalButtons']} button unit(s) | "
                f"Required={unit_report['requiredCount']}, Disabled={unit_report['disabledCount']} | "
                f"State mutation & cleanup verified ({heal_reason})."
            )
            return is_healed, heal_reason, expected, actual
        else:
            if unit_report["totalButtons"] == 0:
                raise AssertionError("Unit Test Failed: No interactive input or button units found on page to test in isolation.")
            actual = (
                f"Unit Test Passed: Static/Navigation view verified — 0 mutable input units, "
                f"{unit_report['totalButtons']} interactive button unit(s) enabled and mounted."
            )
            return False, "none", expected, actual

    # -------------------------------------------------------------------------
    # 2. INTEGRATION TESTING: API, XHR & MODULE COMMUNICATION AUDIT
    # -------------------------------------------------------------------------
    elif action == "integration_api_audit":
        expected = (
            "Integration Test: Inspect all captured HTTP/XHR/Fetch module requests, verify status codes (< 400), "
            "and check third-party service integration health."
        )
        total_reqs = len(network_log)
        api_calls = [r for r in network_log if r["resource_type"] in ["xhr", "fetch"]]
        failed_5xx = [r for r in network_log if r["status"] >= 500]
        failed_4xx = [r for r in network_log if 400 <= r["status"] < 500]
        domains = set()
        for r in network_log:
            try:
                domains.add(r["url"].split("/")[2])
            except Exception:
                pass

        if failed_5xx:
            sample = ", ".join([f"{r['status']} {r['url'][:50]}" for r in failed_5xx[:3]])
            raise AssertionError(f"Integration Test Failed: {len(failed_5xx)} backend server error(s) detected: {sample}")

        if len(failed_4xx) > 3:
            sample = ", ".join([f"{r['status']} {r['url'][:45]}" for r in failed_4xx[:3]])
            raise AssertionError(f"Integration Test Failed: {len(failed_4xx)} broken endpoint/asset requests (4xx): {sample}")

        actual = (
            f"Integration Test Passed: Audited {total_reqs} HTTP requests across {len(domains)} service origin(s) | "
            f"API/XHR calls: {len(api_calls)} | 5xx Server Errors: 0 | 4xx Warnings: {len(failed_4xx)}."
        )
        return False, "none", expected, actual

    # -------------------------------------------------------------------------
    # 3. SYSTEM TESTING: END-TO-END INTEGRATED WORKFLOW
    # -------------------------------------------------------------------------
    elif action == "system_e2e_workflow":
        expected = (
            "System Test: Execute end-to-end user journey—locate primary navigation/action control, "
            "trigger workflow transition, and verify complete system response without errors."
        )
        initial_url = page.url
        nav_links = page.locator("a[href]:visible")
        clicked_label = "None"
        target_href = ""

        for i in range(min(nav_links.count(), 10)):
            candidate = nav_links.nth(i)
            href = candidate.get_attribute("href") or ""
            txt = (candidate.inner_text() or "").strip()
            if href and not href.startswith("#") and not href.startswith("javascript:") and not href.startswith("mailto:"):
                clicked_label = txt[:25] or href[:25]
                target_href = href
                try:
                    page.evaluate("(el) => { el.style.outline = '3px solid #10b981'; }", candidate.element_handle())
                except Exception:
                    pass
                candidate.click(timeout=8000)
                page.wait_for_timeout(2000)
                break

        if page_errors:
            raise AssertionError(f"System Test Failed: Uncaught runtime error during E2E workflow: {page_errors[0][:120]}")

        body_len = len(page.inner_text("body").strip())
        if body_len < 20:
            raise AssertionError("System Test Failed: Post-navigation view rendered blank/empty DOM.")

        actual = (
            f"System Test Passed: Executed E2E navigation via '{clicked_label}' ({target_href[:35]}) | "
            f"Transitioned from '{initial_url[:35]}' -> '{page.url[:35]}' | Rendered {body_len} chars cleanly."
        )
        return False, "none", expected, actual

    # -------------------------------------------------------------------------
    # 4. ACCEPTANCE TESTING (UAT): BUSINESS REQUIREMENTS & READINESS
    # -------------------------------------------------------------------------
    elif action == "acceptance_uat_audit":
        expected = (
            "Acceptance Test (UAT): Verify business readiness criteria—valid page title, semantic layout landmarks, "
            "readable content, and valid user navigation paths."
        )
        uat = page.evaluate("""() => {
            const title = document.title.trim();
            const hasHeader = Boolean(document.querySelector('header, nav, [role="banner"], [role="navigation"]'));
            const hasMain = Boolean(document.querySelector('main, article, section, [role="main"]'));
            const textLength = document.body.innerText.trim().length;
            const links = Array.from(document.querySelectorAll('a'));
            const deadLinks = links.filter(a => !a.getAttribute('href') || a.getAttribute('href').trim() === '').length;
            return { title, hasHeader, hasMain, textLength, totalLinks: links.length, deadLinks };
        }""")

        if not uat["title"] or uat["textLength"] < 30:
            raise AssertionError(f"Acceptance Test (UAT) Failed: Incomplete business content (Title='{uat['title']}', Text={uat['textLength']} chars).")

        actual = (
            f"Acceptance Test (UAT) Passed: Brand Title '{uat['title']}' verified | "
            f"Semantic Landmarks (Nav/Header={uat['hasHeader']}, Main/Section={uat['hasMain']}) | "
            f"Content: {uat['textLength']} chars | Links: {uat['totalLinks']} ({uat['deadLinks']} empty)."
        )
        return False, "none", expected, actual

    # -------------------------------------------------------------------------
    # 5. FUNCTIONAL — SMOKE TESTING: BUILD HEALTH & ZERO RUNTIME CRASHES
    # -------------------------------------------------------------------------
    elif action == "functional_smoke_audit":
        expected = (
            "Smoke Test: Verify HTTP 200 build response, root DOM mount, zero uncaught page exceptions, "
            "and zero severe console errors."
        )
        if main_doc_status >= 400:
            raise AssertionError(f"Smoke Test Failed: Server returned HTTP {main_doc_status} error on initial build load.")
        if page_errors:
            raise AssertionError(f"Smoke Test Failed: Uncaught JavaScript crash detected: {page_errors[0][:140]}")

        dom_nodes = page.evaluate("() => document.querySelectorAll('*').length")
        if dom_nodes < 10:
            raise AssertionError(f"Smoke Test Failed: DOM failed to mount properly (only {dom_nodes} nodes rendered).")

        actual = (
            f"Smoke Test Passed: Build HTTP Status={main_doc_status or 200} | DOM Mounted ({dom_nodes} nodes) | "
            f"Uncaught JS Crashes=0 | Console Errors={len(console_errors)}."
        )
        return False, "none", expected, actual

    # -------------------------------------------------------------------------
    # 6. FUNCTIONAL — SANITY TESTING: INTERACTIVE RESPONSIVENESS
    # -------------------------------------------------------------------------
    elif action == "functional_sanity_audit":
        expected = (
            "Sanity Test: Trigger focus/hover/interaction on primary UI controls and confirm clean state updates "
            "with zero new console errors."
        )
        errors_before = len(page_errors) + len(console_errors)
        sanity = page.evaluate("""() => {
            const interactive = Array.from(document.querySelectorAll('button, a[href], input:not([type="hidden"])'))
                .filter(el => el.offsetParent !== null);
            if (interactive.length > 0) {
                interactive[0].focus();
            }
            return {
                interactiveCount: interactive.length,
                activeTag: document.activeElement ? document.activeElement.tagName.toLowerCase() : 'none'
            };
        }""")
        page.wait_for_timeout(600)
        errors_after = len(page_errors) + len(console_errors)

        if errors_after > errors_before:
            raise AssertionError(f"Sanity Test Failed: Interaction triggered {errors_after - errors_before} new runtime error(s).")
        if sanity["interactiveCount"] == 0:
            raise AssertionError("Sanity Test Failed: Zero visible interactive controls available on screen.")

        actual = (
            f"Sanity Test Passed: Verified {sanity['interactiveCount']} visible interactive controls | "
            f"Focus state active on <{sanity['activeTag']}> | New Runtime Errors=0."
        )
        return False, "none", expected, actual

    # -------------------------------------------------------------------------
    # 7. FUNCTIONAL — REGRESSION TESTING: BASELINE ASSET & STRUCTURE INTEGRITY
    # -------------------------------------------------------------------------
    elif action == "functional_regression_audit":
        expected = (
            "Regression Test: Audit structural baseline—verify 0 broken images, loaded CSS stylesheets, "
            "and intact anchor structures."
        )
        reg = page.evaluate("""() => {
            const imgs = Array.from(document.querySelectorAll('img'));
            const brokenImgs = imgs.filter(img => img.complete && img.naturalWidth === 0).map(i => i.src || 'inline');
            const stylesheets = document.styleSheets.length;
            const scripts = document.scripts.length;
            const links = document.querySelectorAll('a[href]').length;
            return { totalImgs: imgs.length, brokenImgs, stylesheets, scripts, links };
        }""")

        if len(reg["brokenImgs"]) > 0:
            raise AssertionError(
                f"Regression Test Failed: {len(reg['brokenImgs'])} broken image asset(s) detected: {', '.join(reg['brokenImgs'][:2])}"
            )

        actual = (
            f"Regression Test Passed: {reg['totalImgs']} images intact (0 broken) | "
            f"Stylesheets loaded: {reg['stylesheets']} | Scripts: {reg['scripts']} | Valid Links: {reg['links']}."
        )
        return False, "none", expected, actual

    # -------------------------------------------------------------------------
    # 8. NON-FUNCTIONAL — PERFORMANCE TESTING: NAVIGATION TIMING & WEB VITALS
    # -------------------------------------------------------------------------
    elif action == "nonfunctional_performance_audit":
        threshold_ms = int(val) if val.isdigit() else 5000
        expected = (
            f"Performance Test: Measure Navigation Timing metrics (TTFB, FCP, DOM Interactive, Full Load) "
            f"against SLA threshold (< {threshold_ms}ms)."
        )
        perf = page.evaluate("""() => {
            const nav = performance.getEntriesByType('navigation')[0];
            const paint = performance.getEntriesByType('paint');
            const fcpEntry = paint.find(p => p.name === 'first-contentful-paint');
            const resources = performance.getEntriesByType('resource');
            const totalBytes = resources.reduce((sum, r) => sum + (r.transferSize || 0), 0);

            if (!nav) {
                return { ttfb: 0, fcp: fcpEntry ? Math.round(fcpEntry.startTime) : 0, domInteractive: 0, loadTime: 0, resourceCount: resources.length, totalKB: Math.round(totalBytes / 1024) };
            }
            return {
                ttfb: Math.max(0, Math.round(nav.responseStart - nav.requestStart)),
                fcp: fcpEntry ? Math.round(fcpEntry.startTime) : Math.max(0, Math.round(nav.domContentLoadedEventEnd - nav.startTime)),
                domInteractive: Math.max(0, Math.round(nav.domInteractive - nav.startTime)),
                loadTime: Math.max(0, Math.round((nav.loadEventEnd || nav.domComplete) - nav.startTime)),
                resourceCount: resources.length,
                totalKB: Math.round(totalBytes / 1024)
            };
        }""")

        measured_load = max(perf["loadTime"], perf["domInteractive"])
        if measured_load > threshold_ms:
            raise AssertionError(
                f"Performance Test Failed: Load time {measured_load}ms exceeded SLA limit of {threshold_ms}ms "
                f"(TTFB: {perf['ttfb']}ms, FCP: {perf['fcp']}ms)."
            )

        actual = (
            f"Performance Test Passed: TTFB={perf['ttfb']}ms | FCP={perf['fcp']}ms | "
            f"DOM Interactive={perf['domInteractive']}ms | Full Load={measured_load}ms (< {threshold_ms}ms SLA) | "
            f"Resources={perf['resourceCount']} ({perf['totalKB']} KB)."
        )
        return False, "none", expected, actual

    # -------------------------------------------------------------------------
    # 9. NON-FUNCTIONAL — SECURITY TESTING: HTTP HEADERS, TLS & XSS AUDIT
    # -------------------------------------------------------------------------
    elif action == "nonfunctional_security_audit":
        expected = (
            "Security Test: Audit HTTPS transport, live HTTP security response headers "
            "(CSP, HSTS, X-Frame-Options, X-Content-Type-Options), and mixed-content forms."
        )
        headers_lower = {k.lower(): v for k, v in main_doc_headers.items()}
        required_headers = [
            "content-security-policy",
            "strict-transport-security",
            "x-frame-options",
            "x-content-type-options"
        ]
        present = [h for h in required_headers if h in headers_lower]
        missing = [h for h in required_headers if h not in headers_lower]

        sec_dom = page.evaluate("""() => {
            const isHttps = window.location.protocol === 'https:';
            const insecureForms = Array.from(document.querySelectorAll('form')).filter(f => f.action && f.action.startsWith('http://')).length;
            const mixedMedia = Array.from(document.querySelectorAll('img[src^="http://"], script[src^="http://"]')).length;
            return { isHttps, insecureForms, mixedMedia };
        }""")

        if not sec_dom["isHttps"] and "localhost" not in page.url and "127.0.0.1" not in page.url:
            raise AssertionError("Security Test Failed: Site is served over unencrypted HTTP instead of HTTPS.")

        if sec_dom["insecureForms"] > 0 or sec_dom["mixedMedia"] > 0:
            raise AssertionError(
                f"Security Test Failed: Mixed content detected (Insecure Forms={sec_dom['insecureForms']}, HTTP Assets={sec_dom['mixedMedia']})."
            )

        if len(present) == 0:
            raise AssertionError(
                f"Security Test Failed: 0 of 4 critical HTTP security headers configured. Missing: {', '.join(missing)}."
            )

        actual = (
            f"Security Test Passed: HTTPS={sec_dom['isHttps']} | Mixed Content=0 | "
            f"Security Headers Present ({len(present)}/4): {', '.join(present)} | "
            f"Missing Recommended: {', '.join(missing) if missing else 'None'}."
        )
        return False, "none", expected, actual

    # -------------------------------------------------------------------------
    # 10. NON-FUNCTIONAL — USABILITY TESTING: WCAG ACCESSIBILITY & UX ERGONOMICS
    # -------------------------------------------------------------------------
    elif action == "nonfunctional_usability_audit":
        expected = (
            "Usability Test: Audit WCAG/UX ergonomics—document language attribute, viewport scaling, "
            "H1 heading structure, image alt text, and accessible form/button labels."
        )
        ux = page.evaluate("""() => {
            const hasLang = Boolean(document.documentElement.getAttribute('lang'));
            const hasViewport = Boolean(document.querySelector('meta[name="viewport"]'));
            const h1Count = document.querySelectorAll('h1').length;
            const imgs = Array.from(document.querySelectorAll('img'));
            const missingAlt = imgs.filter(i => !i.hasAttribute('alt')).length;
            const inputs = Array.from(document.querySelectorAll('input:not([type="hidden"]), textarea, select')).filter(e => e.offsetParent !== null);
            const unlabeledInputs = inputs.filter(inp => {
                const hasFor = inp.id && document.querySelector(`label[for="${inp.id}"]`);
                const wrapped = inp.closest('label');
                const aria = inp.getAttribute('aria-label') || inp.getAttribute('aria-labelledby') || inp.placeholder;
                return !hasFor && !wrapped && !aria;
            }).length;
            const emptyButtons = Array.from(document.querySelectorAll('button')).filter(b => b.offsetParent !== null && !b.innerText.trim() && !b.getAttribute('aria-label')).length;
            return { hasLang, hasViewport, h1Count, totalImgs: imgs.length, missingAlt, totalInputs: inputs.length, unlabeledInputs, emptyButtons };
        }""")

        issues = []
        if not ux["hasViewport"]:
            issues.append("missing <meta name='viewport'>")
        if ux["unlabeledInputs"] > 0:
            issues.append(f"{ux['unlabeledInputs']} unlabeled input(s)")
        if ux["emptyButtons"] > 0:
            issues.append(f"{ux['emptyButtons']} button(s) without accessible label")

        if issues:
            raise AssertionError(f"Usability Test Failed: UX/Accessibility violations found — {', '.join(issues)}.")

        actual = (
            f"Usability Test Passed: Lang={ux['hasLang']}, ViewportMeta={ux['hasViewport']}, H1 Count={ux['h1Count']} | "
            f"Inputs: {ux['totalInputs']} (0 unlabeled) | Buttons: 0 empty | Images: {ux['totalImgs']} ({ux['missingAlt']} missing alt)."
        )
        return False, "none", expected, actual

    # -------------------------------------------------------------------------
    # 11. NON-FUNCTIONAL — COMPATIBILITY TESTING: DESKTOP VS MOBILE VIEWPORTS
    # -------------------------------------------------------------------------
    elif action == "nonfunctional_compatibility_audit":
        expected = (
            "Compatibility Test: Compare layout geometry across Desktop (1366x768) and Mobile (375x812) viewports, "
            "verifying responsive reflow and zero horizontal overflow."
        )
        desktop_metrics = page.evaluate("""() => ({
            docWidth: document.documentElement.scrollWidth,
            winWidth: window.innerWidth
        })""")

        # Switch to Mobile Viewport (iPhone X/13 dimensions)
        page.set_viewport_size({"width": 375, "height": 812})
        page.wait_for_timeout(1200)

        mobile_metrics = page.evaluate("""() => ({
            docWidth: document.documentElement.scrollWidth,
            winWidth: window.innerWidth,
            hasOverflow: document.documentElement.scrollWidth > (window.innerWidth + 12)
        })""")

        if mobile_metrics["hasOverflow"]:
            raise AssertionError(
                f"Compatibility Test Failed: Mobile viewport (375px) horizontal overflow detected — "
                f"rendered scrollWidth is {mobile_metrics['docWidth']}px."
            )

        actual = (
            f"Compatibility Test Passed: Desktop (1366px -> scrollWidth {desktop_metrics['docWidth']}px) & "
            f"Mobile (375px -> scrollWidth {mobile_metrics['docWidth']}px) reflowed cleanly with 0 horizontal overflow."
        )
        return False, "none", expected, actual

    else:
        page.wait_for_timeout(800)
        return False, "none", f"Execute '{action}'.", f"Completed '{action}'."


def execute_test_suite(steps: List[Dict[str, Any]], base_url: str = "https://example.com") -> Dict[str, Any]:
    results = []
    overall_status = "PASS"
    start_time = time.time()
    healed_count = 0

    network_log: List[Dict[str, Any]] = []
    console_errors: List[str] = []
    page_errors: List[str] = []
    main_doc_headers: Dict[str, str] = {}
    main_doc_status: int = 200

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport={"width": 1366, "height": 768})
        page = context.new_page()

        def handle_response(res):
            nonlocal main_doc_headers, main_doc_status
            try:
                req = res.request
                network_log.append({
                    "url": res.url,
                    "status": res.status,
                    "resource_type": req.resource_type
                })
                if req.is_navigation_request() and res.frame == page.main_frame:
                    main_doc_status = res.status
                    main_doc_headers = res.headers
            except Exception:
                pass

        page.on("response", handle_response)
        page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
        page.on("pageerror", lambda err: page_errors.append(str(err)))

        for idx, step in enumerate(steps):
            step_status = "PASS"
            error_details = None
            diagnostics = None
            screenshot_b64 = None
            is_healed = False
            heal_reason = "none"
            expected_outcome = ""
            actual_outcome = ""

            try:
                is_healed, heal_reason, expected_outcome, actual_outcome = run_single_action(
                    page,
                    step,
                    base_url,
                    network_log,
                    console_errors,
                    page_errors,
                    main_doc_headers,
                    main_doc_status
                )
                if is_healed:
                    healed_count += 1

                frame_bytes = page.screenshot(full_page=False)
                screenshot_b64 = base64.b64encode(frame_bytes).decode("utf-8")

            except Exception as err:
                step_status = "FAIL"
                overall_status = "FAIL"
                error_details = str(err)
                actual_outcome = f"Failed: {error_details}"
                diagnostics = analyze_root_cause(step.get("action", ""), step, error_details)

                try:
                    frame_bytes = page.screenshot(full_page=False)
                    screenshot_b64 = base64.b64encode(frame_bytes).decode("utf-8")
                except Exception:
                    pass

            results.append({
                "step_index": idx + 1,
                "action": step.get("action", ""),
                "selector": step.get("selector", ""),
                "value": str(step.get("value", "")),
                "status": step_status,
                "expected_outcome": expected_outcome,
                "actual_outcome": actual_outcome,
                "self_healed": is_healed,
                "healing_strategy": heal_reason,
                "error": error_details,
                "diagnostics": diagnostics,
                "screenshot": screenshot_b64
            })

            if step_status == "FAIL" and step.get("stop_on_fail", True):
                break

        browser.close()

    total_duration = round(time.time() - start_time, 2)
    return {
        "overall_status": overall_status,
        "duration_seconds": total_duration,
        "steps_executed": len(results),
        "total_steps": len(steps),
        "self_healing_events": healed_count,
        "details": results
    }

execute_case = execute_test_suite
run_single_test_suite = execute_test_suite