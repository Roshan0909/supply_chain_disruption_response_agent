import React, { useState, useEffect } from 'react';
import { useAuth } from '../context/AuthContext';
import { AlertTriangle, RefreshCw, CheckCircle2, ShieldAlert, ArrowRight, MessageSquare } from 'lucide-react';
import { LoadingState, Spinner } from '../components/LoadingState';

export default function ManualReview() {
  const { token, user } = useAuth();
  const [cases, setCases] = useState([]);
  const [loading, setLoading] = useState(true);
  const [selectedCase, setSelectedCase] = useState(null);
  const [actionNotes, setActionNotes] = useState('');
  const [processing, setProcessing] = useState(false);

  const fetchManualReviewCases = () => {
    fetch('/api/v1/manual-review/cases', {
      headers: { 'Authorization': `Bearer ${token}` }
    })
      .then(res => (res.ok ? res.json() : []))
      .then(data => {
        setCases(Array.isArray(data) ? data : []);
        setLoading(false);
      })
      .catch(err => {
        console.error("Failed to fetch manual review cases:", err);
        setLoading(false);
      });
  };

  useEffect(() => {
    if (token) fetchManualReviewCases();
  }, [token]);

  const handleAction = async (action) => {
    if (!actionNotes.trim()) {
      alert("Please provide operational review notes.");
      return;
    }
    setProcessing(true);
    try {
      const res = await fetch(`/api/v1/workflow-runs/${selectedCase.id}/manual-review`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`
        },
        body: JSON.stringify({
          action,
          notes: actionNotes
        })
      });
      if (res.ok) {
        setSelectedCase(null);
        setActionNotes('');
        fetchManualReviewCases();
      } else {
        const err = await res.json();
        alert("Action failed: " + err.detail);
      }
    } catch (err) {
      alert("Error: " + err.message);
    } finally {
      setProcessing(false);
    }
  };

  const isReviewer = ['supply_chain_manager', 'domain_expert'].includes(user?.role);

  return (
    <div style={{ maxWidth: '1200px', margin: '0 auto', padding: '32px 24px' }}>
      <div style={{ marginBottom: '24px' }}>
        <h2 style={{ fontSize: '1.4rem', fontWeight: 700, color: '#0f172a' }}>
          Issues Needing Manual Help
        </h2>
        <p style={{ fontSize: '0.85rem', color: '#64748b', marginTop: '4px' }}>
          Issues paused because rules were missing, outdated, or no backup plan met budget and deadline limits.
        </p>
      </div>

      {!isReviewer && (
        <div style={{ background: '#fef3c7', border: '1px solid #fde68a', color: '#92400e', padding: '12px 16px', borderRadius: '8px', marginBottom: '20px', fontSize: '0.85rem' }}>
          <strong>Notice:</strong> Only <strong>Supply-Chain Managers</strong> and <strong>Domain Experts</strong> are authorized to resolve or retry manual review incidents.
        </div>
      )}

      {loading ? (
        <LoadingState message="Loading manual review queue..." variant="cards" />
      ) : cases.length === 0 ? (
        <div style={{ background: 'white', border: '1px solid #e2e8f0', borderRadius: '10px', padding: '40px', textAlign: 'center' }}>
          <CheckCircle2 size={40} color="#10b981" style={{ margin: '0 auto 12px' }} />
          <h3 style={{ fontSize: '1.1rem', fontWeight: 700, color: '#0f172a' }}>All Clear!</h3>
          <p style={{ color: '#64748b', fontSize: '0.85rem' }}>
            No disruption incidents currently require manual evidence remediation or human constraint override.
          </p>
        </div>
      ) : (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(360px, 1fr))', gap: '20px' }}>
          {cases.map(c => (
            <div key={c.id} style={{ background: 'white', border: '1px solid #fecaca', borderRadius: '10px', padding: '20px', boxShadow: '0 1px 3px rgba(0,0,0,0.05)' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
                <span style={{ background: '#fee2e2', color: '#dc2626', fontSize: '0.75rem', fontWeight: 700, padding: '2px 8px', borderRadius: '4px' }}>
                  MANUAL REVIEW
                </span>
                <span style={{ fontSize: '0.75rem', color: '#64748b' }}>Run #{c.id}</span>
              </div>
              <h3 style={{ fontSize: '1rem', fontWeight: 700, color: '#0f172a', marginBottom: '6px' }}>
                Case #{c.disruption_id}
              </h3>
              <p style={{ fontSize: '0.8rem', color: '#475569', marginBottom: '14px' }}>
                Current Node: <strong>{c.current_node}</strong> &bull; Initiated by: {c.initiated_by}
              </p>
              
              {isReviewer && (
                <button
                  onClick={() => setSelectedCase(c)}
                  style={{
                    background: '#0284c7',
                    color: 'white',
                    border: 'none',
                    padding: '8px 14px',
                    borderRadius: '6px',
                    fontSize: '0.8rem',
                    fontWeight: 600,
                    cursor: 'pointer'
                  }}
                >
                  Review Issue &rarr;
                </button>
              )}
            </div>
          ))}
        </div>
      )}

      {/* Modal: Triage Dialog */}
      {selectedCase && (
        <div style={{
          position: 'fixed',
          top: 0,
          left: 0,
          right: 0,
          bottom: 0,
          background: 'rgba(15, 23, 42, 0.6)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          zIndex: 1000,
          padding: '20px'
        }}>
          <div style={{ background: 'white', borderRadius: '12px', width: '100%', maxWidth: '540px', padding: '28px' }}>
            <h3 style={{ fontSize: '1.2rem', fontWeight: 700, color: '#0f172a', marginBottom: '8px' }}>
              Manual Review Triage: Run #{selectedCase.id}
            </h3>
            <p style={{ fontSize: '0.8rem', color: '#64748b', marginBottom: '16px' }}>
              Supply-Chain Manager / Domain Expert joint resolution per BRD Section 5.
            </p>

            <div style={{ marginBottom: '16px' }}>
              <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 600, marginBottom: '6px' }}>
                Triage Rationale & Investigation Findings:
              </label>
              <textarea
                rows={4}
                required
                placeholder="Document supplier communications, updated pricing agreements, or why automated retry is appropriate..."
                value={actionNotes}
                onChange={e => setActionNotes(e.target.value)}
                style={{ width: '100%', padding: '10px', borderRadius: '6px', border: '1px solid #cbd5e1', fontFamily: 'inherit' }}
              />
            </div>

            <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px' }}>
              <button
                type="button"
                onClick={() => setSelectedCase(null)}
                style={{ background: '#f1f5f9', border: 'none', padding: '10px 16px', borderRadius: '6px', fontWeight: 600, color: '#475569' }}
              >
                Cancel
              </button>
              <button
                type="button"
                disabled={processing}
                onClick={() => handleAction('CLOSE')}
                style={{ background: '#64748b', border: 'none', padding: '10px 16px', borderRadius: '6px', fontWeight: 600, color: 'white' }}
              >
                Close Incident
              </button>
              <button
                type="button"
                disabled={processing}
                onClick={() => handleAction('RETRY')}
                style={{
                  background: '#0284c7',
                  border: 'none',
                  padding: '10px 16px',
                  borderRadius: '6px',
                  fontWeight: 600,
                  color: 'white',
                  display: 'flex',
                  alignItems: 'center',
                  gap: '6px',
                  cursor: processing ? 'not-allowed' : 'pointer'
                }}
              >
                {processing && <Spinner size={14} />}
                {processing ? 'Retrying...' : 'Try AI Check Again'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
