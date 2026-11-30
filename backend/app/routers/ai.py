import os
import re
import ast
import json
import urllib.request
from typing import List, Dict, Any, Optional
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

router = APIRouter(prefix="/ai", tags=["Universal QA Co-Pilot"])


class AnalyzeCodeRequest(BaseModel):
    technology: Optional[str] = "Auto-Detect"
    code: str
    base_inputs: Optional[Dict[str, str]] = {}
    api_key: Optional[str] = None


def detect_programming_language(code: str) -> str:
    s = code.strip()
    if not s:
        return "Unknown"

    if re.search(r"\bimport\s+.*from\s+['\"]react['\"]|\buseState\s*\(|\buseEffect\s*\(|\buseContext\s*\(|\bclassName=", s):
        return "React / JSX"

    if re.search(r"\b(?:public|private|protected)\s+(?:static\s+)?(?:class|interface|enum)\b|\bSystem\.out\.println\b|@(?:RestController|Controller|Service|RequestMapping|GetMapping|PostMapping)\b|\bpackage\s+[a-z0-9_.]+;", s):
        if re.search(r"@(?:RestController|Controller|SpringBootApplication|GetMapping|PostMapping|RequestMapping)\b", s):
            return "Java (Spring Boot)"
        return "Java"

    if re.search(r"\busing\s+System\b|\bnamespace\s+[A-Za-z0-9_.]+\b|\bConsole\.WriteLine\b|\[(?:HttpGet|HttpPost|ApiController|Route)\]", s):
        if re.search(r"\[(?:HttpGet|HttpPost|ApiController)\]|IActionResult|ActionResult", s):
            return "C# (ASP.NET)"
        return "C#"

    if re.search(r"<\?php|\$_POST|\$_GET|\$_REQUEST|\$[a-zA-Z_][a-zA-Z0-9_]*\s*=", s):
        return "PHP"

    if re.search(r"^\s*(?:def\s+\w+|async\s+def\s+\w+|class\s+\w+|import\s+\w+|from\s+\w+\s+import|@\w+\.(?:get|post|put|delete))", s, re.MULTILINE):
        if re.search(r"\bFastAPI\b|@router\.(?:get|post)|@app\.(?:get|post)", s):
            return "Python (FastAPI / Flask)"
        return "Python"

    if re.search(r"\bpackage\s+main\b|\bfunc\s+\w+\s*\(|\bfmt\.Print", s):
        return "Go (Golang)"

    if re.search(r"\b(?:require\(|express\(\)|app\.(?:get|post|put|delete)|router\.(?:get|post)|req\.body|res\.status|res\.json|module\.exports)\b", s):
        return "Node.js / Express"

    if re.search(r"\b(?:function|const|let|async|await)\b", s) and not re.search(r"<(?:form|input|html|div|select|textarea)\b", s, re.IGNORECASE):
        return "JavaScript / TypeScript"

    if re.search(r"<(?:!DOCTYPE|html|head|body|form|input|div|script|button|select|textarea)\b", s, re.IGNORECASE):
        return "HTML / JS"

    return "Custom Source Code"


def detect_database_layer(code: str) -> Optional[str]:
    if re.search(r"\bmongoose\b|\bMongoClient\b|\.findOne\(|\.insertOne\(|\.updateOne\(|\bSchema\(", code, re.IGNORECASE):
        return "MongoDB / Mongoose"
    if re.search(r"\bprisma\b|\.create\(\{\s*data:|\.findUnique\(", code, re.IGNORECASE):
        return "Prisma ORM (SQLite/PostgreSQL)"
    if re.search(r"\bSQLAlchemy\b|\bsession\.add\(|\bsession\.commit\(|\bBase\.metadata\b", code):
        return "SQLAlchemy + SQLite"
    if re.search(r"\bJpaRepository\b|\bEntityManager\b|@Entity\b|@Table\b", code):
        return "Spring Data JPA + SQL"
    if re.search(r"\bmysqli\b|\bPDO\b|->prepare\(|->query\(", code, re.IGNORECASE):
        return "MySQL / SQLite Relational DB"
    if re.search(r"\bsqlite3\b|\bpsycopg2\b|\bpg\.Pool\b|\bmysql2\b|\bSELECT\s+.+\s+FROM\b|\bINSERT\s+INTO\b|\bUPDATE\s+\w+\s+SET\b|\bCREATE\s+TABLE\b", code, re.IGNORECASE):
        return "Relational SQLite / SQL DB"
    if re.search(r"\baxios\.(?:post|put|get|delete)\b|\bfetch\s*\(", code, re.IGNORECASE):
        return "Backend API + SQLite Persistence"
    return None


def infer_domain_base_value(field_name: str, field_type: str, min_val: Optional[float], max_val: Optional[float]) -> str:
    n = field_name.lower()
    if any(k in n for k in ["card_number", "cardnumber", "card_no", "cc_num"]):
        return "4532015112830366"
    if any(k in n for k in ["cvv", "cvc", "security_code"]):
        return "842"
    if any(k in n for k in ["expiry", "exp_date", "expiration"]):
        return "09/29"
    if "iban" in n:
        return "PK36SCBL0000001123456702"
    if any(k in n for k in ["postal", "zip", "pincode", "postcode"]):
        return "44000"
    if any(k in n for k in ["street", "address", "location"]):
        return "House 14, Street 7, Sector F-8/3"
    if any(k in n for k in ["city", "town"]):
        return "Islamabad"
    if any(k in n for k in ["cnic", "nic", "national_id", "passport"]):
        return "61101-1234567-1"
    if any(k in n for k in ["phone", "mobile", "contact", "tel"]):
        return "+923376306162"
    if "gpa" in n or "cgpa" in n:
        return "3.65"
    if "blood" in n:
        return "O+"
    if field_type == "email" or "email" in n:
        return "alex.dev@example.com"
    if field_type == "password" or "pass" in n:
        return "SecurePass#2026"
    if field_type == "date" or "date" in n:
        return "2026-12-01"
    if field_type == "url" or "url" in n or "website" in n:
        return "https://example.org/portal"
    if field_type == "number":
        if min_val is not None and max_val is not None:
            return str(round((min_val + max_val) / 2, 1)).rstrip("0").rstrip(".")
        if n.endswith("_id") or n == "id":
            return "101"
        return str(int((min_val or 1) + 2))
    if any(k in n for k in ["full_name", "fullname", "username", "patient", "student", "customer", "recipient", "name"]):
        return "Muhammad Bilal Arif"
    return f"Valid {field_name.replace('_', ' ').title()}"


def infer_domain_negative_case(field_name: str, field_type: str, min_val: Optional[float]) -> tuple[str, str, str]:
    n = field_name.lower()
    if any(k in n for k in ["card_number", "cardnumber", "card_no", "cc_num"]):
        return "4111-INVALID-999", "invalid card digits", "Unit Test — Card Format Check"
    if any(k in n for k in ["cvv", "cvc"]):
        return "1", "incomplete CVV ('1')", "Unit Test — Security Code Length"
    if any(k in n for k in ["postal", "zip", "pincode"]):
        return "ABC-00", "invalid alphanumeric postal code ('ABC-00')", "Unit Test — Postal Pattern Check"
    if field_type == "number":
        bad_num = str(int((min_val or 1) - 10))
        return bad_num, f"below-minimum boundary value ({bad_num})", "Unit Test — Numeric Boundary Analysis"
    if field_type == "email" or "email" in n:
        return "invalid-email-format@", "malformed email syntax ('invalid-email-format@')", "Unit Test — Email Format Partition"
    if field_type == "password" or "pass" in n:
        return "12", "below-minimum length password ('12')", "Unit Test — Length Constraint Check"
    if field_type == "date":
        return "1899-01-01", "out-of-range date ('1899-01-01')", "Unit Test — Temporal Boundary"
    return "<script>alert('xss')</script>", "unsanitized script payload", "Unit Test — Input Sanitization"


def extract_universal_parameters(code: str, detected_lang: str) -> List[Dict[str, Any]]:
    results = []
    seen = set()

    # Detect component or page title if present (e.g., function Login(), <h2>Sign In</h2>)
    comp_m = re.search(r"\bfunction\s+([A-Z][A-Za-z0-9_]*)\s*\(", code)
    default_step_title = f"Step 1: {comp_m.group(1)} Component" if comp_m else "Step 1: Application Input"

    # 1. React useState hooks (e.g., const [email, setEmail] = useState(""))
    if "React" in detected_lang or "useState" in code:
        state_vars = re.findall(r"\[\s*([a-zA-Z_]\w*)\s*,\s*set[A-Z]\w*\s*\]\s*=\s*useState\s*\(", code)
        ignored_states = {"loading", "error", "show", "open", "active", "submitting", "visible", "darkmode", "modal"}
        for sv in state_vars:
            if sv.lower() in ignored_states or sv.lower().startswith(("is_", "has_", "show_")):
                continue
            if sv not in seen:
                seen.add(sv)
                svl = sv.lower()
                ftype = "email" if "email" in svl else (
                    "password" if "pass" in svl else (
                        "number" if any(k in svl for k in ["age", "qty", "quantity", "price", "amount", "count", "score", "id"]) else "text"
                    )
                )
                results.append({
                    "name": sv,
                    "type": ftype,
                    "page_step": 1,
                    "page_title": default_step_title,
                    "required": True
                })
        if results:
            return results[:15]

    # 2. Multiple HTML/JSX <form> blocks
    form_blocks = re.findall(r"<form\b[^>]*>.*?</form>", code, re.IGNORECASE | re.DOTALL)
    if len(form_blocks) > 1:
        for form_idx, block in enumerate(form_blocks, start=1):
            heading_m = re.search(r"<h[1-4][^>]*>(.*?)</h[1-4]>", block, re.IGNORECASE | re.DOTALL)
            step_label = re.sub(r"<[^>]+>", "", heading_m.group(1)).strip() if heading_m else f"Step {form_idx}"
            tags = re.findall(r"<(?:input|textarea|select)\b[^>]*>", block, re.IGNORECASE)
            for tag in tags:
                if "${" in tag:
                    continue
                type_m = re.search(r"""type\s*=\s*['"]([^'"]+)['"]""", tag, re.IGNORECASE)
                raw_type = type_m.group(1).lower() if type_m else ("select" if tag.lower().startswith("<select") else "text")
                if raw_type in ["submit", "button", "hidden", "checkbox", "radio"]:
                    continue
                name_m = re.search(r"""name\s*=\s*['"]([^'"]+)['"]""", tag, re.IGNORECASE)
                id_m = re.search(r"""id\s*=\s*['"]([^'"]+)['"]""", tag, re.IGNORECASE)
                val_m = re.search(r"""value\s*=\s*\{([a-zA-Z_]\w*)\}""", tag)
                min_m = re.search(r"""min\s*=\s*['"]?(-?\d+(?:\.\d+)?)['"]?""", tag, re.IGNORECASE)
                max_m = re.search(r"""max\s*=\s*['"]?(-?\d+(?:\.\d+)?)['"]?""", tag, re.IGNORECASE)
                fname = name_m.group(1) if name_m else (id_m.group(1) if id_m else (val_m.group(1) if val_m else None))
                if fname and fname not in seen:
                    seen.add(fname)
                    results.append({
                        "name": fname,
                        "type": raw_type,
                        "page_step": form_idx,
                        "page_title": f"Step {form_idx}: {step_label}",
                        "min_val": float(min_m.group(1)) if min_m else None,
                        "max_val": float(max_m.group(1)) if max_m else None,
                        "required": bool(re.search(r"\brequired\b", tag, re.IGNORECASE))
                    })
        if results:
            return results[:15]

    # 3. Python AST function/endpoint parameters
    if "Python" in detected_lang:
        try:
            tree = ast.parse(code)
            func_idx = 0
            for node in ast.walk(tree):
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    func_params = []
                    for arg in node.args.args:
                        if arg.arg in ["self", "cls", "request", "db", "session", "conn", "cursor"]:
                            continue
                        ann = ast.unparse(arg.annotation).lower() if arg.annotation else ""
                        ftype = "number" if any(t in ann for t in ["int", "float", "decimal"]) else (
                            "email" if "email" in arg.arg.lower() else
                            "password" if "pass" in arg.arg.lower() else "text"
                        )
                        func_params.append({"name": arg.arg, "type": ftype})
                    if func_params:
                        func_idx += 1
                        for fp in func_params:
                            if fp["name"] not in seen:
                                seen.add(fp["name"])
                                results.append({
                                    "name": fp["name"],
                                    "type": fp["type"],
                                    "page_step": func_idx,
                                    "page_title": f"Step {func_idx}: {node.name}()"
                                })
            if results:
                return results[:15]
        except Exception:
            pass

    # 4. Single-form HTML/JSX tags (supports name=, id=, placeholder=, and JSX value={var})
    tags = re.findall(r"<(?:input|textarea|select)\b[^>]*>", code, re.IGNORECASE)
    for idx, tag in enumerate(tags):
        if "${" in tag:
            continue
        type_m = re.search(r"""type\s*=\s*['"]([^'"]+)['"]""", tag, re.IGNORECASE)
        raw_type = type_m.group(1).lower() if type_m else ("select" if tag.lower().startswith("<select") else "text")
        if raw_type in ["submit", "button", "hidden", "checkbox", "radio"]:
            continue
        name_m = re.search(r"""name\s*=\s*['"]([^'"]+)['"]""", tag, re.IGNORECASE)
        id_m = re.search(r"""id\s*=\s*['"]([^'"]+)['"]""", tag, re.IGNORECASE)
        val_m = re.search(r"""value\s*=\s*\{([a-zA-Z_]\w*)\}""", tag)
        ph_m = re.search(r"""placeholder\s*=\s*['"]([^'"]+)['"]""", tag, re.IGNORECASE)
        min_m = re.search(r"""min\s*=\s*['"]?(-?\d+(?:\.\d+)?)['"]?""", tag, re.IGNORECASE)
        max_m = re.search(r"""max\s*=\s*['"]?(-?\d+(?:\.\d+)?)['"]?""", tag, re.IGNORECASE)

        if name_m:
            fname = name_m.group(1)
        elif id_m:
            fname = id_m.group(1)
        elif val_m:
            fname = val_m.group(1)
        elif ph_m:
            fname = re.sub(r"[^a-zA-Z0-9]+", "_", ph_m.group(1).lower()).strip("_") or f"field_{idx+1}"
        else:
            fname = f"field_{idx+1}"

        if fname not in seen:
            seen.add(fname)
            results.append({
                "name": fname,
                "type": raw_type,
                "page_step": 1,
                "page_title": default_step_title,
                "min_val": float(min_m.group(1)) if min_m else None,
                "max_val": float(max_m.group(1)) if max_m else None,
                "required": bool(re.search(r"\brequired\b", tag, re.IGNORECASE))
            })
    if results:
        return results[:15]

    # 5. Typed/Untyped Method Signatures (Java, C#, JS/TS, Go, PHP, C++)
    method_matches = re.findall(
        r"""(?:public|private|protected|static|async|func|fn)?\s*(?:[\w<>\[\],\s?]+)?\s+([a-zA-Z_]\w*)\s*\(([^()]{2,2000})\)\s*(?:\{|->|throws)""",
        code,
        re.DOTALL
    )
    step_counter = 0
    for m_name, param_list in method_matches:
        if m_name in ["if", "while", "for", "switch", "catch", "constructor"]:
            continue
        step_counter += 1
        for raw_param in param_list.split(","):
            clean = re.sub(r"@\w+(?:\([^)]*\))?\s*", "", raw_param)
            clean = re.sub(r"\[[^\]]+\]\s*", "", clean)
            clean = " ".join(clean.split()).split("=")[0].strip()
            if not clean:
                continue
            m_type_first = re.match(r"""^(?:final\s+)?([A-Za-z_][\w<>\[\]]*)\s+([a-zA-Z_]\w*)$""", clean)
            m_name_first = re.match(r"""^(?:mut\s+)?([a-zA-Z_]\w*)\s*:?\s*([A-Za-z_][\w<>\[\]]*)$""", clean)
            pname = None
            ptype_raw = ""
            if m_type_first and m_type_first.group(1) not in ["return", "new", "throw", "if", "while", "for", "switch", "catch"]:
                ptype_raw, pname = m_type_first.group(1).lower(), m_type_first.group(2)
            elif m_name_first and m_name_first.group(1) not in ["if", "while", "for", "switch", "catch"]:
                pname, ptype_raw = m_name_first.group(1), m_name_first.group(2).lower()
            elif re.match(r"^\$?[a-zA-Z_]\w*$", clean):
                pname = clean.lstrip("$")

            if pname and pname not in ["req", "res", "request", "response", "ctx", "model", "e", "event", "db", "conn", "next"] and pname not in seen:
                seen.add(pname)
                is_num = any(t in ptype_raw for t in ["int", "long", "double", "float", "decimal", "number"]) or any(
                    k in pname.lower() for k in ["age", "qty", "quantity", "price", "amount", "count", "score", "id", "balance", "marks"]
                )
                ftype = "number" if is_num else ("email" if "email" in pname.lower() else ("password" if "pass" in pname.lower() else "text"))
                results.append({
                    "name": pname,
                    "type": ftype,
                    "page_step": step_counter,
                    "page_title": f"Step {step_counter}: {m_name}()"
                })
        if results:
            return results[:15]

    # 6. Request body / query variables
    direct_vars = re.findall(
        r"""(?:req\.body\.|req\.query\.|payload\.|data\.|\$_POST\[['"]|\$_GET\[['"]|\$_REQUEST\[['"]|getParameter\(['"])([a-zA-Z_]\w*)""",
        code
    )
    for v in direct_vars:
        if v not in seen:
            seen.add(v)
            vl = v.lower()
            ftype = "number" if any(k in vl for k in ["age", "qty", "quantity", "price", "amount", "count", "score", "id"]) else (
                "email" if "email" in vl else ("password" if "pass" in vl else "text")
            )
            results.append({
                "name": v,
                "type": ftype,
                "page_step": 1,
                "page_title": default_step_title
            })

    return results[:15]


def analyze_with_llm_api(code: str, base_inputs: Dict[str, str], api_key: Optional[str]) -> Optional[Dict[str, Any]]:
    key = (api_key or os.getenv("OPENAI_API_KEY") or os.getenv("GEMINI_API_KEY") or "").strip()
    if not key:
        return None

    system_prompt = (
        "You are an Autonomous Full-Stack White-Box QA Architect. "
        "1. Detect 'detected_language' and 'detected_database' (or null if no backend/DB call exists). "
        "2. Extract all user inputs/state variables ('inputs_identified') with exact names (e.g., email, password) and assign 'page_step' and 'page_title' from the actual component/form/function name. "
        "3. Generate sequential test cases in three phases: "
        "   - 'Unit Testing': isolated boundary, format, and null/empty checks per input. "
        "   - 'Database Integration': ONLY if detected_database is non-null: (a) SQLite INSERT & SELECT verification (+ve), (b) SQLite UNIQUE constraint / credential lookup check against the stored row (-ve), (c) SQL injection probe (-ve). "
        "   - 'Integration Testing': end-to-end execution (+ve). "
        "Return STRICT JSON with keys: detected_language, detected_database, detected_purpose, issues_found, inputs_identified, test_combinations."
    )
    user_prompt = f"User Overrides: {json.dumps(base_inputs)}\n\nSource Code:\n```\n{code[:14000]}\n```"

    if key.startswith("AIza"):
        try:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={key}"
            payload = {
                "contents": [{"parts": [{"text": f"{system_prompt}\n\n{user_prompt}"}]}],
                "generationConfig": {"responseMimeType": "application/json", "temperature": 0.15}
            }
            req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"), headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=25) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                return json.loads(data["candidates"][0]["content"]["parts"][0]["text"])
        except Exception:
            pass
    elif key:
        try:
            payload = {
                "model": "gpt-4o-mini",
                "response_format": {"type": "json_object"},
                "messages": [{"role": "system", "content": system_prompt}, {"role": "user", "content": user_prompt}],
                "temperature": 0.15
            }
            req = urllib.request.Request(
                "https://api.openai.com/v1/chat/completions",
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}"}
            )
            with urllib.request.urlopen(req, timeout=25) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                return json.loads(data["choices"][0]["message"]["content"])
        except Exception:
            pass
    return None


def analyze_code_dynamically(code: str, base_inputs: Dict[str, str]) -> Dict[str, Any]:
    detected_lang = detect_programming_language(code)
    detected_db = detect_database_layer(code)
    raw_params = extract_universal_parameters(code, detected_lang)

    if not raw_params:
        raise HTTPException(
            status_code=400,
            detail=f"Recognized language as '{detected_lang}', but no user input fields, state variables, or parameters were found."
        )

    inputs_identified = []
    for p in raw_params:
        fname = p["name"]
        ftype = p.get("type", "text")
        min_val = p.get("min_val")
        max_val = p.get("max_val")

        base_val = (
            base_inputs[fname].strip()
            if fname in base_inputs and str(base_inputs[fname]).strip()
            else infer_domain_base_value(fname, ftype, min_val, max_val)
        )

        inputs_identified.append({
            "name": fname,
            "type": ftype,
            "page_step": p.get("page_step", 1),
            "page_title": p.get("page_title", "Step 1: Application Input"),
            "selector": f"[name='{fname}']",
            "required": p.get("required", True),
            "min_val": min_val,
            "max_val": max_val,
            "min_len": None,
            "base_value": base_val
        })

    field_names = [i["name"] for i in inputs_identified]
    field_names_str = ", ".join(field_names)
    distinct_steps = sorted(set(i["page_step"] for i in inputs_identified))
    is_multistep = len(distinct_steps) > 1

    issues_found = []
    if detected_db:
        if re.search(r"""(?:SELECT|INSERT|UPDATE|DELETE).*(?:\$\w+|\+\s*\w+|\$\{)""", code, re.IGNORECASE):
            issues_found.append({
                "severity": "Critical",
                "title": f"SQL Injection Risk in {detected_db}",
                "detail": "User-supplied variables are interpolated directly into a database query without parameterized placeholders."
            })
        if not re.search(r"\b(?:UNIQUE|duplicate|exists|findOne|findUnique|IntegrityError|1062)\b", code, re.IGNORECASE):
            issues_found.append({
                "severity": "High",
                "title": "Database Persistence & Constraint Audit",
                "detail": f"Verifying SQLite INSERT/SELECT roundtrip, UNIQUE key collision, and credential lookup on [{field_names_str}]."
            })

    if not issues_found:
        issues_found.append({
            "severity": "Low",
            "title": f"Autonomous White-Box Audit ({detected_lang})",
            "detail": f"Running Unit Tests on [{field_names_str}] followed by {'Real SQLite DB & ' if detected_db else ''}End-to-End Integration."
        })

    combinations = []
    pos_inputs = {inp["name"]: inp["base_value"] for inp in inputs_identified}

    # --- STAGE 1: UNIT TESTING ---
    for idx, target_inp in enumerate(inputs_identified[:3], start=1):
        unit_inputs = dict(pos_inputs)
        fname = target_inp["name"]
        ftype = target_inp["type"]
        invalid_val, reason, method = infer_domain_negative_case(fname, ftype, target_inp.get("min_val"))
        unit_inputs[fname] = invalid_val
        combinations.append({
            "id": f"UT-0{idx}",
            "test_phase": "Unit Testing",
            "polarity": "-ve",
            "method": method,
            "title": f"[Unit] Isolate '{fname}' Validation",
            "narration_goal": f"Unit-tested '{fname}' with {reason} while keeping remaining inputs valid.",
            "inputs": unit_inputs,
            "expected_behavior": f"Unit validation rejects invalid '{fname}'."
        })

    empty_inputs = {inp["name"]: "" for inp in inputs_identified}
    combinations.append({
        "id": f"UT-0{len(combinations)+1}",
        "test_phase": "Unit Testing",
        "polarity": "-ve",
        "method": "Unit Test — Empty / Null Guard",
        "title": "[Unit] Empty / Missing Input Guard",
        "narration_goal": f"Unit-tested empty state across [{field_names_str}] to verify required-field guards.",
        "inputs": empty_inputs,
        "expected_behavior": "Unit guard blocks incomplete submission."
    })

    # --- STAGE 2: REAL SQLITE DATABASE WRITE -> SELECT -> CONSTRAINT CHECK ---
    if detected_db:
        combinations.append({
            "id": "DB-01",
            "test_phase": "Database Integration",
            "polarity": "+ve",
            "method": "Real SQLite — INSERT INTO & SELECT Verification",
            "title": "[SQLite DB] Insert Record & Verify via SELECT",
            "narration_goal": f"Executed SQL INSERT for [{field_names_str}] into live SQLite table and ran SELECT * to verify row persistence.",
            "inputs": pos_inputs,
            "expected_behavior": "Row committed to SQLite database and verified via SELECT."
        })

        key_col = next((i["name"] for i in inputs_identified if any(k in i["name"].lower() for k in ["email", "id", "cnic", "code", "username", "account"])), field_names[0])
        dup_inputs = dict(pos_inputs)
        dup_inputs["__db_mode__"] = "DUPLICATE_CHECK"
        combinations.append({
            "id": "DB-02",
            "test_phase": "Database Integration",
            "polarity": "-ve",
            "method": "Real SQLite — UNIQUE Key Collision Check",
            "title": f"[SQLite DB] Duplicate '{key_col}' Constraint Check",
            "narration_goal": f"Re-submitted existing '{key_col}={pos_inputs[key_col]}' against live SQLite table to verify UNIQUE constraint blocks duplicate records.",
            "inputs": dup_inputs,
            "expected_behavior": "SQLite UNIQUE constraint rejects duplicate record."
        })

        text_cols = [i["name"] for i in inputs_identified if i["type"] in ["text", "email"]]
        if text_cols:
            sqli_inputs = dict(pos_inputs)
            sqli_inputs[text_cols[0]] = "' OR '1'='1'; DROP TABLE qa_records; --"
            combinations.append({
                "id": "DB-03",
                "test_phase": "Database Integration",
                "polarity": "-ve",
                "method": "Real SQLite — SQL Injection Defense",
                "title": f"[SQLite DB] SQL Injection Probe on '{text_cols[0]}'",
                "narration_goal": f"Tested SQL injection payload on '{text_cols[0]}' to verify parameterized query protection.",
                "inputs": sqli_inputs,
                "expected_behavior": "Parameterized SQLite layer blocks injection."
            })

    # --- STAGE 3: END-TO-END FLOW INTEGRATION ---
    flow_desc = " ➔ ".join(f"Step {s}" for s in distinct_steps) if is_multistep else inputs_identified[0]["page_title"]
    combinations.append({
        "id": "IT-01",
        "test_phase": "Integration Testing",
        "polarity": "+ve",
        "method": f"Full Integration ({flow_desc})",
        "title": f"[Integration] End-to-End {detected_lang} Flow",
        "narration_goal": f"Integrated all {len(field_names)} extracted inputs ({', '.join(f'{k}={v}' for k, v in pos_inputs.items())}) across {flow_desc}.",
        "inputs": pos_inputs,
        "expected_behavior": "All inputs integrate and pass end-to-end execution."
    })

    return {
        "detected_language": detected_lang,
        "detected_database": detected_db,
        "detected_purpose": f"{detected_lang}{f' + {detected_db}' if detected_db else ''}",
        "issues_found": issues_found[:5],
        "inputs_identified": inputs_identified,
        "test_combinations": combinations
    }


@router.post("/analyze-code")
def analyze_code(payload: AnalyzeCodeRequest):
    if len(payload.code.strip()) < 10:
        raise HTTPException(status_code=400, detail="Please paste valid source code before running analysis.")

    llm_res = analyze_with_llm_api(payload.code, payload.base_inputs or {}, payload.api_key)
    if llm_res and "test_combinations" in llm_res:
        if "detected_language" not in llm_res:
            llm_res["detected_language"] = detect_programming_language(payload.code)
        if "detected_database" not in llm_res:
            llm_res["detected_database"] = detect_database_layer(payload.code)
        return llm_res

    return analyze_code_dynamically(payload.code, payload.base_inputs or {})