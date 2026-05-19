import { useState, useEffect } from 'react';
import { interventionsAPI } from '../services/api';
import { HiOutlineCheckCircle, HiOutlineXCircle, HiOutlineCheck, HiOutlineFilter } from 'react-icons/hi';

const PRIORITY_COLORS = { critical: '#ef4444', high: '#f97316', medium: '#f59e0b', low: '#22c55e' };
const STATUS_COLORS = { suggested: '#60a5fa', applied: '#a78bfa', completed: '#34d399', dismissed: '#6b7280' };

export default function Interventions() {
  const [interventions, setInterventions] = useState([]);
  const [stats, setStats] = useState(null);
  const [statusFilter, setStatusFilter] = useState('');
  const [loading, setLoading] = useState(true);

  const fetchData = async () => {
    setLoading(true);
    try {
      const [iRes, sRes] = await Promise.all([
        interventionsAPI.list(statusFilter || undefined),
        interventionsAPI.stats(),
      ]);
      setInterventions(iRes.data.interventions || []);
      setStats(sRes.data);
    } catch (err) { console.error(err); }
    finally { setLoading(false); }
  };

  useEffect(() => { fetchData(); }, [statusFilter]);

  // Use stats for filter counts (accurate totals, not just filtered list)
  const statusCounts = stats ? {
    suggested: stats.total_suggested - stats.total_applied - stats.total_completed - stats.total_dismissed,
    applied: stats.total_applied,
    completed: stats.total_completed,
    dismissed: stats.total_dismissed,
  } : {};

  const handleAction = async (id, action) => {
    try {
      if (action === 'apply') await interventionsAPI.apply(id);
      else if (action === 'complete') await interventionsAPI.complete(id);
      else if (action === 'dismiss') await interventionsAPI.dismiss(id);
      fetchData();
    } catch (err) { console.error(err); }
  };

  return (
    <div className="page">
      <div className="page-header">
        <h1>Interventions</h1>
        <p>Manage AI-suggested intervention plans for at-risk students</p>
      </div>

      {/* Stats Cards */}
      {stats && (
        <div className="grid-4" style={{ marginBottom: '1.5rem' }}>
          {[
            { label: 'Total Suggested', value: stats.total_suggested, color: '#60a5fa' },
            { label: 'Applied', value: stats.total_applied, color: '#a78bfa' },
            { label: 'Completed', value: stats.total_completed, color: '#34d399' },
            { label: 'Application Rate', value: `${stats.application_rate}%`, color: '#f59e0b' },
          ].map(s => (
            <div key={s.label} className="card" style={{ position: 'relative', overflow: 'hidden' }}>
              <div style={{ position: 'absolute', top: 0, left: 0, right: 0, height: 3, background: s.color }} />
              <div style={{ fontSize: '1.75rem', fontWeight: 800 }}>{s.value}</div>
              <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '0.5px', marginTop: '0.25rem' }}>{s.label}</div>
            </div>
          ))}
        </div>
      )}

      {/* Filter */}
      <div style={{ display: 'flex', gap: '0.5rem', marginBottom: '1.25rem', flexWrap: 'wrap' }}>
        <HiOutlineFilter style={{ color: 'var(--text-muted)', marginTop: '0.6rem' }} />
        {['', 'suggested', 'applied', 'completed', 'dismissed'].map(s => (
          <button key={s} className={`btn btn-sm ${statusFilter === s ? 'btn-primary' : 'btn-secondary'}`}
            onClick={() => setStatusFilter(s)}
            style={statusFilter === s ? {} : { opacity: 0.7 }}>
            {s || 'All'} {s && statusCounts[s] != null ? `(${statusCounts[s]})` : ''}
          </button>
        ))}
      </div>

      {/* Interventions List */}
      {loading ? (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem' }}>
          {[1,2,3].map(i => <div key={i} className="skeleton" style={{ height: 100, borderRadius: 'var(--radius-md)' }} />)}
        </div>
      ) : interventions.length === 0 ? (
        <div className="card empty-state">
          <div className="empty-icon">📋</div>
          <h3>No interventions found</h3>
          <p>Run predictions on students first to generate intervention suggestions</p>
        </div>
      ) : (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem' }}>
          {interventions.map(intv => (
            <div key={intv.id} className="card" style={{
              padding: '1rem 1.25rem',
              borderLeft: `3px solid ${PRIORITY_COLORS[intv.priority]}`,
            }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                <div style={{ flex: 1 }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', marginBottom: '0.375rem', flexWrap: 'wrap' }}>
                    <span style={{ fontWeight: 600, fontSize: '0.9rem' }}>{intv.title}</span>
                    <span style={{
                      fontSize: '0.65rem', padding: '0.125rem 0.5rem', borderRadius: '100px',
                      background: `${PRIORITY_COLORS[intv.priority]}18`, color: PRIORITY_COLORS[intv.priority],
                      fontWeight: 600, textTransform: 'uppercase',
                    }}>{intv.priority}</span>
                    <span style={{
                      fontSize: '0.65rem', padding: '0.125rem 0.5rem', borderRadius: '100px',
                      background: `${STATUS_COLORS[intv.status]}18`, color: STATUS_COLORS[intv.status],
                      fontWeight: 600, textTransform: 'uppercase',
                    }}>{intv.status}</span>
                  </div>
                  <p style={{ fontSize: '0.825rem', color: 'var(--text-secondary)', lineHeight: 1.5, marginBottom: '0.5rem' }}>
                    {intv.description}
                  </p>
                  <div style={{ fontSize: '0.7rem', color: 'var(--text-muted)', display: 'flex', gap: '1rem', flexWrap: 'wrap' }}>
                    <span>Category: <span style={{ color: 'var(--text-secondary)' }}>{intv.category}</span></span>
                    <span>Trigger: <span style={{ color: 'var(--accent-primary-light)' }}>{intv.triggered_by}</span></span>
                    <span>Date: {new Date(intv.suggested_at).toLocaleDateString()}</span>
                  </div>
                </div>
                <div style={{ display: 'flex', gap: '0.375rem', marginLeft: '1rem', flexShrink: 0 }}>
                  {intv.status === 'suggested' && (
                    <>
                      <button className="btn btn-sm btn-success" onClick={() => handleAction(intv.id, 'apply')} title="Apply">
                        <HiOutlineCheckCircle /> Apply
                      </button>
                      <button className="btn btn-sm btn-danger" onClick={() => handleAction(intv.id, 'dismiss')} title="Dismiss">
                        <HiOutlineXCircle />
                      </button>
                    </>
                  )}
                  {intv.status === 'applied' && (
                    <button className="btn btn-sm btn-success" onClick={() => handleAction(intv.id, 'complete')} title="Mark Complete">
                      <HiOutlineCheck /> Done
                    </button>
                  )}
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
