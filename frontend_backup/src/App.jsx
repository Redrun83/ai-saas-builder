import { useEffect, useState } from "react";

const API_BASE = "http://localhost:8000";

export default function App() {
  const [controls, setControls] = useState([]);
  const [score, setScore] = useState(null);
  const [report, setReport] = useState("");

  async function loadData() {
    const controlsRes = await fetch(`${API_BASE}/data/controls`);
    const controlsData = await controlsRes.json();
    setControls(controlsData);

    const scoreRes = await fetch(`${API_BASE}/data/compliance/nis2-score`);
    const scoreData = await scoreRes.json();
    setScore(scoreData);

    const reportRes = await fetch(`${API_BASE}/data/reports/nis2`);
    const reportData = await reportRes.json();
    setReport(reportData.report_markdown || "");
  }

  useEffect(() => {
    loadData();
  }, []);

  return (
    <main style={{ padding: 32, fontFamily: "Arial, sans-serif" }}>
      <h1>Compliance Copilot for SMEs</h1>
      <p>NIS2 readiness dashboard</p>

      <section style={{ marginTop: 24, padding: 24, border: "1px solid #ddd", borderRadius: 12 }}>
        <h2>Overall NIS2 Score</h2>
        {score ? (
          <>
            <div style={{ fontSize: 48, fontWeight: "bold" }}>{score.overall_score}/100</div>
            <div>Status: {score.status}</div>
          </>
        ) : (
          <p>Loading score...</p>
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
