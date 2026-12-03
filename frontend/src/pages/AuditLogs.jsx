import React, { useState, useEffect } from 'react';
import { useAuth } from '../context/AuthContext';
import { Shield, Eye, X, CheckCircle2, FileText, UserCheck } from 'lucide-react';
import { LoadingState } from '../components/LoadingState';

export default function AuditLogs() {
  const { token } = useAuth();
  const [runs, setRuns] = useState([]);
  const [loading, setLoading] = useState(true);
  const [selectedRun, setSelectedRun] = useState(null);

  useEffect(() => {
    fetch('/api/v1/audit/runs', {
      headers: { 'Authorization': `Bearer ${token}` }
    })
      .then(res => (res.ok ? res.json() : []))
      .then(data => {
        setRuns(Array.isArray(data) ? data : []);
        setLoading(false);
      })
      .catch(err => {
        console.error("Failed to load audit logs:", err);
        setLoading(false);
      });
  }, [token]);

  return (
    <div style={{ maxWidth: '1200px', margin: '0 auto', padding: '32px 24px' }}>
      <div style={{ marginBottom: '24px' }}>
        <h2 style={{ fontSize: '1.4rem', fontWeight: 700, color: '#0f172a' }}>
          System Activity &amp; Approval History
        </h2>
        <p style={{ fontSize: '0.85rem', color: '#64748b', marginTop: '4px' }}>
          Complete history of AI checks, company rules used, limit validations, and manager sign-offs.
        </p>
      </div>

      {loading ? (
        <LoadingState message="Loading compliance audit telemetry..." variant="table" />
      ) : (
        <div style={{ background: 'white', border: '1px solid #e2e8f0', borderRadius: '10px', overflow: 'hidden' }}>
          <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '0.825rem' }}>
            <thead>
              <tr style={{ background: '#f8fafc', borderBottom: '1px solid #e2e8f0', textAlign: 'left', color: '#64748b' }}>
                <th style={{ padding: '12px 16px' }}>Run ID / UUID</th>
                <th style={{ padding: '12px 16px' }}>Case #</th>
                <th style={{ padding: '12px 16px' }}>Terminal Status</th>
                <th style={{ padding: '12px 16px' }}>Current Node</th>
                <th style={{ padding: '12px 16px' }}>Initiated By</th>
                <th style={{ padding: '12px 16px' }}>Timestamp</th>
                <th style={{ padding: '12px 16px' }}>Manager Decision</th>
                <th style={{ padding: '12px 16px', textAlign: 'right' }}>Trace</th>
              </tr>
            </thead>
            <tbody>
              {runs.map(r => (
                <tr key={r.id} style={{ borderBottom: '1px solid #f1f5f9' }}>
                  <td style={{ padding: '12px 16px', fontFamily: 'monospace', fontWeight: 600, color: '#0f172a' }}>
                    #{r.id} <span style={{ color: '#94a3b8', fontSize: '0.75rem' }}>({r.run_uuid.slice(0, 8)}...)</span>
                  </td>
                  <td style={{ padding: '12px 16px' }}>Case #{r.disruption_id}</td>
                  <td style={{ padding: '12px 16px' }}>
                    <span style={{
                      padding: '3px 8px',
                      borderRadius: '4px',
                      fontSize: '0.725rem',
                      fontWeight: 700,
                      background: r.status === 'COMPLETED' ? '#dcfce7' : r.status === 'PAUSED_FOR_APPROVAL' ? '#fef3c7' : '#fee2e2',
                      color: r.status === 'COMPLETED' ? '#15803d' : r.status === 'PAUSED_FOR_APPROVAL' ? '#b45309' : '#b91c1c'
                    }}>
                      {r.status}
                    </span>
                  </td>
                  <td style={{ padding: '12px 16px', color: '#334155' }}>{r.current_node}</td>
                  <td style={{ padding: '12px 16px', color: '#475569' }}>{r.initiated_by}</td>
                  <td style={{ padding: '12px 16px', color: '#64748b' }}>
                    {new Date(r.started_at).toLocaleString()}
                  </td>
                  <td style={{ padding: '12px 16px' }}>
                    {r.decisions && r.decisions.length > 0 ? (
                      <span style={{ fontWeight: 600, color: '#0369a1' }}>
                        {r.decisions[0].decision} by {r.decisions[0].approver_username}
                      </span>
                    ) : (
                      <span style={{ color: '#94a3b8' }}>None recorded</span>
                    )}
                  </td>
                  <td style={{ padding: '12px 16px', textAlign: 'right' }}>
                    <button
                      onClick={() => setSelectedRun(r)}
                      style={{
                        background: '#e0f2fe',
                        color: '#0369a1',
                        border: 'none',
                        padding: '5px 10px',
                        borderRadius: '4px',
                        fontSize: '0.75rem',
                        fontWeight: 600,
                        display: 'inline-flex',
                        alignItems: 'center',
                        gap: '4px',
                        cursor: 'pointer'
                      }}
                    >
                      <Eye size={13} /> Inspect
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Traceability & Evidence Inspection Modal */}
      {selectedRun && (
        <div style={{
          position: 'fixed', top: 0, left: 0, right: 0, bottom: 0,
          background: 'rgba(15, 23, 42, 0.65)', display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 1000, padding: '20px'
        }}>
          <div style={{ background: 'white', borderRadius: '12px', width: '100%', maxWidth: '820px', maxHeight: '90vh', display: 'flex', flexDirection: 'column', overflow: 'hidden' }}>
            <div style={{ padding: '16px 24px', borderBottom: '1px solid #e2e8f0', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                <Shield size={20} color="#059669" />
                <h3 style={{ fontSize: '1.05rem', fontWeight: 700, color: '#0f172a' }}>
                  Compliance Trace: Run #{selectedRun.id} (Case #{selectedRun.disruption_id})
                </h3>
              </div>
              <button onClick={() => setSelectedRun(null)} style={{ background: 'none', border: 'none', color: '#64748b', cursor: 'pointer' }}>
                <X size={20} />
              </button>
            </div>

            <div style={{ padding: '20px 24px', overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: '18px' }}>
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '12px', background: '#f8fafc', padding: '12px', borderRadius: '8px', fontSize: '0.8rem' }}>
                <div><span style={{ color: '#64748b' }}>Status:</span> <strong>{selectedRun.status}</strong></div>
                <div><span style={{ color: '#64748b' }}>Model:</span> <strong>{selectedRun.model_name}</strong></div>
                <div><span style={{ color: '#64748b' }}>Embedding:</span> <strong>{selectedRun.embedding_model}</strong></div>
              </div>

              <div>
                <h4 style={{ fontSize: '0.9rem', fontWeight: 700, color: '#0f172a', marginBottom: '8px', display: 'flex', alignItems: 'center', gap: '6px' }}>
                  <FileText size={15} color="#0284c7" /> Evidence Traceability ({selectedRun.evidence_chunks?.length || 0} Chunks)
                </h4>
                {selectedRun.evidence_chunks?.length ? (
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                    {selectedRun.evidence_chunks.map((ev, idx) => (
                      <div key={idx} style={{ background: '#f8fafc', border: '1px solid #e2e8f0', borderRadius: '6px', padding: '10px', fontSize: '0.78rem' }}>
                        <div style={{ fontWeight: 700, color: '#0284c7', marginBottom: '4px' }}>
                          {ev.chunk_id} &bull; {ev.document_name} v{ev.document_version} ({ev.section_reference}) &bull; Score: {(ev.similarity_score * 100).toFixed(1)}%
                        </div>
                        <div style={{ color: '#475569' }}>{ev.content.slice(0, 180)}...</div>
                      </div>
                    ))}
                  </div>
                ) : <p style={{ fontSize: '0.8rem', color: '#64748b' }}>No evidence chunks recorded.</p>}
              </div>

              <div>
                <h4 style={{ fontSize: '0.9rem', fontWeight: 700, color: '#0f172a', marginBottom: '8px', display: 'flex', alignItems: 'center', gap: '6px' }}>
                  <UserCheck size={15} color="#059669" /> Human Approval Enforcement
                </h4>
                {selectedRun.decisions?.length ? (
                  selectedRun.decisions.map((dec, idx) => (
                    <div key={idx} style={{ background: '#f0fdf4', border: '1px solid #bbf7d0', borderRadius: '6px', padding: '10px', fontSize: '0.8rem' }}>
                      <div><strong>Decision:</strong> {dec.decision} &bull; <strong>Approver:</strong> {dec.approver_username} ({dec.approver_role})</div>
                      <div style={{ marginTop: '4px', color: '#334155' }}><strong>Rationale:</strong> {dec.rationale}</div>
                    </div>
                  ))
                ) : (
                  <div style={{ background: '#fffbeb', border: '1px solid #fde68a', borderRadius: '6px', padding: '10px', fontSize: '0.8rem', color: '#92400e' }}>
                    No final report released: Manager approval has not been recorded.
                  </div>
                )}
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
