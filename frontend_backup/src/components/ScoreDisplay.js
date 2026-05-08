import React, { useState, useEffect } from 'react';

function ScoreDisplay() {
  const [score, setScore] = useState({ score: 0, total: 0 });

  useEffect(() => {
    fetch('http://localhost:8000/scoring/')
      .then(res => res.json())
      .then(setScore);
  }, []);

  return (
    <div>
      <h2>Compliance Score</h2>
      <div>{score.score}% ({score.total} controls)</div>
    </div>
  );
}

export default ScoreDisplay;
