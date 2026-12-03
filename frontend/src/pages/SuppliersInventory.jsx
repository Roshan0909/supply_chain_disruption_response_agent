import React, { useState, useEffect } from 'react';
import { useAuth } from '../context/AuthContext';
import { Truck, Package, ShieldCheck, CheckCircle2, XCircle } from 'lucide-react';
import { LoadingState } from '../components/LoadingState';

export default function SuppliersInventory() {
  const { token, user } = useAuth();
  const canViewInventory = user?.role === 'supply_chain_manager';
  const [activeSubTab, setActiveSubTab] = useState('suppliers');
  const [suppliers, setSuppliers] = useState([]);
  const [inventory, setInventory] = useState([]);
  const [logistics, setLogistics] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([
      fetch('/api/v1/suppliers', { headers: { 'Authorization': `Bearer ${token}` } }).then(r => (r.ok ? r.json() : [])),
      canViewInventory
        ? fetch('/api/v1/inventory', { headers: { 'Authorization': `Bearer ${token}` } }).then(r => (r.ok ? r.json() : []))
        : Promise.resolve([]),
      fetch('/api/v1/logistics', { headers: { 'Authorization': `Bearer ${token}` } }).then(r => (r.ok ? r.json() : []))
    ]).then(([sup, inv, log]) => {
      setSuppliers(Array.isArray(sup) ? sup : []);
      setInventory(Array.isArray(inv) ? inv : []);
      setLogistics(Array.isArray(log) ? log : []);
      setLoading(false);
    }).catch(err => {
      console.error("Failed to load supply chain entities:", err);
      setLoading(false);
    });
  }, [token, canViewInventory]);

  return (
    <div style={{ maxWidth: '1200px', margin: '0 auto', padding: '32px 24px' }}>
      <div style={{ marginBottom: '24px' }}>
        <h2 style={{ fontSize: '1.4rem', fontWeight: 700, color: '#0f172a' }}>
          Suppliers, Stock &amp; Shipping
        </h2>
        <p style={{ fontSize: '0.85rem', color: '#64748b', marginTop: '4px' }}>
          Approved backup suppliers, current warehouse stock, and shipping speed and cost options.
        </p>
      </div>

      <div style={{ display: 'flex', gap: '16px', borderBottom: '1px solid #e2e8f0', marginBottom: '20px' }}>
        <button
          onClick={() => setActiveSubTab('suppliers')}
          style={{
            padding: '10px 4px',
            border: 'none',
            background: 'none',
            borderBottom: activeSubTab === 'suppliers' ? '2px solid #0284c7' : '2px solid transparent',
            color: activeSubTab === 'suppliers' ? '#0284c7' : '#64748b',
            fontWeight: 600,
            fontSize: '0.875rem'
          }}
        >
          Approved Suppliers ({suppliers.length})
        </button>
        {canViewInventory && (
          <button
            onClick={() => setActiveSubTab('inventory')}
            style={{
              padding: '10px 4px',
              border: 'none',
              background: 'none',
              borderBottom: activeSubTab === 'inventory' ? '2px solid #0284c7' : '2px solid transparent',
              color: activeSubTab === 'inventory' ? '#0284c7' : '#64748b',
              fontWeight: 600,
              fontSize: '0.875rem'
            }}
          >
            Current Stock ({inventory.length})
          </button>
        )}
        <button
          onClick={() => setActiveSubTab('logistics')}
          style={{
            padding: '10px 4px',
            border: 'none',
            background: 'none',
            borderBottom: activeSubTab === 'logistics' ? '2px solid #0284c7' : '2px solid transparent',
            color: activeSubTab === 'logistics' ? '#0284c7' : '#64748b',
            fontWeight: 600,
            fontSize: '0.875rem'
          }}
        >
          Shipping Options ({logistics.length})
        </button>
      </div>

      {loading ? (
        <LoadingState message="Loading suppliers, inventory & logistics..." variant="table" />
      ) : activeSubTab === 'suppliers' ? (
        <div style={{ background: 'white', border: '1px solid #e2e8f0', borderRadius: '10px', overflow: 'hidden' }}>
          <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '0.825rem' }}>
            <thead>
              <tr style={{ background: '#f8fafc', borderBottom: '1px solid #e2e8f0', textAlign: 'left', color: '#64748b' }}>
                <th style={{ padding: '12px 16px' }}>Code</th>
                <th style={{ padding: '12px 16px' }}>Supplier Name</th>
                <th style={{ padding: '12px 16px' }}>Country</th>
                <th style={{ padding: '12px 16px' }}>Lead Time</th>
                <th style={{ padding: '12px 16px' }}>Capacity</th>
                <th style={{ padding: '12px 16px' }}>Reliability</th>
                <th style={{ padding: '12px 16px' }}>Allowlist Status (AVL)</th>
              </tr>
            </thead>
            <tbody>
              {suppliers.map(s => (
                <tr key={s.id} style={{ borderBottom: '1px solid #f1f5f9' }}>
                  <td style={{ padding: '12px 16px', fontWeight: 600, color: '#0f172a' }}>{s.code}</td>
                  <td style={{ padding: '12px 16px', fontWeight: 600, color: '#334155' }}>{s.name}</td>
                  <td style={{ padding: '12px 16px', color: '#64748b' }}>{s.location_country}</td>
                  <td style={{ padding: '12px 16px', color: '#0f172a' }}>{s.base_lead_time_days} days</td>
                  <td style={{ padding: '12px 16px', color: '#0f172a' }}>{s.capacity_units?.toLocaleString()} units</td>
                  <td style={{ padding: '12px 16px', color: '#d97706', fontWeight: 700 }}>{s.rating} &star;</td>
                  <td style={{ padding: '12px 16px' }}>
                    <span style={{
                      padding: '3px 8px',
                      borderRadius: '4px',
                      fontSize: '0.725rem',
                      fontWeight: 700,
                      background: s.is_allowlisted ? '#dcfce7' : '#fee2e2',
                      color: s.is_allowlisted ? '#15803d' : '#b91c1c'
                    }}>
                      {s.is_allowlisted ? 'APPROVED AVL' : 'UNAPPROVED'}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : activeSubTab === 'inventory' ? (
        <div style={{ background: 'white', border: '1px solid #e2e8f0', borderRadius: '10px', overflow: 'hidden' }}>
          <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '0.825rem' }}>
            <thead>
              <tr style={{ background: '#f8fafc', borderBottom: '1px solid #e2e8f0', textAlign: 'left', color: '#64748b' }}>
                <th style={{ padding: '12px 16px' }}>SKU</th>
                <th style={{ padding: '12px 16px' }}>Part Description</th>
                <th style={{ padding: '12px 16px' }}>Stock on Hand</th>
                <th style={{ padding: '12px 16px' }}>Safety Stock</th>
                <th style={{ padding: '12px 16px' }}>Daily Consumption</th>
                <th style={{ padding: '12px 16px' }}>Unit Standard Cost</th>
              </tr>
            </thead>
            <tbody>
              {inventory.map(i => (
                <tr key={i.id} style={{ borderBottom: '1px solid #f1f5f9' }}>
                  <td style={{ padding: '12px 16px', fontWeight: 700, color: '#0f172a' }}>{i.sku}</td>
                  <td style={{ padding: '12px 16px', color: '#334155' }}>{i.name}</td>
                  <td style={{ padding: '12px 16px', fontWeight: 700, color: i.current_stock < i.safety_stock ? '#dc2626' : '#15803d' }}>
                    {i.current_stock?.toLocaleString()} units
                  </td>
                  <td style={{ padding: '12px 16px', color: '#64748b' }}>{i.safety_stock?.toLocaleString()} units</td>
                  <td style={{ padding: '12px 16px', color: '#475569' }}>{i.daily_demand_rate} units / day</td>
                  <td style={{ padding: '12px 16px', fontWeight: 600, color: '#059669' }}>${i.unit_cost?.toFixed(2)} USD</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <div style={{ background: 'white', border: '1px solid #e2e8f0', borderRadius: '10px', overflow: 'hidden' }}>
          <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '0.825rem' }}>
            <thead>
              <tr style={{ background: '#f8fafc', borderBottom: '1px solid #e2e8f0', textAlign: 'left', color: '#64748b' }}>
                <th style={{ padding: '12px 16px' }}>Route Code</th>
                <th style={{ padding: '12px 16px' }}>Carrier Name</th>
                <th style={{ padding: '12px 16px' }}>Transit Mode</th>
                <th style={{ padding: '12px 16px' }}>Lane (Origin &rarr; Dest)</th>
                <th style={{ padding: '12px 16px' }}>Transit Time</th>
                <th style={{ padding: '12px 16px' }}>Freight Rate / Unit</th>
                <th style={{ padding: '12px 16px' }}>Max Capacity</th>
              </tr>
            </thead>
            <tbody>
              {logistics.map(l => (
                <tr key={l.id} style={{ borderBottom: '1px solid #f1f5f9' }}>
                  <td style={{ padding: '12px 16px', fontWeight: 700, color: '#0f172a' }}>{l.route_code}</td>
                  <td style={{ padding: '12px 16px', fontWeight: 600, color: '#334155' }}>{l.carrier_name}</td>
                  <td style={{ padding: '12px 16px', color: '#0284c7', fontWeight: 600 }}>{l.transport_mode}</td>
                  <td style={{ padding: '12px 16px', color: '#475569' }}>{l.origin} &rarr; {l.destination}</td>
                  <td style={{ padding: '12px 16px', color: '#0f172a' }}>{l.transit_days} days</td>
                  <td style={{ padding: '12px 16px', fontWeight: 600, color: '#059669' }}>${l.cost_per_unit?.toFixed(2)} USD</td>
                  <td style={{ padding: '12px 16px', color: '#0f172a', fontWeight: 600 }}>{l.max_capacity_units?.toLocaleString()} units</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
