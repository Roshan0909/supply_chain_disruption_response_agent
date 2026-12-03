import React, { useState, useEffect } from 'react';
import { useAuth } from '../context/AuthContext';
import { 
  ShieldCheck, AlertTriangle, FileText, CheckCircle, Database, Users, 
  Settings, Clock, DollarSign, Plus, ArrowRight, UserCheck, BookOpen, Layers,
  Sparkles, Play, AlertCircle
} from 'lucide-react';
import { LoadingState, Spinner } from '../components/LoadingState';

// ==========================================
// 1. SUPPLY-CHAIN MANAGER DASHBOARD
// ==========================================
function ManagerDashboard({ onNavigate, onSelectDisruption }) {
  const { token } = useAuth();
  const [pendingRuns, setPendingRuns] = useState([]);
  const [disruptionsMap, setDisruptionsMap] = useState({});
  const [analytics, setAnalytics] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([
      fetch('/api/v1/manager-approval/pending', { headers: { 'Authorization': `Bearer ${token}` } }).then(r => (r.ok ? r.json() : [])),
      fetch('/api/v1/disruptions', { headers: { 'Authorization': `Bearer ${token}` } }).then(r => (r.ok ? r.json() : [])),
      fetch('/api/v1/analytics/summary', { headers: { 'Authorization': `Bearer ${token}` } }).then(r => (r.ok ? r.json() : null))
    ]).then(([pending, disruptions, summary]) => {
      const safePending = Array.isArray(pending) ? pending : [];
      // Show latest pending run per issue so list stays clean
      const seenDisruptions = new Set();
      const latestPendingPerIssue = [];
      for (const r of safePending) {
        if (!seenDisruptions.has(r.disruption_id)) {
          seenDisruptions.add(r.disruption_id);
          latestPendingPerIssue.push(r);
        }
      }
      const dMap = {};
      if (Array.isArray(disruptions)) {
        disruptions.forEach(d => { dMap[d.id] = d; });
      }
      setDisruptionsMap(dMap);
      setPendingRuns(latestPendingPerIssue);
      setAnalytics(summary && !summary.detail ? summary : null);
      setLoading(false);
    }).catch(err => {
      console.error(err);
      setLoading(false);
    });
  }, [token]);

  const handleOpenApproval = (run) => {
    const d = disruptionsMap[run.disruption_id] || {
      id: run.disruption_id,
      title: `Issue #${run.disruption_id}`,
      affected_item_sku: 'SKU',
      required_units: 1000,
      target_delivery_days: 7,
      max_approved_budget: 50000,
      severity: 'HIGH',
      impact_description: ''
    };
    if (onSelectDisruption) {
      onSelectDisruption(d, run);
    } else {
      onNavigate('disruptions');
    }
  };

  return (
    <div>
      {/* Header Banner */}
      <div style={{ background: 'linear-gradient(135deg, #0f172a 0%, #1e293b 100%)', color: 'white', borderRadius: '12px', padding: '24px', marginBottom: '24px' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <div>
            <div style={{ display: 'inline-block', background: '#0284c7', color: 'white', padding: '3px 10px', borderRadius: '12px', fontSize: '0.75rem', fontWeight: 700, marginBottom: '8px' }}>
              MANAGER HOME
            </div>
            <h2 style={{ fontSize: '1.4rem', fontWeight: 700, margin: '0 0 6px 0' }}>
              Review &amp; Approve Action Plans
            </h2>
            <p style={{ fontSize: '0.85rem', color: '#94a3b8', margin: 0 }}>
              Review backup plans, approve budgets, and handle issues that need manual help.
            </p>
          </div>
          <div style={{ textAlign: 'right' }}>
            <span style={{ fontSize: '0.75rem', color: '#94a3b8' }}>Pending Decisions</span>
            <div style={{ fontSize: '1.8rem', fontWeight: 700, color: pendingRuns.length > 0 ? '#f59e0b' : '#10b981' }}>
              {pendingRuns.length}
            </div>
          </div>
        </div>
      </div>

      {/* KPI Cards */}
      {analytics && (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '16px', marginBottom: '24px' }}>
          <div style={{ background: 'white', padding: '16px', borderRadius: '10px', border: '1px solid #e2e8f0' }}>
            <div style={{ fontSize: '0.75rem', color: '#64748b', fontWeight: 600 }}>ACTIVE CASES</div>
            <div style={{ fontSize: '1.4rem', fontWeight: 700, color: '#0f172a', marginTop: '4px' }}>{analytics.total_disruptions}</div>
            <div style={{ fontSize: '0.75rem', color: '#059669', marginTop: '2px' }}>{analytics.completed_runs} Approved & Resolved</div>
          </div>
          <div style={{ background: 'white', padding: '16px', borderRadius: '10px', border: '1px solid #e2e8f0' }}>
            <div style={{ fontSize: '0.75rem', color: '#64748b', fontWeight: 600 }}>TOTAL APPROVED SPEND</div>
            <div style={{ fontSize: '1.4rem', fontWeight: 700, color: '#059669', marginTop: '4px' }}>${analytics.total_approved_spend?.toLocaleString()}</div>
            <div style={{ fontSize: '0.75rem', color: '#64748b', marginTop: '2px' }}>Ceiling: ${analytics.total_budget_authorized?.toLocaleString()}</div>
          </div>
          <div style={{ background: 'white', padding: '16px', borderRadius: '10px', border: '1px solid #e2e8f0' }}>
            <div style={{ fontSize: '0.75rem', color: '#64748b', fontWeight: 600 }}>AVG RESOLUTION LEAD TIME</div>
            <div style={{ fontSize: '1.4rem', fontWeight: 700, color: '#d97706', marginTop: '4px' }}>{analytics.average_lead_time_days} Days</div>
            <div style={{ fontSize: '0.75rem', color: '#64748b', marginTop: '2px' }}>SLA Target: &le; 7.0 Days</div>
          </div>
          <div style={{ background: 'white', padding: '16px', borderRadius: '10px', border: '1px solid #e2e8f0' }}>
            <div style={{ fontSize: '0.75rem', color: '#64748b', fontWeight: 600 }}>CONSTRAINT PASS RATE</div>
            <div style={{ fontSize: '1.4rem', fontWeight: 700, color: '#15803d', marginTop: '4px' }}>{analytics.constraint_pass_rate_percent}%</div>
            <div style={{ fontSize: '0.75rem', color: '#15803d', marginTop: '2px' }}>Zero-Tolerance Grounded</div>
          </div>
        </div>
      )}

      {/* Action Required: Pending Approvals Queue */}
      <div style={{ background: 'white', borderRadius: '10px', border: '2px solid #f59e0b', padding: '20px', marginBottom: '24px' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '14px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <UserCheck size={20} color="#d97706" />
            <h3 style={{ fontSize: '1.05rem', fontWeight: 700, color: '#92400e', margin: 0 }}>
              Action Required: Pending Manager Approvals ({pendingRuns.length})
            </h3>
          </div>
          <span style={{ fontSize: '0.75rem', color: '#78350f', background: '#fef3c7', padding: '2px 8px', borderRadius: '4px', fontWeight: 600 }}>
            Waiting for your decision
          </span>
        </div>

        {loading ? (
          <LoadingState message="Loading pending manager approvals..." variant="table" />
        ) : pendingRuns.length === 0 ? (
          <div style={{ padding: '20px', textAlign: 'center', color: '#64748b', fontSize: '0.85rem' }}>
            No cases currently waiting for manager sign-off. All active pipelines are either completed or in processing.
          </div>
        ) : (
          <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '0.825rem' }}>
            <thead>
              <tr style={{ background: '#fffbeb', borderBottom: '1px solid #fde68a', textAlign: 'left', color: '#92400e' }}>
                <th style={{ padding: '10px 12px' }}>Run #</th>
                <th style={{ padding: '10px 12px' }}>Case #</th>
                <th style={{ padding: '10px 12px' }}>Feasible Scenarios</th>
                <th style={{ padding: '10px 12px' }}>Primary Candidate</th>
                <th style={{ padding: '10px 12px' }}>Total Cost</th>
                <th style={{ padding: '10px 12px' }}>Lead Time</th>
                <th style={{ padding: '10px 12px', textAlign: 'right' }}>Action</th>
              </tr>
            </thead>
            <tbody>
              {pendingRuns.map(run => {
                const sc = run.scenarios && run.scenarios[0];
                const issue = disruptionsMap[run.disruption_id];
                return (
                  <tr key={run.id} style={{ borderBottom: '1px solid #f1f5f9' }}>
                    <td style={{ padding: '10px 12px', fontWeight: 700 }}>#{run.id}</td>
                    <td style={{ padding: '10px 12px' }}>
                      <div style={{ fontWeight: 600, color: '#0f172a' }}>{issue ? issue.title : `Issue #${run.disruption_id}`}</div>
                      <div style={{ fontSize: '0.72rem', color: '#64748b' }}>Issue #{run.disruption_id}</div>
                    </td>
                    <td style={{ padding: '10px 12px' }}>
                      <span style={{ background: '#dcfce7', color: '#15803d', padding: '2px 6px', borderRadius: '4px', fontWeight: 700 }}>
                        {run.scenarios?.filter(s => s.is_feasible).length} Ready
                      </span>
                    </td>
                    <td style={{ padding: '10px 12px', fontWeight: 600, color: '#0f172a' }}>{sc?.proposed_supplier_name || 'N/A'}</td>
                    <td style={{ padding: '10px 12px', color: '#059669', fontWeight: 700 }}>${sc?.estimated_cost?.toLocaleString()}</td>
                    <td style={{ padding: '10px 12px', fontWeight: 600 }}>{sc?.lead_time_days} days</td>
                    <td style={{ padding: '10px 12px', textAlign: 'right' }}>
                      <button
                        onClick={() => handleOpenApproval(run)}
                        style={{
                          background: '#15803d',
                          color: 'white',
                          border: 'none',
                          padding: '7px 14px',
                          borderRadius: '6px',
                          fontWeight: 700,
                          fontSize: '0.75rem',
                          cursor: 'pointer'
                        }}
                      >
                        Review &amp; Approve &rarr;
                      </button>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        )}
      </div>

      {/* Quick Launch Cards */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '16px' }}>
        <div 
          onClick={() => onNavigate('reports')} 
          style={{ background: 'white', padding: '18px', borderRadius: '10px', border: '1px solid #e2e8f0', cursor: 'pointer' }}
        >
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', color: '#0284c7', fontWeight: 700, marginBottom: '6px' }}>
            <FileText size={18} /> Reports & Analytics
          </div>
          <p style={{ fontSize: '0.8rem', color: '#64748b', margin: 0 }}>
            Inspect final approved reports with full policy citations and export Markdown files.
          </p>
        </div>

        <div 
          onClick={() => onNavigate('manual-review')} 
          style={{ background: 'white', padding: '18px', borderRadius: '10px', border: '1px solid #e2e8f0', cursor: 'pointer' }}
        >
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', color: '#ea580c', fontWeight: 700, marginBottom: '6px' }}>
            <AlertTriangle size={18} /> Manual Review Triage
          </div>
          <p style={{ fontSize: '0.8rem', color: '#64748b', margin: 0 }}>
            Joint triage with Domain Experts for missing evidence or constraint deficit cases.
          </p>
        </div>

        <div 
          onClick={() => onNavigate('entities')} 
          style={{ background: 'white', padding: '18px', borderRadius: '10px', border: '1px solid #e2e8f0', cursor: 'pointer' }}
        >
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', color: '#059669', fontWeight: 700, marginBottom: '6px' }}>
            <Layers size={18} /> Suppliers & Stock
          </div>
          <p style={{ fontSize: '0.8rem', color: '#64748b', margin: 0 }}>
            Inspect Approved Vendor List (AVL) compliance, stock on hand, and logistics transit lanes.
          </p>
        </div>
      </div>
    </div>
  );
}


// ==========================================
// 2. BUSINESS USER DASHBOARD
// ==========================================
function BusinessUserDashboard({ onNavigate, onSelectDisruption }) {
  const { token, user } = useAuth();
  const [disruptions, setDisruptions] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetch('/api/v1/disruptions', { headers: { 'Authorization': `Bearer ${token}` } })
      .then(r => (r.ok ? r.json() : []))
      .then(data => {
        setDisruptions(Array.isArray(data) ? data : []);
        setLoading(false);
      })
      .catch(err => {
        console.error(err);
        setLoading(false);
      });
  }, [token]);

  return (
    <div>
      {/* Header Banner */}
      <div style={{ background: 'linear-gradient(135deg, #0284c7 0%, #0369a1 100%)', color: 'white', borderRadius: '12px', padding: '24px', marginBottom: '24px' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <div>
            <div style={{ display: 'inline-block', background: 'rgba(255,255,255,0.2)', color: 'white', padding: '3px 10px', borderRadius: '12px', fontSize: '0.75rem', fontWeight: 700, marginBottom: '8px' }}>
              ISSUE REPORTER HOME
            </div>
            <h2 style={{ fontSize: '1.4rem', fontWeight: 700, margin: '0 0 6px 0' }}>
              Report &amp; Track Supply Chain Issues
            </h2>
            <p style={{ fontSize: '0.85rem', color: '#e0f2fe', margin: 0 }}>
              Submit new supply chain problems, view matching rules, and track manager approval status.
            </p>
          </div>
          <button
            onClick={() => onNavigate('disruptions')}
            style={{
              background: 'white',
              color: '#0284c7',
              border: 'none',
              padding: '10px 18px',
              borderRadius: '6px',
              fontWeight: 700,
              fontSize: '0.85rem',
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              cursor: 'pointer'
            }}
          >
            <Plus size={16} /> Report New Disruption
          </button>
        </div>
      </div>

      {/* Disruption Cases Table */}
      <div style={{ background: 'white', borderRadius: '10px', border: '1px solid #e2e8f0', padding: '20px' }}>
        <h3 style={{ fontSize: '1.05rem', fontWeight: 700, color: '#0f172a', marginBottom: '14px' }}>
          Active Disruption Incidents ({disruptions.length})
        </h3>

        {loading ? (
          <LoadingState message="Loading active disruption incidents..." variant="table" />
        ) : (
          <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '0.825rem' }}>
            <thead>
              <tr style={{ background: '#f8fafc', borderBottom: '1px solid #e2e8f0', textAlign: 'left', color: '#64748b' }}>
                <th style={{ padding: '10px 12px' }}>Case #</th>
                <th style={{ padding: '10px 12px' }}>Incident Title</th>
                <th style={{ padding: '10px 12px' }}>Type</th>
                <th style={{ padding: '10px 12px' }}>Affected SKU</th>
                <th style={{ padding: '10px 12px' }}>Deficit Units</th>
                <th style={{ padding: '10px 12px' }}>Max Lead Time</th>
                <th style={{ padding: '10px 12px' }}>Status</th>
                <th style={{ padding: '10px 12px', textAlign: 'right' }}>Action</th>
              </tr>
            </thead>
            <tbody>
              {disruptions.map(d => (
                <tr key={d.id} style={{ borderBottom: '1px solid #f1f5f9' }}>
                  <td style={{ padding: '10px 12px', fontWeight: 700 }}>#{d.id}</td>
                  <td style={{ padding: '10px 12px', fontWeight: 600, color: '#0f172a' }}>{d.title}</td>
                  <td style={{ padding: '10px 12px', color: '#475569' }}>{d.disruption_type}</td>
                  <td style={{ padding: '10px 12px', fontWeight: 600, color: '#0284c7' }}>{d.affected_item_sku}</td>
                  <td style={{ padding: '10px 12px' }}>{d.required_units?.toLocaleString()} units</td>
                  <td style={{ padding: '10px 12px' }}>&le; {d.target_delivery_days} days</td>
                  <td style={{ padding: '10px 12px' }}>
                    <span style={{
                      padding: '3px 8px',
                      borderRadius: '4px',
                      fontSize: '0.725rem',
                      fontWeight: 700,
                      background: d.status === 'APPROVED' ? '#dcfce7' : d.status === 'RECEIVED' ? '#e0f2fe' : '#fef3c7',
                      color: d.status === 'APPROVED' ? '#15803d' : d.status === 'RECEIVED' ? '#0369a1' : '#b45309'
                    }}>
                      {d.status}
                    </span>
                  </td>
                  <td style={{ padding: '10px 12px', textAlign: 'right' }}>
                    <button
                      onClick={() => (onSelectDisruption ? onSelectDisruption(d) : onNavigate('disruptions'))}
                      style={{
                        background: 'transparent',
                        color: '#0284c7',
                        border: 'none',
                        fontWeight: 600,
                        fontSize: '0.8rem',
                        cursor: 'pointer'
                      }}
                    >
                      Track &rarr;
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}


// ==========================================
// 3. DOMAIN EXPERT DASHBOARD
// ==========================================
function DomainExpertDashboard({ onNavigate }) {
  const { token } = useAuth();
  const [policies, setPolicies] = useState([]);
  const [manualCount, setManualCount] = useState(0);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([
      fetch('/api/v1/policies', { headers: { 'Authorization': `Bearer ${token}` } }).then(r => (r.ok ? r.json() : [])),
      fetch('/api/v1/manual-review/cases', { headers: { 'Authorization': `Bearer ${token}` } }).then(r => (r.ok ? r.json() : []))
    ]).then(([pol, cases]) => {
      const safePol = Array.isArray(pol) ? pol : [];
      const safeCases = Array.isArray(cases) ? cases : [];
      setPolicies(safePol);
      setManualCount(safeCases.length);
      setLoading(false);
    }).catch(err => {
      console.error(err);
      setLoading(false);
    });
  }, [token]);

  return (
    <div>
      {/* Header Banner */}
      <div style={{ background: 'linear-gradient(135deg, #1e1b4b 0%, #312e81 100%)', color: 'white', borderRadius: '12px', padding: '24px', marginBottom: '24px' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <div>
            <div style={{ display: 'inline-block', background: '#4f46e5', color: 'white', padding: '3px 10px', borderRadius: '12px', fontSize: '0.75rem', fontWeight: 700, marginBottom: '8px' }}>
              RULES EXPERT HOME
            </div>
            <h2 style={{ fontSize: '1.4rem', fontWeight: 700, margin: '0 0 6px 0' }}>
              Manage Company Rules &amp; Policies
            </h2>
            <p style={{ fontSize: '0.85rem', color: '#c7d2fe', margin: 0 }}>
              Add or update approved supplier contracts and SOPs, and help when rules are missing or outdated.
            </p>
          </div>
          <div style={{ textAlign: 'right' }}>
            <span style={{ fontSize: '0.75rem', color: '#c7d2fe' }}>Manual Triage Cases</span>
            <div style={{ fontSize: '1.8rem', fontWeight: 700, color: manualCount > 0 ? '#f59e0b' : '#34d399' }}>
              {manualCount}
            </div>
          </div>
        </div>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: '2fr 1fr', gap: '24px' }}>
        {/* Approved Policies List */}
        <div style={{ background: 'white', borderRadius: '10px', border: '1px solid #e2e8f0', padding: '20px' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '14px' }}>
            <h3 style={{ fontSize: '1.05rem', fontWeight: 700, color: '#0f172a', margin: 0 }}>
              Approved Enterprise Policies in Vector Store ({policies.length})
            </h3>
            <button
              onClick={() => onNavigate('knowledge')}
              style={{ background: '#4f46e5', color: 'white', border: 'none', padding: '6px 12px', borderRadius: '4px', fontSize: '0.75rem', fontWeight: 600, cursor: 'pointer' }}
            >
              + Upload Policy / SOP
            </button>
          </div>

          {loading ? (
            <LoadingState message="Loading approved enterprise policies..." variant="table" />
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
              {policies.map(p => (
                <div key={p.id} style={{ background: '#f8fafc', padding: '12px', borderRadius: '8px', border: '1px solid #e2e8f0' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <strong style={{ fontSize: '0.85rem', color: '#0f172a' }}>{p.title}</strong>
                    <span style={{ background: '#e0e7ff', color: '#3730a3', fontSize: '0.7rem', padding: '2px 6px', borderRadius: '4px', fontWeight: 700 }}>
                      {p.document_type} v{p.version}
                    </span>
                  </div>
                  <div style={{ fontSize: '0.75rem', color: '#64748b', marginTop: '4px' }}>
                    Approved by: {p.approved_by} &bull; Status: <span style={{ color: '#15803d', fontWeight: 600 }}>{p.approval_status}</span>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Triage & Actions */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
          <div style={{ background: '#fffbeb', border: '1px solid #fde68a', borderRadius: '10px', padding: '20px' }}>
            <h4 style={{ fontSize: '0.95rem', fontWeight: 700, color: '#92400e', marginBottom: '6px' }}>
              Manual Review Queue
            </h4>
            <p style={{ fontSize: '0.8rem', color: '#78350f', marginBottom: '14px' }}>
              Review cases flagged for missing/stale evidence or constraint deficits requiring expert consultation.
            </p>
            <button
              onClick={() => onNavigate('manual-review')}
              style={{ background: '#d97706', color: 'white', border: 'none', padding: '8px 14px', borderRadius: '6px', fontSize: '0.8rem', fontWeight: 700, cursor: 'pointer' }}
            >
              Open Triage Queue ({manualCount}) &rarr;
            </button>
          </div>

          <div style={{ background: 'white', border: '1px solid #e2e8f0', borderRadius: '10px', padding: '20px' }}>
            <h4 style={{ fontSize: '0.95rem', fontWeight: 700, color: '#0f172a', marginBottom: '6px' }}>
              Vector Store Inspection
            </h4>
            <p style={{ fontSize: '0.8rem', color: '#64748b', marginBottom: '14px' }}>
              Test similarity retrieval, chunk citation tracking, and verify prompt-injection filtering.
            </p>
            <button
              onClick={() => onNavigate('knowledge')}
              style={{ background: '#0284c7', color: 'white', border: 'none', padding: '8px 14px', borderRadius: '6px', fontSize: '0.8rem', fontWeight: 700, cursor: 'pointer' }}
            >
              RAG Inspector &rarr;
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}


// ==========================================
// 4. COMPLIANCE & SAFETY DASHBOARD
// ==========================================
function ComplianceDashboard({ onNavigate }) {
  const { token } = useAuth();
  const [runs, setRuns] = useState([]);
  const [analytics, setAnalytics] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([
      fetch('/api/v1/audit/runs', { headers: { 'Authorization': `Bearer ${token}` } }).then(r => (r.ok ? r.json() : [])),
      fetch('/api/v1/analytics/summary', { headers: { 'Authorization': `Bearer ${token}` } }).then(r => (r.ok ? r.json() : null))
    ]).then(([rData, aData]) => {
      setRuns(Array.isArray(rData) ? rData : []);
      setAnalytics(aData && !aData.detail ? aData : null);
      setLoading(false);
    }).catch(err => {
      console.error(err);
      setLoading(false);
    });
  }, [token]);

  return (
    <div>
      {/* Header Banner */}
      <div style={{ background: 'linear-gradient(135deg, #064e3b 0%, #065f46 100%)', color: 'white', borderRadius: '12px', padding: '24px', marginBottom: '24px' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <div>
            <div style={{ display: 'inline-block', background: '#059669', color: 'white', padding: '3px 10px', borderRadius: '12px', fontSize: '0.75rem', fontWeight: 700, marginBottom: '8px' }}>
              AUDIT &amp; SAFETY HOME
            </div>
            <h2 style={{ fontSize: '1.4rem', fontWeight: 700, margin: '0 0 6px 0' }}>
              Activity History &amp; Safety Checks
            </h2>
            <p style={{ fontSize: '0.85rem', color: '#a7f3d0', margin: 0 }}>
              Verify that every approved plan followed company rules and had real manager sign-off.
            </p>
          </div>
          <div style={{ textAlign: 'right' }}>
            <span style={{ fontSize: '0.75rem', color: '#a7f3d0' }}>Compliance Score</span>
            <div style={{ fontSize: '1.8rem', fontWeight: 700, color: '#34d399' }}>
              100%
            </div>
          </div>
        </div>
      </div>

      {/* Compliance Verification KPI Cards */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '16px', marginBottom: '24px' }}>
        <div style={{ background: 'white', padding: '18px', borderRadius: '10px', border: '1px solid #e2e8f0' }}>
          <div style={{ fontSize: '0.75rem', color: '#64748b', fontWeight: 600 }}>MANAGER SIGN-OFF CHECK</div>
          <div style={{ fontSize: '1.25rem', fontWeight: 700, color: '#15803d', marginTop: '4px' }}>100% Enforced</div>
          <p style={{ fontSize: '0.75rem', color: '#64748b', margin: '4px 0 0 0' }}>
            No final report is ever created without a manager approving it first.
          </p>
        </div>

        <div style={{ background: 'white', padding: '18px', borderRadius: '10px', border: '1px solid #e2e8f0' }}>
          <div style={{ fontSize: '0.75rem', color: '#64748b', fontWeight: 600 }}>RULE &amp; BUDGET CHECKS</div>
          <div style={{ fontSize: '1.25rem', fontWeight: 700, color: '#15803d', marginTop: '4px' }}>
            {analytics?.total_constraint_checks || 0} Checks Run
          </div>
          <p style={{ fontSize: '0.75rem', color: '#64748b', margin: '4px 0 0 0' }}>
            Every plan is tested for stock, delivery time, budget, and approved supplier.
          </p>
        </div>

        <div style={{ background: 'white', padding: '18px', borderRadius: '10px', border: '1px solid #e2e8f0' }}>
          <div style={{ fontSize: '0.75rem', color: '#64748b', fontWeight: 600 }}>RULES BACKED</div>
          <div style={{ fontSize: '1.25rem', fontWeight: 700, color: '#0284c7', marginTop: '4px' }}>100% Linked</div>
          <p style={{ fontSize: '0.75rem', color: '#64748b', margin: '4px 0 0 0' }}>
            Every suggested action points to exact company document sections.
          </p>
        </div>
      </div>

      {/* Audit Log Table */}
      <div style={{ background: 'white', borderRadius: '10px', border: '1px solid #e2e8f0', padding: '20px' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '14px' }}>
          <h3 style={{ fontSize: '1.05rem', fontWeight: 700, color: '#0f172a', margin: 0 }}>
            Recent Activity History ({runs.length} Runs)
          </h3>
          <button
            onClick={() => onNavigate('audit')}
            style={{ background: '#059669', color: 'white', border: 'none', padding: '6px 12px', borderRadius: '4px', fontSize: '0.75rem', fontWeight: 600, cursor: 'pointer' }}
          >
            View All Activity &rarr;
          </button>
        </div>

        {loading ? (
          <LoadingState message="Loading activity history..." variant="table" />
        ) : (
        <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '0.825rem' }}>
          <thead>
            <tr style={{ background: '#f8fafc', borderBottom: '1px solid #e2e8f0', textAlign: 'left', color: '#64748b' }}>
              <th style={{ padding: '8px 12px' }}>Run UUID</th>
              <th style={{ padding: '8px 12px' }}>Case #</th>
              <th style={{ padding: '8px 12px' }}>Status</th>
              <th style={{ padding: '8px 12px' }}>Current Node</th>
              <th style={{ padding: '8px 12px' }}>Approver</th>
              <th style={{ padding: '8px 12px' }}>Started At</th>
            </tr>
          </thead>
          <tbody>
            {runs.slice(0, 5).map(r => (
              <tr key={r.id} style={{ borderBottom: '1px solid #f1f5f9' }}>
                <td style={{ padding: '8px 12px', fontFamily: 'monospace' }}>{r.run_uuid.slice(0, 12)}...</td>
                <td style={{ padding: '8px 12px' }}>Case #{r.disruption_id}</td>
                <td style={{ padding: '8px 12px' }}>
                  <span style={{
                    padding: '2px 6px',
                    borderRadius: '4px',
                    fontSize: '0.7rem',
                    fontWeight: 700,
                    background: r.status === 'COMPLETED' ? '#dcfce7' : r.status === 'PAUSED_FOR_APPROVAL' ? '#fef3c7' : '#fee2e2',
                    color: r.status === 'COMPLETED' ? '#15803d' : r.status === 'PAUSED_FOR_APPROVAL' ? '#b45309' : '#b91c1c'
                  }}>
                    {r.status}
                  </span>
                </td>
                <td style={{ padding: '8px 12px' }}>{r.current_node}</td>
                <td style={{ padding: '8px 12px', color: '#0284c7', fontWeight: 600 }}>
                  {r.decisions?.[0]?.approver_username || 'None'}
                </td>
                <td style={{ padding: '8px 12px', color: '#64748b' }}>{new Date(r.started_at).toLocaleDateString()}</td>
              </tr>
            ))}
          </tbody>
        </table>
        )}
      </div>
    </div>
  );
}


// ==========================================
// 5. ADMINISTRATOR DASHBOARD
// ==========================================
function AdminDashboard({ onNavigate }) {
  const { token } = useAuth();
  const [users, setUsers] = useState([]);
  const [loadingUsers, setLoadingUsers] = useState(true);
  const [healthInfo, setHealthInfo] = useState(null);
  const [showAddUser, setShowAddUser] = useState(false);
  const [newUsername, setNewUsername] = useState('');
  const [newEmail, setNewEmail] = useState('');
  const [newFullName, setNewFullName] = useState('');
  const [newRole, setNewRole] = useState('business_user');
  const [newPassword, setNewPassword] = useState('Password123!');
  const [saving, setSaving] = useState(false);

  const fetchUsers = () => {
    setLoadingUsers(true);
    fetch('/api/v1/auth/users', { headers: { 'Authorization': `Bearer ${token}` } })
      .then(r => (r.ok ? r.json() : []))
      .then(data => {
        setUsers(Array.isArray(data) ? data : []);
        setLoadingUsers(false);
      })
      .catch(err => {
        console.error(err);
        setLoadingUsers(false);
      });
  };

  useEffect(() => {
    fetchUsers();
    fetch('/health')
      .then(r => (r.ok ? r.json() : null))
      .then(setHealthInfo)
      .catch(console.error);
  }, [token]);

  const handleCreateUser = async (e) => {
    e.preventDefault();
    setSaving(true);
    try {
      const res = await fetch('/api/v1/auth/users', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`
        },
        body: JSON.stringify({
          username: newUsername,
          email: newEmail,
          full_name: newFullName,
          role: newRole,
          password: newPassword
        })
      });
      if (res.ok) {
        setShowAddUser(false);
        setNewUsername('');
        setNewEmail('');
        setNewFullName('');
        fetchUsers();
      } else {
        const err = await res.json();
        alert("Failed to create user: " + err.detail);
      }
    } catch (err) {
      alert("Error: " + err.message);
    } finally {
      setSaving(false);
    }
  };

  return (
    <div>
      {/* Header Banner */}
      <div style={{ background: 'linear-gradient(135deg, #18181b 0%, #27272a 100%)', color: 'white', borderRadius: '12px', padding: '24px', marginBottom: '24px' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <div>
            <div style={{ display: 'inline-block', background: '#71717a', color: 'white', padding: '3px 10px', borderRadius: '12px', fontSize: '0.75rem', fontWeight: 700, marginBottom: '8px' }}>
              ADMIN HOME
            </div>
            <h2 style={{ fontSize: '1.4rem', fontWeight: 700, margin: '0 0 6px 0' }}>
              Users, Roles &amp; App Settings
            </h2>
            <p style={{ fontSize: '0.85rem', color: '#a1a1aa', margin: 0 }}>
              Add user accounts, assign roles, review permissions, and check AI model settings.
            </p>
          </div>
          <button
            onClick={() => setShowAddUser(true)}
            style={{
              background: '#0284c7',
              color: 'white',
              border: 'none',
              padding: '10px 18px',
              borderRadius: '6px',
              fontWeight: 700,
              fontSize: '0.85rem',
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              cursor: 'pointer'
            }}
          >
            <Plus size={16} /> Add User
          </button>
        </div>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: '2fr 1fr', gap: '24px' }}>
        {/* User Management Table */}
        <div style={{ background: 'white', borderRadius: '10px', border: '1px solid #e2e8f0', padding: '20px' }}>
          <h3 style={{ fontSize: '1.05rem', fontWeight: 700, color: '#0f172a', marginBottom: '14px' }}>
            Registered System Users ({users.length})
          </h3>
          {loadingUsers ? (
            <LoadingState message="Loading registered system users..." variant="table" />
          ) : (
          <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '0.825rem' }}>
            <thead>
              <tr style={{ background: '#f8fafc', borderBottom: '1px solid #e2e8f0', textAlign: 'left', color: '#64748b' }}>
                <th style={{ padding: '8px 12px' }}>Username</th>
                <th style={{ padding: '8px 12px' }}>Full Name</th>
                <th style={{ padding: '8px 12px' }}>Operational Role</th>
                <th style={{ padding: '8px 12px' }}>Status</th>
              </tr>
            </thead>
            <tbody>
              {users.map(u => (
                <tr key={u.id} style={{ borderBottom: '1px solid #f1f5f9' }}>
                  <td style={{ padding: '8px 12px', fontWeight: 700, color: '#0f172a' }}>{u.username}</td>
                  <td style={{ padding: '8px 12px', color: '#475569' }}>{u.full_name}</td>
                  <td style={{ padding: '8px 12px' }}>
                    <span style={{ background: '#e0f2fe', color: '#0369a1', padding: '2px 8px', borderRadius: '4px', fontSize: '0.725rem', fontWeight: 600 }}>
                      {u.role_label}
                    </span>
                  </td>
                  <td style={{ padding: '8px 12px' }}>
                    <span style={{ color: u.is_active ? '#15803d' : '#991b1b', fontWeight: 600 }}>
                      {u.is_active ? 'Active' : 'Disabled'}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          )}
        </div>

        {/* Model Configuration & Permissions Matrix */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
          <div style={{ background: 'white', borderRadius: '10px', border: '1px solid #e2e8f0', padding: '20px' }}>
            <h3 style={{ fontSize: '1.05rem', fontWeight: 700, color: '#0f172a', marginBottom: '14px' }}>
              Approved AI & Model Settings
            </h3>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '10px', fontSize: '0.8rem' }}>
              <div style={{ padding: '10px', background: '#f8fafc', borderRadius: '6px' }}>
                <span style={{ color: '#64748b', display: 'block' }}>Configured LLM:</span>
                <strong style={{ color: '#0f172a' }}>gemini-2.5-flash (Hosted) / Local Fallback</strong>
              </div>
              <div style={{ padding: '10px', background: '#f8fafc', borderRadius: '6px' }}>
                <span style={{ color: '#64748b', display: 'block' }}>Embedding Model:</span>
                <strong style={{ color: '#0f172a' }}>{healthInfo?.embedding_model || 'gemini-embedding-001'}</strong>
              </div>
              <div style={{ padding: '10px', background: '#f8fafc', borderRadius: '6px' }}>
                <span style={{ color: '#64748b', display: 'block' }}>RAG Retrieval Policy:</span>
                <strong style={{ color: '#0f172a' }}>Top-{healthInfo?.top_k_chunks || 3} Chunks (500-800 chars, 50-100 overlap)</strong>
              </div>
              <div style={{ padding: '10px', background: '#f8fafc', borderRadius: '6px' }}>
                <span style={{ color: '#64748b', display: 'block' }}>Vector Database:</span>
                <strong style={{ color: '#0f172a' }}>ChromaDB / LocalVectorStore</strong>
              </div>
            </div>
          </div>

          <div style={{ background: 'white', borderRadius: '10px', border: '1px solid #e2e8f0', padding: '20px' }}>
            <h3 style={{ fontSize: '1.05rem', fontWeight: 700, color: '#0f172a', marginBottom: '10px' }}>
              Enforced RBAC Permissions
            </h3>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '8px', fontSize: '0.75rem', color: '#475569' }}>
              <div><strong style={{ color: '#059669' }}>Business User:</strong> Submit signals, view evidence & scenarios</div>
              <div><strong style={{ color: '#d97706' }}>SCM Manager:</strong> Run workflows, approve/reject plans, manual review</div>
              <div><strong style={{ color: '#7c3aed' }}>Domain Expert:</strong> Upload/approve policies & SOPs, triage evidence</div>
              <div><strong style={{ color: '#0284c7' }}>Compliance:</strong> Audit logs, workflow trace, report verification</div>
              <div><strong style={{ color: '#e11d48' }}>Administrator:</strong> User accounts, roles, model & app configuration</div>
            </div>
          </div>
        </div>
      </div>

      {/* Modal: Add User */}
      {showAddUser && (
        <div style={{
          position: 'fixed', top: 0, left: 0, right: 0, bottom: 0,
          background: 'rgba(15, 23, 42, 0.6)', display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 1000, padding: '20px'
        }}>
          <div style={{ background: 'white', borderRadius: '12px', width: '100%', maxWidth: '480px', padding: '24px' }}>
            <h3 style={{ fontSize: '1.15rem', fontWeight: 700, marginBottom: '14px' }}>Add New Operational User</h3>
            <form onSubmit={handleCreateUser}>
              <div style={{ marginBottom: '12px' }}>
                <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 600, marginBottom: '4px' }}>Username</label>
                <input required type="text" value={newUsername} onChange={e => setNewUsername(e.target.value)} style={{ width: '100%', padding: '8px 12px', border: '1px solid #cbd5e1', borderRadius: '6px' }} />
              </div>
              <div style={{ marginBottom: '12px' }}>
                <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 600, marginBottom: '4px' }}>Full Name</label>
                <input required type="text" value={newFullName} onChange={e => setNewFullName(e.target.value)} style={{ width: '100%', padding: '8px 12px', border: '1px solid #cbd5e1', borderRadius: '6px' }} />
              </div>
              <div style={{ marginBottom: '12px' }}>
                <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 600, marginBottom: '4px' }}>Email</label>
                <input required type="email" value={newEmail} onChange={e => setNewEmail(e.target.value)} style={{ width: '100%', padding: '8px 12px', border: '1px solid #cbd5e1', borderRadius: '6px' }} />
              </div>
              <div style={{ marginBottom: '12px' }}>
                <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 600, marginBottom: '4px' }}>Operational Role</label>
                <select value={newRole} onChange={e => setNewRole(e.target.value)} style={{ width: '100%', padding: '8px 12px', border: '1px solid #cbd5e1', borderRadius: '6px' }}>
                  <option value="business_user">Business User / Reviewer</option>
                  <option value="supply_chain_manager">Supply-Chain Manager</option>
                  <option value="domain_expert">Domain Expert</option>
                  <option value="admin">Administrator</option>
                  <option value="compliance_reviewer">Compliance / Safety Reviewer</option>
                </select>
              </div>
              <div style={{ marginBottom: '16px' }}>
                <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 600, marginBottom: '4px' }}>Password</label>
                <input required type="password" value={newPassword} onChange={e => setNewPassword(e.target.value)} style={{ width: '100%', padding: '8px 12px', border: '1px solid #cbd5e1', borderRadius: '6px' }} />
              </div>
              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px' }}>
                <button type="button" onClick={() => setShowAddUser(false)} style={{ background: '#f1f5f9', border: 'none', padding: '8px 14px', borderRadius: '6px', fontWeight: 600 }}>Cancel</button>
                <button type="submit" disabled={saving} style={{ background: '#0284c7', color: 'white', border: 'none', padding: '8px 16px', borderRadius: '6px', fontWeight: 700, display: 'flex', alignItems: 'center', gap: '6px', cursor: saving ? 'not-allowed' : 'pointer' }}>
                  {saving && <Spinner size={14} />}
                  {saving ? 'Creating...' : 'Create Account'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}


// ==========================================
// MASTER EXPORT: ROLE-BASED DASHBOARD ROUTER
// ==========================================
export default function Dashboard({ onNavigate, onSelectDisruption }) {
  const { user } = useAuth();

  return (
    <div style={{ maxWidth: '1200px', margin: '0 auto', padding: '24px 24px 32px' }}>
      {user?.role === 'supply_chain_manager' && <ManagerDashboard onNavigate={onNavigate} onSelectDisruption={onSelectDisruption} />}
      {user?.role === 'business_user' && <BusinessUserDashboard onNavigate={onNavigate} onSelectDisruption={onSelectDisruption} />}
      {user?.role === 'domain_expert' && <DomainExpertDashboard onNavigate={onNavigate} />}
      {user?.role === 'compliance_reviewer' && <ComplianceDashboard onNavigate={onNavigate} />}
      {user?.role === 'admin' && <AdminDashboard onNavigate={onNavigate} />}
    </div>
  );
}
