import React from 'react';
import { useAuth } from '../context/AuthContext';
import { Shield, UserCheck, LogOut, ArrowRightLeft } from 'lucide-react';

export default function Navbar() {
  const { user, logout, demoAccounts, login } = useAuth();

  return (
    <header style={{
      background: '#0f172a',
      color: 'white',
      padding: '12px 24px',
      display: 'flex',
      justifyContent: 'space-between',
      alignItems: 'center',
      borderBottom: '1px solid #1e293b'
    }}>
      <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
        <div style={{
          background: '#0284c7',
          padding: '8px',
          borderRadius: '8px',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center'
        }}>
          <Shield size={20} color="white" />
        </div>
        <div>
          <h1 style={{ fontSize: '1.1rem', fontWeight: 600 }}>Supply Chain Disruption Response Agent</h1>
          <p style={{ fontSize: '0.75rem', color: '#94a3b8' }}>BRD v1.3 | Evidence-Grounded, Human-Controlled Agentic AI</p>
        </div>
      </div>

      {user && (
        <div style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
          {/* Quick Demo Role Switcher */}
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', background: '#1e293b', padding: '6px 12px', borderRadius: '6px' }}>
            <ArrowRightLeft size={14} color="#94a3b8" />
            <span style={{ fontSize: '0.75rem', color: '#94a3b8' }}>Switch Role:</span>
            <select
              value={user.username}
              onChange={(e) => {
                const target = demoAccounts.find(a => a.username === e.target.value);
                if (target) login(target.username, target.password);
              }}
              style={{
                background: '#0f172a',
                color: '#e2e8f0',
                border: '1px solid #334155',
                borderRadius: '4px',
                padding: '4px 8px',
                fontSize: '0.75rem'
              }}
            >
              {demoAccounts.map(acc => (
                <option key={acc.username} value={acc.username}>
                  {acc.role_label} ({acc.username})
                </option>
              ))}
            </select>
          </div>

          {/* Active User Badge */}
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <div style={{ textAlign: 'right' }}>
              <div style={{ fontSize: '0.85rem', fontWeight: 600, color: '#f8fafc' }}>
                {user.username}
              </div>
              <div style={{
                fontSize: '0.7rem',
                color: '#38bdf8',
                fontWeight: 500,
                textTransform: 'uppercase',
                letterSpacing: '0.5px'
              }}>
                {user.role_label}
              </div>
            </div>
            <button
              onClick={logout}
              title="Logout"
              style={{
                background: '#334155',
                border: 'none',
                color: '#e2e8f0',
                padding: '8px',
                borderRadius: '6px',
                display: 'flex',
                alignItems: 'center'
              }}
            >
              <LogOut size={16} />
            </button>
          </div>
        </div>
      )}
    </header>
  );
}
