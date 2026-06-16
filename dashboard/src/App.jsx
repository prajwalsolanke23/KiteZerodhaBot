import React, { useState, useEffect } from 'react';
import { Activity, TrendingUp, TrendingDown, Target, ShieldAlert, CheckCircle2, XCircle } from 'lucide-react';
import axios from 'axios';
import './index.css';

const API_URL = 'http://localhost:8000/api';

function App() {
  const [statusData, setStatusData] = useState(null);
  const [loading, setLoading] = useState(true);

  // Poll for live status every 2 seconds
  useEffect(() => {
    const fetchStatus = async () => {
      try {
        const response = await axios.get(`${API_URL}/status`);
        setStatusData(response.data);
        setLoading(false);
      } catch (error) {
        console.error("Error fetching status", error);
      }
    };

    fetchStatus();
    const interval = setInterval(fetchStatus, 2000);
    return () => clearInterval(interval);
  }, []);

  const handleExecute = async (action) => {
    try {
      await axios.post(`${API_URL}/execute`, { action });
      alert(`Successfully triggered Playwright execution for ${action}`);
    } catch (error) {
      alert("Error executing trade: " + (error.response?.data?.detail || error.message));
    }
  };

  const handleReject = async () => {
    try {
      await axios.post(`${API_URL}/reject`);
    } catch (error) {
      alert("Error rejecting trade");
    }
  };

  if (loading || !statusData) {
    return <div className="card" style={{margin: '2rem', textAlign: 'center'}}>Initializing Billionaire Terminal...</div>;
  }

  const isGreen = statusData.current_direction === 'GREEN';
  const isRed = statusData.current_direction === 'RED';

  return (
    <>
      <header className="dashboard-header">
        <h1>Billionaire Terminal</h1>
        <div className={`status-pill ${statusData.status === 'active' ? 'status-active' : 'status-inactive'}`}>
          <div className={statusData.status === 'active' ? 'pulsing-dot' : ''}></div>
          {statusData.status === 'active' ? 'LIVE MONITORING' : 'OFFLINE'}
        </div>
      </header>

      <main>
        <div className="grid-main">
          {/* Main Trend Card */}
          <div className="card">
            <div className="stat-label" style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
              <Activity size={16} /> Current Market Trend
            </div>
            <div className={`stat-value ${isGreen ? 'value-green' : isRed ? 'value-red' : ''}`}>
              {statusData.current_direction}
            </div>
            <div style={{ marginTop: '1rem', color: 'var(--text-muted)' }}>
              Bank Nifty 1000-Point Renko
            </div>
            
            <div className="bricks-container">
              {statusData.recent_bricks.map((dir, idx) => (
                <div key={idx} className={`brick ${dir === 1 ? 'green' : 'red'}`} title={dir === 1 ? 'Bullish Brick' : 'Bearish Brick'} />
              ))}
            </div>
          </div>

          {/* Pricing Card */}
          <div className="card">
            <div className="stat-label" style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
              <Target size={16} /> Last Closed Brick Level
            </div>
            <div className="stat-value">
              ₹{statusData.last_price.toLocaleString()}
            </div>
            <div style={{ marginTop: '1rem', color: 'var(--text-muted)' }}>
              {isGreen ? 'Reversal (Sell) at: ' : 'Reversal (Buy) at: '}
              <strong>₹{(statusData.last_price + (isGreen ? -2000 : 2000)).toLocaleString()}</strong>
            </div>
          </div>

          {/* Backtest Stats Card */}
          <div className="card">
            <div className="stat-label" style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
              <TrendingUp size={16} /> Edge & Analytics
            </div>
            <div style={{ marginTop: '1rem', display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                <span>Historical Win Rate</span>
                <strong className="value-green">63.79%</strong>
              </div>
              <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                <span>Risk/Reward Ratio</span>
                <strong>1 : 10.38</strong>
              </div>
              <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                <span>Total 24y Edge</span>
                <strong className="value-green">+121,000 Points</strong>
              </div>
              <div style={{ display: 'flex', justifyContent: 'space-between', borderTop: '1px solid rgba(255,255,255,0.1)', paddingTop: '0.5rem', marginTop: '0.5rem' }}>
                <span>Current Strategy</span>
                <strong>Continuous SAR</strong>
              </div>
            </div>
          </div>
        </div>

        {/* Action Panel for Signals */}
        {statusData.pending_signal && (
          <div className="card action-panel">
            <ShieldAlert size={48} color="var(--accent-red)" style={{ marginBottom: '1rem' }} />
            <h2 style={{ fontSize: '1.5rem', marginBottom: '0.5rem' }}>ACTION REQUIRED: {statusData.pending_signal}</h2>
            <p style={{ color: 'var(--text-muted)' }}>
              The Renko bot has identified a trend reversal. Please verify margin and authorize the Playwright order execution.
            </p>
            
            <div className="btn-group">
              <button className="btn btn-execute" onClick={() => handleExecute(statusData.pending_signal)}>
                <CheckCircle2 size={20} /> AUTHORIZE EXECUTE
              </button>
              <button className="btn btn-reject" onClick={handleReject}>
                <XCircle size={20} /> REJECT SIGNAL
              </button>
            </div>
          </div>
        )}
      </main>
    </>
  );
}

export default App;
