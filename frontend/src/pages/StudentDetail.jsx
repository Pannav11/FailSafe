import { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { studentsAPI, predictionsAPI, interventionsAPI } from '../services/api';
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell } from 'recharts';
import { HiOutlineArrowLeft, HiOutlineCheckCircle, HiOutlineXCircle, HiOutlineCheck,
         HiOutlineBell, HiOutlineUserGroup, HiOutlineAcademicCap } from 'react-icons/hi';

const RISK_COLORS = { low: '#22c55e', medium: '#f59e0b', high: '#f97316', critical: '#ef4444' };
const CHECKPOINT_ICONS = { 1: '📊', 2: '📈', 3: '🎯' };

export default function StudentDetail() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [student, setStudent] = useState(null);
  const [prediction, setPrediction] = useState(null);
  const [interventions, setInterventions] = useState([]);
  const [loading, setLoading] = useState(true);
  const [activeCP, setActiveCP] = useState(null);

  useEffect(() => {
    const load = async () => {
      try {
        const [sRes, pRes, iRes] = await Promise.allSettled([
          studentsAPI.get(id),
          predictionsAPI.get(id),
          interventionsAPI.forStudent(id),
        ]);
        if (sRes.status === 'fulfilled') setStudent(sRes.value.data);
        if (pRes.status === 'fulfilled') setPrediction(pRes.value.data);
        if (iRes.status === 'fulfilled') setInterventions(iRes.value.data.interventions || []);
      } catch (err) { console.error(err); }
      finally { setLoading(false); }
    };
    load();
  }, [id]);

  const handleIntervention = async (intId, action) => {
    try {
      if (action === 'apply') await interventionsAPI.apply(intId);
      else if (action === 'complete') await interventionsAPI.complete(intId);
      else if (action === 'dismiss') await interventionsAPI.dismiss(intId);
      const res = await interventionsAPI.forStudent(id);
      setInterventions(res.data.interventions || []);
    } catch (err) { console.error(err); }
  };

  if (loading) return <div className="page"><div className="skeleton" style={{ height: 400, borderRadius: 'var(--radius-md)' }} /></div>;
  if (!student) return <div className="page"><div className="empty-state"><h3>Student not found</h3></div></div>;

  // Parse prediction data
  const riskColor = RISK_COLORS[prediction?.risk_level] || '#6b7280';
  const riskPct = prediction ? Math.round(prediction.risk_score * 100) : 0;
  const predG1 = prediction?.predicted_g1;
  const predG2 = prediction?.predicted_g2;
  const predG3 = prediction?.predicted_g3;
  const actualG1 = student?.raw_features?.G1 != null ? parseFloat(student.raw_features.G1) : null;
  const actualG2 = student?.raw_features?.G2 != null ? parseFloat(student.raw_features.G2) : null;

  // Build checkpoint data for timeline
  const checkpoints = [
    {
      cp: 1, label: 'Before G1', predicted: predG1, actual: actualG1,
      deviation: (predG1 != null && actualG1 != null) ? (predG1 - actualG1).toFixed(1) : null,
      hasData: true,
    },
    {
      cp: 2, label: 'Before G2', predicted: predG2, actual: actualG2,
      deviation: (predG2 != null && actualG2 != null) ? (predG2 - actualG2).toFixed(1) : null,
      hasData: actualG1 != null,
    },
    {
      cp: 3, label: 'Before G3', predicted: predG3, actual: null,
      deviation: null,
      hasData: actualG1 != null && actualG2 != null,
    },
  ];

  // Determine active checkpoint from prediction
  const activeCPNum = prediction?.prediction_stage?.replace('checkpoint', '') || '3';

  // SHAP data
  const shapData = prediction?.top_risk_factors?.map(f => ({
    name: f.feature.replace(/_/g, ' '),
    value: f.shap_value,
    direction: f.direction,
  })) || [];

  return (
    <div className="page">
      <button className="btn btn-secondary" onClick={() => navigate('/students')} style={{ marginBottom: '1.25rem' }}>
        <HiOutlineArrowLeft /> Back to Students
      </button>

      {/* Student Info + Grade Predictions */}
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1.25rem' }}>
        {/* Student Info Card */}
        <div className="card">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '1.25rem' }}>
            <div>
              <h2 style={{ fontSize: '1.25rem', fontWeight: 700 }}>{student.name}</h2>
              <span style={{ fontSize: '0.8rem', color: 'var(--accent-primary-light)', fontFamily: 'monospace' }}>{student.student_id}</span>
            </div>
            {prediction && <span className={`badge badge-${prediction.risk_level}`}>{prediction.risk_level}</span>}
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '0.75rem', fontSize: '0.85rem' }}>
            {[
              ['Age', student.age], ['Sex', student.sex], ['School', student.school],
              ['Address', student.address], ['Absences', student.absences], ['Study Time', student.studytime],
              ['Failures', student.failures], ['G1 Grade', actualG1 ?? '-'],
            ].map(([label, val]) => (
              <div key={label} style={{ padding: '0.5rem 0', borderBottom: '1px solid var(--border-color)' }}>
                <span style={{ color: 'var(--text-muted)', fontSize: '0.75rem', textTransform: 'uppercase', letterSpacing: '0.5px' }}>{label}</span>
                <div style={{ fontWeight: 500, marginTop: '0.125rem' }}>{val ?? '-'}</div>
              </div>
            ))}
          </div>
        </div>

        {/* Predicted G3 + Risk Gauge */}
        <div className="card" style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center' }}>
          <h3 style={{ fontSize: '0.95rem', fontWeight: 600, marginBottom: '1rem', alignSelf: 'flex-start' }}>Final Grade Prediction</h3>
          {prediction ? (
            <>
              <div style={{
                width: 140, height: 140, borderRadius: '50%',
                background: `conic-gradient(${riskColor} ${(predG3 || 0) / 20 * 360}deg, rgba(255,255,255,0.06) 0deg)`,
                display: 'flex', alignItems: 'center', justifyContent: 'center',
                boxShadow: `0 0 30px ${riskColor}33`,
              }}>
                <div style={{
                  width: 110, height: 110, borderRadius: '50%', background: 'var(--bg-secondary)',
                  display: 'flex', alignItems: 'center', justifyContent: 'center', flexDirection: 'column',
                }}>
                  <span style={{ fontSize: '2rem', fontWeight: 800, color: riskColor }}>{predG3 ?? '?'}</span>
                  <span style={{ fontSize: '0.7rem', color: 'var(--text-muted)' }}>/ 20</span>
                </div>
              </div>
              <div style={{ marginTop: '1rem', textAlign: 'center' }}>
                <div style={{ fontSize: '0.85rem', color: 'var(--text-secondary)' }}>
                  Risk Factor: <span style={{ fontWeight: 700, color: riskColor }}>{riskPct}%</span>
                </div>
                <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)', marginTop: '0.25rem' }}>
                  {predG3 && predG3 < 10 ? '⚠️ At-Risk (Below passing grade 10/20)' : '✅ Expected to pass'}
                </div>
              </div>
            </>
          ) : (
            <div className="empty-state" style={{ padding: '2rem' }}><p>No predictions yet</p></div>
          )}
        </div>
      </div>

      {/* ═══ 3-CHECKPOINT TIMELINE ═══ */}
      {prediction && (
        <div className="card" style={{ marginTop: '1.25rem' }}>
          <h3 style={{ fontSize: '0.95rem', fontWeight: 600, marginBottom: '1.25rem' }}>
            📋 3-Checkpoint Risk Timeline
          </h3>

          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', gap: '0.75rem' }}>
            {checkpoints.map(cp => {
              const isActive = String(cp.cp) === String(activeCPNum);
              const dev = cp.deviation ? parseFloat(cp.deviation) : null;
              const devColor = dev === null ? 'var(--text-muted)' : dev > 0 ? '#f97316' : dev < 0 ? '#22c55e' : '#f59e0b';
              const gradeColor = cp.predicted != null && cp.predicted < 10 ? '#ef4444' : '#22c55e';

              return (
                <div key={cp.cp} style={{
                  padding: '1rem', borderRadius: 'var(--radius-sm)',
                  border: isActive ? '2px solid var(--accent-primary)' : '1px solid var(--border-color)',
                  background: isActive ? 'rgba(99, 102, 241, 0.06)' : 'rgba(255,255,255,0.02)',
                  position: 'relative',
                }}>
                  {isActive && (
                    <div style={{
                      position: 'absolute', top: -8, right: 10, fontSize: '0.6rem', padding: '0.1rem 0.5rem',
                      background: 'var(--accent-primary)', color: 'white', borderRadius: '100px', fontWeight: 700,
                    }}>ACTIVE</div>
                  )}

                  <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '0.75rem' }}>
                    <span style={{ fontSize: '1.25rem' }}>{CHECKPOINT_ICONS[cp.cp]}</span>
                    <div>
                      <div style={{ fontWeight: 600, fontSize: '0.85rem' }}>Checkpoint {cp.cp}</div>
                      <div style={{ fontSize: '0.7rem', color: 'var(--text-muted)' }}>{cp.label}</div>
                    </div>
                  </div>

                  {/* Predicted Grade */}
                  <div style={{ marginBottom: '0.5rem' }}>
                    <span style={{ fontSize: '0.7rem', color: 'var(--text-muted)', textTransform: 'uppercase' }}>
                      Predicted {cp.cp === 1 ? 'G1' : cp.cp === 2 ? 'G2' : 'G3'}
                    </span>
                    <div style={{ fontSize: '1.5rem', fontWeight: 800, color: gradeColor }}>
                      {cp.predicted != null ? cp.predicted.toFixed(1) : '—'}
                      <span style={{ fontSize: '0.7rem', fontWeight: 400, color: 'var(--text-muted)' }}> / 20</span>
                    </div>
                  </div>

                  {/* Actual Grade + Deviation */}
                  {cp.actual != null && (
                    <div style={{ marginBottom: '0.5rem' }}>
                      <span style={{ fontSize: '0.7rem', color: 'var(--text-muted)', textTransform: 'uppercase' }}>
                        Actual {cp.cp === 1 ? 'G1' : 'G2'}
                      </span>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                        <span style={{ fontSize: '1.25rem', fontWeight: 700 }}>{cp.actual}</span>
                        {dev !== null && (
                          <span style={{
                            fontSize: '0.7rem', fontWeight: 700, padding: '0.1rem 0.4rem',
                            borderRadius: '100px', background: `${devColor}15`, color: devColor,
                          }}>
                            {dev > 0 ? `↓ ${dev} below` : dev < 0 ? `↑ ${Math.abs(dev)} above` : '= on track'}
                          </span>
                        )}
                      </div>
                    </div>
                  )}

                  {/* Grade bar */}
                  <div style={{
                    height: 6, borderRadius: 3, background: 'rgba(255,255,255,0.06)',
                    marginTop: '0.5rem', overflow: 'hidden',
                  }}>
                    <div style={{
                      height: '100%', borderRadius: 3,
                      width: `${Math.min(100, ((cp.predicted || 0) / 20) * 100)}%`,
                      background: gradeColor,
                      transition: 'width 0.5s ease',
                    }} />
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* SHAP Explanation */}
      {shapData.length > 0 && (
        <div className="card" style={{ marginTop: '1.25rem' }}>
          <h3 style={{ fontSize: '0.95rem', fontWeight: 600, marginBottom: '0.25rem' }}>
            🔍 SHAP Explanation — What's Driving Risk
          </h3>
          <p style={{ fontSize: '0.8rem', color: 'var(--text-muted)', marginBottom: '1rem' }}>
            Red bars lower the predicted grade (increase risk). Green bars raise the predicted grade (reduce risk).
          </p>
          <ResponsiveContainer width="100%" height={Math.max(200, shapData.length * 35)}>
            <BarChart data={shapData} layout="vertical" margin={{ left: 100, right: 30 }}>
              <XAxis type="number" tick={{ fill: 'var(--text-muted)', fontSize: 11 }} axisLine={false} tickLine={false} />
              <YAxis type="category" dataKey="name" tick={{ fill: 'var(--text-secondary)', fontSize: 12 }} axisLine={false} tickLine={false} width={95} />
              <Tooltip
                contentStyle={{ background: 'var(--bg-secondary)', border: '1px solid var(--border-color)', borderRadius: '8px', fontSize: '0.8rem' }}
                formatter={(val) => [val.toFixed(4), 'SHAP Value']}
              />
              <Bar dataKey="value" radius={[0, 4, 4, 0]} maxBarSize={20}>
                {shapData.map((entry, i) => (
                  <Cell key={i} fill={entry.direction === 'increases_risk' ? '#ef4444' : '#22c55e'} fillOpacity={0.8} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      )}

      {/* Interventions */}
      <div className="card" style={{ marginTop: '1.25rem' }}>
        <h3 style={{ fontSize: '0.95rem', fontWeight: 600, marginBottom: '1rem' }}>
          🛡️ Interventions ({interventions.length})
        </h3>
        {interventions.length === 0 ? (
          <div className="empty-state"><p>No interventions for this student</p></div>
        ) : (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem' }}>
            {interventions.map(intv => {
              const priorityColors = { high: '#ef4444', medium: '#f59e0b', low: '#22c55e' };
              const statusColors = { suggested: '#60a5fa', applied: '#a78bfa', completed: '#34d399', dismissed: '#6b7280' };
              const typeIcons = {
                notification: <HiOutlineBell />,
                parent_notification: <HiOutlineBell />,
                student_meeting: <HiOutlineAcademicCap />,
                parent_student_meeting: <HiOutlineUserGroup />,
                action_plan: <HiOutlineCheckCircle />,
              };

              return (
                <div key={intv.id} style={{
                  padding: '1rem', borderRadius: 'var(--radius-sm)',
                  border: `1px solid ${priorityColors[intv.priority] || '#6b7280'}22`,
                  background: `${priorityColors[intv.priority] || '#6b7280'}08`,
                }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '0.5rem' }}>
                    <div>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                        <span style={{ color: priorityColors[intv.priority], fontSize: '1rem' }}>{typeIcons[intv.type] || <HiOutlineBell />}</span>
                        <span style={{ fontWeight: 600, fontSize: '0.9rem' }}>{intv.title}</span>
                      </div>
                      <div style={{ display: 'flex', gap: '0.375rem', marginTop: '0.25rem' }}>
                        <span style={{
                          fontSize: '0.65rem', padding: '0.1rem 0.4rem', borderRadius: '100px',
                          background: `${priorityColors[intv.priority]}22`, color: priorityColors[intv.priority],
                          textTransform: 'uppercase', fontWeight: 700,
                        }}>{intv.priority}</span>
                        <span style={{
                          fontSize: '0.65rem', padding: '0.1rem 0.4rem', borderRadius: '100px',
                          background: `${statusColors[intv.status]}22`, color: statusColors[intv.status],
                          textTransform: 'uppercase', fontWeight: 700,
                        }}>{intv.status}</span>
                      </div>
                    </div>
                    {intv.status === 'suggested' && (
                      <div style={{ display: 'flex', gap: '0.375rem' }}>
                        <button className="btn btn-sm btn-success" onClick={() => handleIntervention(intv.id, 'apply')}>
                          <HiOutlineCheckCircle /> Apply
                        </button>
                        <button className="btn btn-sm btn-danger" onClick={() => handleIntervention(intv.id, 'dismiss')}>
                          <HiOutlineXCircle /> Dismiss
                        </button>
                      </div>
                    )}
                    {intv.status === 'applied' && (
                      <button className="btn btn-sm btn-success" onClick={() => handleIntervention(intv.id, 'complete')}>
                        <HiOutlineCheck /> Complete
                      </button>
                    )}
                  </div>
                  <p style={{ fontSize: '0.825rem', color: 'var(--text-secondary)', lineHeight: 1.6 }}>{intv.description}</p>
                </div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
}
