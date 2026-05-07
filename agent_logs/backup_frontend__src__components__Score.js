import React, { useEffect, useState } from 'react';
import axios from 'axios';

function Score() {
  const [score, setScore] = useState(null);

  useEffect(() => {
    axios.get('http://localhost:8000/scoring/').then(res => setScore(res.data));
  }, []);

  if (!score) return null;
  return (
    <div>
      <h2>Score</h2>
      <div>Total Controls: {score.total_controls}</div>
      <div>Passed Controls: {score.passed_controls}</div>
      <div>Score: {(score.score * 100).toFixed(1)}%</div>
    </div>
  );
}
export default Score;
