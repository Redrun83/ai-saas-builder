import { useEffect, useState } from "react";

const API_BASE = "http://localhost:8000";

export default function App() {
  const [controls, setControls] = useState([]);
  const [score, setScore] = useState(null);
  const [report, setReport] = useState("");
  const [selectedControlId, setSelectedControlId] = useState("");
  const [file, setFile] = useState(null);
  const [uploadResult, setUploadResult] = useState(null);
  const [analysisResult, setAnalysisResult] = useState(null);

  async function loadData() {
    const controlsRes = await fetch(`${API_BASE}/data/controls`);
    setControls(await controlsRes.json());

    const scoreRes = await fetch(`${API_BASE}/data/compliance/nis2-score`);
    setScore(await scoreRes.json());

    const reportRes = await fetch(`${API_BASE}/data/reports/nis2`);
    const reportData = await reportRes.json();
    setReport(reportData.report_markdown || "");
  }

  async function uploadEvidence(event) {
    event.preventDefault();

    if (!selectedControlId || !file) {
      alert("Select a control and choose a file first.");
      return;
    }

    const formData = new FormData();
    formData.append("control_id", selectedControlId);
    formData.append("file", file);

    const res = await fetch(`${API_BASE}/data/evidence/upload`, {
      method: "POST",
      body: formData,
    });

    const data = await res.json();
    setUploadResult(data);

    if (data.ok && data.evidence_id) {
      const analyzeRes = await fetch(`${API_BASE}/data/evidence/${data.evidence_id}/analyze`, {
        method: "POST",
      });

      const analyzeData = await analyzeRes.json();
      setAnalysisResult(analyzeData);
      await loadData();
    }
  }

  useEffect(() => {
    loadData();
  }, []);

  return (
    <main style={{ padding: 32, fontFamily: "Arial, sans-serif" }}>
      <h1>Compliance Copilot for SMEs</h1>
      <p>NIS2 readiness dashboard</p>

      <section style={{ marginTop: 24, padding: 24, border: "1px solid #ddd", borderRadius: 12 }}>
        <h2>NIS2 Readiness Score</h2>
        {score ? (
          <>
            <div style={{ fontSize: 48, fontWeight: "bold" }}>{score.overall_score}/100</div>
            <div>Status: {score.status}</div>
          </>
        ) : (
          <p>Loading score...</p>
        )}
      </section>

      <section style={{ marginTop: 24, padding: 24, border: "1px solid #ddd", borderRadius: 12 }}>
        <h2>Upload Evidence</h2>

        <form onSubmit={uploadEvidence}>
          <div style={{ marginBottom: 12 }}>
            <label>Control: </label>
            <select
              value={selectedControlId}
              onChange={(event) => setSelectedControlId(event.target.value)}
            >
              <option value="">Select control</option>
              {controls.map((control) => (
                <option key={control.id} value={control.id}>
                  {control.id} - {control.title}
                </option>
              ))}
            </select>
          </div>

          <div style={{ marginBottom: 12 }}>
            <input type="file" onChange={(event) => setFile(event.target.files[0])} />
          </div>

          <button type="submit">Upload and Analyze</button>
        </form>

        {uploadResult && (
          <pre style={{ background: "#f6f6f6", padding: 12, marginTop: 16 }}>
            {JSON.stringify(uploadResult, null, 2)}
          </pre>
        )}

        {analysisResult && (
          <pre style={{ background: "#eef6ee", padding: 12, marginTop: 16 }}>
            {JSON.stringify(analysisResult, null, 2)}
          </pre>
        )}
      </section>

      <section style={{ marginTop: 24 }}>
        <h2>Controls</h2>
        <table border="1" cellPadding="8" style={{ borderCollapse: "collapse", width: "100%" }}>
          <thead>
            <tr>
              <th>ID</th>
              <th>Control</th>
              <th>Regulation</th>
              <th>Automation</th>
            </tr>
          </thead>
          <tbody>
            {controls.map((control) => (
              <tr key={control.id}>
                <td>{control.id}</td>
                <td>{control.title}</td>
                <td>{control.regulation}</td>
                <td>{control.automation_level}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>

      <section style={{ marginTop: 24 }}>
        <h2>Audit Report</h2>
        <pre style={{ whiteSpace: "pre-wrap", background: "#f6f6f6", padding: 16, borderRadius: 12 }}>
          {report}
        </pre>
      </section>
    </main>
  );
}
