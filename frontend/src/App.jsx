import { useState } from 'react'
import ReactMarkdown from 'react-markdown'
import { createAgent } from './api/agentApi'
import './App.css'

function App() {
  const [agentName, setAgentName] = useState('')
  const [description, setDescription] = useState('')
  const [sampleInput, setSampleInput] = useState('')
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)

  const handleCreateAgent = async () => {
    if (!agentName.trim() || !description.trim()) return;

    setLoading(true);
    setError(null);
    setResult(null);

    try {
      const data = await createAgent({
        agent_name: agentName,
        agent_description: description,
        sample_input: sampleInput
      });
      setResult(data);
    } catch (err) {
      setError("Failed to create agent. Is the backend running?");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="container">
      <h1>Agent Factory</h1>
      <p>Build your production-ready agents from natural language.</p>
      <div className='inner'>
        <div className="card">
          <div className="input-group">
            <label htmlFor="agent-name">Agent Name</label>
            <input
              id="agent-name"
              type="text"
              placeholder="e.g. DocumentExtractor"
              value={agentName}
              onChange={(e) => setAgentName(e.target.value)}
            />
          </div>

          <div className="input-group">
            <label htmlFor="agent-desc">Agent Description</label>
            <textarea
              id="agent-desc"
              placeholder="Describe what your agent should do, including roles and policies..."
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              rows={4}
            />
          </div>

          <div className="input-group">
            <label htmlFor="sample-input">Sample Input</label>
            <input
              id="sample-input"
              type="text"
              placeholder="Example text the agent will process"
              value={sampleInput}
              onChange={(e) => setSampleInput(e.target.value)}
            />
          </div>

          <button
            onClick={handleCreateAgent}
            disabled={loading || !description.trim() || !agentName.trim()}
          >
            {loading ? 'Generating...' : 'Generate Agent'}
          </button>
        </div>

        {error && <div className="error-box">{error}</div>}

        {result && (
          <>
            <div className="result-box">
              <h3>Agent Created Successfully</h3>
              <div className="details">
                <p><strong>Agent ID:</strong> {result.agent_id}</p>
                <p><strong>Package Name:</strong> <code>{result.agent_slug}</code></p>
                <p><strong>Install Status:</strong> <span className={`status-${result.install_status.includes('failed') ? 'error' : 'success'}`}>{result.install_status}</span></p>
                <p><strong>Path:</strong> <code>{result.path}</code></p>
                <p><strong>Files Created:</strong></p>
                <ul>
                  {result.files_created.map(file => (
                    <li key={file}>{file}</li>
                  ))}
                </ul>
              </div>
            </div>

            <div className="readme-section">
              <h2>Agent Documentation (README.md)</h2>
              <div className="markdown-body">
                <ReactMarkdown>{result.readme_content}</ReactMarkdown>
              </div>
            </div>
          </>
        )}
      </div>
    </div>
  )
}

export default App
