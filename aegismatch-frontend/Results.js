import React, { useState } from "react";
import axios from "axios";
import "./Results.css";

function Results({ resumeText, filename }) {
  const [biasMode, setBiasMode] = useState(false);
  const [results, setResults] = useState(null);

  const fetchResults = async (newBias) => {
    const formData = new FormData();
    formData.append("resume-text", resumeText);
    formData.append("bias_mode", newBias);

    const res = await axios.post("http://localhost:5000/results", formData);
    setResults(res.data.results);
  };

  const toggleBias = () => {
    const newBias = !biasMode;
    setBiasMode(newBias);
    fetchResults(newBias);
  };

  if (!results) return <p>No results yet. Upload and analyze a resume.</p>;

  return (
    <div className="results-container">
      <h2>Analysis Results for {filename}</h2>

      {/* Bias toggle */}
      <div className="bias-toggle">
        <label>
          <input type="checkbox" checked={biasMode} onChange={toggleBias} />
          Bias Reduction Mode {biasMode ? "ON" : "OFF"}
        </label>
      </div>

      {Object.entries(results).map(([jobTitle, data]) => (
        <div key={jobTitle} className="job-card">
          <h3>{jobTitle}</h3>

          {/* Progress bar */}
          <div className="progress-bar">
            <div
              className="progress-fill"
              style={{ width: `${data.score}%` }}
            >
              {data.score}%
            </div>
          </div>

          {/* Skills */}
          <div className="skills">
            <h4>Matched Skills</h4>
            {data.matched.map((skill, idx) => (
              <span key={idx} className="chip matched">{skill}</span>
            ))}

            <h4>Missing Skills</h4>
            {data.missing.map((skill, idx) => (
              <span key={idx} className="chip missing">{skill}</span>
            ))}
          </div>

          {/* Recommendations */}
          {data.recommendations.length > 0 && (
            <div className="recommendations">
              <h4>Recommendations</h4>
              <ul>
                {data.recommendations.map((rec, idx) => (
                  <li key={idx}>{rec}</li>
                ))}
              </ul>
            </div>
          )}

          {/* Extended NLP extraction */}
          <div className="extra-info">
            <h4>Education</h4>
            <ul>{data.education.map((e, idx) => <li key={idx}>{e}</li>)}</ul>

            <h4>Certifications</h4>
            <ul>{data.certifications.map((c, idx) => <li key={idx}>{c}</li>)}</ul>

            <h4>Job Titles</h4>
            <ul>{data.job_titles.map((j, idx) => <li key={idx}>{j}</li>)}</ul>
          </div>
        </div>
      ))}
    </div>
  );
}

export default Results;
