import React, { useState, useEffect } from 'react';
import { useAuth } from '../context/AuthContext';
import { AlertCircle, Plus, Clock, DollarSign, Calendar, Truck, ArrowRight, CheckCircle2, Play } from 'lucide-react';
import { LoadingState, Spinner } from '../components/LoadingState';

export default function Disruptions({ onSelectDisruption }) {
  const { token, user } = useAuth();
  const [disruptions, setDisruptions] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showModal, setShowModal] = useState(false);
  
  // Form state
  const [title, setTitle] = useState('');
  const [disruptionType, setDisruptionType] = useState('supplier_outage');
  const [sku, setSku] = useState('MCU-9901');
  const [supplierName, setSupplierName] = useState('ChipCore Microelectronics');
  const [severity, setSeverity] = useState('HIGH');
  const [description, setDescription] = useState('');
  const [requiredUnits, setRequiredUnits] = useState(1000);
  const [targetDays, setTargetDays] = useState(7);
  const [budget, setBudget] = useState(50000);
  const [selectedSignalFile, setSelectedSignalFile] = useState(null);
  const [submitting, setSubmitting] = useState(false);

  const handleUploadSignalFile = async () => {
    if (!selectedSignalFile) return;
    setSubmitting(true);
    try {
      const formData = new FormData();
      formData.append('file', selectedSignalFile);
      const res = await fetch('/api/v1/disruptions/upload', {
        method: 'POST',
        headers: { 'Authorization': `Bearer ${token}` },
        body: formData
      });
      if (res.ok) {
        setShowModal(false);
        setSelectedSignalFile(null);
        fetchDisruptions();
      } else {
        const err = await res.json().catch(() => ({}));
        alert('Upload failed: ' + (err.detail || 'Invalid file schema'));
      }
    } catch (err) {
      alert('Error uploading file: ' + err.message);
    } finally {
      setSubmitting(false);
    }
  };

  const fetchDisruptions = () => {
    fetch('/api/v1/disruptions', {
      headers: { 'Authorization': `Bearer ${token}` }
    })
      .then(res => (res.ok ? res.json() : []))
      .then(data => {
        setDisruptions(Array.isArray(data) ? data : []);
        setLoading(false);
      })
      .catch(err => {
        console.error("Failed to load disruptions:", err);
        setLoading(false);
      });
  };

  useEffect(() => {
    if (token) fetchDisruptions();
  }, [token]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    try {
      const res = await fetch('/api/v1/disruptions', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`
        },
        body: JSON.stringify({
          title,
          disruption_type: disruptionType,
          affected_item_sku: sku,
          affected_supplier_name: supplierName,
          severity,
          impact_description: description,
          required_units: Number(requiredUnits),
          target_delivery_days: Number(targetDays),
          max_approved_budget: Number(budget)
        })
      });
      if (res.ok) {
        setShowModal(false);
        setTitle('');
        setDescription('');
        fetchDisruptions();
      }
    } catch (err) {
      console.error("Submission failed:", err);
    } finally {
      setSubmitting(false);
    }
  };

  const getSeverityBadge = (sev) => {
    switch (sev) {
      case 'CRITICAL':
        return <span style={{ background: '#fee2e2', color: '#dc2626', padding: '4px 8px', borderRadius: '4px', fontSize: '0.75rem', fontWeight: 600 }}>CRITICAL</span>;
      case 'HIGH':
        return <span style={{ background: '#ffedd5', color: '#ea580c', padding: '4px 8px', borderRadius: '4px', fontSize: '0.75rem', fontWeight: 600 }}>HIGH</span>;
      default:
        return <span style={{ background: '#fef3c7', color: '#d97706', padding: '4px 8px', borderRadius: '4px', fontSize: '0.75rem', fontWeight: 600 }}>MEDIUM</span>;
    }
  };

  return (
    <div style={{ maxWidth: '1200px', margin: '0 auto', padding: '32px 24px' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '24px' }}>
        <div>
          <h2 style={{ fontSize: '1.4rem', fontWeight: 700, color: '#0f172a' }}>
            Supply Chain Issues
          </h2>
          <p style={{ fontSize: '0.85rem', color: '#64748b', marginTop: '4px' }}>
            View reported supply chain problems or report a new issue to generate an action plan.
          </p>
        </div>

        {['business_user', 'supply_chain_manager'].includes(user?.role) && (
          <button
            onClick={() => setShowModal(true)}
            style={{
              background: '#0284c7',
              color: 'white',
              border: 'none',
              padding: '10px 18px',
              borderRadius: '6px',
              fontSize: '0.875rem',
              fontWeight: 600,
              display: 'flex',
              alignItems: 'center',
              gap: '8px'
            }}
          >
            <Plus size={16} />
            Report New Issue
          </button>
        )}
      </div>

      {loading ? (
        <LoadingState message="Loading disruption signals..." variant="cards" />
      ) : (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(360px, 1fr))', gap: '20px' }}>
          {disruptions.map(d => (
            <div
              key={d.id}
              style={{
                background: 'white',
                borderRadius: '10px',
                padding: '20px',
                boxShadow: '0 1px 3px rgba(0,0,0,0.08)',
                border: '1px solid #e2e8f0',
                display: 'flex',
                flexDirection: 'column',
                justifyContent: 'space-between'
              }}
            >
              <div>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '10px' }}>
                  {getSeverityBadge(d.severity)}
                  <span style={{ fontSize: '0.75rem', color: '#64748b' }}>Issue #{d.id}</span>
                </div>

                <h3 style={{ fontSize: '1.05rem', fontWeight: 600, color: '#0f172a', marginBottom: '8px', lineHeight: 1.4 }}>
                  {d.title}
                </h3>

                <p style={{ fontSize: '0.825rem', color: '#475569', lineHeight: 1.5, marginBottom: '14px' }}>
                  {d.impact_description}
                </p>

                <div style={{ background: '#f8fafc', padding: '12px', borderRadius: '6px', fontSize: '0.775rem', display: 'flex', flexDirection: 'column', gap: '6px' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                    <span style={{ color: '#64748b' }}>Item Code (SKU):</span>
                    <strong style={{ color: '#0f172a' }}>{d.affected_item_sku}</strong>
                  </div>
                  <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                    <span style={{ color: '#64748b' }}>Units Needed:</span>
                    <strong style={{ color: '#0f172a' }}>{d.required_units.toLocaleString()} units</strong>
                  </div>
                  <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                    <span style={{ color: '#64748b' }}>Needed Within:</span>
                    <strong style={{ color: '#0f172a' }}>&le; {d.target_delivery_days} days</strong>
                  </div>
                  <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                    <span style={{ color: '#64748b' }}>Max Budget:</span>
                    <strong style={{ color: '#059669' }}>${d.max_approved_budget.toLocaleString()} USD</strong>
                  </div>
                </div>
              </div>

              <div style={{ marginTop: '16px', paddingTop: '14px', borderTop: '1px solid #f1f5f9', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <span style={{
                  fontSize: '0.75rem',
                  fontWeight: 700,
                  padding: '3px 8px',
                  borderRadius: '4px',
                  background: d.status === 'APPROVED' ? '#dcfce7' : d.status === 'RECEIVED' ? '#e0f2fe' : '#fef3c7',
                  color: d.status === 'APPROVED' ? '#15803d' : d.status === 'RECEIVED' ? '#0369a1' : '#b45309'
                }}>
                  {d.status === 'RECEIVED' ? '● Ready to Check' : d.status === 'APPROVED' ? '✓ Approved' : d.status === 'PENDING_APPROVAL' ? '⏳ Waiting Approval' : d.status}
                </span>

                <button
                  onClick={() => onSelectDisruption && onSelectDisruption(d)}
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
                    cursor: 'pointer',
                    boxShadow: '0 2px 4px rgba(2, 132, 199, 0.2)',
                    transition: 'all 0.15s ease'
                  }}
                  onMouseEnter={(e) => e.currentTarget.style.background = '#0369a1'}
                  onMouseLeave={(e) => e.currentTarget.style.background = '#0284c7'}
                >
                  <Play size={13} fill="white" /> Open & Plan
                </button>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Modal: Report Disruption */}
      {showModal && (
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
          <div style={{ background: 'white', borderRadius: '12px', width: '100%', maxWidth: '600px', padding: '28px', maxHeight: '90vh', overflowY: 'auto' }}>
            <h3 style={{ fontSize: '1.2rem', fontWeight: 700, color: '#0f172a', marginBottom: '6px' }}>
              Report a New Issue
            </h3>
            <p style={{ fontSize: '0.8rem', color: '#64748b', marginBottom: '20px' }}>
              Enter the issue details so the system can check rules and suggest backup plans.
            </p>

            <form onSubmit={handleSubmit}>
              <div style={{ marginBottom: '14px', padding: '10px 12px', background: '#f8fafc', border: '1px dashed #cbd5e1', borderRadius: '8px' }}>
                <label style={{ display: 'block', fontSize: '0.78rem', fontWeight: 600, color: '#334155', marginBottom: '4px' }}>
                  Optional: Load Issue from JSON or CSV File (max 2 MB)
                </label>
                <input
                  type="file"
                  accept=".json,.csv"
                  onChange={e => {
                    const file = e.target.files?.[0];
                    if (!file) return;
                    const lower = file.name.toLowerCase();
                    if (!lower.endsWith('.json') && !lower.endsWith('.csv')) {
                      alert('Invalid file type. Only .json and .csv files are supported.');
                      e.target.value = '';
                      return;
                    }
                    if (file.size > 2 * 1024 * 1024) {
                      alert('File size exceeds 2 MB limit.');
                      e.target.value = '';
                      setSelectedSignalFile(null);
                      return;
                    }
                    setSelectedSignalFile(file);
                    const reader = new FileReader();
                    reader.onload = (ev) => {
                      try {
                        const text = String(ev.target.result || '');
                        if (lower.endsWith('.json')) {
                          const obj = JSON.parse(text);
                          if (obj.title) setTitle(obj.title);
                          if (obj.disruption_type) setDisruptionType(obj.disruption_type);
                          if (obj.affected_item_sku) setSku(obj.affected_item_sku);
                          if (obj.affected_supplier_name) setSupplierName(obj.affected_supplier_name);
                          if (obj.severity) setSeverity(obj.severity);
                          if (obj.impact_description) setDescription(obj.impact_description);
                          if (obj.required_units) setRequiredUnits(obj.required_units);
                          if (obj.target_delivery_days) setTargetDays(obj.target_delivery_days);
                          if (obj.max_approved_budget) setBudget(obj.max_approved_budget);
                        } else {
                          const lines = text.trim().split(/\r?\n/);
                          if (lines.length >= 2) {
                            const headers = lines[0].split(',').map(h => h.trim());
                            const vals = lines[1].split(',').map(v => v.trim());
                            const row = {};
                            headers.forEach((h, idx) => { row[h] = vals[idx]; });
                            if (row.title) setTitle(row.title);
                            if (row.disruption_type) setDisruptionType(row.disruption_type);
                            if (row.affected_item_sku) setSku(row.affected_item_sku);
                            if (row.affected_supplier_name) setSupplierName(row.affected_supplier_name);
                            if (row.severity) setSeverity(row.severity);
                            if (row.impact_description) setDescription(row.impact_description);
                            if (row.required_units) setRequiredUnits(Number(row.required_units));
                            if (row.target_delivery_days) setTargetDays(Number(row.target_delivery_days));
                            if (row.max_approved_budget) setBudget(Number(row.max_approved_budget));
                          }
                        }
                      } catch {
                        alert('Could not parse file schema. Please check the JSON/CSV format.');
                      }
                    };
                    reader.readAsText(file);
                  }}
                  style={{ fontSize: '0.78rem', width: '100%' }}
                />
                {selectedSignalFile && (
                  <div style={{ marginTop: '8px', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <span style={{ fontSize: '0.72rem', color: '#0369a1' }}>Selected: {selectedSignalFile.name}</span>
                    <button
                      type="button"
                      disabled={submitting}
                      onClick={handleUploadSignalFile}
                      style={{
                        background: '#059669',
                        color: 'white',
                        border: 'none',
                        padding: '5px 10px',
                        borderRadius: '4px',
                        fontSize: '0.72rem',
                        fontWeight: 600,
                        cursor: 'pointer'
                      }}
                    >
                      {submitting ? 'Uploading...' : 'Import File Directly'}
                    </button>
                  </div>
                )}
              </div>

              <div style={{ marginBottom: '14px' }}>
                <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 600, marginBottom: '4px' }}>Incident Title</label>
                <input
                  type="text"
                  required
                  placeholder="e.g. Critical Port Delays Affecting Microcontroller Transit"
                  value={title}
                  onChange={e => setTitle(e.target.value)}
                  style={{ width: '100%', padding: '8px 12px', border: '1px solid #cbd5e1', borderRadius: '6px' }}
                />
              </div>

              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '14px', marginBottom: '14px' }}>
                <div>
                  <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 600, marginBottom: '4px' }}>Disruption Type</label>
                  <select
                    value={disruptionType}
                    onChange={e => setDisruptionType(e.target.value)}
                    style={{ width: '100%', padding: '8px 12px', border: '1px solid #cbd5e1', borderRadius: '6px' }}
                  >
                    <option value="supplier_outage">Supplier Factory Outage</option>
                    <option value="inventory_shortage">Inventory Stock Shortage</option>
                    <option value="logistics_delay">Logistics Transit Corridor Blockage</option>
                  </select>
                </div>
                <div>
                  <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 600, marginBottom: '4px' }}>Severity</label>
                  <select
                    value={severity}
                    onChange={e => setSeverity(e.target.value)}
                    style={{ width: '100%', padding: '8px 12px', border: '1px solid #cbd5e1', borderRadius: '6px' }}
                  >
                    <option value="MEDIUM">MEDIUM</option>
                    <option value="HIGH">HIGH</option>
                    <option value="CRITICAL">CRITICAL</option>
                  </select>
                </div>
              </div>

              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '14px', marginBottom: '14px' }}>
                <div>
                  <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 600, marginBottom: '4px' }}>Affected Item SKU</label>
                  <input
                    type="text"
                    required
                    value={sku}
                    onChange={e => setSku(e.target.value)}
                    style={{ width: '100%', padding: '8px 12px', border: '1px solid #cbd5e1', borderRadius: '6px' }}
                  />
                </div>
                <div>
                  <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 600, marginBottom: '4px' }}>Affected Supplier</label>
                  <input
                    type="text"
                    value={supplierName}
                    onChange={e => setSupplierName(e.target.value)}
                    style={{ width: '100%', padding: '8px 12px', border: '1px solid #cbd5e1', borderRadius: '6px' }}
                  />
                </div>
              </div>

              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', gap: '10px', marginBottom: '14px' }}>
                <div>
                  <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 600, marginBottom: '4px' }}>Required Units</label>
                  <input
                    type="number"
                    required
                    value={requiredUnits}
                    onChange={e => setRequiredUnits(e.target.value)}
                    style={{ width: '100%', padding: '8px 12px', border: '1px solid #cbd5e1', borderRadius: '6px' }}
                  />
                </div>
                <div>
                  <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 600, marginBottom: '4px' }}>Max Lead Time (Days)</label>
                  <input
                    type="number"
                    required
                    value={targetDays}
                    onChange={e => setTargetDays(e.target.value)}
                    style={{ width: '100%', padding: '8px 12px', border: '1px solid #cbd5e1', borderRadius: '6px' }}
                  />
                </div>
                <div>
                  <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 600, marginBottom: '4px' }}>Max Budget ($)</label>
                  <input
                    type="number"
                    required
                    value={budget}
                    onChange={e => setBudget(e.target.value)}
                    style={{ width: '100%', padding: '8px 12px', border: '1px solid #cbd5e1', borderRadius: '6px' }}
                  />
                </div>
              </div>

              <div style={{ marginBottom: '20px' }}>
                <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 600, marginBottom: '4px' }}>Impact Description</label>
                <textarea
                  required
                  rows={3}
                  placeholder="Detail the operational failure and affected manufacturing line..."
                  value={description}
                  onChange={e => setDescription(e.target.value)}
                  style={{ width: '100%', padding: '8px 12px', border: '1px solid #cbd5e1', borderRadius: '6px', fontFamily: 'inherit' }}
                />
              </div>

              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px' }}>
                <button
                  type="button"
                  onClick={() => setShowModal(false)}
                  style={{ background: '#f1f5f9', border: 'none', padding: '10px 18px', borderRadius: '6px', fontWeight: 600, color: '#475569' }}
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={submitting}
                  style={{
                    background: '#0284c7',
                    border: 'none',
                    padding: '10px 18px',
                    borderRadius: '6px',
                    fontWeight: 600,
                    color: 'white',
                    display: 'flex',
                    alignItems: 'center',
                    gap: '6px',
                    cursor: submitting ? 'not-allowed' : 'pointer'
                  }}
                >
                  {submitting && <Spinner size={14} />}
                  {submitting ? 'Saving...' : 'Submit Issue'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
