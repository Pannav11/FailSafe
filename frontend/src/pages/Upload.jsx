import { useState, useRef } from 'react';
import { studentsAPI } from '../services/api';
import { HiOutlineCloudUpload, HiOutlineDocumentText, HiOutlineCheckCircle, HiOutlineXCircle, HiOutlineTrash } from 'react-icons/hi';

export default function Upload() {
  const [file, setFile] = useState(null);
  const [dragOver, setDragOver] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [clearing, setClearing] = useState(false);
  const [showConfirm, setShowConfirm] = useState(false);
  const [result, setResult] = useState(null);
  const [clearResult, setClearResult] = useState(null);
  const [error, setError] = useState('');
  const fileRef = useRef();

  const handleFile = (f) => {
    if (f && f.name.endsWith('.csv')) {
      setFile(f);
      setError('');
      setResult(null);
      setClearResult(null);
    } else {
      setError('Please select a CSV file');
    }
  };

  const handleUpload = async () => {
    if (!file) return;
    setUploading(true);
    setError('');
    setClearResult(null);
    try {
      const res = await studentsAPI.upload(file);
      setResult(res.data);
      setFile(null);
    } catch (err) {
      setError(
        err.response?.data?.detail || 
        (err.response?.status === 500 ? 'Server error — try logging out and back in, then retry' : null) ||
        err.message || 
        'Upload failed — is the backend running?'
      );
    } finally {
      setUploading(false);
    }
  };

  const handleClearAll = async () => {
    setClearing(true);
    setError('');
    setResult(null);
    try {
      const res = await studentsAPI.clearAll();
      setClearResult(res.data);
      setShowConfirm(false);
    } catch (err) {
      setError(
        err.response?.data?.detail || err.message || 'Failed to clear data'
      );
      setShowConfirm(false);
    } finally {
      setClearing(false);
    }
  };

  return (
    <div className="page">
      <div className="page-header" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
        <div>
          <h1>Upload Student Data</h1>
          <p>Import students from a CSV file (UCI Student Performance format)</p>
        </div>
        <button
          className="btn btn-danger"
          onClick={() => setShowConfirm(true)}
          style={{ display: 'flex', alignItems: 'center', gap: '0.375rem' }}
        >
          <HiOutlineTrash /> Clear All Data
        </button>
      </div>

      {/* Confirm Dialog */}
      {showConfirm && (
        <div style={{
          padding: '1.25rem', marginBottom: '1.25rem',
          borderRadius: 'var(--radius-md)',
          background: 'rgba(239, 68, 68, 0.08)', border: '2px solid rgba(239, 68, 68, 0.3)',
        }}>
          <p style={{ fontWeight: 600, marginBottom: '0.75rem', color: '#ef4444' }}>
            ⚠️ Are you sure? This will permanently delete ALL students, predictions, and interventions.
          </p>
          <div style={{ display: 'flex', gap: '0.5rem' }}>
            <button className="btn btn-danger" onClick={handleClearAll} disabled={clearing}>
              {clearing ? 'Clearing...' : 'Yes, Clear Everything'}
            </button>
            <button className="btn btn-secondary" onClick={() => setShowConfirm(false)}>Cancel</button>
          </div>
        </div>
      )}

      {/* Clear Result */}
      {clearResult && (
        <div style={{
          padding: '1rem', marginBottom: '1.25rem',
          borderRadius: 'var(--radius-sm)',
          background: 'rgba(249, 115, 22, 0.08)', border: '1px solid rgba(249, 115, 22, 0.2)',
        }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '0.5rem' }}>
            <HiOutlineTrash style={{ color: '#f97316' }} />
            <span style={{ fontWeight: 600, color: '#f97316' }}>Data Cleared</span>
          </div>
          <div style={{ fontSize: '0.85rem', display: 'flex', gap: '1.5rem' }}>
            <span>Students: <strong>{clearResult.students_deleted}</strong></span>
            <span>Predictions: <strong>{clearResult.predictions_deleted}</strong></span>
            <span>Interventions: <strong>{clearResult.interventions_deleted}</strong></span>
          </div>
          <p style={{ fontSize: '0.8rem', color: 'var(--text-muted)', marginTop: '0.5rem' }}>
            You can now upload fresh data.
          </p>
        </div>
      )}

      <div className="card" style={{ maxWidth: 640 }}>
        {/* Drop Zone */}
        <div
          onDragOver={e => { e.preventDefault(); setDragOver(true); }}
          onDragLeave={() => setDragOver(false)}
          onDrop={e => { e.preventDefault(); setDragOver(false); handleFile(e.dataTransfer.files[0]); }}
          onClick={() => fileRef.current?.click()}
          style={{
            border: `2px dashed ${dragOver ? 'var(--accent-primary)' : 'var(--border-color)'}`,
            borderRadius: 'var(--radius-md)',
            padding: '3rem 2rem',
            textAlign: 'center',
            cursor: 'pointer',
            transition: 'all var(--transition-base)',
            background: dragOver ? 'rgba(99, 102, 241, 0.05)' : 'transparent',
          }}
        >
          <input ref={fileRef} type="file" accept=".csv" hidden onChange={e => handleFile(e.target.files[0])} />
          <HiOutlineCloudUpload style={{ fontSize: '2.5rem', color: dragOver ? 'var(--accent-primary)' : 'var(--text-muted)', marginBottom: '0.75rem' }} />
          <p style={{ fontWeight: 500, marginBottom: '0.25rem' }}>
            {file ? file.name : 'Drag & drop your CSV file here'}
          </p>
          <p style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>
            {file ? `${(file.size / 1024).toFixed(1)} KB` : 'or click to browse'}
          </p>
        </div>

        {/* File Info */}
        {file && (
          <div style={{
            display: 'flex', alignItems: 'center', justifyContent: 'space-between',
            padding: '0.75rem 1rem', marginTop: '1rem',
            background: 'rgba(99, 102, 241, 0.08)', borderRadius: 'var(--radius-sm)',
            border: '1px solid rgba(99, 102, 241, 0.15)',
          }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
              <HiOutlineDocumentText style={{ color: 'var(--accent-primary-light)' }} />
              <span style={{ fontSize: '0.85rem', fontWeight: 500 }}>{file.name}</span>
            </div>
            <button className="btn btn-primary btn-sm" onClick={handleUpload} disabled={uploading}>
              {uploading ? 'Uploading...' : 'Upload'}
            </button>
          </div>
        )}

        {error && (
          <div style={{
            display: 'flex', alignItems: 'center', gap: '0.5rem', marginTop: '1rem',
            padding: '0.75rem 1rem', borderRadius: 'var(--radius-sm)',
            background: 'rgba(239, 68, 68, 0.1)', border: '1px solid rgba(239, 68, 68, 0.2)',
            color: 'var(--risk-critical)', fontSize: '0.85rem',
          }}>
            <HiOutlineXCircle /> {error}
          </div>
        )}

        {/* Success Result */}
        {result && (
          <div style={{
            marginTop: '1rem', padding: '1.25rem',
            borderRadius: 'var(--radius-sm)',
            background: 'rgba(34, 197, 94, 0.08)', border: '1px solid rgba(34, 197, 94, 0.2)',
          }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '0.75rem' }}>
              <HiOutlineCheckCircle style={{ color: 'var(--risk-low)', fontSize: '1.25rem' }} />
              <span style={{ fontWeight: 600, color: 'var(--risk-low)' }}>Upload Successful!</span>
            </div>
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '0.5rem', fontSize: '0.85rem' }}>
              <div>Students Created: <strong>{result.created}</strong></div>
              <div>Skipped (duplicates): <strong>{result.skipped}</strong></div>
            </div>
            {result.errors?.length > 0 && (
              <div style={{ marginTop: '0.75rem', fontSize: '0.8rem', color: 'var(--text-muted)' }}>
                <p style={{ fontWeight: 500, marginBottom: '0.25rem' }}>Warnings:</p>
                {result.errors.map((err, i) => <div key={i}>• {err}</div>)}
              </div>
            )}
          </div>
        )}

        {/* Expected Format */}
        <div style={{ marginTop: '1.5rem', padding: '1rem', borderRadius: 'var(--radius-sm)', background: 'rgba(255,255,255,0.02)', border: '1px solid var(--border-color)' }}>
          <h4 style={{ fontSize: '0.85rem', fontWeight: 600, marginBottom: '0.5rem' }}>Expected CSV Format</h4>
          <p style={{ fontSize: '0.8rem', color: 'var(--text-muted)', lineHeight: 1.6 }}>
            The CSV should match the UCI Student Performance dataset format with columns:
            <span style={{ color: 'var(--accent-primary-light)', fontFamily: 'monospace', fontSize: '0.75rem' }}>
              {' '}school, sex, age, address, famsize, Pstatus, Medu, Fedu, Mjob, Fjob, reason, guardian, traveltime, studytime, failures, schoolsup, famsup, paid, activities, nursery, higher, internet, romantic, famrel, freetime, goout, Dalc, Walc, health, absences, G1, G2, G3
            </span>
          </p>
        </div>
      </div>
    </div>
  );
}
