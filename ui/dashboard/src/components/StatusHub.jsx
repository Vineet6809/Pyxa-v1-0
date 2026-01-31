import { useState, useEffect } from 'react';

function StatusHub({ status }) {
    const [cpuUsage, setCpuUsage] = useState(0);

    // Mock CPU usage (oscillates for visual effect)
    useEffect(() => {
        const interval = setInterval(() => {
            setCpuUsage(Math.floor(Math.random() * 30) + 10);
        }, 1000);
        return () => clearInterval(interval);
    }, []);

    const getStateColor = (state) => {
        switch (state?.toLowerCase()) {
            case 'thinking':
            case 'deciding':
                return '#f59e0b'; // Amber
            case 'acting':
                return '#10b981'; // Green
            case 'observing':
                return '#3b82f6'; // Blue
            case 'halted':
            case 'offline':
                return '#ef4444'; // Red
            default:
                return '#6b7280'; // Gray
        }
    };

    return (
        <section className="status-hub glass-panel">
            <h2>System Status</h2>

            <div className="metrics-grid">
                <div className="metric-card">
                    <span className="metric-label">Agent State</span>
                    <span
                        className="metric-value state"
                        style={{ color: getStateColor(status.state) }}
                    >
                        {status.state || 'IDLE'}
                    </span>
                </div>

                <div className="metric-card">
                    <span className="metric-label">CPU Load</span>
                    <span className="metric-value">{cpuUsage}%</span>
                    <div className="progress-bar">
                        <div
                            className="progress-fill"
                            style={{ width: `${cpuUsage}%` }}
                        ></div>
                    </div>
                </div>

                <div className="metric-card">
                    <span className="metric-label">Cycle</span>
                    <span className="metric-value">{status.cycle}</span>
                </div>

                <div className="metric-card">
                    <span className="metric-label">Active Window</span>
                    <span className="metric-value small">{status.active_window}</span>
                </div>

                <div className="metric-card">
                    <span className="metric-label">Confidence</span>
                    <span className="metric-value">
                        {(status.last_confidence * 100).toFixed(1)}%
                    </span>
                </div>
            </div>
        </section>
    );
}

export default StatusHub;
