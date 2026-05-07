import React, { useEffect, useState } from 'react';
import axios from 'axios';

function Checklist() {
  const [controls, setControls] = useState([]);
  const [checklists, setChecklists] = useState([]);
  const [newChecklistName, setNewChecklistName] = useState('');
  const [selectedControls, setSelectedControls] = useState([]);
  const [message, setMessage] = useState('');

  const api = axios.create({
    baseURL: process.env.REACT_APP_API_URL || 'http://localhost:8000',
  });

  useEffect(() => {
    fetchControls();
    fetchChecklists();
  }, []);

  const fetchControls = async () => {
    const res = await api.get('/controls');
    setControls(res.data);
  };

  const fetchChecklists = async () => {
    const res = await api.get('/checklists');
    setChecklists(res.data);
  };

  const handleChecklistCreate = async (e) => {
    e.preventDefault();
    try {
      await api.post('/checklists', {
        name: newChecklistName,
        control_ids: selectedControls,
      });
      setMessage('Checklist created');
      setNewChecklistName('');
      setSelectedControls([]);
      fetchChecklists();
    } catch {
      setMessage('Error creating checklist');
    }
  };

  const handleControlSelect = (id) => {
    setSelectedControls((prev) =>
      prev.includes(id) ? prev.filter((c) => c !== id) : [...prev, id]
    );
  };

  const handleCompleteControl = async (checklistId, controlId) => {
    try {
      await api.post(`/checklists/${checklistId}/complete_control/${controlId}`);
      setMessage('Control marked as completed');
    } catch {
      setMessage('Error marking control as completed');
    }
  };

  return (
    <div>
      <h2>Controls</h2>
      <ul>
        {controls.map((control) => (
          <li key={control.id}>{control.name}: {control.description}</li>
        ))}
      </ul>
      <h2>Create Checklist</h2>
      <form onSubmit={handleChecklistCreate}>
        <input
          type="text"
          value={newChecklistName}
          onChange={(e) => setNewChecklistName(e.target.value)}
          placeholder="Checklist name"
        />
        <div>
          {controls.map((control) => (
            <label key={control.id}>
              <input
                type="checkbox"
                checked={selectedControls.includes(control.id)}
                onChange={() => handleControlSelect(control.id)}
              />
              {control.name}
            </label>
          ))}
        </div>
        <button type="submit">Create Checklist</button>
      </form>
      <h2>Checklists</h2>
      <ul>
        {checklists.map((checklist) => (
          <li key={checklist.id}>
            <strong>{checklist.name}</strong>
            <ul>
              {checklist.controls.map((control) => (
                <li key={control.id}>
                  {control.name}
                  <button onClick={() => handleCompleteControl(checklist.id, control.id)}>
                    Mark Complete
                  </button>
                </li>
              ))}
            </ul>
          </li>
        ))}
      </ul>
      {message && <p>{message}</p>}
    </div>
  );
}

export default Checklist;
