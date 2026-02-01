import { useState, useEffect } from 'react';
import './index.css';
import SettingsPanel from './components/SettingsPanel';
import SkillStore from './components/SkillStore';

const API_BASE = 'http://localhost:8000';

// Approval Modal Component
function ApprovalModal() {
  const [pending, setPending] = useState([]);

  useEffect(() => {
    const interval = setInterval(async () => {
      try {
        const res = await fetch(`${API_BASE}/control/pending`);
        if (res.ok) {
          const data = await res.json();
          setPending(data.pending || []);
        }
      } catch (e) { }
    }, 1000);
    return () => clearInterval(interval);
  }, []);

  const handleDecision = async (skillName, decision) => {
    await fetch(`${API_BASE}/control/approve`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ skill_name: skillName, decision })
    });
    setPending(p => p.filter(x => x.skill_name !== skillName));
  };

  if (pending.length === 0) return null;
  const item = pending[0];

  return (
    <div className="modal-overlay">
      <div className="modal">
        <div className="modal-header">
          <div className="modal-icon">🔐</div>
          <div>
            <div className="modal-title">Permission Required</div>
            <div className="modal-subtitle">Community skill wants to run</div>
          </div>
        </div>
        <div className="modal-body">
          <div className="skill-name">{item.skill_name}</div>
          <span className={`risk-badge ${item.risk_level?.toLowerCase()}`}>
            {item.risk_level}
          </span>
        </div>
        <p className="modal-question">
          Allow <strong>{item.skill_name}</strong> to execute?
        </p>
        <div className="modal-actions">
          <button className="modal-btn deny" onClick={() => handleDecision(item.skill_name, 'deny')}>
            ✗ DENY
          </button>
          <button className="modal-btn allow" onClick={() => handleDecision(item.skill_name, 'grant')}>
            ✓ ALLOW
          </button>
        </div>
      </div>
    </div>
  );
}

// Main App
function App() {
  const [activeTab, setActiveTab] = useState('dashboard');
  const [status, setStatus] = useState({
    state: 'OFFLINE',
    cycle: 0,
    paused: false,
    active_window: 'Unknown',
    last_confidence: 0
  });
  const [metrics, setMetrics] = useState({ uptime_seconds: 0, tokens_used: 0 });
  const [command, setCommand] = useState('');

  useEffect(() => {
    const interval = setInterval(async () => {
      try {
        const [statusRes, statsRes] = await Promise.all([
          fetch(`${API_BASE}/status`),
          fetch(`${API_BASE}/stats`)
        ]);
        if (statusRes.ok) setStatus(await statusRes.json());
        if (statsRes.ok) setMetrics(await statsRes.json());
      } catch (err) {
        setStatus(prev => ({ ...prev, state: 'OFFLINE' }));
      }
    }, 1000);
    return () => clearInterval(interval);
  }, []);

  const togglePause = async () => {
    const endpoint = status.paused ? '/control/resume' : '/control/pause';
    await fetch(`${API_BASE}${endpoint}`, { method: 'POST' });
  };

  const sendCommand = async (e) => {
    e.preventDefault();
    if (!command.trim()) return;
    await fetch(`${API_BASE}/command`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ command })
    });
    setCommand('');
  };

  const getStateColor = (state) => {
    const colors = {
      'OBSERVING': '#3b82f6',
      'THINKING': '#f59e0b',
      'DECIDING': '#f59e0b',
      'ACTING': '#10b981',
      'VERIFYING': '#8b5cf6',
      'OFFLINE': '#ef4444',
      'HALTED': '#ef4444'
    };
    return colors[state?.toUpperCase()] || '#6b7280';
  };

  const formatUptime = (seconds) => {
    const h = Math.floor(seconds / 3600);
    const m = Math.floor((seconds % 3600) / 60);
    const s = Math.floor(seconds % 60);
    return `${h.toString().padStart(2, '0')}:${m.toString().padStart(2, '0')}:${s.toString().padStart(2, '0')}`;
  };

  return (
    <div className="app">
      <ApprovalModal />

      {/* Header */}
      <header className="header">
        <div className="header-left">
          <div className="logo">P</div>
          <div>
            <div className="title">PYXA MISSION CONTROL</div>
            <div className="subtitle">
              <span className="status-dot" style={{ backgroundColor: getStateColor(status.state) }}></span>
              {status.state?.toLowerCase() || 'offline'}
            </div>
          </div>
        </div>

        {/* Navigation Tabs */}
        <div className="nav-tabs">
          <button
            className={`nav-tab ${activeTab === 'dashboard' ? 'active' : ''}`}
            onClick={() => setActiveTab('dashboard')}
          >
            🎛️ Dashboard
          </button>
          <button
            className={`nav-tab ${activeTab === 'store' ? 'active' : ''}`}
            onClick={() => setActiveTab('store')}
          >
            🧩 Store
          </button>
        </div>

        <button className="avatar-btn">👁 Avatar</button>
      </header>

      {/* Main Layout */}
      <div className="main">
        {/* Sidebar */}
        <aside className="sidebar">
          <div className="card">
            <div className="card-title">Agent Control</div>
            <button
              className={`pause-btn ${status.paused ? 'paused' : 'running'}`}
              onClick={togglePause}
            >
              {status.paused ? '▶ RESUME' : '⏸ PAUSE'}
            </button>
          </div>

          <div className="card">
            <div className="card-title">Metrics</div>
            <div className="metric-row">
              <span className="metric-label">Tokens Used</span>
              <span className="metric-value">{metrics.tokens_used || 0}</span>
            </div>
            <div className="metric-row">
              <span className="metric-label">Uptime</span>
              <span className="metric-value">{formatUptime(metrics.uptime_seconds || 0)}</span>
            </div>
            <div className="metric-row">
              <span className="metric-label">OODA Cycles</span>
              <span className="metric-value">{status.cycle}</span>
            </div>
          </div>
          <SettingsPanel />
        </aside>

        {/* Content - Conditional Rendering */}
        <div className="content">
          {activeTab === 'dashboard' ? (
            <>
              {/* Stats Grid */}
              <div className="stats-grid">
                <div className="stat-card">
                  <div className="stat-label">State</div>
                  <div className="stat-value state" style={{ color: getStateColor(status.state) }}>
                    {status.state || 'IDLE'}
                  </div>
                </div>
                <div className="stat-card">
                  <div className="stat-label">Cycle</div>
                  <div className="stat-value cycle">{status.cycle}</div>
                </div>
                <div className="stat-card">
                  <div className="stat-label">Confidence</div>
                  <div className="stat-value confidence">
                    {((status.last_confidence || 0) * 100).toFixed(0)}%
                  </div>
                </div>
                <div className="stat-card">
                  <div className="stat-label">Active Window</div>
                  <div className="stat-value window">{status.active_window || 'None'}</div>
                </div>
              </div>

              {/* Command Deck */}
              <div className="command-deck">
                <div className="card-title">Command Deck</div>
                <form className="command-form" onSubmit={sendCommand}>
                  <input
                    className="command-input"
                    type="text"
                    placeholder="Enter command..."
                    value={command}
                    onChange={(e) => setCommand(e.target.value)}
                  />
                  <button className="send-btn" type="submit">Send</button>
                </form>
              </div>
            </>
          ) : (
            <SkillStore />
          )}
        </div>
      </div>
    </div>
  );
}

export default App;
