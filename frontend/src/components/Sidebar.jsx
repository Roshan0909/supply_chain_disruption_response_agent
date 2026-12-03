import React, { useState } from 'react';
import { useAuth } from '../context/AuthContext';
import { Spinner } from './LoadingState';
import { 
  LayoutDashboard, AlertCircle, BookOpen, Layers, 
  FileBarChart, AlertTriangle, Shield, Workflow, 
  LogOut, ArrowRightLeft, UserCheck, CheckCircle2, ChevronRight, Sparkles
} from 'lucide-react';

export default function Sidebar({ activeTab, onTabChange, selectedDisruption, onSelectWorkflow, onLaunchDemo }) {
  const { user, logout, demoAccounts, login } = useAuth();
  const [switchingRole, setSwitchingRole] = useState(false);

  const getRoleBadgeStyle = (role) => {
    switch (role) {
      case 'supply_chain_manager':
        return { bg: '#451a03', color: '#fbbf24', border: '#b45309', label: 'Manager' };
      case 'business_user':
        return { bg: '#064e3b', color: '#34d399', border: '#059669', label: 'Reporter' };
      case 'domain_expert':
        return { bg: '#2e1065', color: '#c084fc', border: '#7c3aed', label: 'Rules Expert' };
      case 'compliance_reviewer':
        return { bg: '#083344', color: '#38bdf8', border: '#0284c7', label: 'Auditor' };
      case 'admin':
        return { bg: '#4c0519', color: '#fb7185', border: '#e11d48', label: 'Admin' };
      default:
        return { bg: '#1e293b', color: '#94a3b8', border: '#334155', label: role };
    }
  };

  const getRoleTabs = (role) => {
    switch (role) {
      case 'business_user':
        return [
          { id: 'dashboard', label: 'Home', icon: LayoutDashboard },
          { id: 'disruptions', label: 'Supply Chain Issues', icon: AlertCircle },
          { id: 'knowledge', label: 'Company Rules', icon: BookOpen }
        ];
      case 'supply_chain_manager':
        return [
          { id: 'dashboard', label: 'Manager Home', icon: LayoutDashboard },
          { id: 'disruptions', label: 'All Issues', icon: AlertCircle },
          { id: 'manual-review', label: 'Needs Manual Help', icon: AlertTriangle },
          { id: 'reports', label: 'Final Reports', icon: FileBarChart },
          { id: 'entities', label: 'Suppliers & Stock', icon: Layers },
          { id: 'knowledge', label: 'Company Rules', icon: BookOpen }
        ];
      case 'domain_expert':
        return [
          { id: 'dashboard', label: 'Rules Home', icon: LayoutDashboard },
          { id: 'knowledge', label: 'Company Rules', icon: BookOpen },
          { id: 'manual-review', label: 'Needs Manual Help', icon: AlertTriangle },
          { id: 'entities', label: 'Approved Suppliers', icon: Layers }
        ];
      case 'compliance_reviewer':
        return [
          { id: 'dashboard', label: 'Audit Home', icon: LayoutDashboard },
          { id: 'audit', label: 'Activity History', icon: Shield },
          { id: 'reports', label: 'Approved Reports', icon: FileBarChart },
          { id: 'knowledge', label: 'Company Rules', icon: BookOpen }
        ];
      case 'admin':
      default:
        return [
          { id: 'dashboard', label: 'Users & Settings', icon: LayoutDashboard }
        ];
    }
  };

  const roleBadge = getRoleBadgeStyle(user?.role);
  const roleTabs = getRoleTabs(user?.role);
  const canLaunchCaseDemo = ['business_user', 'supply_chain_manager'].includes(user?.role);

  return (
    <aside style={{
      width: '270px',
      minWidth: '270px',
      height: '100vh',
      position: 'sticky',
      top: 0,
      background: '#0f172a',
      color: '#e2e8f0',
      display: 'flex',
      flexDirection: 'column',
      borderRight: '1px solid #1e293b',
      zIndex: 50,
      userSelect: 'none'
    }}>
      {/* 1. Brand Header */}
      <div style={{
        padding: '20px 18px',
        borderBottom: '1px solid #1e293b',
        display: 'flex',
        alignItems: 'center',
        gap: '12px'
      }}>
        <div style={{
          background: 'linear-gradient(135deg, #0284c7 0%, #0369a1 100%)',
          width: '38px',
          height: '38px',
          borderRadius: '10px',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          boxShadow: '0 4px 12px rgba(2, 132, 199, 0.3)',
          flexShrink: 0
        }}>
          <Shield size={20} color="white" />
        </div>
        <div style={{ overflow: 'hidden' }}>
          <div style={{ fontSize: '0.95rem', fontWeight: 700, color: '#f8fafc', letterSpacing: '-0.2px', whiteSpace: 'nowrap' }}>
            Supply Chain Helper
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '6px', marginTop: '2px' }}>
            <span style={{ fontSize: '0.68rem', color: '#38bdf8', fontWeight: 600 }}>
              Issue & Plan Assistant
            </span>
          </div>
        </div>
      </div>

      {/* 2. Active User & Role Switcher */}
      <div style={{ padding: '14px 16px', borderBottom: '1px solid #1e293b' }}>
        <div style={{
          background: '#1e293b',
          borderRadius: '8px',
          padding: '10px 12px',
          border: '1px solid #334155'
        }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
              <div style={{
                width: '26px',
                height: '26px',
                borderRadius: '50%',
                background: '#0284c7',
                color: 'white',
                fontSize: '0.75rem',
                fontWeight: 700,
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center'
              }}>
                {user?.username ? user.username.charAt(0).toUpperCase() : 'U'}
              </div>
              <div style={{ fontSize: '0.825rem', fontWeight: 600, color: '#f1f5f9', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis', maxWidth: '110px' }}>
                {user?.full_name || user?.username}
              </div>
            </div>
            <span style={{
              fontSize: '0.65rem',
              fontWeight: 700,
              padding: '2px 6px',
              borderRadius: '4px',
              background: roleBadge.bg,
              color: roleBadge.color,
              border: `1px solid ${roleBadge.border}`,
              letterSpacing: '0.3px',
              textTransform: 'uppercase'
            }}>
              {roleBadge.label}
            </span>
          </div>

          {/* Quick Demo Switcher */}
          <div style={{ display: 'flex', alignItems: 'center', gap: '6px', paddingTop: '4px', borderTop: '1px solid #334155' }}>
            {switchingRole ? <Spinner size={12} color="#38bdf8" /> : <ArrowRightLeft size={12} color="#94a3b8" />}
            <select
              value={user?.username}
              disabled={switchingRole}
              onChange={async (e) => {
                const target = demoAccounts.find(a => a.username === e.target.value);
                if (target) {
                  setSwitchingRole(true);
                  try {
                    await login(target.username, target.password);
                  } finally {
                    setSwitchingRole(false);
                  }
                }
              }}
              style={{
                width: '100%',
                background: '#0f172a',
                color: '#cbd5e1',
                border: '1px solid #475569',
                borderRadius: '4px',
                padding: '3px 6px',
                fontSize: '0.72rem',
                cursor: 'pointer'
              }}
            >
              {demoAccounts.map(acc => (
                <option key={acc.username} value={acc.username}>
                  Switch: {acc.role_label}
                </option>
              ))}
            </select>
          </div>
        </div>
      </div>

      {/* 3. Navigation Links */}
      <nav style={{
        flex: 1,
        padding: '14px 10px',
        overflowY: 'auto',
        display: 'flex',
        flexDirection: 'column',
        gap: '4px'
      }}>
        {/* 1-Click Quick Demo Action (only for Business User & Supply-Chain Manager) */}
        {onLaunchDemo && canLaunchCaseDemo && (
          <button
            onClick={onLaunchDemo}
            style={{
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              gap: '8px',
              margin: '0 4px 12px',
              padding: '9px 12px',
              borderRadius: '8px',
              border: 'none',
              background: 'linear-gradient(135deg, #0284c7 0%, #0369a1 100%)',
              color: 'white',
              fontSize: '0.8rem',
              fontWeight: 700,
              cursor: 'pointer',
              boxShadow: '0 2px 8px rgba(2, 132, 199, 0.35)'
            }}
          >
            <Sparkles size={15} /> Try Sample Issue (#1)
          </button>
        )}

        <div style={{
          fontSize: '0.65rem',
          fontWeight: 700,
          color: '#64748b',
          letterSpacing: '1px',
          textTransform: 'uppercase',
          padding: '4px 10px 8px'
        }}>
          Menu
        </div>

        {roleTabs.map(tab => {
          const Icon = tab.icon;
          const isActive = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              onClick={() => onTabChange(tab.id)}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: '10px',
                padding: '9px 12px',
                borderRadius: '6px',
                border: 'none',
                background: isActive ? '#1e293b' : 'transparent',
                color: isActive ? '#f8fafc' : '#94a3b8',
                borderLeft: isActive ? '3px solid #0284c7' : '3px solid transparent',
                textAlign: 'left',
                cursor: 'pointer',
                transition: 'all 0.15s ease',
                width: '100%'
              }}
              onMouseEnter={(e) => {
                if (!isActive) {
                  e.currentTarget.style.background = '#1e293b66';
                  e.currentTarget.style.color = '#f1f5f9';
                }
              }}
              onMouseLeave={(e) => {
                if (!isActive) {
                  e.currentTarget.style.background = 'transparent';
                  e.currentTarget.style.color = '#94a3b8';
                }
              }}
            >
              <Icon size={17} color={isActive ? '#38bdf8' : '#64748b'} style={{ flexShrink: 0 }} />
              <div style={{ flex: 1, overflow: 'hidden' }}>
                <div style={{ fontSize: '0.825rem', fontWeight: isActive ? 600 : 500, whiteSpace: 'nowrap', textOverflow: 'ellipsis', overflow: 'hidden' }}>
                  {tab.label}
                </div>
              </div>
              {isActive && <ChevronRight size={14} color="#38bdf8" />}
            </button>
          );
        })}

        {/* Active Incident Case Section (only for Business User & Supply-Chain Manager) */}
        {selectedDisruption && canLaunchCaseDemo && (
          <div style={{ marginTop: '16px', paddingTop: '14px', borderTop: '1px solid #1e293b' }}>
            <div style={{
              fontSize: '0.65rem',
              fontWeight: 700,
              color: '#38bdf8',
              letterSpacing: '1px',
              textTransform: 'uppercase',
              padding: '4px 10px 8px',
              display: 'flex',
              alignItems: 'center',
              gap: '6px'
            }}>
              <Sparkles size={11} color="#38bdf8" /> Open Issue
            </div>
            <button
              onClick={onSelectWorkflow}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: '10px',
                padding: '9px 12px',
                borderRadius: '6px',
                border: 'none',
                background: activeTab === 'workflow' ? '#1e293b' : 'rgba(2, 132, 199, 0.1)',
                color: activeTab === 'workflow' ? '#38bdf8' : '#e0f2fe',
                borderLeft: activeTab === 'workflow' ? '3px solid #0284c7' : '3px solid #0284c788',
                textAlign: 'left',
                cursor: 'pointer',
                width: '100%'
              }}
            >
              <Workflow size={17} color="#38bdf8" style={{ flexShrink: 0 }} />
              <div style={{ flex: 1, overflow: 'hidden' }}>
                <div style={{ fontSize: '0.8rem', fontWeight: 600, whiteSpace: 'nowrap', textOverflow: 'ellipsis', overflow: 'hidden' }}>
                  Issue #{selectedDisruption.id} Plan
                </div>
                <div style={{ fontSize: '0.68rem', color: '#94a3b8', whiteSpace: 'nowrap', textOverflow: 'ellipsis', overflow: 'hidden' }}>
                  {selectedDisruption.affected_item_sku}
                </div>
              </div>
              <ChevronRight size={14} color="#38bdf8" />
            </button>
          </div>
        )}
      </nav>

      {/* 4. Sidebar Footer */}
      <div style={{
        padding: '14px 14px',
        borderTop: '1px solid #1e293b',
        display: 'flex',
        flexDirection: 'column',
        gap: '10px',
        background: '#0b1120'
      }}>
        {/* Model telemetry badge */}
        <div style={{
          background: '#111827',
          padding: '8px 10px',
          borderRadius: '6px',
          border: '1px solid #1f2937',
          fontSize: '0.7rem'
        }}>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '3px' }}>
            <span style={{ color: '#6b7280', fontWeight: 600 }}>AI ENGINE</span>
            <span style={{ color: '#10b981', fontWeight: 700, display: 'flex', alignItems: 'center', gap: '4px' }}>
              <span style={{ width: '6px', height: '6px', borderRadius: '50%', background: '#10b981' }}></span>
              Ready
            </span>
          </div>
          <div style={{ color: '#d1d5db', fontFamily: 'monospace', fontWeight: 600, fontSize: '0.68rem' }}>
            gemini-2.5-flash
          </div>
          <div style={{ color: '#6b7280', fontSize: '0.65rem', marginTop: '2px' }}>
            Embedding: gemini-embedding-001
          </div>
        </div>

        {/* Sign Out Button */}
        <button
          onClick={logout}
          style={{
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            gap: '8px',
            width: '100%',
            padding: '8px',
            background: 'transparent',
            border: '1px solid #334155',
            borderRadius: '6px',
            color: '#94a3b8',
            fontSize: '0.78rem',
            fontWeight: 600,
            cursor: 'pointer',
            transition: 'all 0.15s ease'
          }}
          onMouseEnter={(e) => {
            e.currentTarget.style.background = '#dc262622';
            e.currentTarget.style.borderColor = '#dc2626';
            e.currentTarget.style.color = '#f87171';
          }}
          onMouseLeave={(e) => {
            e.currentTarget.style.background = 'transparent';
            e.currentTarget.style.borderColor = '#334155';
            e.currentTarget.style.color = '#94a3b8';
          }}
        >
          <LogOut size={14} />
          Sign Out ({user?.username})
        </button>
      </div>
    </aside>
  );
}
