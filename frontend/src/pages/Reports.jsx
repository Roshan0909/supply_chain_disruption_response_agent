import React, { useState, useEffect } from 'react';
import { useAuth } from '../context/AuthContext';
import { 
  FileText, Download, CheckCircle2, TrendingUp, ShieldCheck, 
  DollarSign, Clock, AlertCircle, Copy, ExternalLink, X
} from 'lucide-react';
import { LoadingState } from '../components/LoadingState';

export default function Reports() {
  const { token } = useAuth();
  const [analytics, setAnalytics] = useState(null);
  const [reports, setReports] = useState([]);
  const [loading, setLoading] = useState(true);
  const [activeReport, setActiveReport] = useState(null);
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    Promise.all([
      fetch('/api/v1/analytics/summary', { headers: { 'Authorization': `Bearer ${token}` } }).then(r => (r.ok ? r.json() : null)),
      fetch('/api/v1/reports', { headers: { 'Authorization': `Bearer ${token}` } }).then(r => (r.ok ? r.json() : []))
    ]).then(([analyticsData, reportsData]) => {
      setAnalytics(analyticsData && !analyticsData.detail ? analyticsData : null);
      setReports(Array.isArray(reportsData) ? reportsData : []);
      setLoading(false);
    }).catch(err => {
      console.error("Failed to load analytics & reports:", err);
      setLoading(false);
    });
  }, [token]);

  const handleDownload = async (runId) => {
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

  const handleCopy = (text) => {
    navigator.clipboard.writeText(text);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div style={{ maxWidth: '1200px', margin: '0 auto', padding: '32px 24px' }}>
      <div style={{ marginBottom: '24px' }}>
        <h2 style={{ fontSize: '1.4rem', fontWeight: 700, color: '#0f172a' }}>
          Approved Action Reports &amp; Summary
        </h2>
        <p style={{ fontSize: '0.85rem', color: '#64748b', marginTop: '4px' }}>
          Final approved action plans, cost and time savings, and downloadable reports.
        </p>
      </div>

      {loading ? (
        <LoadingState message="Loading analytics and approved reports..." variant="table" />
      ) : (
        <>
          {/* KPI Analytics Cards */}
          {analytics && (
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))', gap: '16px', marginBottom: '28px' }}>
              <div style={{ background: 'white', borderRadius: '10px', padding: '18px', border: '1px solid #e2e8f0', boxShadow: '0 1px 3px rgba(0,0,0,0.05)' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
                  <span style={{ fontSize: '0.75rem', fontWeight: 600, color: '#64748b' }}>TOTAL CASES</span>
                  <AlertCircle size={18} color="#0284c7" />
                </div>
                <div style={{ fontSize: '1.5rem', fontWeight: 700, color: '#0f172a' }}>
                  {analytics.total_disruptions}
                </div>
                <div style={{ fontSize: '0.75rem', color: '#059669', marginTop: '4px' }}>
                  {analytics.completed_runs} Approved & Resolved
                </div>
              </div>

              <div style={{ background: 'white', borderRadius: '10px', padding: '18px', border: '1px solid #e2e8f0', boxShadow: '0 1px 3px rgba(0,0,0,0.05)' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
                  <span style={{ fontSize: '0.75rem', fontWeight: 600, color: '#64748b' }}>APPROVED SPEND</span>
                  <DollarSign size={18} color="#059669" />
                </div>
                <div style={{ fontSize: '1.5rem', fontWeight: 700, color: '#059669' }}>
                  ${analytics.total_approved_spend?.toLocaleString()}
                </div>
                <div style={{ fontSize: '0.75rem', color: '#64748b', marginTop: '4px' }}>
                  Ceiling: ${analytics.total_budget_authorized?.toLocaleString()}
                </div>
              </div>

              <div style={{ background: 'white', borderRadius: '10px', padding: '18px', border: '1px solid #e2e8f0', boxShadow: '0 1px 3px rgba(0,0,0,0.05)' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
                  <span style={{ fontSize: '0.75rem', fontWeight: 600, color: '#64748b' }}>AVG LEAD TIME</span>
                  <Clock size={18} color="#d97706" />
                </div>
                <div style={{ fontSize: '1.5rem', fontWeight: 700, color: '#d97706' }}>
                  {analytics.average_lead_time_days} Days
                </div>
                <div style={{ fontSize: '0.75rem', color: '#64748b', marginTop: '4px' }}>
                  Residual Risk: {analytics.average_residual_risk} / 10
                </div>
              </div>

              <div style={{ background: 'white', borderRadius: '10px', padding: '18px', border: '1px solid #e2e8f0', boxShadow: '0 1px 3px rgba(0,0,0,0.05)' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
                  <span style={{ fontSize: '0.75rem', fontWeight: 600, color: '#64748b' }}>CONSTRAINT AUDIT</span>
                  <ShieldCheck size={18} color="#15803d" />
                </div>
                <div style={{ fontSize: '1.5rem', fontWeight: 700, color: '#15803d' }}>
                  {analytics.constraint_pass_rate_percent}%
                </div>
                <div style={{ fontSize: '0.75rem', color: '#64748b', marginTop: '4px' }}>
                  {analytics.compliance_enforcement_status}
                </div>
              </div>
            </div>
          )}

          {/* Completed Reports Table */}
          <div style={{ background: 'white', borderRadius: '10px', border: '1px solid #e2e8f0', overflow: 'hidden' }}>
            <div style={{ padding: '16px 20px', borderBottom: '1px solid #e2e8f0', background: '#f8fafc', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <h3 style={{ fontSize: '1rem', fontWeight: 700, color: '#0f172a' }}>
                Completed Action Reports ({reports.length})
              </h3>
            </div>

            {reports.length === 0 ? (
              <div style={{ padding: '32px', textAlign: 'center', color: '#64748b', fontSize: '0.85rem' }}>
                No final reports have completed manager approval yet. Trigger an incident workflow and approve a scenario.
              </div>
            ) : (
              <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '0.825rem' }}>
                <thead>
                  <tr style={{ background: '#f8fafc', borderBottom: '1px solid #e2e8f0', textAlign: 'left', color: '#64748b' }}>
                    <th style={{ padding: '12px 16px' }}>Run #</th>
                    <th style={{ padding: '12px 16px' }}>Case #</th>
                    <th style={{ padding: '12px 16px' }}>Primary Vendor</th>
                    <th style={{ padding: '12px 16px' }}>Cost</th>
                    <th style={{ padding: '12px 16px' }}>Lead Time</th>
                    <th style={{ padding: '12px 16px' }}>Approver</th>
                    <th style={{ padding: '12px 16px' }}>Approved Date</th>
                    <th style={{ padding: '12px 16px', textAlign: 'right' }}>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {reports.map(r => {
                    const sc = r.scenarios && r.scenarios[0];
                    const dec = r.decisions && r.decisions[0];
                    return (
                      <tr key={r.id} style={{ borderBottom: '1px solid #f1f5f9' }}>
                        <td style={{ padding: '12px 16px', fontWeight: 600, color: '#0f172a' }}>#{r.id}</td>
                        <td style={{ padding: '12px 16px' }}>Case #{r.disruption_id}</td>
                        <td style={{ padding: '12px 16px', fontWeight: 600, color: '#334155' }}>
                          {sc ? sc.proposed_supplier_name : 'N/A'}
                        </td>
                        <td style={{ padding: '12px 16px', fontWeight: 600, color: '#059669' }}>
                          {sc ? `$${sc.estimated_cost?.toLocaleString()}` : 'N/A'}
                        </td>
                        <td style={{ padding: '12px 16px', color: '#0f172a' }}>
                          {sc ? `${sc.lead_time_days} days` : 'N/A'}
                        </td>
                        <td style={{ padding: '12px 16px', color: '#0284c7', fontWeight: 600 }}>
                          {dec ? dec.approver_username : r.initiated_by}
                        </td>
                        <td style={{ padding: '12px 16px', color: '#64748b' }}>
                          {r.completed_at ? new Date(r.completed_at).toLocaleDateString() : 'Recent'}
                        </td>
                        <td style={{ padding: '12px 16px', textAlign: 'right' }}>
                          <button
                            onClick={() => setActiveReport(r)}
                            style={{
                              background: '#e0f2fe',
                              color: '#0369a1',
                              border: 'none',
                              padding: '6px 12px',
                              borderRadius: '4px',
                              fontWeight: 600,
                              fontSize: '0.75rem',
                              marginRight: '8px',
                              cursor: 'pointer'
                            }}
                          >
                            View Report
                          </button>
                          <button
                            onClick={() => handleDownload(r.id)}
                            style={{
                              background: '#0284c7',
                              color: 'white',
                              border: 'none',
                              padding: '6px 12px',
                              borderRadius: '4px',
                              fontWeight: 600,
                              fontSize: '0.75rem',
                              cursor: 'pointer'
                            }}
                          >
                            <Download size={12} style={{ marginRight: '4px', verticalAlign: 'middle' }} />
                            Export .md
                          </button>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            )}
          </div>
        </>
      )}

      {/* Modal: View Report */}
      {activeReport && (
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
          <div style={{
            background: 'white',
            borderRadius: '12px',
            width: '100%',
            maxWidth: '800px',
            maxHeight: '90vh',
            display: 'flex',
            flexDirection: 'column',
            overflow: 'hidden'
          }}>
            <div style={{ padding: '16px 24px', borderBottom: '1px solid #e2e8f0', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                <CheckCircle2 size={20} color="#10b981" />
                <h3 style={{ fontSize: '1.1rem', fontWeight: 700, color: '#0f172a' }}>
                  Audited Report: Run #{activeReport.id} (Case #{activeReport.disruption_id})
                </h3>
              </div>
              <button 
                onClick={() => setActiveReport(null)}
                style={{ background: 'none', border: 'none', color: '#64748b', cursor: 'pointer' }}
              >
                <X size={20} />
              </button>
            </div>

            <div style={{ flex: 1, padding: '24px', overflowY: 'auto' }}>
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
                {activeReport.final_report}
              </pre>
            </div>

            <div style={{ padding: '16px 24px', borderTop: '1px solid #e2e8f0', display: 'flex', justifyContent: 'flex-end', gap: '10px' }}>
              <button
                onClick={() => handleCopy(activeReport.final_report)}
                style={{ background: '#f1f5f9', border: 'none', padding: '8px 14px', borderRadius: '6px', fontWeight: 600, color: '#475569', display: 'flex', alignItems: 'center', gap: '6px' }}
              >
                <Copy size={14} /> {copied ? 'Copied!' : 'Copy Markdown'}
              </button>
              <button
                onClick={() => handleDownload(activeReport.id)}
                style={{ background: '#0284c7', border: 'none', padding: '8px 16px', borderRadius: '6px', fontWeight: 600, color: 'white', display: 'flex', alignItems: 'center', gap: '6px' }}
              >
                <Download size={14} /> Download File
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
