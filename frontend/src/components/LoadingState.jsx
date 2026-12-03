import React from 'react';
import { Loader2 } from 'lucide-react';

export function Spinner({ size = 16, color = 'currentColor', style = {} }) {
  return <Loader2 size={size} color={color} className="spin" style={{ flexShrink: 0, ...style }} />;
}

export function LoadingState({ message = 'Loading...', variant = 'cards' }) {
  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
      {/* Header status pill */}
      <div style={{
        display: 'flex',
        alignItems: 'center',
        gap: '10px',
        padding: '12px 16px',
        background: '#f0f9ff',
        border: '1px solid #bae6fd',
        borderRadius: '8px',
        color: '#0369a1',
        fontSize: '0.85rem',
        fontWeight: 600
      }}>
        <Spinner size={18} color="#0284c7" />
        <span>{message}</span>
      </div>

      {/* Skeleton placeholders */}
      {variant === 'cards' ? (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(320px, 1fr))', gap: '16px' }}>
          {[1, 2, 3].map(i => (
            <div key={i} style={{ background: 'white', borderRadius: '10px', padding: '20px', border: '1px solid #e2e8f0' }}>
              <div className="skeleton" style={{ height: '14px', width: '35%', marginBottom: '12px' }} />
              <div className="skeleton" style={{ height: '20px', width: '80%', marginBottom: '10px' }} />
              <div className="skeleton" style={{ height: '12px', width: '95%', marginBottom: '6px' }} />
              <div className="skeleton" style={{ height: '12px', width: '65%', marginBottom: '16px' }} />
              <div className="skeleton" style={{ height: '56px', width: '100%' }} />
            </div>
          ))}
        </div>
      ) : (
        <div style={{ background: 'white', borderRadius: '10px', padding: '20px', border: '1px solid #e2e8f0', display: 'flex', flexDirection: 'column', gap: '12px' }}>
          <div className="skeleton" style={{ height: '18px', width: '40%', marginBottom: '4px' }} />
          {[1, 2, 3, 4].map(i => (
            <div key={i} className="skeleton" style={{ height: '38px', width: '100%' }} />
          ))}
        </div>
      )}
    </div>
  );
}
