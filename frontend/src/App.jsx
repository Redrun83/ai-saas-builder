import { useEffect, useState, useRef } from "react";
import axios from "axios";
import { Shield, BarChart3, LogOut, Menu, X, Upload, CheckCircle, AlertCircle, FileText, User, Settings, Sun, Moon, ChevronDown } from "lucide-react";

const API_BASE = "http://localhost:8000";

function App() {
  const [token, setToken] = useState(null);
  const [loading, setLoading] = useState(true);
  const [theme, setTheme] = useState(() => localStorage.getItem('theme') || 'light');

  useEffect(() => {
    const root = document.documentElement;
    if (theme === 'dark') root.classList.add('dark'); else root.classList.remove('dark');
    localStorage.setItem('theme', theme);
  }, [theme]);

  useEffect(() => {
    const storedToken = localStorage.getItem("token");
    setToken(storedToken);
    setLoading(false);
  }, []);

  if (loading) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-blue-900 to-blue-700 flex items-center justify-center">
        <div className="text-center">
          <Shield className="h-16 w-16 text-white mx-auto animate-pulse" />
          <p className="mt-4 text-white text-lg">Loading...</p>
        </div>
      </div>
    );
  }

  if (!token) {
    return <Login onLogin={(t) => { localStorage.setItem("token", t); setToken(t); }} />;
  }

  return <Dashboard token={token} theme={theme} setTheme={setTheme} onLogout={() => { localStorage.removeItem("token"); setToken(null); }} />;
}

function Login({ onLogin }) {
  const [email, setEmail] = useState("admin@example.com");
  const [password, setPassword] = useState("password123");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const handleLogin = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError("");
    try {
      const res = await axios.post(
        `${API_BASE}/auth/jwt/login`,
        new URLSearchParams({ username: email, password }),
        { headers: { "Content-Type": "application/x-www-form-urlencoded" } }
      );
      onLogin(res.data.access_token);
    } catch (err) {
      setError(err.response?.data?.detail || "Login failed");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-900 via-blue-800 to-indigo-900 flex items-center justify-center p-4">
      <div className="w-full max-w-md">
        <div className="bg-white rounded-2xl shadow-2xl p-8 space-y-8">
          <div className="text-center space-y-3">
            <div className="flex justify-center">
              <div className="bg-gradient-to-br from-blue-600 to-indigo-600 p-4 rounded-xl">
                <Shield className="h-8 w-8 text-white" />
              </div>
            </div>
            <h1 className="text-3xl font-bold text-gray-900">Compliance Copilot</h1>
            <p className="text-gray-500">AI-powered NIS2 compliance management</p>
          </div>

          <form onSubmit={handleLogin} className="space-y-4">
            <div>
              <label className="block text-sm font-semibold text-gray-700 mb-2">Email Address</label>
              <input
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="w-full px-4 py-3 border-2 border-gray-200 rounded-lg focus:outline-none focus:border-blue-500 transition-colors"
                placeholder="your@email.com"
              />
            </div>
            <div>
              <label className="block text-sm font-semibold text-gray-700 mb-2">Password</label>
              <input
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="w-full px-4 py-3 border-2 border-gray-200 rounded-lg focus:outline-none focus:border-blue-500 transition-colors"
                placeholder="••••••••"
              />
            </div>

            {error && (
              <div className="p-4 bg-red-50 border-l-4 border-red-500 rounded">
                <p className="text-red-700 text-sm font-medium">{error}</p>
              </div>
            )}

            <button
              type="submit"
              disabled={loading}
              className="w-full py-3 px-4 bg-gradient-to-r from-blue-600 to-indigo-600 text-white font-semibold rounded-lg hover:shadow-lg hover:from-blue-700 hover:to-indigo-700 transition-all disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {loading ? "Signing in..." : "Sign In"}
            </button>
          </form>

          <div className="pt-4 border-t border-gray-200">
            <p className="text-xs text-gray-500 text-center">Demo credentials are pre-filled</p>
          </div>
        </div>
      </div>
    </div>
  );
}

function RegulationPicker({ value = "NIS2", onChange, options }) {
  const regs = options && options.length ? options : [
    { code: "NIS2", label: "NIS2" },
    { code: "GDPR", label: "GDPR" },
    { code: "DORA", label: "DORA" },
  ];
  return (
    <div className="inline-flex bg-gray-100 rounded-lg p-1">
      {regs.map((r) => (
        <button
          key={r.code}
          onClick={() => onChange && onChange(r.code)}
          className={`px-3 py-2 text-sm font-semibold rounded-md transition-colors ${
            value === r.code ? "bg-white text-gray-900 shadow" : "text-gray-600 hover:text-gray-900"
          }`}
        >
          {r.label}
        </button>
      ))}
    </div>
  );
}

function Dashboard({ token, onLogout, theme, setTheme }) {
  const getUserEmail = () => {
    try {
      const payload = JSON.parse(atob(token.split('.')[1]));
      return payload.sub || 'user@example.com';
    } catch {
      return 'user@example.com';
    }
  };
  const userEmail = getUserEmail();
  const userName = userEmail.split('@')[0];
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [regulation, setRegulation] = useState("NIS2");
  const [controls, setControls] = useState([]);
  const [controlsQuery, setControlsQuery] = useState("");
  const [score, setScore] = useState(null);
  const [report, setReport] = useState("");
  const [selectedControlId, setSelectedControlId] = useState("");
  const [file, setFile] = useState(null);
  const [analysisResult, setAnalysisResult] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [activeTab, setActiveTab] = useState("overview");
  const [regulations, setRegulations] = useState([
    { code: "NIS2", label: "NIS2" },
    { code: "GDPR", label: "GDPR" },
    { code: "DORA", label: "DORA" },
  ]);
  const [risks, setRisks] = useState([]);
  const [vendors, setVendors] = useState([]);
  const [lastRefreshed, setLastRefreshed] = useState("");
  const [profileOpen, setProfileOpen] = useState(false);
  const profileRef = useRef(null);

  // Close profile dropdown on outside click
  useEffect(() => {
    const handler = (e) => {
      if (profileOpen && profileRef.current && !profileRef.current.contains(e.target)) {
        setProfileOpen(false);
      }
    };
    document.addEventListener('mousedown', handler);
    return () => document.removeEventListener('mousedown', handler);
  }, [profileOpen]);

  const loadData = async () => {
    setLoading(true);
    setError("");
    try {
      const headers = { Authorization: `Bearer ${token}` };
      const [regsRes, controlsRes, scoreRes, reportRes, risksRes, vendorsRes, statusRes] = await Promise.all([
        axios.get(`${API_BASE}/data/regulations`, { headers }),
        axios.get(`${API_BASE}/data/controls`, { headers, params: { regulation } }),
        axios.get(`${API_BASE}/data/compliance/score`, { headers, params: { regulation } }),
        axios.get(`${API_BASE}/data/reports`, { headers, params: { regulation } }),
        axios.get(`${API_BASE}/risk/`, { headers }),
        axios.get(`${API_BASE}/vendors/`, { headers }),
        axios.get(`${API_BASE}/data/refresh/status`, { headers, params: { regulation } }),
      ]);
      setRegulations(regsRes.data || regulations);
      setControls(controlsRes.data);
      setScore(scoreRes.data);
      setReport(reportRes.data.report_markdown || "No report available");
      setRisks(risksRes.data || []);
      setVendors(vendorsRes.data || []);
      setLastRefreshed(statusRes.data?.last_refreshed_at || "");
    } catch (err) {
      setError("Failed to load data");
    } finally {
      setLoading(false);
    }
  };

  const uploadEvidence = async (e) => {
    e.preventDefault();
    if (!selectedControlId || !file) {
      setError("Please select a control and choose a file");
      return;
    }
    setLoading(true);
    const formData = new FormData();
    formData.append("control_id", selectedControlId);
    formData.append("file", file);
    try {
      const uploadRes = await axios.post(`${API_BASE}/data/evidence/upload`, formData, {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (uploadRes.data.ok) {
        const analyzeRes = await axios.post(`${API_BASE}/data/evidence/${uploadRes.data.evidence_id}/analyze`, {}, {
          headers: { Authorization: `Bearer ${token}` },
        });
        setAnalysisResult(analyzeRes.data);
        await loadData();
        setFile(null);
        setSelectedControlId("");
      }
    } catch (err) {
      setError("Upload failed: " + (err.response?.data?.detail || err.message));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, [regulation]);

  const getScoreBadgeColor = (score) => {
    if (score >= 80) return "bg-green-100 text-green-800";
    if (score >= 60) return "bg-yellow-100 text-yellow-800";
    return "bg-red-100 text-red-800";
  };

  const getScoreBadgeText = (score) => {
    if (score >= 80) return "Compliant";
    if (score >= 60) return "Partial";
    return "Non-compliant";
  };

  const downloadPdf = (reg) => {
    const url = `${API_BASE}/data/reports/pdf?regulation=${encodeURIComponent(reg)}`;
    window.open(url, "_blank");
  };

  return (
    <div className="flex h-screen bg-gray-50 dark:bg-gray-900 dark:text-gray-100">
      {/* Sidebar */}
      <div className={`${sidebarOpen ? "w-64" : "w-20"} bg-gradient-to-b from-blue-900 to-blue-800 text-white transition-all duration-300 shadow-lg dark:from-gray-800 dark:to-gray-800`}>
        <div className="p-6 flex items-center justify-between">
          {sidebarOpen && <h1 className="text-xl font-bold">Compliance</h1>}
          <button
            onClick={() => setSidebarOpen(!sidebarOpen)}
            className="p-2 hover:bg-blue-700 rounded-lg transition-colors"
          >
            {sidebarOpen ? <X size={20} /> : <Menu size={20} />}
          </button>
        </div>

        <nav className="mt-8 space-y-2 px-4">
          {[
            { id: "overview", icon: BarChart3, label: "Overview" },
            { id: "controls", icon: FileText, label: "Controls" },
            { id: "upload", icon: Upload, label: "Upload Evidence" },
            { id: "risks", icon: FileText, label: "Risks" },
            { id: "vendors", icon: FileText, label: "Vendors" },
            { id: "integrations", icon: FileText, label: "Integrations" },
            { id: "tasks", icon: FileText, label: "Tasks" },
            { id: "ai", icon: FileText, label: "AI Assistant" },
            { id: "policies", icon: FileText, label: "Policies" },
          ].map((item) => (
            <button
              key={item.id}
              onClick={() => setActiveTab(item.id)}
              className={`w-full flex items-center space-x-3 px-4 py-3 rounded-lg transition-all ${
                activeTab === item.id
                  ? "bg-blue-600 text-white"
                  : "text-blue-100 hover:bg-blue-700"
              }`}
            >
              <item.icon size={20} />
              {sidebarOpen && <span>{item.label}</span>}
            </button>
          ))}
        </nav>

        {/* Logout moved to Profile dropdown */}
      </div>

      {/* Main Content */}
      <div className="flex-1 overflow-auto">
        {/* Header */}
        <div className="bg-white dark:bg-gray-800 shadow-sm border-b border-gray-200 dark:border-gray-700 p-6">
          <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4">
            <div>
              <h2 className="text-2xl font-bold text-gray-900 dark:text-gray-100">{regulation} {activeTab === "overview" ? "Overview" : activeTab.charAt(0).toUpperCase() + activeTab.slice(1)}</h2>
              <p className="text-sm text-gray-500 dark:text-gray-400 flex flex-wrap items-center gap-2">
                <span>{(regulations.find(r => r.code === regulation)?.title) || regulation}</span>
                {regulations.find(r => r.code === regulation)?.source_url ? (
                  <a className="text-indigo-600 dark:text-indigo-400 underline" href={regulations.find(r => r.code === regulation)?.source_url} target="_blank" rel="noreferrer">EUR-Lex</a>
                ) : null}
                {lastRefreshed ? (
                  <span className="text-gray-400 dark:text-gray-500">• Last refreshed: {new Date(lastRefreshed).toLocaleString()}</span>
                ) : null}
              </p>
            </div>
            <div className="flex items-center gap-4">
              <RegulationPicker value={regulation} onChange={setRegulation} options={regulations.map(r => ({ code: r.code, label: r.code }))} />
              {/* Profile */}
              <div className="relative" ref={profileRef}>
                <button onClick={() => setProfileOpen(v => !v)} className="flex items-center gap-2 px-3 py-2 bg-gray-100 dark:bg-gray-700 rounded-md">
                  <User size={16} />
                  <span className="hidden sm:inline">{userName}</span>
                  <ChevronDown size={14} />
                </button>
                <div
                  className={`absolute right-0 mt-2 w-56 bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700 rounded-md shadow-lg z-10 transition ease-out duration-150 transform origin-top-right ${profileOpen ? 'opacity-100 scale-100' : 'opacity-0 scale-95 pointer-events-none'}`}
                  aria-hidden={!profileOpen}
                >
                  <div className="px-4 py-3 border-b border-gray-200 dark:border-gray-700">
                    <p className="text-sm font-semibold">{userEmail}</p>
                  </div>
                  <button onClick={() => setTheme(theme === 'dark' ? 'light' : 'dark')} className="w-full flex items-center gap-2 px-4 py-2 text-left hover:bg-gray-50 dark:hover:bg-gray-700">
                    {theme === 'dark' ? <Sun size={16} /> : <Moon size={16} />}
                    <span>Theme: {theme === 'dark' ? 'Dark' : 'Light'}</span>
                  </button>
                  <button onClick={onLogout} className="w-full flex items-center gap-2 px-4 py-2 text-left hover:bg-gray-50 dark:hover:bg-gray-700 border-t border-gray-200 dark:border-gray-700">
                    <LogOut size={16} />
                    <span>Logout</span>
                  </button>
                </div>
              </div>
            </div>
          </div>
        </div>

        {/* Content */}
        <div className="p-8">
          {error && (
            <div className="mb-6 p-4 bg-red-50 border-l-4 border-red-500 rounded-lg">
              <p className="text-red-700 font-medium">{error}</p>
            </div>
          )}

          {loading ? (
            <div className="flex items-center justify-center h-96">
              <div className="text-center">
                <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mx-auto"></div>
                <p className="mt-4 text-gray-600">Loading data...</p>
              </div>
            </div>
          ) : (
            <>
              {/* Overview Tab */}
              {activeTab === "overview" && (
                <div className="space-y-8">
                  {/* Score Card */}
                  <div className="bg-gradient-to-br from-blue-600 to-indigo-600 rounded-xl shadow-lg p-8 text-white">
                    <div className="flex items-center justify-between">
                      <div>
                        <p className="text-blue-100 text-sm font-semibold mb-2">{regulation} Readiness Score</p>
                        <h3 className="text-5xl font-bold">{score?.overall_score || 0}%</h3>
                      </div>
                      <div className="text-right">
                        <BarChart3 size={48} className="text-blue-200 mb-2" />
                        <span className={`inline-block px-4 py-2 rounded-full text-sm font-semibold ${
                          score?.overall_score >= 80 ? "bg-green-500" :
                          score?.overall_score >= 60 ? "bg-yellow-500" :
                          "bg-red-500"
                        }`}>
                          {getScoreBadgeText(score?.overall_score || 0)}
                        </span>
                      </div>
                    </div>
                  </div>

                  {/* Controls Grid */}
                  <div>
                    <h3 className="text-xl font-bold text-gray-900 mb-4">{regulation} Control Status</h3>
                    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                      {controls.map((c) => (
                        <div key={c.id} className="bg-white rounded-lg shadow hover:shadow-md transition-shadow p-6 border-l-4 border-indigo-600">
                          <div className="flex items-start justify-between mb-2">
                            <div>
                              <h4 className="text-lg font-semibold text-gray-900">{c.title}</h4>
                              <p className="text-sm text-gray-600 mt-1">{c.description}</p>
                            </div>
                            <div className="text-right space-y-1">
                              <span className="px-3 py-1 bg-indigo-100 text-indigo-800 rounded-full text-xs font-semibold">{c.automation_level}</span>
                              {c.article && (
                                <span title={c.article} className="block px-3 py-1 bg-gray-100 text-gray-800 rounded-full text-xs font-semibold">{c.article}</span>
                              )}
                              {c.reference_url && (
                                <a href={c.reference_url} target="_blank" rel="noreferrer" className="block text-indigo-600 text-xs underline">EUR-Lex</a>
                              )}
                            </div>
                          </div>
                          <div className="mt-4 grid grid-cols-2 gap-4 text-sm">
                            <div>
                              <p className="text-gray-600">Regulation</p>
                              <p className="font-semibold text-gray-900">{c.regulation}</p>
                            </div>
                            <div>
                              <p className="text-gray-600">Weight</p>
                              <p className="font-semibold text-gray-900">{c.weight}%</p>
                            </div>
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>

                  {/* Report Section */}
                  <div className="bg-white rounded-lg shadow p-6">
                    <div className="flex items-center justify-between mb-4">
                      <h3 className="text-xl font-bold text-gray-900">Audit Report</h3>
                      <button onClick={() => downloadPdf(regulation)} className="px-3 py-2 text-sm bg-indigo-600 text-white rounded">Download PDF</button>
                    </div>
                    <div className="bg-gray-50 p-6 rounded-lg max-h-96 overflow-y-auto">
                      <pre className="text-sm text-gray-700 whitespace-pre-wrap font-mono">{report}</pre>
                    </div>
                  </div>
                </div>
              )}

              {/* Controls Tab */}
              {activeTab === "controls" && (
                <div className="space-y-4">
                  <div className="flex items-center gap-4 mb-4">
                    <input value={controlsQuery} onChange={(e) => setControlsQuery(e.target.value)} placeholder="Search controls..." className="px-3 py-2 border rounded w-full" />
                    <button onClick={() => setControlsQuery("")} className="px-3 py-2 bg-gray-100 rounded">Clear</button>
                  </div>
                  {controls.length === 0 ? (
                    <div className="text-center py-12">
                      <FileText className="mx-auto h-12 w-12 text-gray-400 mb-4" />
                      <p className="text-gray-500">No controls found</p>
                    </div>
                  ) : (
                    <div className="space-y-3">
                      {controls.filter(c => !controlsQuery || (c.title && c.title.toLowerCase().includes(controlsQuery.toLowerCase())) || (c.description && c.description.toLowerCase().includes(controlsQuery.toLowerCase()))).map((c) => (
                        <div key={c.id} className="bg-white rounded-lg shadow hover:shadow-md transition-shadow p-6 border-l-4 border-indigo-600">
                          <div className="flex items-start justify-between mb-2">
                            <div>
                              <h4 className="text-lg font-semibold text-gray-900">{c.title}</h4>
                              <p className="text-sm text-gray-600 mt-1">{c.description}</p>
                            </div>
                            <span className="px-3 py-1 bg-indigo-100 text-indigo-800 rounded-full text-xs font-semibold">{c.automation_level}</span>
                          </div>
                          <div className="mt-4 grid grid-cols-2 gap-4 text-sm">
                            <div>
                              <p className="text-gray-600">Regulation</p>
                              <p className="font-semibold text-gray-900">{c.regulation}</p>
                            </div>
                            <div>
                              <p className="text-gray-600">Weight</p>
                              <p className="font-semibold text-gray-900">{c.weight}%</p>
                            </div>
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              )}

              {/* Upload Tab */}
              {activeTab === "upload" && (
                <div className="max-w-2xl">
                  <div className="bg-white rounded-lg shadow p-8">
                    <form onSubmit={uploadEvidence} className="space-y-6">
                      <div>
                        <label className="block text-sm font-semibold text-gray-700 mb-3">Select Control</label>
                        <select
                          value={selectedControlId}
                          onChange={(e) => setSelectedControlId(e.target.value)}
                          className="w-full px-4 py-3 border-2 border-gray-200 rounded-lg focus:outline-none focus:border-blue-500 transition-colors bg-white"
                        >
                          <option value="">-- Choose a control --</option>
                          {controls.map((c) => (
                            <option key={c.id} value={c.id}>
                              {c.title} ({c.regulation})
                            </option>
                          ))}
                        </select>
                      </div>

                      <div>
                        <label className="block text-sm font-semibold text-gray-700 mb-3">Upload Evidence File</label>
                        <div className="border-2 border-dashed border-gray-300 rounded-lg p-8 text-center hover:border-blue-500 transition-colors">
                          <input
                            type="file"
                            onChange={(e) => setFile(e.target.files[0])}
                            className="hidden"
                            id="file-upload"
                          />
                          <label htmlFor="file-upload" className="cursor-pointer block">
                            <Upload className="mx-auto h-12 w-12 text-gray-400 mb-2" />
                            <p className="text-sm font-semibold text-gray-900">
                              {file ? file.name : "Click to upload or drag and drop"}
                            </p>
                            <p className="text-xs text-gray-500 mt-1">PDF, DOC, TXT up to 10MB</p>
                          </label>
                        </div>
                      </div>

                      <button
                        type="submit"
                        disabled={loading || !selectedControlId || !file}
                        className="w-full py-3 px-4 bg-gradient-to-r from-blue-600 to-indigo-600 text-white font-semibold rounded-lg hover:shadow-lg hover:from-blue-700 hover:to-indigo-700 transition-all disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center space-x-2"
                      >
                        <Upload size={20} />
                        <span>{loading ? "Uploading..." : "Upload and Analyze"}</span>
                      </button>
                    </form>

                    {analysisResult && (
                      <div className="mt-8 p-6 bg-green-50 rounded-lg border-l-4 border-green-500">
                        <div className="flex items-start space-x-3">
                          <CheckCircle className="text-green-600 flex-shrink-0" size={24} />
                          <div>
                            <h4 className="font-semibold text-green-900">Analysis Complete</h4>
                            <pre className="mt-2 text-sm text-green-700 bg-green-100 p-4 rounded whitespace-pre-wrap">
                              {JSON.stringify(analysisResult, null, 2)}
                            </pre>
                          </div>
                        </div>
                      </div>
                    )}
                  </div>
                </div>
              )}

              {/* Risks Tab */}
              {activeTab === "risks" && (
                <div className="space-y-4">
                  <div className="bg-white rounded-lg shadow p-6">
                    <h3 className="text-lg font-semibold text-gray-900 mb-4">Risk Register</h3>
                    {risks.length === 0 ? (
                      <p className="text-gray-500">No risks yet.</p>
                    ) : (
                      <div className="space-y-3">
                        {risks.map(r => (
                          <div key={r.id} className="flex items-start justify-between p-4 bg-gray-50 rounded-md">
                            <div>
                              <p className="font-semibold text-gray-900">{r.title}</p>
                              <p className="text-sm text-gray-600">{r.description || ""}</p>
                            </div>
                            <div className="text-right">
                              <span className="inline-block px-2 py-1 text-xs rounded-full bg-red-100 text-red-800 mr-2">{r.severity}</span>
                              <span className="inline-block px-2 py-1 text-xs rounded-full bg-gray-100 text-gray-800">{r.status}</span>
                            </div>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                </div>
              )}

              {/* Vendors Tab */}
              {activeTab === "vendors" && (
                <div className="space-y-4">
                  <div className="bg-white rounded-lg shadow p-6">
                    <h3 className="text-lg font-semibold text-gray-900 mb-4">Vendors</h3>
                    {vendors.length === 0 ? (
                      <p className="text-gray-500">No vendors yet.</p>
                    ) : (
                      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                        {vendors.map(v => (
                          <div key={v.id} className="p-4 bg-white border rounded-lg shadow-sm">
                            <p className="font-semibold text-gray-900">{v.name}</p>
                            <p className="text-sm text-gray-600">{v.category || "unknown"}</p>
                            <div className="mt-2 flex items-center justify-between">
                              <span className="text-xs px-2 py-1 rounded-full bg-yellow-100 text-yellow-800">{v.criticality}</span>
                              <span className="text-xs text-gray-500">Risk {Math.round(v.risk_score)}</span>
                            </div>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                </div>
              )}

              {/* Integrations Tab */}
              {activeTab === "integrations" && (
                <div className="space-y-4">
                  <div className="bg-white rounded-lg shadow p-6">
                    <h3 className="text-lg font-semibold text-gray-900 mb-4">Integrations</h3>
                    <p className="text-sm text-gray-600 mb-4">Connect your stack to automate evidence collection and continuous control monitoring.</p>
                    {vendors.length === 0 ? null : null}
                    <IntegrationsList token={token} />
                  </div>
                </div>
              )}

              {/* Tasks Tab */}
              {activeTab === "tasks" && (
                <div className="space-y-4">
                  <div className="bg-white rounded-lg shadow p-6">
                    <h3 className="text-lg font-semibold text-gray-900 mb-4">Tasks</h3>
                    <TasksList token={token} regulation={regulation} />
                  </div>
                </div>
              )}

              {/* AI Assistant Tab */}
              {activeTab === "ai" && (
                <div className="space-y-4 max-w-2xl">
                  <div className="bg-white rounded-lg shadow p-6">
                    <h3 className="text-lg font-semibold text-gray-900 mb-4">AI Questionnaire Assistant</h3>
                    <AIQuestionnaire token={token} regulation={regulation} />
                  </div>
                </div>
              )}

              {/* Policies Tab */}
              {activeTab === "policies" && (
                <div className="space-y-4">
                  <div className="bg-white rounded-lg shadow p-6">
                    <h3 className="text-lg font-semibold text-gray-900 mb-4">Policy Templates</h3>
                    <PolicyTemplates token={token} regulation={regulation} />
                  </div>
                </div>
              )}
            </>
          )}
        </div>
      </div>
    </div>
  );
}

export default App;

function IntegrationsList({ token }) {
  const [items, setItems] = useState([]);
  const [error, setError] = useState("");
  const load = async () => {
    try {
      const res = await axios.get(`${API_BASE}/integrations/`, { headers: { Authorization: `Bearer ${token}` } });
      setItems(res.data);
    } catch (e) {
      setError("Failed to load integrations");
    }
  };
  const connect = async (name) => {
    await axios.post(`${API_BASE}/integrations/connect`, null, { params: { name }, headers: { Authorization: `Bearer ${token}` } });
    await load();
  };
  const disconnect = async (name) => {
    await axios.post(`${API_BASE}/integrations/disconnect`, null, { params: { name }, headers: { Authorization: `Bearer ${token}` } });
    await load();
  };
  useEffect(() => { load(); }, []);
  return (
    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
      {items.map((i) => (
        <div key={i.id} className="p-4 bg-white border rounded-lg shadow-sm">
          <p className="font-semibold text-gray-900">{i.name}</p>
          <p className="text-sm text-gray-600">{i.category || "general"}</p>
          <div className="mt-3 flex items-center justify-between">
            <span className={`text-xs px-2 py-1 rounded-full ${i.status === 'connected' ? 'bg-green-100 text-green-800' : 'bg-gray-100 text-gray-800'}`}>{i.status}</span>
            {i.status === 'connected' ? (
              <button onClick={() => disconnect(i.name)} className="text-sm text-red-600 hover:underline">Disconnect</button>
            ) : (
              <button onClick={() => connect(i.name)} className="text-sm text-indigo-600 hover:underline">Connect</button>
            )}
          </div>
        </div>
      ))}
    </div>
  );
}

function TasksList({ token, regulation }) {
  const [items, setItems] = useState([]);
  const [title, setTitle] = useState("");
  const [owner, setOwner] = useState("");
  const [error, setError] = useState("");
  const load = async () => {
    try {
      const res = await axios.get(`${API_BASE}/tasks/`, { headers: { Authorization: `Bearer ${token}` }, params: { regulation } });
      setItems(res.data);
    } catch (e) {
      setError("Failed to load tasks");
    }
  };
  const add = async (e) => {
    e.preventDefault();
    await axios.post(`${API_BASE}/tasks/`, { title, owner, regulation }, { headers: { Authorization: `Bearer ${token}` } });
    setTitle(""); setOwner("");
    await load();
  };
  const markDone = async (id) => {
    await axios.patch(`${API_BASE}/tasks/${id}`, { status: 'done' }, { headers: { Authorization: `Bearer ${token}` } });
    await load();
  };
  useEffect(() => { load(); }, [regulation]);
  return (
    <div className="space-y-6">
      <form onSubmit={add} className="flex gap-2">
        <input value={title} onChange={(e) => setTitle(e.target.value)} placeholder="Task title" className="flex-1 px-3 py-2 border rounded" />
        <input value={owner} onChange={(e) => setOwner(e.target.value)} placeholder="Owner" className="w-48 px-3 py-2 border rounded" />
        <button className="px-4 py-2 bg-indigo-600 text-white rounded">Add</button>
      </form>
      <div className="space-y-3">
        {items.map(t => (
          <div key={t.id} className="flex items-center justify-between p-4 bg-gray-50 rounded">
            <div>
              <p className="font-semibold text-gray-900">{t.title}</p>
              <p className="text-sm text-gray-600">{t.owner || 'Unassigned'} • {t.status}</p>
            </div>
            {t.status !== 'done' && (
              <button onClick={() => markDone(t.id)} className="text-sm text-green-700 hover:underline">Mark Done</button>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}

function AIQuestionnaire({ token, regulation }) {
  const [question, setQuestion] = useState("");
  const [answer, setAnswer] = useState("");
  const [loading, setLoading] = useState(false);
  const [useContext, setUseContext] = useState(true);
  const [draftTitle, setDraftTitle] = useState("");
  const ask = async (e) => {
    e.preventDefault();
    setLoading(true);
    setAnswer("");
    try {
      const res = await axios.post(`${API_BASE}/ai/questionnaire/answer`, { question, regulation: useContext ? regulation : null });
      setAnswer(res.data?.answer || "");
    } finally {
      setLoading(false);
    }
  };
  const saveDraft = async () => {
    if (!answer) return;
    const title = draftTitle || (question ? `AI Policy Draft - ${question.slice(0, 40)}` : 'AI Policy Draft');
    await axios.post(`${API_BASE}/policies/draft`, { regulation, title, content: answer });
    setDraftTitle("");
    alert("Policy draft saved under data/policies/");
  };
  const createTask = async () => {
    if (!answer) return;
    const title = `AI follow-up: ${question.slice(0, 60)}`;
    await axios.post(`${API_BASE}/tasks/`, { title, description: answer, regulation });
    alert("Task created from AI answer");
  };
  return (
    <div className="space-y-4">
      <form onSubmit={ask} className="space-y-2">
        <div className="flex gap-2">
          <input value={question} onChange={(e) => setQuestion(e.target.value)} placeholder="Ask a compliance question..." className="flex-1 px-3 py-2 border rounded" />
          <button disabled={loading || !question} className="px-4 py-2 bg-indigo-600 text-white rounded">{loading ? "Asking..." : "Ask"}</button>
        </div>
        <label className="inline-flex items-center gap-2 text-sm text-gray-600">
          <input type="checkbox" checked={useContext} onChange={(e) => setUseContext(e.target.checked)} />
          Use {regulation} policy context
        </label>
      </form>
      {answer && (
        <div className="p-4 bg-gray-50 rounded border">
          <pre className="text-sm whitespace-pre-wrap">{answer}</pre>
          <div className="mt-3 flex items-center gap-2">
            <input value={draftTitle} onChange={(e) => setDraftTitle(e.target.value)} placeholder="Policy draft title (optional)" className="px-2 py-1 border rounded text-sm flex-1" />
            <button onClick={saveDraft} className="px-3 py-2 text-sm bg-gray-200 rounded">Save as Policy Draft</button>
            <button onClick={createTask} className="px-3 py-2 text-sm bg-green-600 text-white rounded">Create Task</button>
          </div>
        </div>
      )}
    </div>
  );
}

function PolicyTemplates({ token, regulation }) {
  const [items, setItems] = useState([]);
  const [selected, setSelected] = useState(null);
  const [content, setContent] = useState("");
  const load = async () => {
    const res = await axios.get(`${API_BASE}/policies/`, { params: { regulation }, headers: { Authorization: `Bearer ${token}` } });
    setItems(res.data || []);
  };
  const open = async (filename) => {
    setSelected(filename);
    const res = await axios.get(`${API_BASE}/policies/get`, { params: { filename }, headers: { Authorization: `Bearer ${token}` } });
    setContent(res.data?.content || "");
  };
  const copy = async () => {
    try { await navigator.clipboard.writeText(content); } catch {}
  };
  useEffect(() => { load(); }, [regulation]);
  return (
    <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
      <div className="space-y-2">
        {items.map(i => (
          <button key={i.filename} onClick={() => open(i.filename)} className={`w-full text-left px-3 py-2 rounded border ${selected === i.filename ? 'border-indigo-400 bg-indigo-50' : 'border-gray-200'}`}>{i.title}</button>
        ))}
      </div>
      <div className="lg:col-span-2">
        {content ? (
          <div className="space-y-3">
            <div className="flex items-center justify-between">
              <h4 className="text-lg font-semibold text-gray-900">{selected?.replace(/_/g, ' ')}</h4>
              <button onClick={copy} className="px-3 py-2 text-sm bg-gray-200 rounded">Copy</button>
            </div>
            <pre className="p-4 bg-gray-50 rounded border whitespace-pre-wrap">{content}</pre>
          </div>
        ) : (
          <p className="text-gray-500">Select a template to view.</p>
        )}
      </div>
    </div>
  );
}