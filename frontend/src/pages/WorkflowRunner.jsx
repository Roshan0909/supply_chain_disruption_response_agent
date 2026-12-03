import React, { useState, useEffect } from 'react';
import { useAuth } from '../context/AuthContext';
import { 
  Play, CheckCircle2, XCircle, AlertTriangle, Clock, DollarSign, 
  ShieldCheck, FileText, UserCheck, ArrowRight, RefreshCw, Send, AlertCircle, Sparkles, Download
} from 'lucide-react';
import { LoadingState, Spinner } from '../components/LoadingState';

export default function WorkflowRunner({ disruption, initialRun = null, onBack }) {
  const { token, user } = useAuth();
  const [run, setRun] = useState(initialRun);
  const [fetchingRun, setFetchingRun] = useState(!initialRun);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  // Manager Approval Form
  const [selectedScenarioId, setSelectedScenarioId] = useState(null);
  const [rationale, setRationale] = useState('');
  const [deciding, setDeciding] = useState(false);

  const fetchLatestRun = async () => {
    if (initialRun && initialRun.disruption_id === disruption?.id) {
      setRun(initialRun);
      if (initialRun.scenarios && initialRun.scenarios.length > 0) {
        const feasible = initialRun.scenarios.find(s => s.is_feasible);
        setSelectedScenarioId(feasible ? feasible.id : initialRun.scenarios[0].id);
      }
      setFetchingRun(false);
      return;
    }
    if (!disruption || !token) {
      setFetchingRun(false);
      return;
    }
    setFetchingRun(true);
    setRun(null);
    setError(null);
    try {
      const res = await fetch(`/api/v1/disruptions/${disruption.id}/runs`, {
        headers: { 'Authorization': `Bearer ${token}` }
      });
      if (!res.ok) return;
      const runs = await res.json();
      if (Array.isArray(runs) && runs.length > 0) {
        // Prefer an active run waiting for manager approval if one exists, else latest
        const pending = runs.find(r => r.status === 'PAUSED_FOR_APPROVAL');
        const latest = pending || runs[0];
        setRun(latest);
        if (latest.scenarios && latest.scenarios.length > 0) {
          const feasible = latest.scenarios.find(s => s.is_feasible);
          setSelectedScenarioId(feasible ? feasible.id : latest.scenarios[0].id);
        }
      }
    } catch (err) {
      console.error("Failed to load workflow run:", err);
    } finally {
      setFetchingRun(false);
    }
  };

  useEffect(() => {
    fetchLatestRun();
  }, [disruption, initialRun]);

  const handleTriggerRun = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await fetch(`/api/v1/disruptions/${disruption.id}/run`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`
        }
      });
      if (!res.ok) {
        const errData = await res.json();
        throw new Error(errData.detail || 'Execution failed');
      }
      const data = await res.json();
      setRun(data);
      if (data.scenarios && data.scenarios.length > 0) {
        const feasible = data.scenarios.find(s => s.is_feasible);
        setSelectedScenarioId(feasible ? feasible.id : data.scenarios[0].id);
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleDownloadReport = async (runId) => {
    try {
      const res = await fetch(`/api/v1/reports/${runId}/download`, {
        headers: { 'Authorization': `Bearer ${token}` }
      });
      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        alert('Download failed: ' + (err.detail || res.statusText));
        return;
      }
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `disruption_report_run_${runId}.md`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
    } catch (err) {
      alert('Error downloading report: ' + err.message);
    }
  };

  const handleManagerDecision = async (decision) => {
    if (!rationale.trim()) {
      alert("Please provide a decision reason first.");
      return;
    }
    if (decision === 'APPROVE') {
      const chosen = run?.scenarios?.find(s => s.id === selectedScenarioId);
      if (!chosen || !chosen.is_feasible) {
        alert("Cannot approve a plan that failed any rule or budget check.");
        return;
      }
    }
    setDeciding(true);
    try {
      const res = await fetch(`/api/v1/workflow-runs/${run.id}/decide`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`
        },
        body: JSON.stringify({
          decision,
          rationale,
          scenario_id: selectedScenarioId
        })
      });
      if (!res.ok) {
        const errData = await res.json();
        throw new Error(errData.detail || 'Decision submission failed');
      }
      const updatedRun = await res.json();
      setRun(updatedRun);
      setRationale('');
    } catch (err) {
      alert("Error: " + err.message);
    } finally {
      setDeciding(false);
    }
  };

  const nodes = [
    { num: 1, name: "Read Issue", match: "signal" },
    { num: 2, name: "Check Stock", match: "supplier" },
    { num: 3, name: "Check Rules", match: "policy" },
    { num: 4, name: "Create Plans", match: "scenario" },
    { num: 5, name: "Verify Limits", match: "constraint" },
    { num: 6, name: "Rank Plans", match: "risk" },
    { num: 7, name: "Manager Approval", match: "manager" },
    { num: 8, name: "Final Report", match: "reporting" },
  ];

  const getNodeStatus = (node) => {
    if (!run) return 'pending';
    if (run.status === 'COMPLETED') return 'completed';
    if (run.status === 'PAUSED_FOR_APPROVAL' && node.num === 7) return 'active';
    if (run.current_node && run.current_node.toLowerCase().includes(node.match)) return 'active';
    return 'completed';
  };

  const isManager = user?.role === 'supply_chain_manager';

  return (
    <div style={{ maxWidth: '1200px', margin: '0 auto', padding: '24px' }}>
      {/* Top Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '20px' }}>
        <button
          onClick={onBack}
          style={{ background: 'transparent', border: 'none', color: '#0284c7', fontWeight: 600, fontSize: '0.9rem', cursor: 'pointer' }}
        >
          &larr; Back to All Issues
        </button>

        <div style={{ display: 'flex', gap: '12px', alignItems: 'center' }}>
          <span style={{ fontSize: '0.85rem', color: '#64748b' }}>
            Signed in as: <strong>{user?.username}</strong>
          </span>
          <button
            onClick={handleTriggerRun}
            disabled={loading}
            style={{
              background: '#0284c7',
              color: 'white',
              border: 'none',
              padding: '8px 16px',
              borderRadius: '6px',
              fontWeight: 600,
              fontSize: '0.85rem',
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              cursor: loading ? 'not-allowed' : 'pointer'
            }}
          >
            {loading ? <RefreshCw size={14} className="spin" /> : <Play size={14} />}
            {run ? 'Run Check Again' : 'Start AI Check'}
          </button>
        </div>
      </div>

      {/* Incident Summary Card */}
      <div style={{ background: 'white', borderRadius: '10px', padding: '20px', border: '1px solid #e2e8f0', marginBottom: '24px', boxShadow: '0 1px 3px rgba(0,0,0,0.05)' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '10px' }}>
          <h2 style={{ fontSize: '1.25rem', fontWeight: 700, color: '#0f172a' }}>{disruption.title}</h2>
          <span style={{ background: '#fee2e2', color: '#dc2626', padding: '4px 8px', borderRadius: '4px', fontSize: '0.75rem', fontWeight: 700 }}>
            {disruption.severity}
          </span>
        </div>
        <p style={{ color: '#475569', fontSize: '0.875rem', marginBottom: '16px' }}>{disruption.impact_description}</p>
        
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '16px', background: '#f8fafc', padding: '12px', borderRadius: '8px' }}>
          <div>
            <div style={{ fontSize: '0.75rem', color: '#64748b' }}>Affected SKU</div>
            <div style={{ fontWeight: 700, color: '#0f172a' }}>{disruption.affected_item_sku}</div>
          </div>
          <div>
            <div style={{ fontSize: '0.75rem', color: '#64748b' }}>Required Units</div>
            <div style={{ fontWeight: 700, color: '#0f172a' }}>{disruption.required_units?.toLocaleString()} units</div>
          </div>
          <div>
            <div style={{ fontSize: '0.75rem', color: '#64748b' }}>Delivery Deadline</div>
            <div style={{ fontWeight: 700, color: '#0f172a' }}>&le; {disruption.target_delivery_days} days</div>
          </div>
          <div>
            <div style={{ fontSize: '0.75rem', color: '#64748b' }}>Max Approved Budget</div>
            <div style={{ fontWeight: 700, color: '#059669' }}>${disruption.max_approved_budget?.toLocaleString()} USD</div>
          </div>
        </div>
      </div>

      {/* 8-Node LangGraph Stepper */}
      <div style={{ background: 'white', borderRadius: '10px', padding: '20px', border: '1px solid #e2e8f0', marginBottom: '24px' }}>
        <h3 style={{ fontSize: '0.95rem', fontWeight: 700, color: '#0f172a', marginBottom: '14px' }}>
          Step-by-Step Progress (8 Stages)
        </h3>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(8, 1fr)', gap: '8px' }}>
          {nodes.map(node => {
            const status = loading ? (node.num <= 6 ? 'active' : 'pending') : getNodeStatus(node);
            let bg = '#f1f5f9';
            let color = '#64748b';
            let border = '1px solid #cbd5e1';
            if (status === 'completed') {
              bg = '#ecfdf5';
              color = '#059669';
              border = '1px solid #a7f3d0';
            } else if (status === 'active') {
              bg = loading ? '#e0f2fe' : '#fffbeb';
              color = loading ? '#0284c7' : '#d97706';
              border = loading ? '2px solid #0284c7' : '2px solid #f59e0b';
            }
            return (
              <div key={node.num} className={status === 'active' ? 'pulse-soft' : ''} style={{ background: bg, border, borderRadius: '6px', padding: '10px 6px', textAlign: 'center' }}>
                <div style={{ fontSize: '0.75rem', fontWeight: 700, color }}>Step {node.num}</div>
                <div style={{ fontSize: '0.725rem', color: '#1e293b', marginTop: '2px', fontWeight: 600 }}>{node.name}</div>
              </div>
            );
          })}
        </div>

        {/* Live Animated Pipeline Progress Banner */}
        {loading && (
          <div style={{ marginTop: '16px', background: '#f0f9ff', border: '1px solid #bae6fd', borderRadius: '8px', padding: '14px 16px' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '10px', marginBottom: '8px', color: '#0369a1', fontWeight: 700, fontSize: '0.85rem' }}>
              <Spinner size={16} color="#0284c7" />
              Checking company rules, building backup plans, and verifying stock & budget limits...
            </div>
            <div className="progress-bar-track"><div className="progress-bar-fill" /></div>
          </div>
        )}
      </div>

      {fetchingRun && !run && !loading && (
        <div style={{ marginBottom: '24px' }}>
          <LoadingState message="Checking existing workflow run history..." variant="table" />
        </div>
      )}

      {/* Prominent Status Callout for Managers */}
      {run && run.status === 'PAUSED_FOR_APPROVAL' && isManager && (
        <div style={{
          background: '#fffbeb',
          border: '2px solid #f59e0b',
          borderRadius: '10px',
          padding: '14px 20px',
          marginBottom: '20px',
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          gap: '16px'
        }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px', color: '#92400e', fontSize: '0.88rem', fontWeight: 600 }}>
            <UserCheck size={20} color="#d97706" />
            <span>Action Needed: Review the plans below and click <strong>APPROVE Selected Plan &amp; Finish</strong> to complete this issue.</span>
          </div>
          <button
            onClick={() => document.getElementById('manager-approval-box')?.scrollIntoView({ behavior: 'smooth' })}
            style={{
              background: '#15803d',
              color: 'white',
              border: 'none',
              padding: '8px 16px',
              borderRadius: '6px',
              fontWeight: 700,
              fontSize: '0.8rem',
              whiteSpace: 'nowrap',
              cursor: 'pointer'
            }}
          >
            Jump to Approve &darr;
          </button>
        </div>
      )}

      {run && run.status === 'MANUAL_REVIEW' && (
        <div style={{
          background: '#fef2f2',
          border: '1px solid #fecaca',
          borderRadius: '10px',
          padding: '14px 20px',
          marginBottom: '20px',
          color: '#991b1b',
          fontSize: '0.85rem'
        }}>
          <strong>Needs Manual Help:</strong> This issue was paused because company rules were missing/outdated or fewer than 2 plans met budget/deadline limits. Open <strong>Needs Manual Help</strong> in the left sidebar to retry or close it, or click <strong>Run Check Again</strong> above.
        </div>
      )}

      {run && run.status === 'COMPLETED' && (
        <div style={{
          background: '#ecfdf5',
          border: '1px solid #a7f3d0',
          borderRadius: '10px',
          padding: '12px 18px',
          marginBottom: '20px',
          color: '#065f46',
          fontSize: '0.85rem',
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center'
        }}>
          <span><strong>✓ Already Approved:</strong> Manager sign-off is already recorded (see Final Approved Action Report at the bottom).</span>
          {isManager && (
            <span style={{ fontSize: '0.78rem', color: '#047857' }}>Want to test a new approval? Click <strong>Run Check Again</strong> above.</span>
          )}
        </div>
      )}

      {/* 1-Click Launch Hero Card when Workflow has not been run yet */}
      {!run && !fetchingRun && (
        <div style={{
          background: 'linear-gradient(135deg, #0284c7 0%, #0369a1 100%)',
          color: 'white',
          borderRadius: '12px',
          padding: '24px 28px',
          marginBottom: '24px',
          boxShadow: '0 4px 15px rgba(2, 132, 199, 0.25)',
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          gap: '20px'
        }}>
          <div>
            <div style={{ display: 'inline-flex', alignItems: 'center', gap: '6px', background: 'rgba(255,255,255,0.2)', padding: '3px 10px', borderRadius: '20px', fontSize: '0.72rem', fontWeight: 700, marginBottom: '8px' }}>
              <Sparkles size={13} /> STEP 1: START AI CHECK
            </div>
            <h3 style={{ fontSize: '1.25rem', fontWeight: 700, margin: '0 0 6px 0' }}>
              Find the Best Way to Fix This Issue
            </h3>
            <p style={{ fontSize: '0.85rem', color: '#e0f2fe', margin: 0, lineHeight: 1.5, maxWidth: '620px' }}>
              Click the button to check company rules, build 2 backup options, verify budget and deadlines, and prepare a plan for manager approval.
            </p>
          </div>
          <button
            onClick={handleTriggerRun}
            disabled={loading}
            style={{
              background: 'white',
              color: '#0284c7',
              border: 'none',
              padding: '14px 26px',
              borderRadius: '8px',
              fontWeight: 700,
              fontSize: '0.95rem',
              cursor: loading ? 'not-allowed' : 'pointer',
              boxShadow: '0 4px 10px rgba(0,0,0,0.15)',
              display: 'flex',
              alignItems: 'center',
              gap: '10px',
              flexShrink: 0
            }}
          >
            {loading ? <RefreshCw size={18} className="spin" /> : <Play size={18} fill="#0284c7" />}
            {loading ? 'Checking Rules & Plans...' : 'Start AI Check'}
          </button>
        </div>
      )}

      {/* Evidence Viewer (Node 3) */}
      {run && run.evidence_chunks && run.evidence_chunks.length > 0 && (
        <div style={{ background: 'white', borderRadius: '10px', padding: '20px', border: '1px solid #e2e8f0', marginBottom: '24px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '14px' }}>
            <FileText size={18} color="#0284c7" />
            <h3 style={{ fontSize: '1rem', fontWeight: 700, color: '#0f172a' }}>
              Supporting Company Rules Found (Top 3)
            </h3>
          </div>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))', gap: '14px' }}>
            {run.evidence_chunks.map((ev, idx) => (
              <div key={idx} style={{ background: '#f8fafc', border: '1px solid #e2e8f0', borderRadius: '8px', padding: '14px' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '6px' }}>
                  <span style={{ fontSize: '0.75rem', fontWeight: 700, color: '#0284c7' }}>
                    {ev.chunk_id}
                  </span>
                  <span style={{ fontSize: '0.7rem', background: '#e0f2fe', color: '#0369a1', padding: '2px 6px', borderRadius: '4px', fontWeight: 600 }}>
                    Similarity: {(ev.similarity_score * 100).toFixed(1)}%
                  </span>
                </div>
                <div style={{ fontSize: '0.75rem', fontWeight: 600, color: '#334155', marginBottom: '6px' }}>
                  {ev.document_name} ({ev.section_reference})
                </div>
                <p style={{ fontSize: '0.775rem', color: '#475569', lineHeight: 1.4, margin: 0, fontStyle: 'italic' }}>
                  "{ev.content.slice(0, 240)}..."
                </p>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Scenarios & Constraint Validation (Nodes 4 & 5 & 6) */}
      {run && run.scenarios && run.scenarios.length > 0 && (
        <div style={{ background: 'white', borderRadius: '10px', padding: '20px', border: '1px solid #e2e8f0', marginBottom: '24px' }}>
          <h3 style={{ fontSize: '1rem', fontWeight: 700, color: '#0f172a', marginBottom: '14px' }}>
            Suggested Action Plans &amp; Rule Checks
          </h3>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(450px, 1fr))', gap: '20px' }}>
            {run.scenarios.map(sc => (
              <div 
                key={sc.id} 
                style={{ 
                  border: sc.is_feasible ? '2px solid #0284c7' : '1px solid #e2e8f0', 
                  borderRadius: '10px', 
                  padding: '18px',
                  background: sc.is_feasible ? '#ffffff' : '#fafafa'
                }}
              >
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '8px' }}>
                  <div>
                    <span style={{ fontSize: '0.75rem', fontWeight: 700, color: '#0284c7' }}>RANK #{sc.rank || 1}</span>
                    <h4 style={{ fontSize: '1.05rem', fontWeight: 700, color: '#0f172a', margin: '2px 0 0 0' }}>{sc.scenario_name}</h4>
                  </div>
                  <span style={{ 
                    padding: '4px 8px', 
                    borderRadius: '4px', 
                    fontSize: '0.75rem', 
                    fontWeight: 700,
                    background: sc.is_feasible ? '#dcfce7' : '#fee2e2',
                    color: sc.is_feasible ? '#15803d' : '#b91c1c'
                  }}>
                    {sc.is_feasible ? 'FEASIBLE' : 'INFEASIBLE'}
                  </span>
                </div>

                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '10px', margin: '14px 0', background: '#f8fafc', padding: '10px', borderRadius: '6px', fontSize: '0.8rem' }}>
                  <div>
                    <span style={{ color: '#64748b', fontSize: '0.7rem' }}>Lead Time:</span>
                    <div style={{ fontWeight: 700, color: '#0f172a' }}>{sc.lead_time_days} Days</div>
                  </div>
                  <div>
                    <span style={{ color: '#64748b', fontSize: '0.7rem' }}>Total Cost:</span>
                    <div style={{ fontWeight: 700, color: '#059669' }}>${sc.estimated_cost?.toLocaleString()}</div>
                  </div>
                  <div>
                    <span style={{ color: '#64748b', fontSize: '0.7rem' }}>Risk Score:</span>
                    <div style={{ fontWeight: 700, color: '#d97706' }}>{sc.risk_score} / 10</div>
                  </div>
                </div>

                {/* Supplier, Carrier & Plan Details */}
                <div style={{ fontSize: '0.78rem', color: '#334155', marginBottom: '10px', display: 'flex', flexDirection: 'column', gap: '4px' }}>
                  <div><strong>Supplier:</strong> {sc.proposed_supplier_name}</div>
                  <div><strong>Shipping Carrier:</strong> {sc.proposed_carrier_name} ({sc.quantity?.toLocaleString()} units)</div>
                </div>

                {sc.actions && sc.actions.length > 0 && (
                  <div style={{ marginBottom: '10px', fontSize: '0.76rem' }}>
                    <strong style={{ color: '#0f172a', display: 'block', marginBottom: '4px' }}>Action Steps:</strong>
                    <ol style={{ paddingLeft: '18px', margin: 0, color: '#475569', lineHeight: 1.45 }}>
                      {sc.actions.map((act, idx) => <li key={idx}>{act}</li>)}
                    </ol>
                  </div>
                )}

                {((sc.assumptions && sc.assumptions.length > 0) || (sc.trade_offs && sc.trade_offs.length > 0)) && (
                  <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '10px', marginBottom: '10px', fontSize: '0.73rem', background: '#f8fafc', padding: '8px 10px', borderRadius: '6px' }}>
                    <div>
                      <strong style={{ color: '#334155' }}>Assumptions:</strong>
                      <ul style={{ paddingLeft: '14px', margin: '4px 0 0 0', color: '#64748b' }}>
                        {(sc.assumptions || []).map((a, idx) => <li key={idx}>{a}</li>)}
                      </ul>
                    </div>
                    <div>
                      <strong style={{ color: '#334155' }}>Trade-offs:</strong>
                      <ul style={{ paddingLeft: '14px', margin: '4px 0 0 0', color: '#64748b' }}>
                        {(sc.trade_offs || []).map((t, idx) => <li key={idx}>{t}</li>)}
                      </ul>
                    </div>
                  </div>
                )}

                {sc.citations && sc.citations.length > 0 && (
                  <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px', marginBottom: '10px' }}>
                    {sc.citations.map((cit, idx) => (
                      <span key={idx} style={{ fontSize: '0.7rem', background: '#e0f2fe', color: '#0369a1', padding: '2px 7px', borderRadius: '4px', fontWeight: 600 }}>
                        Ref: {cit}
                      </span>
                    ))}
                  </div>
                )}

                {/* 4 Deterministic Constraint Checks */}
                <div style={{ marginTop: '12px', borderTop: '1px solid #f1f5f9', paddingTop: '10px' }}>
                  <div style={{ fontSize: '0.75rem', fontWeight: 700, color: '#334155', marginBottom: '8px' }}>
                    Rule &amp; Limit Checks:
                  </div>
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
                    {sc.constraint_results && sc.constraint_results.map((c, i) => (
                      <div key={i} style={{ fontSize: '0.75rem', background: c.is_passed ? '#f0fdf4' : '#fef2f2', padding: '6px 10px', borderRadius: '4px' }}>
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                          <div>
                            <strong style={{ color: c.is_passed ? '#166534' : '#991b1b' }}>{c.constraint_type}:</strong>
                            <span style={{ color: '#475569', marginLeft: '6px' }}>{c.observed_value}</span>
                          </div>
                          <span style={{ fontWeight: 700, color: c.is_passed ? '#166534' : '#dc2626' }}>
                            {c.is_passed ? 'PASS' : 'FAIL'}
                          </span>
                        </div>
                        {!c.is_passed && c.violation_details && (
                          <div style={{ fontSize: '0.71rem', color: '#991b1b', marginTop: '3px' }}>
                            {c.violation_details}
                          </div>
                        )}
                      </div>
                    ))}
                  </div>
                </div>

                {/* Radio selection for manager approval (strictly disabled if infeasible) */}
                {run.status === 'PAUSED_FOR_APPROVAL' && isManager && (
                  <div style={{ marginTop: '16px', paddingTop: '10px', borderTop: '1px solid #e2e8f0' }}>
                    {sc.is_feasible ? (
                      <label style={{ display: 'flex', alignItems: 'center', gap: '8px', cursor: 'pointer', fontSize: '0.85rem', fontWeight: 600 }}>
                        <input 
                          type="radio" 
                          name="approval_scenario" 
                          checked={selectedScenarioId === sc.id} 
                          onChange={() => setSelectedScenarioId(sc.id)}
                        />
                        Select this plan for Approval
                      </label>
                    ) : (
                      <div style={{ fontSize: '0.78rem', color: '#b91c1c', fontWeight: 600 }}>
                        Cannot approve: this plan failed one or more required rule checks.
                      </div>
                    )}
                  </div>
                )}
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Node 7: Manager Approval Gate (HITL) */}
      {run && run.status === 'PAUSED_FOR_APPROVAL' && (
        <div id="manager-approval-box" style={{ background: '#fffbeb', borderRadius: '10px', padding: '24px', border: '2px solid #f59e0b', marginBottom: '24px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px', marginBottom: '10px' }}>
            <UserCheck size={22} color="#d97706" />
            <h3 style={{ fontSize: '1.15rem', fontWeight: 700, color: '#92400e' }}>
              Step 2: Manager Approval Needed
            </h3>
          </div>
          <p style={{ fontSize: '0.85rem', color: '#78350f', marginBottom: '16px' }}>
            The AI checks are done. A manager must review the options above and approve, request changes, or reject before a final report is created.
          </p>

          {!isManager ? (
            <div style={{ background: '#eff6ff', border: '1px solid #bfdbfe', padding: '14px', borderRadius: '6px', color: '#1e3a8a', fontSize: '0.85rem' }}>
              <strong>Pending Manager Sign-Off:</strong> Execution is paused at Node 7 awaiting a <strong>Supply-Chain Manager</strong> decision. You may review the retrieved policy evidence, generated scenarios, and deterministic constraint results above while the case awaits approval.
            </div>
          ) : (
            <div>
              <div style={{ marginBottom: '16px' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '6px' }}>
                  <label style={{ fontSize: '0.85rem', fontWeight: 600, color: '#78350f' }}>
                    Manager Decision Rationale & Instructions (Mandatory Audit Trail):
                  </label>
                  <span style={{ fontSize: '0.72rem', color: '#92400e' }}>Tip: Click a preset below to auto-fill</span>
                </div>

                {/* Quick Presets for Demo Convenience */}
                <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap', marginBottom: '10px' }}>
                  <button
                    type="button"
                    onClick={() => setRationale("Approved under Emergency Allocation SOP Section 9 with Verified Budget ($42,500 <= $50,000) and Lead Time (3 days <= 7 days).")}
                    style={{ background: '#fef3c7', border: '1px solid #fde68a', color: '#92400e', padding: '4px 8px', borderRadius: '4px', fontSize: '0.72rem', fontWeight: 600, cursor: 'pointer' }}
                  >
                    ⚡ Auto-Fill: Emergency SOP Approval
                  </button>
                  <button
                    type="button"
                    onClick={() => setRationale("Approved Option A: Expedited air carrier satisfies line starvation deadline. Secondary vendor on approved allowlist.")}
                    style={{ background: '#fef3c7', border: '1px solid #fde68a', color: '#92400e', padding: '4px 8px', borderRadius: '4px', fontSize: '0.72rem', fontWeight: 600, cursor: 'pointer' }}
                  >
                    ⚡ Auto-Fill: Expedited Air Carrier Approval
                  </button>
                </div>

                <textarea
                  rows={3}
                  required
                  placeholder="Record justification, budget authorizations, or reasons for rejection..."
                  value={rationale}
                  onChange={e => setRationale(e.target.value)}
                  style={{ width: '100%', padding: '10px', borderRadius: '6px', border: '1px solid #d97706', fontFamily: 'inherit', fontSize: '0.85rem' }}
                />
              </div>

              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                <div style={{ display: 'flex', gap: '12px' }}>
                  <button
                    onClick={() => handleManagerDecision('APPROVE')}
                    disabled={deciding}
                    style={{
                      background: '#15803d',
                      color: 'white',
                      border: 'none',
                      padding: '12px 24px',
                      borderRadius: '6px',
                      fontWeight: 700,
                      fontSize: '0.9rem',
                      cursor: deciding ? 'not-allowed' : 'pointer',
                      display: 'flex',
                      alignItems: 'center',
                      gap: '8px',
                      boxShadow: '0 2px 4px rgba(21, 128, 61, 0.2)'
                    }}
                  >
                    {deciding ? <Spinner size={16} /> : <CheckCircle2 size={16} />}
                    {deciding ? 'Recording Approval & Generating Report...' : 'APPROVE Selected Plan & Finish'}
                  </button>

                  <button
                    onClick={() => handleManagerDecision('REQUEST_CHANGES')}
                    disabled={deciding}
                    style={{
                      background: '#d97706',
                      color: 'white',
                      border: 'none',
                      padding: '10px 18px',
                      borderRadius: '6px',
                      fontWeight: 600,
                      fontSize: '0.85rem',
                      cursor: deciding ? 'not-allowed' : 'pointer'
                    }}
                  >
                    REQUEST CHANGES
                  </button>

                  <button
                    onClick={() => handleManagerDecision('REJECT')}
                    disabled={deciding}
                    style={{
                      background: '#b91c1c',
                      color: 'white',
                      border: 'none',
                      padding: '10px 18px',
                      borderRadius: '6px',
                      fontWeight: 600,
                      fontSize: '0.85rem',
                      cursor: deciding ? 'not-allowed' : 'pointer'
                    }}
                  >
                    REJECT
                  </button>
                </div>

                <span style={{ fontSize: '0.75rem', color: '#78350f', fontStyle: 'italic' }}>
                  👉 Click APPROVE to generate Node 8 Audited Report
                </span>
              </div>
            </div>
          )}
        </div>
      )}

      {/* Recorded Manager Decision History (if rejected / changed / approved) */}
      {run && run.decisions && run.decisions.length > 0 && run.status !== 'COMPLETED' && (
        <div style={{ background: '#fff7ed', borderRadius: '10px', padding: '16px 20px', border: '1px solid #fed7aa', marginBottom: '24px' }}>
          <h4 style={{ fontSize: '0.9rem', fontWeight: 700, color: '#9a3412', margin: '0 0 8px 0' }}>
            Latest Manager Decision Recorded
          </h4>
          {run.decisions.map((dec, idx) => (
            <div key={idx} style={{ fontSize: '0.82rem', color: '#7c2d12' }}>
              <strong>{dec.decision}</strong> by <strong>{dec.approver_username}</strong>: &ldquo;{dec.rationale}&rdquo;
            </div>
          ))}
        </div>
      )}

      {/* Node 8: Final Report */}
      {run && run.status === 'COMPLETED' && run.final_report && (
        <div style={{ background: 'white', borderRadius: '10px', padding: '24px', border: '1px solid #10b981', boxShadow: '0 2px 8px rgba(16, 185, 129, 0.1)' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '14px', borderBottom: '1px solid #e2e8f0', paddingBottom: '10px' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
              <CheckCircle2 size={24} color="#10b981" />
              <div>
                <h3 style={{ fontSize: '1.2rem', fontWeight: 700, color: '#0f172a' }}>
                  Final Approved Action Report
                </h3>
                <p style={{ fontSize: '0.8rem', color: '#64748b' }}>
                  Approved by {run.decisions?.[0]?.approver_username || 'Manager'} &bull; Backed by company rules &amp; budget checks
                </p>
              </div>
            </div>

            <button
              onClick={() => handleDownloadReport(run.id)}
              style={{
                background: '#0284c7',
                color: 'white',
                border: 'none',
                padding: '8px 14px',
                borderRadius: '6px',
                fontWeight: 600,
                fontSize: '0.8rem',
                display: 'flex',
                alignItems: 'center',
                gap: '6px',
                cursor: 'pointer'
              }}
            >
              <Download size={14} /> Download Report (.md)
            </button>
          </div>
          <pre style={{
            background: '#f8fafc',
            padding: '20px',
            borderRadius: '8px',
            fontSize: '0.85rem',
            lineHeight: 1.6,
            color: '#1e293b',
            whiteSpace: 'pre-wrap',
            fontFamily: 'Consolas, Monaco, monospace'
          }}>
            {run.final_report}
          </pre>
        </div>
      )}
    </div>
  );
}
