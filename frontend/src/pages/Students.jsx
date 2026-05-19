import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { studentsAPI, predictionsAPI } from '../services/api';
import { HiOutlineSearch, HiOutlineRefresh, HiOutlineEye } from 'react-icons/hi';

const RISK_COLORS = { low: '#22c55e', medium: '#f59e0b', high: '#f97316', critical: '#ef4444' };

export default function Students() {
  const [students, setStudents] = useState([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState('');
  const [riskFilter, setRiskFilter] = useState('');
  const [loading, setLoading] = useState(true);
  const [predicting, setPredicting] = useState(false);
  const [toast, setToast] = useState(null);
  const navigate = useNavigate();

  const fetchStudents = async () => {
    setLoading(true);
    try {
      const params = { page, per_page: 15 };
      if (search) params.search = search;
      if (riskFilter) params.risk_level = riskFilter;
      const res = await studentsAPI.list(params);
      setStudents(res.data.students);
      setTotal(res.data.total);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { fetchStudents(); }, [page, riskFilter]);

  const handleSearch = (e) => {
    e.preventDefault();
    setPage(1);
    fetchStudents();
  };

  const runPredictions = async () => {
    setPredicting(true);
    try {
      const res = await predictionsAPI.run(null);
      setToast({ type: 'success', msg: `Predicted ${res.data.predictions_made} students!` });
      fetchStudents();
    } catch (err) {
      setToast({ type: 'error', msg: 'Prediction failed' });
    } finally {
      setPredicting(false);
      setTimeout(() => setToast(null), 3000);
    }
  };

  const totalPages = Math.ceil(total / 15);

  return (
    <div className="page">
      <div className="page-header" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
        <div>
          <h1>Students</h1>
          <p>{total} students enrolled</p>
        </div>
        <button className="btn btn-primary" onClick={runPredictions} disabled={predicting}>
          <HiOutlineRefresh style={predicting ? { animation: 'spin 1s linear infinite' } : {}} />
          {predicting ? 'Running...' : 'Run Predictions'}
        </button>
      </div>

      {/* Filters */}
      <div style={{ display: 'flex', gap: '0.75rem', marginBottom: '1.25rem', flexWrap: 'wrap' }}>
        <form onSubmit={handleSearch} style={{ position: 'relative', flex: '1 1 300px' }}>
          <HiOutlineSearch style={{ position: 'absolute', left: '0.75rem', top: '50%', transform: 'translateY(-50%)', color: 'var(--text-muted)' }} />
          <input className="input" style={{ paddingLeft: '2.25rem' }} placeholder="Search by name or ID..."
            value={search} onChange={e => setSearch(e.target.value)} />
        </form>
        <select className="input" style={{ width: 'auto', minWidth: '150px' }}
          value={riskFilter} onChange={e => { setRiskFilter(e.target.value); setPage(1); }}>
          <option value="">All Risk Levels</option>
          <option value="low">Low</option>
          <option value="medium">Medium</option>
          <option value="high">High</option>
          <option value="critical">Critical</option>
        </select>
      </div>

      {/* Table */}
      <div className="table-container card" style={{ padding: 0 }}>
        <table>
          <thead>
            <tr>
              <th>Student ID</th>
              <th>Name</th>
              <th>Age</th>
              <th>School</th>
              <th>Failures</th>
              <th>Absences</th>
              <th>Pred. G3</th>
              <th>Risk Level</th>
              <th>Risk Factor</th>
              <th>Top Factor</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            {loading ? (
              [...Array(5)].map((_, i) => (
                <tr key={i}><td colSpan={10}><div className="skeleton" style={{ height: 20, width: '100%' }} /></td></tr>
              ))
            ) : students.length === 0 ? (
              <tr><td colSpan={10} style={{ textAlign: 'center', padding: '3rem', color: 'var(--text-muted)' }}>No students found</td></tr>
            ) : (
              students.map(s => (
                <tr key={s.id} style={{ cursor: 'pointer' }} onClick={() => navigate(`/students/${s.id}`)}>
                  <td style={{ fontFamily: 'monospace', fontSize: '0.8rem', color: 'var(--accent-primary-light)' }}>{s.student_id}</td>
                  <td style={{ fontWeight: 500, color: 'var(--text-primary)' }}>{s.name}</td>
                  <td>{s.age || '-'}</td>
                  <td>{s.school || '-'}</td>
                  <td>{s.failures ?? '-'}</td>
                  <td>{s.absences ?? '-'}</td>
                  <td>
                    {s.predicted_grade != null ? (
                      <span style={{
                        fontWeight: 700, fontSize: '0.9rem',
                        color: s.predicted_grade < 10 ? '#ef4444' : s.predicted_grade < 14 ? '#f59e0b' : '#22c55e',
                      }}>
                        {s.predicted_grade.toFixed(0)}<span style={{ fontSize: '0.65rem', fontWeight: 400, color: 'var(--text-muted)' }}>/20</span>
                      </span>
                    ) : <span style={{ color: 'var(--text-muted)', fontSize: '0.8rem' }}>—</span>}
                  </td>
                  <td>
                    {s.risk_level ? (
                      <span className={`badge badge-${s.risk_level}`}>{s.risk_level}</span>
                    ) : <span style={{ color: 'var(--text-muted)', fontSize: '0.8rem' }}>Not predicted</span>}
                  </td>
                  <td>
                    {s.risk_score != null ? (
                      <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                        <div style={{ width: 50, height: 6, borderRadius: 3, background: 'rgba(255,255,255,0.06)', overflow: 'hidden' }}>
                          <div style={{ width: `${s.risk_score * 100}%`, height: '100%', borderRadius: 3, background: RISK_COLORS[s.risk_level] || '#6b7280' }} />
                        </div>
                        <span style={{ fontSize: '0.8rem', fontWeight: 500 }}>{(s.risk_score * 100).toFixed(0)}%</span>
                      </div>
                    ) : '-'}
                  </td>
                  <td style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>{s.top_risk_factor?.replace(/_/g, ' ') || '-'}</td>
                  <td>
                    <button className="btn btn-sm btn-secondary" onClick={e => { e.stopPropagation(); navigate(`/students/${s.id}`); }}>
                      <HiOutlineEye />
                    </button>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>

      {/* Pagination */}
      {totalPages > 1 && (
        <div style={{ display: 'flex', justifyContent: 'center', gap: '0.5rem', marginTop: '1.25rem' }}>
          <button className="btn btn-sm btn-secondary" disabled={page <= 1} onClick={() => setPage(page - 1)}>Previous</button>
          <span style={{ padding: '0.375rem 0.75rem', fontSize: '0.8rem', color: 'var(--text-muted)' }}>Page {page} of {totalPages}</span>
          <button className="btn btn-sm btn-secondary" disabled={page >= totalPages} onClick={() => setPage(page + 1)}>Next</button>
        </div>
      )}

      {/* Toast */}
      {toast && <div className={`toast toast-${toast.type}`}>{toast.msg}</div>}

      <style>{`@keyframes spin { to { transform: rotate(360deg); } }`}</style>
    </div>
  );
}
