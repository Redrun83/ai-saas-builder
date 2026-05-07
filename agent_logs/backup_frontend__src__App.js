import React from "react";
import Checklist from "./components/Checklist";
import EvidenceUpload from "./components/EvidenceUpload";
import axios from "axios";

axios.defaults.baseURL = process.env.REACT_APP_API_URL || "http://localhost:8000";

function App() {
  return (
    <div style={{ maxWidth: 600, margin: "2rem auto", fontFamily: "sans-serif" }}>
      <h1>Compliance SaaS MVP</h1>
      <Checklist />
      <hr />
      <EvidenceUpload />
    </div>
  );
}

export default App;
