import React, { useState, useEffect } from 'react';
import {
  RefreshCw, Zap, Sparkles, FileText, Sun, Moon, ArrowRight,
  Code2, Video, Edit3, ShieldAlert, ListChecks, Lock, Mail, User,
  LogOut, History, FolderOpen, Cpu, Database, Clock
} from 'lucide-react';

const UNIVERSAL_SAMPLES = {
  auth_db: {
    label: 'Auth + Database (PHP/MySQL)',
    code: `<?php
$conn = new mysqli("localhost", "root", "", "portal_db");
if ($_SERVER["REQUEST_METHOD"] === "POST") {
    $full_name = $_POST['full_name'] ?? '';
    $email = $_POST['email'] ?? '';
    $password = $_POST['password'] ?? '';
    $stmt = $conn->prepare("SELECT id, full_name, password FROM users WHERE email = ?");
    $stmt->bind_param("s", $email);
    $stmt->execute();
    $user = $stmt->get_result()->fetch_assoc();
    if (!$user || $user['password'] !== $password) { die("Invalid credentials"); }
    echo "Authenticated: " . htmlspecialchars($user['full_name']);
}
?>
<form method="POST" action="/login.php">
  <input type="text" name="full_name" required placeholder="Full Name" />
  <input type="email" name="email" required placeholder="Email" />
  <input type="password" name="password" required placeholder="Password" />
  <button type="submit">Sign In</button>
</form>`
  },
  multistep_flow: {
    label: 'Multi-Step Flow (Step 1 ➔ Step 2)',
    code: `<form action="/step1">
  <h2>Step 1: Account & Selection</h2>
  <input type="text" name="applicant_name" required />
  <input type="email" name="email" required />
  <input type="number" name="quantity" min="1" max="20" required />
</form>
<form action="/step2">
  <h2>Step 2: Address & Verification</h2>
  <input type="text" name="street_address" required />
  <input type="text" name="city" required />
  <input type="text" name="postal_code" required />
</form>`
  },
  healthcare_api: {
    label: 'Hospital Intake (Python/FastAPI)',
    code: `from fastapi import FastAPI
app = FastAPI()

@app.post("/patients/register")
def register_patient(patient_name: str, cnic: str, age: int, blood_group: str):
    if age < 0 or age > 120:
        return {"error": "Invalid age"}
    return {"status": "Registered", "patient": patient_name}`
  }
};

export default function App() {
  const [darkMode, setDarkMode] = useState(true);

  const [token, setToken] = useState(() => localStorage.getItem('wf_token') || '');
  const [user, setUser] = useState(() => {
    try {
      return JSON.parse(localStorage.getItem('wf_user') || 'null');
    } catch {
      return null;
    }
  });
  const [authMode, setAuthMode] = useState('login');
  const [authName, setAuthName] = useState('');
  const [authEmail, setAuthEmail] = useState('');
  const [authPassword, setAuthPassword] = useState('');
  const [authLoading, setAuthLoading] = useState(false);
  const [authError, setAuthError] = useState('');

  const [activeTab, setActiveTab] = useState('copilot_studio');

  const [code, setCode] = useState('');
  const [apiKey, setApiKey] = useState('');

  const [analyzing, setAnalyzing] = useState(false);
  const [analysis, setAnalysis] = useState(null);
  const [baseInputs, setBaseInputs] = useState({});

  const [executing, setExecuting] = useState(false);
  const [runReport, setRunReport] = useState(null);
  const [activeStepIdx, setActiveStepIdx] = useState(0);
  const [savedRecords, setSavedRecords] = useState([]);
  const [loadingHistory, setLoadingHistory] = useState(false);

  const detectedLanguage = analysis?.detected_language || 'Auto-Detect Any Language';
  const detectedDatabase = analysis?.detected_database || null;

  const t = darkMode ? {
    bg: 'bg-[#0D0F0E] text-zinc-100',
    rail: 'bg-[#111412] border-zinc-800/80',
    header: 'bg-[#0D0F0E]/90 border-zinc-800/80',
    card: 'bg-[#141816] border-zinc-800/90 shadow-2xl',
    subCard: 'bg-[#0E110F] border-zinc-800/80',
    pillBg: 'bg-[#171B19] border-zinc-800 text-zinc-200',
    inputBg: 'bg-[#161A18] border-zinc-800 text-zinc-100 placeholder-zinc-500',
    textMuted: 'text-zinc-400',
    textHeading: 'text-white',
    secondaryBtn: 'bg-[#1C211E] hover:bg-[#242B27] text-zinc-200 border-zinc-800',
    accentText: 'text-[#65C435]',
    accentBadge: 'bg-[#65C435]/15 text-[#7CE047] border-[#65C435]/30',
    gridBg: 'bg-[radial-gradient(#1f2922_1px,transparent_1px)] [background-size:24px_24px]'
  } : {
    bg: 'bg-[#F8F9F8] text-zinc-900',
    rail: 'bg-white border-zinc-200/90',
    header: 'bg-white/90 border-zinc-200/80',
    card: 'bg-white border-zinc-200/90 shadow-[0_8px_30px_rgb(0,0,0,0.04)]',
    subCard: 'bg-[#F4F6F5] border-zinc-200/80',
    pillBg: 'bg-zinc-100 border-zinc-200/80 text-zinc-700',
    inputBg: 'bg-white border-zinc-200 text-zinc-900 placeholder-zinc-400 shadow-sm',
    textMuted: 'text-zinc-500',
    textHeading: 'text-zinc-950',
    secondaryBtn: 'bg-zinc-100 hover:bg-zinc-200/80 text-zinc-800 border-zinc-200',
    accentText: 'text-[#399918]',
    accentBadge: 'bg-[#399918]/10 text-[#2E7D12] border-[#399918]/25',
    gridBg: 'bg-[radial-gradient(#e4e7e5_1px,transparent_1px)] [background-size:24px_24px]'
  };

  const fetchUserRecords = async (authToken) => {
    if (!authToken) return;
    setLoadingHistory(true);
    try {
      const res = await fetch('http://127.0.0.1:8000/history/my-records', {
        headers: { Authorization: `Bearer ${authToken}` }
      });
      if (res.status === 401) {
        handleLogout();
        return;
      }
      if (res.ok) {
        const data = await res.json();
        setSavedRecords(data.records || []);
      }
    } catch {
      // Ignore network error on initial load
    } finally {
      setLoadingHistory(false);
    }
  };

  useEffect(() => {
    if (token) {
      fetchUserRecords(token);
    }
  }, [token]);

  const handleAuthSubmit = async (e) => {
    e.preventDefault();
    setAuthError('');
    setAuthLoading(true);

    const endpoint = authMode === 'signup' ? '/auth/signup' : '/auth/login';
    const payload = authMode === 'signup'
      ? { full_name: authName, email: authEmail, password: authPassword }
      : { email: authEmail, password: authPassword };

    try {
      const res = await fetch(`http://127.0.0.1:8000${endpoint}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      });
      const data = await res.json();
      if (!res.ok) {
        throw new Error(data.detail || 'Authentication failed');
      }

      localStorage.setItem('wf_token', data.token);
      localStorage.setItem('wf_user', JSON.stringify(data.user));
      setToken(data.token);
      setUser(data.user);
      setAuthPassword('');
    } catch (err) {
      setAuthError(err.message);
    } finally {
      setAuthLoading(false);
    }
  };

  const handleLogout = () => {
    localStorage.removeItem('wf_token');
    localStorage.removeItem('wf_user');
    setToken('');
    setUser(null);
    setAnalysis(null);
    setBaseInputs({});
    setRunReport(null);
    setSavedRecords([]);
    setActiveTab('copilot_studio');
  };

  if (!token || !user) {
    return (
      <div className={`min-h-screen flex flex-col justify-between transition-colors duration-300 font-sans ${t.bg} ${t.gridBg}`}>
        <header className="px-8 py-5 flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <div className="w-9 h-9 rounded-2xl bg-gradient-to-br from-[#65C435] to-[#399918] flex items-center justify-center text-white shadow-lg shadow-[#65C435]/25">
              <Zap className="w-4 h-4 fill-current" />
            </div>
            <span className={`text-xl font-bold tracking-tight ${t.textHeading}`}>WebForge</span>
            <span className={`px-2.5 py-0.5 rounded-full text-[10px] font-semibold border ${t.accentBadge}`}>
              Protected QA Workspace
            </span>
          </div>

          <button
            onClick={() => setDarkMode(!darkMode)}
            className={`w-10 h-10 rounded-full border flex items-center justify-center ${t.secondaryBtn}`}
            title="Toggle Light / Dark Theme"
          >
            {darkMode ? <Sun className="w-4 h-4 text-amber-300" /> : <Moon className="w-4 h-4 text-zinc-800" />}
          </button>
        </header>

        <main className="flex-1 flex items-center justify-center px-4 py-8">
          <div className={`w-full max-w-md p-8 rounded-[30px] border space-y-6 ${t.card}`}>
            <div className="space-y-1.5 text-center">
              <span className={`text-[10px] font-bold uppercase tracking-[0.18em] ${t.accentText}`}>
                AUTHENTICATED ACCESS ONLY
              </span>
              <h1 className={`text-2xl font-bold ${t.textHeading}`}>
                {authMode === 'login' ? 'Sign In to Your Workspace' : 'Create QA Engineer Account'}
              </h1>
              <p className={`text-xs ${t.textMuted}`}>
                {authMode === 'login'
                  ? 'Access your isolated LLM testing workspace and saved screen recordings.'
                  : 'Register to save your code analyses, test logs, and video recordings.'}
              </p>
            </div>

            <div className={`p-1 rounded-full border grid grid-cols-2 ${t.subCard}`}>
              <button
                type="button"
                onClick={() => { setAuthMode('login'); setAuthError(''); }}
                className={`py-2 rounded-full text-xs font-bold transition-all ${
                  authMode === 'login' ? 'bg-[#65C435] text-zinc-950 shadow-sm' : t.textMuted
                }`}
              >
                Sign In
              </button>
              <button
                type="button"
                onClick={() => { setAuthMode('signup'); setAuthError(''); }}
                className={`py-2 rounded-full text-xs font-bold transition-all ${
                  authMode === 'signup' ? 'bg-[#65C435] text-zinc-950 shadow-sm' : t.textMuted
                }`}
              >
                Create Account
              </button>
            </div>

            {authError && (
              <div className="p-3 rounded-2xl bg-rose-500/15 border border-rose-500/30 text-rose-400 text-xs text-center font-medium">
                {authError}
              </div>
            )}

            <form onSubmit={handleAuthSubmit} className="space-y-4">
              {authMode === 'signup' && (
                <div>
                  <label className={`block text-[11px] font-bold uppercase mb-1.5 ${t.textMuted}`}>Full Name</label>
                  <div className={`flex items-center rounded-2xl border px-3.5 py-2.5 ${t.inputBg}`}>
                    <User className={`w-4 h-4 mr-2.5 ${t.textMuted}`} />
                    <input
                      type="text"
                      required
                      value={authName}
                      onChange={(e) => setAuthName(e.target.value)}
                      placeholder="Muhammad Bilal Arif"
                      className="flex-1 bg-transparent text-xs focus:outline-none"
                    />
                  </div>
                </div>
              )}

              <div>
                <label className={`block text-[11px] font-bold uppercase mb-1.5 ${t.textMuted}`}>Email Address</label>
                <div className={`flex items-center rounded-2xl border px-3.5 py-2.5 ${t.inputBg}`}>
                  <Mail className={`w-4 h-4 mr-2.5 ${t.textMuted}`} />
                  <input
                    type="email"
                    required
                    value={authEmail}
                    onChange={(e) => setAuthEmail(e.target.value)}
                    placeholder="engineer@webforge.io"
                    className="flex-1 bg-transparent text-xs focus:outline-none"
                  />
                </div>
              </div>

              <div>
                <label className={`block text-[11px] font-bold uppercase mb-1.5 ${t.textMuted}`}>Password</label>
                <div className={`flex items-center rounded-2xl border px-3.5 py-2.5 ${t.inputBg}`}>
                  <Lock className={`w-4 h-4 mr-2.5 ${t.textMuted}`} />
                  <input
                    type="password"
                    required
                    minLength={6}
                    value={authPassword}
                    onChange={(e) => setAuthPassword(e.target.value)}
                    placeholder="Minimum 6 characters"
                    className="flex-1 bg-transparent text-xs focus:outline-none"
                  />
                </div>
              </div>

              <button
                type="submit"
                disabled={authLoading}
                className="w-full py-3.5 rounded-full bg-[#3E9C1C] hover:bg-[#49B322] text-white text-xs font-bold flex items-center justify-center gap-2 shadow-lg shadow-[#3E9C1C]/25 transition-all"
              >
                {authLoading ? <RefreshCw className="w-4 h-4 animate-spin" /> : <ArrowRight className="w-4 h-4" />}
                <span>{authMode === 'login' ? 'Enter Personal Workspace' : 'Register & Open Workspace'}</span>
              </button>
            </form>
          </div>
        </main>

        <footer className={`py-4 text-center text-[11px] ${t.textMuted}`}>
          WebForge Autonomous QA Platform • Isolated User Sessions &amp; Persistent Audit Logs
        </footer>
      </div>
    );
  }

  const handleCodeChange = (newCode) => {
    setCode(newCode);
    if (analysis) {
      setAnalysis(null);
      setBaseInputs({});
      setRunReport(null);
    }
  };

  const handleAnalyzeCode = async (useOverrides = false) => {
    if (!code.trim()) {
      alert('Please paste your source code first.');
      return;
    }
    setAnalyzing(true);
    try {
      const res = await fetch('http://127.0.0.1:8000/ai/analyze-code', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`
        },
        body: JSON.stringify({
          code,
          base_inputs: useOverrides ? baseInputs : {},
          api_key: apiKey.trim() || null
        })
      });
      if (!res.ok) {
        const errData = await res.json().catch(() => ({}));
        throw new Error(errData.detail || `Server returned ${res.status}`);
      }
      const data = await res.json();
      setAnalysis(data);

      const freshMap = {};
      (data.inputs_identified || []).forEach(inp => {
        freshMap[inp.name] = inp.base_value;
      });
      setBaseInputs(freshMap);
    } catch (err) {
      alert(err.message);
    } finally {
      setAnalyzing(false);
    }
  };

  const handleRunAndRecordAll = async () => {
    if (!analysis?.test_combinations?.length) return;
    setExecuting(true);
    setRunReport(null);
    setActiveStepIdx(0);

    try {
      const res = await fetch('http://127.0.0.1:8000/runs/execute-combinations', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`
        },
        body: JSON.stringify({
          technology: detectedLanguage,
          detected_database: detectedDatabase,
          code,
          inputs_identified: analysis.inputs_identified,
          combinations: analysis.test_combinations
        })
      });
      if (!res.ok) {
        const errText = await res.text();
        throw new Error(`Backend status ${res.status}: ${errText}`);
      }
      const data = await res.json();
      setRunReport(data);

      await fetchUserRecords(token);
      setActiveTab('screen_recording');
    } catch (err) {
      alert('Screen Recording Error: ' + err.message);
    } finally {
      setExecuting(false);
    }
  };

  const handleLoadSavedRecord = (rec) => {
    setCode(rec.code_snippet);
    setRunReport({
      technology: rec.technology,
      duration_seconds: rec.duration_seconds,
      total_combinations: rec.total_combinations,
      passed_count: rec.passed_count,
      video_base64: rec.video_base64,
      step_logs: rec.step_logs
    });
    setActiveStepIdx(0);
    setActiveTab('screen_recording');
  };

  const handleDownloadPdf = () => {
    const activeReport = runReport || (savedRecords.length > 0 ? savedRecords[0] : null);
    if (!activeReport) {
      alert('Run at least one test suite first to generate your PDF report.');
      return;
    }

    const html = `
      <!DOCTYPE html>
      <html><head><title>WebForge QA Evidence Report — ${user.full_name}</title></head>
      <body style="font-family:sans-serif;padding:28px;color:#0f172a;">
        <h1>WebForge Universal Full-Stack QA Report (${activeReport.technology})</h1>
        <p><strong>Authenticated QA Engineer:</strong> ${user.full_name} (${user.email})</p>
        <p>Executed ${activeReport.total_combinations} Unit, Database &amp; Integration Test Events in ${activeReport.duration_seconds}s total</p>
        ${(activeReport.step_logs || []).map(st => `
          <div style="border:1px solid #cbd5e1;border-radius:12px;padding:14px;margin-top:16px;page-break-inside:avoid;">
            <div style="font-weight:700;font-size:14px;">Event ${st.step_index}: ${st.title} [${st.polarity}] — ${st.status} (Duration: ${st.event_duration_s ?? '-'}s)</div>
            <p style="font-size:12px;color:#334155;"><strong>QA Co-Pilot Narration:</strong> ${st.copilot_narration}</p>
            ${st.screenshot ? `<img src="data:image/jpeg;base64,${st.screenshot}" style="max-width:100%;max-height:320px;border-radius:8px;border:1px solid #cbd5e1;" />` : ''}
          </div>
        `).join('')}
        <script>window.onload = () => setTimeout(() => window.print(), 400);</script>
      </body></html>
    `;
    const win = window.open('', '_blank', 'width=1024,height=800');
    if (win) {
      win.document.write(html);
      win.document.close();
    }
  };

  const navItems = [
    { id: 'copilot_studio', label: '1. Code & LLM Analysis', icon: Code2 },
    { id: 'screen_recording', label: '2. Screen Recording & Narration', icon: Video },
    { id: 'test_log', label: '3. Step-by-Step Test Log', icon: ListChecks },
    { id: 'saved_history', label: '4. My Saved History', icon: History }
  ];

  const activeLog = runReport?.step_logs?.[activeStepIdx];
  const initials = (user.full_name || 'QA').split(' ').map(w => w[0]).join('').slice(0, 2).toUpperCase();

  return (
    <div className={`min-h-screen flex transition-colors duration-300 font-sans ${t.bg}`}>
      <aside className={`w-16 md:w-20 border-r flex flex-col items-center py-6 justify-between sticky top-0 h-screen z-50 ${t.rail}`}>
        <div className="flex flex-col items-center gap-6">
          <button
            onClick={() => setActiveTab('copilot_studio')}
            className="w-10 h-10 rounded-2xl bg-gradient-to-br from-[#65C435] to-[#399918] flex items-center justify-center text-white shadow-lg shadow-[#65C435]/25"
            title="WebForge QA Co-Pilot"
          >
            <Zap className="w-5 h-5 fill-current" />
          </button>

          <div className={`w-6 h-[1px] ${darkMode ? 'bg-zinc-800' : 'bg-zinc-200'}`} />

          <nav className="flex flex-col items-center gap-3">
            {navItems.map((item) => {
              const Icon = item.icon;
              const isActive = activeTab === item.id;
              return (
                <button
                  key={item.id}
                  onClick={() => setActiveTab(item.id)}
                  title={item.label}
                  className={`relative w-11 h-11 rounded-2xl flex items-center justify-center transition-all ${
                    isActive ? 'bg-[#65C435] text-zinc-950 shadow-md shadow-[#65C435]/20' : `${t.textMuted} hover:bg-zinc-500/10`
                  }`}
                >
                  <Icon className="w-5 h-5 stroke-[1.9]" />
                  {item.id === 'saved_history' && savedRecords.length > 0 && (
                    <span className="absolute top-2 right-2 w-2 h-2 rounded-full bg-[#65C435]" />
                  )}
                </button>
              );
            })}
          </nav>
        </div>

        <div className="flex flex-col items-center gap-2">
          <div
            className={`w-10 h-10 rounded-full border flex items-center justify-center text-xs font-bold ${t.pillBg}`}
            title={`${user.full_name} (${user.email})`}
          >
            {initials}
          </div>
          <button
            onClick={handleLogout}
            className="p-2 rounded-full text-zinc-400 hover:text-rose-500 transition-colors"
            title="Sign Out"
          >
            <LogOut className="w-4 h-4" />
          </button>
        </div>
      </aside>

      <div className="flex-1 flex flex-col min-w-0">
        <header className={`sticky top-0 z-40 border-b backdrop-blur-xl px-6 md:px-10 py-3.5 flex flex-wrap items-center justify-between gap-4 ${t.header}`}>
          <div className="flex items-center gap-2.5">
            <span className={`text-xl font-bold tracking-tight ${t.textHeading}`}>WebForge</span>
            <span className={`hidden sm:inline-flex items-center px-2.5 py-0.5 rounded-full text-[10px] font-semibold border ${t.accentBadge}`}>
              {user.full_name}&apos;s Workspace
            </span>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <div className={`px-3.5 py-1.5 rounded-full border flex items-center gap-2 text-xs font-semibold ${t.pillBg}`}>
              <Cpu className="w-3.5 h-3.5 text-[#65C435]" />
              <span>Code:</span>
              <span className={t.accentText}>{detectedLanguage}</span>
            </div>

            {detectedDatabase && (
              <div className="px-3.5 py-1.5 rounded-full border border-purple-500/30 bg-purple-500/15 text-purple-300 flex items-center gap-1.5 text-xs font-semibold">
                <Database className="w-3.5 h-3.5" />
                <span>DB: {detectedDatabase}</span>
              </div>
            )}
          </div>

          <div className="flex items-center gap-2.5">
            <button
              onClick={() => setActiveTab('saved_history')}
              className={`px-3.5 py-2 rounded-full text-xs font-semibold border flex items-center gap-1.5 ${t.secondaryBtn}`}
            >
              <History className="w-3.5 h-3.5 text-[#65C435]" />
              <span>Saved Runs ({savedRecords.length})</span>
            </button>

            <button
              onClick={handleDownloadPdf}
              className="px-4 py-2 rounded-full bg-[#3E9C1C] hover:bg-[#49B322] text-white text-xs font-semibold flex items-center gap-1.5 shadow-sm transition-all"
              title="Export Full Test & Screenshot Report as PDF"
            >
              <FileText className="w-3.5 h-3.5" />
              <span>Export PDF</span>
            </button>

            <button
              onClick={() => setDarkMode(!darkMode)}
              className={`w-10 h-10 rounded-full border flex items-center justify-center ${t.secondaryBtn}`}
              title="Toggle Light / Dark Theme"
            >
              {darkMode ? <Sun className="w-4 h-4 text-amber-300" /> : <Moon className="w-4 h-4 text-zinc-800" />}
            </button>
          </div>
        </header>

        <main className={`flex-1 px-6 md:px-12 py-8 max-w-7xl w-full mx-auto space-y-8 ${t.gridBg}`}>
          {activeTab === 'copilot_studio' && (
            <div className="space-y-8">
              <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-start">
                <div className={`lg:col-span-7 p-6 rounded-[28px] border space-y-4 ${t.card}`}>
                  <div className="flex flex-wrap justify-between items-center gap-3">
                    <div>
                      <span className={`text-[10px] font-bold uppercase tracking-widest ${t.accentText}`}>
                        UNIVERSAL FULL-STACK QA ENGINE
                      </span>
                      <h2 className={`text-xl font-bold mt-0.5 ${t.textHeading}`}>
                        Paste Any Source Code (Frontend, Backend, Multi-Step, or DB)
                      </h2>
                    </div>

                    <div className="flex flex-wrap items-center gap-2">
                      {Object.entries(UNIVERSAL_SAMPLES).map(([key, sample]) => (
                        <button
                          key={key}
                          onClick={() => {
                            setCode(sample.code);
                            setAnalysis(null);
                            setBaseInputs({});
                          }}
                          className={`px-3 py-1.5 rounded-full text-xs font-semibold border ${t.secondaryBtn}`}
                        >
                          {sample.label}
                        </button>
                      ))}
                      <button
                        onClick={() => {
                          setCode('');
                          setAnalysis(null);
                          setBaseInputs({});
                        }}
                        className={`px-3 py-1.5 rounded-full text-xs font-semibold border ${t.secondaryBtn}`}
                      >
                        Clear
                      </button>
                    </div>
                  </div>

                  <textarea
                    rows={14}
                    value={code}
                    onChange={(e) => handleCodeChange(e.target.value)}
                    placeholder="Paste any website or backend code (React, PHP, Python, Node.js, Java, C#, HTML/JS — single-step, multi-step, or database-connected)..."
                    className={`w-full rounded-2xl border p-4 font-mono text-xs leading-relaxed focus:outline-none focus:ring-2 focus:ring-[#65C435]/40 ${t.subCard}`}
                  />

                  <div className="flex flex-wrap items-center justify-between gap-3">
                    <input
                      type="password"
                      value={apiKey}
                      onChange={(e) => setApiKey(e.target.value)}
                      placeholder="Optional OpenAI (sk-...) or Gemini (AIza...) API Key"
                      className={`flex-1 min-w-[230px] rounded-full border px-4 py-2.5 text-xs font-mono ${t.inputBg}`}
                    />

                    <button
                      onClick={() => handleAnalyzeCode(false)}
                      disabled={analyzing}
                      className="px-6 py-3 rounded-full bg-[#3E9C1C] hover:bg-[#49B322] text-white text-xs font-semibold flex items-center gap-2 shadow-lg shadow-[#3E9C1C]/25"
                    >
                      {analyzing ? <RefreshCw className="w-4 h-4 animate-spin" /> : <Sparkles className="w-4 h-4" />}
                      <span>{analyzing ? 'Analyzing Schema & Generating Tests...' : 'Analyze Code & Generate Tests'}</span>
                    </button>
                  </div>
                </div>

                <div className="lg:col-span-5 space-y-6">
                  {!analysis ? (
                    <div className={`p-7 rounded-[28px] border space-y-4 ${t.card}`}>
                      <span className={`text-[10px] font-bold uppercase tracking-widest ${t.accentText}`}>
                        UNIVERSAL QA EXECUTION PIPELINE
                      </span>
                      <h3 className={`text-lg font-bold ${t.textHeading}`}>Unit Testing ➔ Dynamic DB ➔ Integration</h3>
                      <ul className={`space-y-2.5 text-xs leading-relaxed ${t.textMuted}`}>
                        <li><strong>1. Schema &amp; Step Inference:</strong> Automatically detects programming language, multi-step forms/handlers, and any database layer without hardcoded domain assumptions.</li>
                        <li><strong>2. Stage 1 — Unit Testing:</strong> Isolates each parameter with boundary, format, and null/empty guards.</li>
                        <li><strong>3. Stage 2 — Dynamic DB Write &amp; Fetch:</strong> When database queries are detected, persists a dynamic row, fetches it back, and tests duplicate/conflicting keys &amp; query injection.</li>
                        <li><strong>4. Stage 3 — Human-Paced Recording &amp; Timing:</strong> Types inputs at a readable pace, tracks per-event execution time, and saves video evidence.</li>
                      </ul>
                    </div>
                  ) : (
                    <>
                      <div className={`p-6 rounded-[28px] border space-y-3 ${t.card}`}>
                        <div className="flex flex-wrap items-center gap-2">
                          <span className="px-3 py-1 rounded-full text-[11px] font-bold bg-sky-500/15 text-sky-400 border border-sky-500/30">
                            Code: {analysis.detected_language}
                          </span>
                          {analysis.detected_database && (
                            <span className="px-3 py-1 rounded-full text-[11px] font-bold bg-purple-500/15 text-purple-300 border border-purple-500/30">
                              DB: {analysis.detected_database}
                            </span>
                          )}
                        </div>
                        <h3 className={`text-xs font-bold uppercase tracking-wider flex items-center gap-2 ${t.textHeading}`}>
                          <ShieldAlert className="w-4 h-4 text-amber-400" />
                          Code &amp; Flow Risks ({analysis.issues_found?.length || 0})
                        </h3>
                        <div className="space-y-2.5">
                          {(analysis.issues_found || []).map((iss, idx) => (
                            <div key={idx} className={`p-3.5 rounded-2xl border space-y-1 ${t.subCard}`}>
                              <div className="flex justify-between items-center">
                                <span className="text-xs font-bold">{iss.title}</span>
                                <span className="px-2 py-0.5 rounded-full bg-amber-500/15 text-amber-400 text-[10px] font-bold">
                                  {iss.severity}
                                </span>
                              </div>
                              <p className={`text-[11px] leading-relaxed ${t.textMuted}`}>{iss.detail}</p>
                            </div>
                          ))}
                        </div>
                      </div>

                      {analysis.inputs_identified?.length > 0 && (
                        <div className={`p-6 rounded-[28px] border space-y-3 ${t.card}`}>
                          <div className="flex justify-between items-center">
                            <h3 className={`text-xs font-bold uppercase tracking-wider ${t.textHeading}`}>
                              Extracted Inputs by Step (Editable)
                            </h3>
                            <button
                              onClick={() => handleAnalyzeCode(true)}
                              className={`px-3 py-1 rounded-full text-[11px] font-semibold border flex items-center gap-1 ${t.secondaryBtn}`}
                            >
                              <Edit3 className="w-3 h-3" /> Recalculate Tests
                            </button>
                          </div>

                          <div className="space-y-2.5">
                            {analysis.inputs_identified.map((inp, idx) => (
                              <div key={idx} className={`p-3 rounded-2xl border flex items-center justify-between gap-2 ${t.subCard}`}>
                                <div className="min-w-0">
                                  <div className="text-xs font-mono font-bold truncate">{inp.name}</div>
                                  <div className="text-[10px] text-[#65C435] font-semibold">{inp.page_title || `Step ${inp.page_step || 1}`}</div>
                                </div>
                                <input
                                  type="text"
                                  value={baseInputs[inp.name] ?? inp.base_value}
                                  onChange={(e) => setBaseInputs({ ...baseInputs, [inp.name]: e.target.value })}
                                  className={`flex-1 max-w-[200px] rounded-xl border px-3 py-1.5 text-xs font-mono ${t.inputBg}`}
                                />
                              </div>
                            ))}
                          </div>
                        </div>
                      )}
                    </>
                  )}
                </div>
              </div>

              {analysis?.test_combinations?.length > 0 && (
                <section className={`p-7 rounded-[28px] border space-y-5 ${t.card}`}>
                  <div className="flex flex-wrap justify-between items-center gap-4">
                    <div>
                      <span className={`text-[10px] font-bold uppercase tracking-widest ${t.accentText}`}>
                        UNIT TESTING ➔ DYNAMIC DB ➔ FLOW INTEGRATION
                      </span>
                      <h3 className={`text-xl font-bold mt-0.5 ${t.textHeading}`}>
                        Generated Test Cases ({analysis.test_combinations.length})
                      </h3>
                    </div>

                    <button
                      onClick={handleRunAndRecordAll}
                      disabled={executing}
                      className="px-7 py-3.5 rounded-full bg-gradient-to-r from-[#52B728] to-[#8CE03F] hover:brightness-105 text-zinc-950 text-xs font-bold flex items-center gap-2 shadow-lg shadow-[#65C435]/25"
                    >
                      {executing ? <RefreshCw className="w-4 h-4 animate-spin" /> : <Video className="w-4 h-4" />}
                      <span>{executing ? 'Recording Human-Paced Execution...' : 'Run, Screen-Record & Save to Account'}</span>
                      <ArrowRight className="w-4 h-4" />
                    </button>
                  </div>

                  <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                    {analysis.test_combinations.map((comb) => {
                      const isPos = comb.polarity === '+ve';
                      const phaseLower = (comb.test_phase || '').toLowerCase();
                      const phaseStyle = phaseLower.includes('database')
                        ? 'bg-purple-500/15 text-purple-300'
                        : phaseLower.includes('integration')
                          ? 'bg-sky-500/15 text-sky-400'
                          : 'bg-amber-500/15 text-amber-400';

                      return (
                        <div key={comb.id} className={`p-5 rounded-2xl border space-y-2.5 ${t.subCard}`}>
                          <div className="flex flex-wrap justify-between items-center gap-1.5">
                            <span className={`px-2.5 py-0.5 rounded-full text-[10px] font-bold ${phaseStyle}`}>
                              {comb.test_phase || 'Unit Testing'}
                            </span>
                            <span className={`px-2.5 py-0.5 rounded-full text-[10px] font-bold ${
                              isPos ? 'bg-emerald-500/15 text-emerald-400' : 'bg-rose-500/15 text-rose-400'
                            }`}>
                              {comb.polarity} • {comb.id}
                            </span>
                          </div>
                          <h4 className={`text-sm font-bold ${t.textHeading}`}>{comb.title}</h4>
                          <p className={`text-[11px] leading-relaxed ${t.textMuted}`}>{comb.narration_goal}</p>
                          <div className={`p-2.5 rounded-xl border font-mono text-[11px] space-y-1 ${t.card}`}>
                            {Object.entries(comb.inputs || {}).map(([k, v]) => (
                              <div key={k} className="truncate">
                                <span className={t.textMuted}>{k}:</span>{' '}
                                <span className={isPos ? 'text-emerald-400' : 'text-rose-400'}>
                                  {v === '' ? '<EMPTY>' : v}
                                </span>
                              </div>
                            ))}
                          </div>
                        </div>
                      );
                    })}
                  </div>
                </section>
              )}
            </div>
          )}

          {activeTab === 'screen_recording' && (
            <div className="space-y-6">
              {!runReport ? (
                <div className={`p-16 text-center rounded-[28px] border space-y-3 ${t.card}`}>
                  <Video className={`w-12 h-12 mx-auto ${t.textMuted}`} />
                  <h3 className={`text-lg font-bold ${t.textHeading}`}>No Active Screen Recording</h3>
                  <p className={`text-xs ${t.textMuted}`}>Analyze your code and run the suite, or load a previous recording from My Saved History.</p>
                </div>
              ) : (
                <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
                  <div className={`lg:col-span-7 p-6 rounded-[28px] border space-y-4 ${t.card}`}>
                    <div className="flex justify-between items-center">
                      <span className={`text-xs font-mono font-bold uppercase ${t.accentText}`}>
                        ● Total Suite Duration: {runReport.duration_seconds}s
                      </span>
                      <span className={`text-xs font-semibold ${t.textMuted}`}>
                        {runReport.passed_count} / {runReport.total_combinations} Passed
                      </span>
                    </div>

                    {runReport.video_base64 && (
                      <video
                        controls
                        autoPlay
                        loop
                        src={`data:video/webm;base64,${runReport.video_base64}`}
                        className="w-full rounded-2xl border border-zinc-800 bg-black max-h-[460px]"
                      />
                    )}

                    {activeLog && (
                      <div className={`p-4 rounded-2xl border space-y-1.5 ${t.subCard}`}>
                        <div className="flex justify-between items-center">
                          <span className={`text-[10px] font-bold uppercase tracking-wider ${t.accentText}`}>
                            Selected Event Narration (Event #{activeLog.step_index})
                          </span>
                          {activeLog.event_duration_s !== undefined && (
                            <span className="px-2.5 py-0.5 rounded-full bg-sky-500/15 text-sky-400 text-[10px] font-mono font-bold flex items-center gap-1">
                              <Clock className="w-3 h-3" /> {Number(activeLog.event_duration_s).toFixed(2)}s
                            </span>
                          )}
                        </div>
                        <p className="text-xs leading-relaxed">{activeLog.copilot_narration}</p>
                      </div>
                    )}
                  </div>

                  <div className={`lg:col-span-5 p-6 rounded-[28px] border space-y-4 ${t.card}`}>
                    <h3 className={`text-sm font-bold uppercase tracking-wider ${t.textHeading}`}>
                      QA Co-Pilot Step-by-Step Narration &amp; Timing
                    </h3>

                    <div className="space-y-3 max-h-[540px] overflow-y-auto pr-1">
                      {runReport.step_logs.map((st, idx) => (
                        <div
                          key={st.comb_id}
                          onClick={() => setActiveStepIdx(idx)}
                          className={`p-4 rounded-2xl border cursor-pointer transition-all space-y-1.5 ${
                            activeStepIdx === idx ? 'ring-2 ring-[#65C435] bg-[#65C435]/10 border-transparent' : t.subCard
                          }`}
                        >
                          <div className="flex flex-wrap justify-between items-center gap-1.5 text-xs">
                            <span className="font-bold">Event {st.step_index}: {st.title}</span>
                            <div className="flex items-center gap-1.5">
                              {st.event_duration_s !== undefined && (
                                <span className="px-2 py-0.5 rounded-full bg-sky-500/15 text-sky-400 text-[10px] font-mono font-bold">
                                  {Number(st.event_duration_s).toFixed(2)}s
                                </span>
                              )}
                              <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${
                                st.status === 'PASS' ? 'bg-emerald-500/15 text-emerald-400' : 'bg-rose-500/15 text-rose-400'
                              }`}>
                                {st.status}
                              </span>
                            </div>
                          </div>
                          <p className={`text-[11px] leading-relaxed ${t.textMuted}`}>
                            {st.copilot_narration}
                          </p>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
              )}
            </div>
          )}

          {activeTab === 'test_log' && (
            <section className={`p-7 rounded-[28px] border space-y-4 ${t.card}`}>
              <div className="flex flex-wrap justify-between items-center gap-2">
                <h2 className={`text-xl font-bold ${t.textHeading}`}>Unit, Database &amp; Integration Execution Log</h2>
                {runReport && (
                  <span className="px-3 py-1 rounded-full bg-sky-500/15 text-sky-400 text-xs font-mono font-bold">
                    Total Suite Time: {runReport.duration_seconds}s
                  </span>
                )}
              </div>
              {!runReport ? (
                <p className={`text-xs ${t.textMuted}`}>No test cases executed yet.</p>
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs">
                    <thead className={`uppercase text-[10px] border-b ${darkMode ? 'border-zinc-800 text-zinc-400' : 'border-zinc-200 text-zinc-500'}`}>
                      <tr>
                        <th className="py-3 px-3">Event</th>
                        <th className="py-3 px-3">Stage</th>
                        <th className="py-3 px-3">Polarity</th>
                        <th className="py-3 px-3">Event Time</th>
                        <th className="py-3 px-3">Method</th>
                        <th className="py-3 px-3">Inputs Tried</th>
                        <th className="py-3 px-3">Observed Output</th>
                        <th className="py-3 px-3">Verdict</th>
                      </tr>
                    </thead>
                    <tbody className={`divide-y ${darkMode ? 'divide-zinc-800/60' : 'divide-zinc-200/70'}`}>
                      {runReport.step_logs.map((st) => (
                        <tr key={st.comb_id}>
                          <td className="py-3 px-3 font-bold">#{st.step_index}</td>
                          <td className="py-3 px-3 font-semibold">{st.test_phase}</td>
                          <td className="py-3 px-3 font-mono">{st.polarity}</td>
                          <td className="py-3 px-3 font-mono text-sky-400 font-bold">
                            {st.event_duration_s !== undefined ? `${Number(st.event_duration_s).toFixed(2)}s` : '-'}
                          </td>
                          <td className="py-3 px-3">{st.method}</td>
                          <td className="py-3 px-3 font-mono text-[11px]">{JSON.stringify(st.inputs_tried)}</td>
                          <td className={`py-3 px-3 ${t.textMuted}`}>{st.observed_result}</td>
                          <td className="py-3 px-3 font-bold text-[#65C435]">{st.status}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </section>
          )}

          {activeTab === 'saved_history' && (
            <section className={`p-7 rounded-[28px] border space-y-5 ${t.card}`}>
              <div className="flex flex-wrap justify-between items-center gap-3">
                <div>
                  <span className={`text-[10px] font-bold uppercase tracking-widest ${t.accentText}`}>
                    PERSISTENT DATABASE RECORDS • {user.email}
                  </span>
                  <h2 className={`text-xl font-bold mt-0.5 ${t.textHeading}`}>
                    Saved QA Runs &amp; Screen Recordings ({savedRecords.length})
                  </h2>
                </div>
                <button
                  onClick={() => fetchUserRecords(token)}
                  className={`px-4 py-2 rounded-full text-xs font-semibold border flex items-center gap-1.5 ${t.secondaryBtn}`}
                >
                  <RefreshCw className={`w-3.5 h-3.5 ${loadingHistory ? 'animate-spin' : ''}`} />
                  <span>Refresh Records</span>
                </button>
              </div>

              {savedRecords.length === 0 ? (
                <div className={`p-12 text-center rounded-2xl border ${t.subCard}`}>
                  <p className={`text-xs ${t.textMuted}`}>
                    No saved runs yet for <strong>{user.full_name}</strong>. Execute any code analysis to automatically save your logs and screen recordings here.
                  </p>
                </div>
              ) : (
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  {savedRecords.map((rec) => (
                    <div key={rec.id} className={`p-5 rounded-2xl border flex flex-col justify-between space-y-4 ${t.subCard}`}>
                      <div className="space-y-2">
                        <div className="flex justify-between items-center">
                          <span className={`px-2.5 py-0.5 rounded-full text-[10px] font-bold border ${t.accentBadge}`}>
                            {rec.technology}
                          </span>
                          <span className={`text-[11px] font-mono ${t.textMuted}`}>{rec.created_at} • {rec.duration_seconds}s</span>
                        </div>
                        <h3 className={`text-sm font-bold ${t.textHeading}`}>
                          Record {rec.id} — {rec.passed_count}/{rec.total_combinations} Test Cases Passed
                        </h3>
                        <pre className={`p-2.5 rounded-xl border font-mono text-[10px] truncate ${t.card}`}>
                          {rec.code_snippet.slice(0, 120)}...
                        </pre>
                      </div>

                      <button
                        onClick={() => handleLoadSavedRecord(rec)}
                        className="w-full py-2.5 rounded-full bg-[#3E9C1C] hover:bg-[#49B322] text-white text-xs font-semibold flex items-center justify-center gap-2"
                      >
                        <FolderOpen className="w-3.5 h-3.5" />
                        <span>Open Saved Video &amp; Narration Logs</span>
                      </button>
                    </div>
                  ))}
                </div>
              )}
            </section>
          )}
        </main>
      </div>
    </div>
  );
}