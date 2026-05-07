import React, { useEffect, useState } from 'react';
import axios from 'axios';

function Score() {
  const [score, setScore] = useState(null);

  useEffect(() => {
    fetchScore();
  }, []);

  const fetchScore = async () => {
    try {
      const res = await axios.get('/score', {
        baseURL: process.env.REACT_APP_API_URL || 'http://localhost:8000',
      });
      setScore(res.data);
    } catch {
      setScore(null);
    }
  };

  return (
    <div>
      <h2>Compliance Score</h2>
      {score ? (
        <div>
          <p>Score: {score.score}%</p>
          <p>Completed Controls: {score.completed_controls} / {score.total_controls}</p>
        </div>
      ) : (
        <p>Loading score...</p>
      )}
    </div>
  );
}

export default Score;
