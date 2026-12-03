import React, { useState, useEffect } from 'react';
import { useAuth } from '../context/AuthContext';
import { BookOpen, Search, CheckCircle, AlertTriangle, FileText, BookmarkCheck, Plus, X, UploadCloud } from 'lucide-react';
import { LoadingState, Spinner } from '../components/LoadingState';

export default function KnowledgeBase() {
  const { token, user } = useAuth();
  const [policies, setPolicies] = useState([]);
  const [loading, setLoading] = useState(true);

  // Modal state for Domain Expert policy creation
  const [showAddModal, setShowAddModal] = useState(false);
  const [newTitle, setNewTitle] = useState('');
  const [newDocType, setNewDocType] = useState('POLICY');
  const [newVersion, setNewVersion] = useState('1.0');
  const [newContent, setNewContent] = useState('');
  const [selectedFile, setSelectedFile] = useState(null);
  const [savingPolicy, setSavingPolicy] = useState(false);

  // Interactive RAG Explorer state
  const [query, setQuery] = useState('emergency air freight budget cap and secondary supplier qualification');
  const [ragResult, setRagResult] = useState(null);
  const [searching, setSearching] = useState(false);

  const fetchPolicies = () => {
    fetch('/api/v1/policies', {
      headers: { 'Authorization': `Bearer ${token}` }
    })
      .then(res => (res.ok ? res.json() : []))
      .then(data => {
        setPolicies(Array.isArray(data) ? data : []);
        setLoading(false);
      })
      .catch(err => {
        console.error("Failed to fetch policy sources:", err);
        setLoading(false);
      });
  };

  useEffect(() => {
    fetchPolicies();
  }, [token]);

  const handleCreatePolicy = async (e) => {
    e.preventDefault();
    if (!newTitle.trim() || (!selectedFile && !newContent.trim())) return;
    setSavingPolicy(true);
    try {
      let res;
      if (selectedFile) {
        const formData = new FormData();
        formData.append('file', selectedFile);
        formData.append('title', newTitle.trim());
        formData.append('document_type', newDocType);
        formData.append('version', newVersion.trim());
        res = await fetch('/api/v1/policies/upload', {
          method: 'POST',
          headers: { 'Authorization': `Bearer ${token}` },
          body: formData
        });
      } else {
        res = await fetch('/api/v1/policies', {
          method: 'POST',
          headers: {
            'Authorization': `Bearer ${token}`,
            'Content-Type': 'application/json'
          },
          body: JSON.stringify({
            title: newTitle.trim(),
            document_type: newDocType,
            file_path: `backend/app/data/policies/${newTitle.toLowerCase().replace(/[^a-z0-9]/g, '_')}.txt`,
            version: newVersion.trim(),
            approval_status: 'APPROVED',
            approved_by: user?.full_name || user?.username || 'Domain Expert',
            content_text: newContent.trim()
          })
        });
      }
      if (res.ok) {
        setShowAddModal(false);
        setNewTitle('');
        setNewContent('');
        setSelectedFile(null);
        fetchPolicies();
        alert('Company rule/policy saved and indexed for AI search!');
      } else {
        const err = await res.json();
        alert('Failed to save policy: ' + (err.detail || 'Access denied'));
      }
    } catch (err) {
      alert('Error saving policy: ' + err.message);
    } finally {
      setSavingPolicy(false);
    }
  };

  const handleSearch = (e) => {
    e.preventDefault();
    if (!query.trim()) return;
    setSearching(true);
    fetch(`/api/v1/rag/retrieve?query=${encodeURIComponent(query)}&top_k=3`, {
      headers: { 'Authorization': `Bearer ${token}` }
    })
      .then(res => res.json())
      .then(data => {
        setRagResult(data);
        setSearching(false);
      })
      .catch(err => {
        console.error("RAG search failed:", err);
        setSearching(false);
      });
  };

  const isDomainExpertOrAdmin = user?.role === 'domain_expert';

  return (
    <div style={{ maxWidth: '1200px', margin: '0 auto', padding: '32px 24px' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '24px' }}>
        <div>
          <h2 style={{ fontSize: '1.4rem', fontWeight: 700, color: '#0f172a' }}>
            Company Rules, SOPs &amp; Contracts
          </h2>
          <p style={{ fontSize: '0.85rem', color: '#64748b', marginTop: '4px' }}>
            Approved company documents used to check limits, backup suppliers, and emergency spending rules.
          </p>
        </div>

        {isDomainExpertOrAdmin && (
          <button
            onClick={() => setShowAddModal(true)}
            style={{
              background: '#7c3aed',
              color: 'white',
              border: 'none',
              padding: '10px 18px',
              borderRadius: '8px',
              fontWeight: 600,
              fontSize: '0.85rem',
              display: 'flex',
              alignItems: 'center',
              gap: '8px',
              boxShadow: '0 2px 4px rgba(124, 58, 237, 0.2)'
            }}
          >
            <Plus size={16} /> Add New Rule / Policy
          </button>
        )}
      </div>

      {/* Domain Expert Policy Creation Modal */}
      {showAddModal && (
        <div style={{
          position: 'fixed',
          top: 0,
          left: 0,
          right: 0,
          bottom: 0,
          background: 'rgba(15, 23, 42, 0.65)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          zIndex: 100,
          padding: '20px'
        }}>
          <div style={{
            background: 'white',
            borderRadius: '12px',
            maxWidth: '650px',
            width: '100%',
            maxHeight: '90vh',
            overflowY: 'auto',
            padding: '28px',
            boxShadow: '0 20px 25px -5px rgba(0, 0, 0, 0.2)'
          }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '18px' }}>
              <div>
                <h3 style={{ fontSize: '1.2rem', fontWeight: 700, color: '#0f172a' }}>
                  Register Approved Reference Policy
                </h3>
                <p style={{ fontSize: '0.8rem', color: '#64748b', margin: '2px 0 0 0' }}>
                  Domain Expert Authority: Register contracts, SOPs, or policies into the RAG vector index.
                </p>
              </div>
              <button
                onClick={() => setShowAddModal(false)}
                style={{ background: 'none', border: 'none', color: '#94a3b8', cursor: 'pointer' }}
              >
                <X size={20} />
              </button>
            </div>

            <form onSubmit={handleCreatePolicy}>
              <div style={{ marginBottom: '16px' }}>
                <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 600, color: '#334155', marginBottom: '4px' }}>
                  Policy / Contract Title *
                </label>
                <input
                  required
                  type="text"
                  placeholder="e.g. Critical Semiconductor Secondary Allocation Agreement"
                  value={newTitle}
                  onChange={e => setNewTitle(e.target.value)}
                  style={{ width: '100%', padding: '9px 12px', border: '1px solid #cbd5e1', borderRadius: '6px', fontSize: '0.85rem' }}
                />
              </div>

              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '14px', marginBottom: '16px' }}>
                <div>
                  <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 600, color: '#334155', marginBottom: '4px' }}>
                    Document Type *
                  </label>
                  <select
                    value={newDocType}
                    onChange={e => setNewDocType(e.target.value)}
                    style={{ width: '100%', padding: '9px 12px', border: '1px solid #cbd5e1', borderRadius: '6px', fontSize: '0.85rem' }}
                  >
                    <option value="POLICY">POLICY</option>
                    <option value="SOP">SOP</option>
                    <option value="CONTRACT">CONTRACT</option>
                  </select>
                </div>
                <div>
                  <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 600, color: '#334155', marginBottom: '4px' }}>
                    Version *
                  </label>
                  <input
                    required
                    type="text"
                    value={newVersion}
                    onChange={e => setNewVersion(e.target.value)}
                    style={{ width: '100%', padding: '9px 12px', border: '1px solid #cbd5e1', borderRadius: '6px', fontSize: '0.85rem' }}
                  />
                </div>
              </div>

              <div style={{ marginBottom: '16px' }}>
                <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 600, color: '#334155', marginBottom: '4px' }}>
                  Upload Approved PDF or TXT File (Optional)
                </label>
                <input
                  type="file"
                  accept=".pdf,.txt"
                  onChange={e => {
                    const f = e.target.files?.[0] || null;
                    if (f && f.size > 5 * 1024 * 1024) {
                      alert('File size must be under 5 MB.');
                      e.target.value = '';
                      setSelectedFile(null);
                      return;
                    }
                    setSelectedFile(f);
                    if (f && !newTitle) {
                      setNewTitle(f.name.replace(/\.(pdf|txt)$/i, ''));
                    }
                  }}
                  style={{ width: '100%', padding: '8px', border: '1px dashed #cbd5e1', borderRadius: '6px', fontSize: '0.82rem', background: '#f8fafc' }}
                />
                <span style={{ fontSize: '0.72rem', color: '#64748b' }}>
                  PDF files are automatically extracted with PyMuPDF (max 5 MB). Or paste text below.
                </span>
              </div>

              <div style={{ marginBottom: '20px' }}>
                <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 600, color: '#334155', marginBottom: '4px' }}>
                  Policy Document Text {!selectedFile ? '*' : '(Optional when PDF uploaded)'}
                </label>
                <textarea
                  required={!selectedFile}
                  rows={7}
                  placeholder="Paste approved agreement terms, spending ceilings, SLA requirements, or emergency allocation clauses..."
                  value={newContent}
                  onChange={e => setNewContent(e.target.value)}
                  disabled={Boolean(selectedFile)}
                  style={{ width: '100%', padding: '10px 12px', border: '1px solid #cbd5e1', borderRadius: '6px', fontSize: '0.825rem', fontFamily: 'monospace', lineHeight: 1.5, background: selectedFile ? '#f1f5f9' : 'white' }}
                />
                <span style={{ fontSize: '0.72rem', color: '#64748b' }}>
                  Split into 500–800 character chunks with 50–100 char overlap for AI rule search.
                </span>
              </div>

              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '12px' }}>
                <button
                  type="button"
                  onClick={() => setShowAddModal(false)}
                  style={{ background: '#f1f5f9', border: 'none', padding: '9px 16px', borderRadius: '6px', fontWeight: 600, fontSize: '0.85rem', color: '#475569' }}
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={savingPolicy}
                  style={{
                    background: '#7c3aed',
                    color: 'white',
                    border: 'none',
                    padding: '9px 20px',
                    borderRadius: '6px',
                    fontWeight: 700,
                    fontSize: '0.85rem',
                    cursor: savingPolicy ? 'not-allowed' : 'pointer',
                    display: 'flex',
                    alignItems: 'center',
                    gap: '6px'
                  }}
                >
                  {savingPolicy && <Spinner size={14} />}
                  {savingPolicy ? 'Indexing Vectors...' : 'Approve & Vector Index Document'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* RAG Search Tester Box */}
      <div style={{
        background: 'white',
        borderRadius: '10px',
        padding: '24px',
        boxShadow: '0 1px 3px rgba(0,0,0,0.08)',
        border: '1px solid #e2e8f0',
        marginBottom: '32px'
      }}>
        <h3 style={{ fontSize: '1.05rem', fontWeight: 700, color: '#1e293b', marginBottom: '8px', display: 'flex', alignItems: 'center', gap: '8px' }}>
          <Search size={18} color="#0284c7" />
          Search Company Rules
        </h3>
        <p style={{ fontSize: '0.8rem', color: '#64748b', marginBottom: '16px' }}>
          Ask a question to see the top 3 matching sections from approved documents.
        </p>

        <form onSubmit={handleSearch} style={{ display: 'flex', gap: '10px', marginBottom: '16px' }}>
          <input
            type="text"
            value={query}
            onChange={e => setQuery(e.target.value)}
            placeholder="Enter policy query (e.g. expedited freight spend limits)..."
            style={{
              flex: 1,
              padding: '10px 14px',
              border: '1px solid #cbd5e1',
              borderRadius: '6px',
              fontSize: '0.875rem'
            }}
          />
          <button
            type="submit"
            disabled={searching}
            style={{
              background: '#0284c7',
              color: 'white',
              border: 'none',
              padding: '10px 20px',
              borderRadius: '6px',
              fontWeight: 600,
              fontSize: '0.875rem',
              display: 'flex',
              alignItems: 'center',
              gap: '8px',
              cursor: searching ? 'not-allowed' : 'pointer'
            }}
          >
            {searching && <Spinner size={15} />}
            {searching ? 'Searching...' : 'Search Rules'}
          </button>
        </form>

        {/* Quick query presets */}
        <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap', marginBottom: '20px' }}>
          <span style={{ fontSize: '0.75rem', color: '#64748b', alignSelf: 'center' }}>Test Presets:</span>
          <button
            type="button"
            onClick={() => setQuery("expedited freight $50,000 spend limit cap")}
            style={{ background: '#f1f5f9', border: '1px solid #cbd5e1', borderRadius: '4px', padding: '4px 8px', fontSize: '0.75rem', color: '#334155' }}
          >
            Spend Cap ($50,000)
          </button>
          <button
            type="button"
            onClick={() => setQuery("secondary supplier approved vendor allowlist")}
            style={{ background: '#f1f5f9', border: '1px solid #cbd5e1', borderRadius: '4px', padding: '4px 8px', fontSize: '0.75rem', color: '#334155' }}
          >
            Supplier Allowlist
          </button>
          <button
            type="button"
            onClick={() => setQuery("quantum cryogenic helium cooling recipe")}
            style={{ background: '#fef2f2', border: '1px solid #fecaca', borderRadius: '4px', padding: '4px 8px', fontSize: '0.75rem', color: '#b91c1c' }}
          >
            Irrelevant Query (Test Not Evidenced Gate)
          </button>
        </div>

        {/* Search Loading Indicator */}
        {searching && (
          <div style={{ marginBottom: '14px' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px', fontSize: '0.82rem', color: '#0369a1', fontWeight: 600, marginBottom: '6px' }}>
              <Spinner size={14} color="#0284c7" />
              Searching ChromaDB embeddings for top-3 relevant evidence chunks...
            </div>
            <div className="progress-bar-track"><div className="progress-bar-fill" /></div>
          </div>
        )}

        {/* Search Results Display */}
        {!searching && ragResult && (
          <div style={{
            background: ragResult.status === 'EVIDENCED' ? '#f0fdf4' : '#fffbeb',
            border: ragResult.status === 'EVIDENCED' ? '1px solid #bbf7d0' : '1px solid #fde68a',
            borderRadius: '8px',
            padding: '16px'
          }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '12px' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                {ragResult.status === 'EVIDENCED' ? (
                  <CheckCircle size={18} color="#16a34a" />
                ) : (
                  <AlertTriangle size={18} color="#d97706" />
                )}
                <span style={{
                  fontWeight: 700,
                  fontSize: '0.85rem',
                  color: ragResult.status === 'EVIDENCED' ? '#166534' : '#92400e'
                }}>
                  {ragResult.status === 'EVIDENCED' ? 'MATCHING RULES FOUND' : 'NO MATCHING RULES FOUND'}
                </span>
              </div>
              <span style={{ fontSize: '0.75rem', color: '#64748b' }}>
                Top Score: {ragResult.top_similarity_score ?? 0.0}
              </span>
            </div>

            {ragResult.reason && (
              <p style={{ fontSize: '0.8rem', color: '#92400e', marginBottom: '12px' }}>
                {ragResult.reason}
              </p>
            )}

            {ragResult.evidence && ragResult.evidence.length > 0 && (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
                {ragResult.evidence.map((ev, idx) => (
                  <div key={idx} style={{ background: 'white', borderRadius: '6px', padding: '12px', border: '1px solid #e2e8f0' }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '6px' }}>
                      <span style={{ fontWeight: 600, fontSize: '0.8rem', color: '#0284c7' }}>
                        {ev.citation}
                      </span>
                      <span style={{ fontSize: '0.75rem', color: '#64748b' }}>
                        Similarity: {ev.similarity_score}
                      </span>
                    </div>
                    <p style={{ fontSize: '0.8rem', color: '#334155', lineHeight: 1.5, margin: 0 }}>
                      "{ev.content}"
                    </p>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}
      </div>

      {/* Policy Documents List */}
      <h3 style={{ fontSize: '1.1rem', fontWeight: 700, color: '#1e293b', marginBottom: '16px' }}>
        Approved Policy Documents ({policies.length})
      </h3>

      {loading ? (
        <LoadingState message="Loading approved knowledge base sources..." variant="cards" />
      ) : (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
          {policies.map(p => (
            <div
              key={p.id}
              style={{
                background: 'white',
                borderRadius: '10px',
                padding: '24px',
                boxShadow: '0 1px 3px rgba(0,0,0,0.08)',
                border: '1px solid #e2e8f0'
              }}
            >
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '12px' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                  <div style={{ background: '#e0f2fe', padding: '8px', borderRadius: '6px', color: '#0284c7' }}>
                    <BookOpen size={20} />
                  </div>
                  <div>
                    <h4 style={{ fontSize: '1.05rem', fontWeight: 700, color: '#0f172a' }}>
                      {p.title}
                    </h4>
                    <div style={{ fontSize: '0.75rem', color: '#64748b', marginTop: '2px' }}>
                      Type: <strong>{p.document_type}</strong> | Version: <strong>{p.version}</strong> | Approved By: <strong>{p.approved_by}</strong>
                    </div>
                  </div>
                </div>

                <span style={{
                  background: '#ecfdf5',
                  color: '#059669',
                  padding: '4px 10px',
                  borderRadius: '20px',
                  fontSize: '0.75rem',
                  fontWeight: 600,
                  display: 'flex',
                  alignItems: 'center',
                  gap: '4px'
                }}>
                  <CheckCircle size={12} /> {p.approval_status}
                </span>
              </div>

              <div style={{
                background: '#f8fafc',
                border: '1px solid #e2e8f0',
                borderRadius: '6px',
                padding: '16px',
                fontSize: '0.8rem',
                color: '#334155',
                lineHeight: 1.6,
                maxHeight: '160px',
                overflowY: 'auto',
                whiteSpace: 'pre-wrap',
                fontFamily: 'monospace'
              }}>
                {p.content_text}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
