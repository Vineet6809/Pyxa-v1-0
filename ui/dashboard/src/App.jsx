import { useState, useEffect } from 'react';
import { appWindow, LogicalSize } from '@tauri-apps/api/window';
import './index.css';
import SettingsPanel from './components/SettingsPanel';
import SkillStore from './components/SkillStore';

const API_BASE = 'http://localhost:8000';

// TitleBar Component
function TitleBar({ miniMode, toggleMiniMode }) {
  return (
    <div className="titlebar" data-tauri-drag-region>
      <div className="titlebar-drag-region">
        {/* PyXA */}
      </div>
      <div className="window-controls">
        <div className="window-btn" onClick={toggleMiniMode} title={miniMode ? "Expand" : "Mini Mode"}>
          {miniMode ? '🗖' : '🗕'}
        </div>
        <div className="window-btn" onClick={() => appWindow.minimize()}>
          <svg width="10" height="1" viewBox="0 0 10 1"><path d="M0 0h10v1H0z" fill="currentColor" /></svg>
        </div>
        <div className="window-btn" onClick={() => appWindow.toggleMaximize()}>
          <svg width="10" height="10" viewBox="0 0 10 10"><path d="M0 0h10v10H0V0zm1 1v8h8V1H1z" fill="currentColor" /></svg>
        </div>
        <div className="window-btn close" onClick={() => appWindow.close()}>
          <svg width="10" height="10" viewBox="0 0 10 10"><path d="M0 0h10L5 5l5 5H0l5-5L0 0z" fill="currentColor" /><path d="M1 0L0 1l4 4-4 4 1 1 4-4 4 4 1-1-4-4 4-4-1-1-4 4-4-4z" fill="currentColor" /></svg>
        </div>
      </div>
    </div>
  );
}

// Mini Dashboard Component
function MiniDashboard({ status, togglePause, lastLog }) {
  return (
    <div className="mini-dashboard" data-tauri-drag-region>
      <div className="mini-header-row">
        <div className="mini-status">
          <span className="status-dot" style={{ backgroundColor: status.state === 'ACTING' ? '#10b981' : '#ef4444' }}></span>
          <span className="mini-state">{status.state || 'OFFLINE'}</span>
        </div>
        <button
          className={`mini-pause-btn ${status.paused ? 'paused' : 'running'}`}
          onClick={togglePause}
          title={status.paused ? "Resume" : "Pause"}
        >
          {status.paused ? '▶' : '⏸'}
        </button>
      </div>
      <div className="mini-log">
        {lastLog || "Agent Idle"}
      </div>
    </div>
  );
}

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

// LogViewer Component
function LogViewer({ logs }) {
  return (
    <div className="card log-viewer" style={{ flex: 1, minHeight: '200px', display: 'flex', flexDirection: 'column' }}>
      <div className="card-header">Activity Feed</div>
      <div className="logs-container" style={{ flex: 1, overflowY: 'auto', fontSize: '12px', display: 'flex', flexDirection: 'column', gap: '4px' }}>
        {logs.length === 0 && <div style={{ color: '#64748b', fontStyle: 'italic', padding: '10px' }}>No activity yet...</div>}
        {logs.map((log, i) => (
          <div key={i} className="log-entry" style={{ display: 'flex', gap: '8px', borderBottom: '1px solid #334155', padding: '4px 0' }}>
            <span style={{ color: '#64748b', minWidth: '60px' }}>{log.timestamp}</span>
            <span style={{ color: log.author === 'User' ? '#38bdf8' : log.author === 'PyXA' ? '#22c55e' : '#f59e0b', fontWeight: 'bold' }}>
              {log.author}:
            </span>
            <span style={{ color: '#e2e8f0' }}>{log.message}</span>
          </div>
        ))}
      </div>
    </div>
  );
}

// Main App
function App() {
  const [activeTab, setActiveTab] = useState('dashboard');
  const [miniMode, setMiniMode] = useState(false);
  const [status, setStatus] = useState({
    state: 'OFFLINE',
    cycle: 0,
    paused: false,
    active_window: 'Unknown',
    last_confidence: 0
  });
  const [metrics, setMetrics] = useState({ uptime_seconds: 0, tokens_used: 0 });
  const [command, setCommand] = useState('');
  const [avatarMode, setAvatarMode] = useState('floating');
  const [avatarVisible, setAvatarVisible] = useState(true); // Added missing state

  // Polling for Status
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

  // SSE Stream Listener
  const [logs, setLogs] = useState([]);
  const [lastLog, setLastLog] = useState("Waiting for agent...");

  useEffect(() => {
    const evtSource = new EventSource(`${API_BASE}/stream`);
    evtSource.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        // Ignore trivial logs if needed, or filter
        const logEntry = {
          timestamp: new Date().toLocaleTimeString(),
          author: data.author,
          message: data.message
        };
        setLogs(prev => [logEntry, ...prev].slice(0, 50)); // Keep last 50
        if (data.author === "Thought" || data.author === "PyXA") {
          setLastLog(data.message);
        }
      } catch (e) { }
    };
    return () => evtSource.close();
  }, []);

  // Avatar Focus Logic
  useEffect(() => {
    const handleFocus = () => {
      if (!miniMode) { // Only do this in full mode
        console.log("App focused - Docking Avatar");
        setAvatarMode('docked');
        updateAvatar('docked');
      }
    };

    const handleBlur = () => {
      // Optional: Undock on blur logic if needed
    };

    window.addEventListener('focus', handleFocus);
    window.addEventListener('blur', handleBlur);

    return () => {
      window.removeEventListener('focus', handleFocus);
      window.removeEventListener('blur', handleBlur);
    };
  }, [miniMode]);

  const updateAvatar = async (mode) => {
    try {
      await fetch(`${API_BASE}/control/avatar`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          visible: true,
          mode: mode
        })
      });
    } catch (e) { console.error(e) }
  };

  const toggleAvatar = async () => {
    const newState = !avatarVisible;
    setAvatarVisible(newState);
    try {
      await fetch(`${API_BASE}/control/avatar`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ visible: newState, mode: newState ? 'floating' : 'docked' })
      });
    } catch (e) {
      console.error('Failed to toggle avatar', e);
      setAvatarVisible(!newState);
    }
  };

  const togglePause = async () => {
    try {
      const endpoint = status.paused ? '/control/resume' : '/control/pause';
      await fetch(`${API_BASE}${endpoint}`, { method: 'POST' });
    } catch (e) { console.error(e) }
  };

  const toggleMiniMode = async () => {
    const newMode = !miniMode;
    setMiniMode(newMode);

    if (newMode) {
      // Shrink
      await appWindow.setSize(new LogicalSize(300, 120));
    } else {
      // Restore (Approx default size)
      await appWindow.setSize(new LogicalSize(1000, 700));
    }
  };

  const sendCommand = async (e) => {
    e.preventDefault();
    if (!command.trim()) return;
    try {
      await fetch(`${API_BASE}/command`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ command })
      });
      setCommand('');
    } catch (e) { console.error(e) }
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

  if (miniMode) {
    return (
      <div className="app mini">
        <TitleBar miniMode={true} toggleMiniMode={toggleMiniMode} />
        <MiniDashboard status={status} togglePause={togglePause} lastLog={lastLog} />
      </div>
    );
  }

  return (
    <div className="app">
      <TitleBar miniMode={false} toggleMiniMode={toggleMiniMode} />
      <ApprovalModal />

      {/* Header */}
      <header className="header" data-tauri-drag-region>
        <div className="header-left" data-tauri-drag-region>
          <div className="logo-box">P</div>
          <div className="app-title">PyXA</div>
        </div>

        {/* Navigation Tabs */}
        <div className="nav-tabs">
          <button
            className={`nav-tab ${activeTab === 'dashboard' ? 'active' : ''}`}
            onClick={() => setActiveTab('dashboard')}
          >
            Dashboard
          </button>
          <button
            className={`nav-tab ${activeTab === 'store' ? 'active' : ''}`}
            onClick={() => setActiveTab('store')}
          >
            Store
          </button>
          <button
            className={`nav-tab ${activeTab === 'settings' ? 'active' : ''}`}
            onClick={() => setActiveTab('settings')}
          >
            Settings
          </button>
        </div>

        <button
          className="avatar-btn"
          onClick={toggleAvatar}
        >
          {avatarVisible ? '👁 Hide Avatar' : '👁 Unhide Avatar'}
        </button>
      </header>

      {/* Main Layout */}
      <div className="main">
        {/* Sidebar */}
        <aside className="sidebar">
          <div className="card">
            <div className="card-header">Agent Control</div>
            <button
              className={`pause-btn ${status.paused ? 'paused' : 'running'}`}
              onClick={togglePause}
            >
              {status.paused ? '▶ RESUME' : '⏸ PAUSE'}
            </button>
          </div>

          <div className="card">
            <div className="card-header">Metrics</div>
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

          {/* Settings moved to Tab */}
        </aside>

        {/* Content - Conditional Rendering */}
        {/* Add 'with-avatar' class to reserve space on the right when avatar is visible */}
        <div className={`content ${avatarVisible ? 'with-avatar' : ''}`}>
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

              <LogViewer logs={logs} />

              {/* Command Deck */}
              <div className="command-deck">
                <div className="card-header">Command Deck</div>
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
          ) : activeTab === 'store' ? (
            <SkillStore />
          ) : (
            <div className="p-8 max-w-3xl mx-auto w-full">
              <div className="mb-6">
                <h2 className="text-2xl font-bold text-white mb-2">System Configuration</h2>
                <p className="text-white/40">Manage Cloud Brain keys and Network preferences.</p>
              </div>
              <SettingsPanel />
            </div>
          )}
        </div>
      </div >
    </div >
  );
}

export default App;
