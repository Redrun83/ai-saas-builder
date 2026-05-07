import React, { useEffect, useState } from "react";
import axios from "axios";

function Checklist() {
  const [controls, setControls] = useState([]);
  const [newControl, setNewControl] = useState({ name: "", description: "" });

  useEffect(() => {
    fetchControls();
  }, []);

  const fetchControls = async () => {
    const res = await axios.get("/controls");
    setControls(res.data);
  };

  const handleAdd = async (e) => {
    e.preventDefault();
    await axios.post("/controls", newControl);
    setNewControl({ name: "", description: "" });
    fetchControls();
  };

  const handleStatusChange = async (id, status) => {
    await axios.put(`/controls/${id}`, { status });
    fetchControls();
  };

  return (
    <div>
      <h2>Control Checklist</h2>
      <form onSubmit={handleAdd}>
        <input
          type="text"
          placeholder="Name"
          value={newControl.name}
          onChange={e => setNewControl({ ...newControl, name: e.target.value })}
          required
        />
        <input
          type="text"
          placeholder="Description"
          value={newControl.description}
          onChange={e => setNewControl({ ...newControl, description: e.target.value })}
        />
        <button type="submit">Add Control</button>
      </form>
      <ul>
        {controls.map(control => (
          <li key={control.id}>
            <strong>{control.name}</strong>: {control.description} - Status: {control.status}
            <select
              value={control.status}
              onChange={e => handleStatusChange(control.id, e.target.value)}
            >
              <option value="not_started">Not Started</option>
              <option value="in_progress">In Progress</option>
              <option value="complete">Complete</option>
            </select>
          </li>
        ))}
      </ul>
    </div>
  );
}

export default Checklist;
