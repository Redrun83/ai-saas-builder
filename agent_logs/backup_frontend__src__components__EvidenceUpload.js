import React, { useState } from "react";
import axios from "axios";

function EvidenceUpload() {
  const [file, setFile] = useState(null);
  const [uploaded, setUploaded] = useState([]);

  const handleFileChange = (e) => {
    setFile(e.target.files[0]);
  };

  const handleUpload = async (e) => {
    e.preventDefault();
    if (!file) return;
    const formData = new FormData();
    formData.append("file", file);
    await axios.post("/evidence/upload", formData, {
      headers: { "Content-Type": "multipart/form-data" },
    });
    setFile(null);
    fetchEvidence();
  };

  const fetchEvidence = async () => {
    const res = await axios.get("/evidence/list");
    setUploaded(res.data);
  };

  React.useEffect(() => {
    fetchEvidence();
  }, []);

  return (
    <div>
      <h2>Evidence Upload</h2>
      <form onSubmit={handleUpload}>
        <input type="file" onChange={handleFileChange} />
        <button type="submit">Upload</button>
      </form>
      <h3>Uploaded Evidence</h3>
      <ul>
        {uploaded.map((filename, idx) => (
          <li key={idx}>{filename}</li>
        ))}
      </ul>
    </div>
  );
}

export default EvidenceUpload;
