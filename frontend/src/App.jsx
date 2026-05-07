import { useEffect, useState } from "react";
import "./App.css";

const API_BASE = "http://localhost:8000";

function Badge({ status }) {
  const className = `badge ${String(status || "").toLowerCase()}`;
  return <span className={className}>{status || "UNKNOWN"}</span>;
}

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
    <main className="app">
      <header className="hero">
        <div>
          <p className="eyebrow">Micro-RegTech SaaS</p>
          <h1>Compliance Copilot for SMEs</h1>
          <p className="subtitle">
            Continuous NIS2 readiness scoring, evidence validation, and audit-ready reporting.
          </p>
        </div>

        <div className="score-card">
          <span>NIS2 Readiness</span>
          <strong>{score ? score.overall_score : "-"}%</strong>
          <Badge status={score?.status} />
        </div>
      </header>

      <section className="grid">
        <div className="card">
          <h2>Upload Evidence</h2>
          <p>Attach policy documents, screenshots, exports, or reports to a NIS2 control.</p>

          <form onSubmit={uploadEvidence} className="upload-form">
            <select value={selectedControlId} onChange={(event) => setSelectedControlId(event.target.value)}>
              <option value="">Select control</option>
              {controls.map((control) => (
                <option key={control.id} value={control.id}>
                  {control.id} - {control.title}
                </option>
              ))}
            </select>

            <input type="file" onChange={(event) => setFile(event.target.files[0])} />

            <button type="submit">Upload and Analyze</button>
          </form>

          {analysisResult && (
            <div className="result">
              <h3>Latest Analysis</h3>
              <p><strong>Score:</strong> {analysisResult.validation_score}/100</p>
              <p><strong>Confidence:</strong> {analysisResult.confidence_score}</p>
              <p><strong>Missing:</strong> {analysisResult.missing_requirements}</p>
              <p><strong>Recommendation:</strong> {analysisResult.remediation_recommendation}</p>
            </div>
          )}

          {uploadResult && !uploadResult.ok && (
            <pre className="debug">{JSON.stringify(uploadResult, null, 2)}</pre>
          )}
        </div>

        <div className="card">
          <h2>Control Status</h2>

          {score?.controls?.length ? (
            <div className="control-list">
              {score.controls.map((control) => (
                <div className="control-row" key={control.control_id}>
                  <div>
                    <strong>{control.title}</strong>
                    <span>{control.evidence_count} evidence item(s)</span>
                  </div>
                  <div>
                    <strong>{control.score}/100</strong>
                    <Badge status={control.status} />
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <p>No score data yet.</p>
          )}
        </div>
      </section>

      <section className="card">
        <h2>NIS2 Controls</h2>
        <table>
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

      <section className="card">
        <h2>Audit Report</h2>
        <pre className="report">{report}</pre>
      </section>
    </main>
  );
}
