import { useEffect, useState } from "react";

const API_BASE = import.meta.env.VITE_API_BASE || "http://localhost:8000";

function Badge({ status }) {
  return (
    <span className={`badge ${String(status || "").toLowerCase()}`}>
      {status || "UNKNOWN"}
    </span>
  );
}

export default function App() {
  const [controls, setControls] = useState([]);
  const [score, setScore] = useState(null);
  const [report, setReport] = useState("");
  const [selectedControlId, setSelectedControlId] = useState("");
  const [file, setFile] = useState(null);
  const [analysisResult, setAnalysisResult] = useState(null);

  const [mappings, setMappings] = useState([]);
  const [requirements, setRequirements] = useState([]);

  async function loadData() {
    setControls(
      await (await fetch(`${API_BASE}/data/controls`)).json()
    );

    setScore(
      await (await fetch(`${API_BASE}/data/compliance/nis2-score`)).json()
    );

    const reportData = await (
      await fetch(`${API_BASE}/data/reports/nis2`)
    ).json();

    setReport(reportData.report_markdown || "");

    setMappings(
      await (await fetch(`${API_BASE}/data/control-mappings`)).json()
    );

    setRequirements(
      await (await fetch(`${API_BASE}/data/evidence-requirements`)).json()
    );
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

    const uploadData = await (
      await fetch(`${API_BASE}/data/evidence/upload`, {
        method: "POST",
        body: formData,
      })
    ).json();

    if (uploadData.ok && uploadData.evidence_id) {
      const analyzeData = await (
        await fetch(
          `${API_BASE}/data/evidence/${uploadData.evidence_id}/analyze`,
          {
            method: "POST",
          }
        )
      ).json();

      setAnalysisResult(analyzeData);
      await loadData();
    } else {
      setAnalysisResult(uploadData);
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
            Continuous NIS2 readiness scoring, evidence validation,
            and audit-ready reporting.
          </p>
        </div>

        <div className="score-card">
          <span>NIS2 Readiness</span>

          <strong>
            {score ? score.overall_score : "-"}%
          </strong>

          <Badge status={score?.status} />
        </div>
      </header>

      <section className="grid">
        <div className="card">
          <h2>Upload Evidence</h2>

          <form onSubmit={uploadEvidence} className="upload-form">
            <select
              value={selectedControlId}
              onChange={(e) => setSelectedControlId(e.target.value)}
            >
              <option value="">Select control</option>

              {controls.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.id} - {c.title}
                </option>
              ))}
            </select>

            <input
              type="file"
              onChange={(e) => setFile(e.target.files[0])}
            />

            <button type="submit">
              Upload and Analyze
            </button>
          </form>

          {analysisResult && (
            <pre className="debug">
              {JSON.stringify(analysisResult, null, 2)}
            </pre>
          )}
        </div>

        <div className="card">
          <h2>Control Status</h2>

          <div className="control-list">
            {score?.controls?.map((c) => (
              <div className="control-row" key={c.control_id}>
                <div>
                  <strong>{c.title}</strong>

                  <span>
                    {c.evidence_count} evidence item(s)
                  </span>
                </div>

                <div>
                  <strong>{c.score}/100</strong>

                  <Badge status={c.status} />
                </div>
              </div>
            ))}
          </div>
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
            {controls.map((c) => (
              <tr key={c.id}>
                <td>{c.id}</td>
                <td>{c.title}</td>
                <td>{c.regulation}</td>
                <td>{c.automation_level}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>

      <section className="card">
        <h2>EU Obligation Mapping</h2>

        <table>
          <thead>
            <tr>
              <th>Control</th>
              <th>Obligation</th>
              <th>Confidence</th>
            </tr>
          </thead>

          <tbody>
            {mappings.map((item) => (
              <tr key={item.id}>
                <td>{item.control_title}</td>
                <td>{item.obligation_text}</td>
                <td>{item.mapping_confidence}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>

      <section className="card">
        <h2>Evidence Requirements</h2>

        <table>
          <thead>
            <tr>
              <th>Control</th>
              <th>Evidence Type</th>
              <th>Required</th>
            </tr>
          </thead>

          <tbody>
            {requirements.map((item) => (
              <tr key={item.id}>
                <td>{item.control_title}</td>
                <td>{item.evidence_type}</td>
                <td>{item.required}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>

      <section className="card">
        <h2>Audit Report</h2>

        <pre className="report">
          {report}
        </pre>
      </section>
    </main>
  );
}