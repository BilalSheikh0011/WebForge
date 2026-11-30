import sys
import json
import urllib.request
import urllib.error

target_url = sys.argv[1] if len(sys.argv) > 1 else "https://example.com"
expected_text = sys.argv[2] if len(sys.argv) > 2 else None

print("========================================================")
print("  WebForge Automated CI/CD Quality Gate Runner")
print(f"  Target URL: {target_url}")
print("========================================================")

if expected_text:
    print(f"  Mode: FORCED FAILURE DEMO (Looking for: '{expected_text}')")
    assertion_step = {
        "action": "assert_text_contains",
        "selector_type": "css",
        "selector": "body",
        "expected": expected_text
    }
else:
    print("  Mode: UNIVERSAL PASS DEMO (Checking page visibility)")
    assertion_step = {
        "action": "assert_visible",
        "selector_type": "css",
        "selector": "body"
    }

payload = {
    "test_case_id": 1,
    "base_url": target_url,
    "stop_on_fail": True,
    "steps": [
        {"action": "navigate", "value": target_url},
        {"action": "wait", "value": "2000"},
        assertion_step
    ]
}

url = "http://localhost:8000/runs/execute"
req_data = json.dumps(payload).encode("utf-8")
req = urllib.request.Request(
    url,
    data=req_data,
    headers={"Content-Type": "application/json"}
)

try:
    print(f"\nTriggering WebForge Execution Engine on target: {target_url}...")
    with urllib.request.urlopen(req, timeout=60) as response:
        res_body = response.read().decode("utf-8")
        data = json.loads(res_body)

    status = data.get("overall_status", "UNKNOWN")
    print(f"Execution Verdict: {status}")

    if status == "FAIL":
        print("\n❌ [QUALITY GATE TRIPPED]: Assertion mismatch detected!")
        print("🛑 [DEPLOYMENT HALTED]: Blocking pipeline release. Exiting with Code 1.")
        print("========================================================")
        sys.exit(1)
    else:
        print("\n✅ [QUALITY GATE PASSED]: All regression steps verified.")
        print("🚀 [DEPLOYMENT PROCEEDING]: Release approved. Exiting with Code 0.")
        print("========================================================")
        sys.exit(0)

except urllib.error.HTTPError as http_err:
    print(f"❌ Backend returned HTTP error: {http_err.code}")
    sys.exit(1)
except Exception as err:
    print(f"\n❌ Error contacting WebForge Engine: {err}")
    sys.exit(1)