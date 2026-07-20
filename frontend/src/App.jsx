import { useState } from "react";
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
} from "recharts";
import "./App.css";

const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

const EXAMPLE_QUESTIONS = [
  "What are the top 5 products by revenue?",
  "Which city has the most customers?",
  "What is the total revenue by category?",
  "How many orders were cancelled vs completed?",
];

function App() {
  const [question, setQuestion] = useState("");
  const [history, setHistory] = useState([]); // {question, sql, rows, insight, error}
  const [loading, setLoading] = useState(false);

  async function runQuery(q) {
    const questionToRun = q ?? question;
    if (!questionToRun.trim()) return;
    setLoading(true);
    try {
      const res = await fetch(`${API_URL}/query`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question: questionToRun }),
      });
      const data = await res.json();
      if (!res.ok) {
        setHistory((h) => [{ question: questionToRun, error: data.detail || "Query failed" }, ...h]);
      } else {
        setHistory((h) => [{ ...data, error: null }, ...h]);
      }
    } catch (err) {
      setHistory((h) => [{ question: questionToRun, error: "Could not reach the backend. Is it running?" }, ...h]);
    } finally {
      setLoading(false);
      setQuestion("");
    }
  }

  function tryChartable(rows) {
    if (!rows || rows.length === 0) return null;
    const keys = Object.keys(rows[0]);
    const numericKey = keys.find((k) => typeof rows[0][k] === "number");
    const labelKey = keys.find((k) => k !== numericKey);
    if (!numericKey || !labelKey || rows.length > 20) return null;
    return { numericKey, labelKey };
  }

  return (
    <div className="app">
      <header className="header">
        <h1>AskYourData</h1>
        <p>Ask business questions in plain English. Get SQL, results, and an insight — instantly.</p>
      </header>

      <div className="examples">
        {EXAMPLE_QUESTIONS.map((q) => (
          <button key={q} className="chip" onClick={() => runQuery(q)} disabled={loading}>
            {q}
          </button>
        ))}
      </div>

      <form
        className="input-row"
        onSubmit={(e) => {
          e.preventDefault();
          runQuery();
        }}
      >
        <input
          type="text"
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          placeholder="e.g. Which customers spent the most in the last 90 days?"
          disabled={loading}
        />
        <button type="submit" disabled={loading}>
          {loading ? "Thinking…" : "Ask"}
        </button>
      </form>

      <div className="results">
        {history.map((item, idx) => (
          <div className="result-card" key={idx}>
            <div className="q">{item.question}</div>

            {item.error ? (
              <div className="error">{item.error}</div>
            ) : (
              <>
                <div className="insight">{item.insight}</div>

                <details className="sql-toggle">
                  <summary>View generated SQL</summary>
                  <pre>{item.sql}</pre>
                </details>

                {item.rows && item.rows.length > 0 && (
                  <>
                    {tryChartable(item.rows) && (
                      <div className="chart-wrap">
                        <ResponsiveContainer width="100%" height={260}>
                          <BarChart data={item.rows}>
                            <CartesianGrid strokeDasharray="3 3" />
                            <XAxis dataKey={tryChartable(item.rows).labelKey} tick={{ fontSize: 11 }} />
                            <YAxis />
                            <Tooltip />
                            <Bar dataKey={tryChartable(item.rows).numericKey} fill="#6366f1" radius={[4, 4, 0, 0]} />
                          </BarChart>
                        </ResponsiveContainer>
                      </div>
                    )}

                    <div className="table-wrap">
                      <table>
                        <thead>
                          <tr>
                            {Object.keys(item.rows[0]).map((col) => (
                              <th key={col}>{col}</th>
                            ))}
                          </tr>
                        </thead>
                        <tbody>
                          {item.rows.slice(0, 20).map((row, ridx) => (
                            <tr key={ridx}>
                              {Object.values(row).map((val, vidx) => (
                                <td key={vidx}>{String(val)}</td>
                              ))}
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </>
                )}
              </>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}

export default App;
