import { useState, useEffect } from 'react';
import StatusHub from './components/StatusHub';
import CommandDeck from './components/CommandDeck';
import './index.css';

const API_BASE = 'http://localhost:8000';

function App() {
  const [status, setStatus] = useState({
    state: 'OFFLINE',
    cycle: 0,
    paused: false,
    active_window: 'Unknown',
    last_confidence: 0
  });

  // Poll status every 500ms
  useEffect(() => {
    const interval = setInterval(async () => {
      try {
        const res = await fetch(`${API_BASE}/status`);
        if (res.ok) {
          const data = await res.json();
          setStatus(data);
        }
      } catch (err) {
        setStatus(prev => ({ ...prev, state: 'OFFLINE' }));
      }
    }, 500);

    return () => clearInterval(interval);
  }, []);

  const sendCommand = async (command) => {
    try {
      await fetch(`${API_BASE}/command`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ command })
      });
    } catch (err) {
      console.error('Command failed:', err);
    }
  };

  return (
    <div className="mission-control">
      <header className="glass-header">
        <h1 className="title">PyXA Mission Control</h1>
        <div className="status-indicator">
          <span className={`status-dot ${status.state.toLowerCase()}`}></span>
          <span className="status-text">{status.state}</span>
        </div>
      </header>

      <main className="dashboard">
        <StatusHub status={status} />
        <CommandDeck onSend={sendCommand} />
      </main>
    </div>
  );
}

export default App;
