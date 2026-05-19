import { useState, useEffect } from 'react';
import { dashboardAPI } from '../services/api';
import { HiOutlineUsers, HiOutlineExclamation, HiOutlineClipboardCheck, HiOutlineTrendingUp } from 'react-icons/hi';
import { PieChart, Pie, Cell, BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer } from 'recharts';

const RISK_COLORS = { low: '#22c55e', medium: '#f59e0b', high: '#f97316', critical: '#ef4444' };

export default function Dashboard() {
  const [overview, setOverview] = useState(null);
  const [riskDist, setRiskDist] = useState(null);
  const [topFactors, setTopFactors] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([
      dashboardAPI.overview(),
      dashboardAPI.riskDistribution(),
      dashboardAPI.topRiskFactors(),
    ]).then(([ov, rd, tf]) => {
      setOverview(ov.data);
      setRiskDist(rd.data);
      setTopFactors(tf.data.factors);
    }).catch(console.error)
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <div className="page"><LoadingSkeleton /></div>;

  const pieData = riskDist ? Object.entries(riskDist).map(([name, value]) => ({ name, value })).filter(d => d.value > 0) : [];
  const barData = topFactors ? Object.entries(topFactors).slice(0, 10).map(([name, value]) => ({
    name: name.replace(/_/g, ' '),
    value: Math.round(value * 1000) / 1000,
  })) : [];

  return (
    <div className="page">
      <div className="page-header">
        <h1>Dashboard</h1>
        <p>Overview of student risk analytics and intervention status</p>
      </div>

      {/* Stat Cards */}
      <div className="grid-4" style={{ marginBottom: '1.5rem' }}>
        <StatCard icon={<HiOutlineUsers />} value={overview?.total_students || 0} label="Total Students" color="#6366f1" />
        <StatCard icon={<HiOutlineExclamation />} value={overview?.at_risk_count || 0} label="At-Risk Students" color="#ef4444" />
        <StatCard icon={<HiOutlineTrendingUp />} value={`${overview?.high_risk_percentage || 0}%`} label="High Risk Rate" color="#f97316" />
        <StatCard icon={<HiOutlineClipboardCheck />} value={overview?.total_interventions || 0} label="Interventions" color="#22c55e" />
      </div>

      {/* Charts Row */}
      <div className="grid-2" style={{ marginBottom: '1.5rem' }}>
        {/* Risk Distribution Donut */}
        <div className="card">
          <h3 style={{ fontSize: '0.95rem', fontWeight: 600, marginBottom: '1rem' }}>Risk Distribution</h3>
          <div style={{ display: 'flex', alignItems: 'center', gap: '1.5rem' }}>
            <ResponsiveContainer width="50%" height={200}>
              <PieChart>
                <Pie data={pieData} cx="50%" cy="50%" innerRadius={55} outerRadius={80} paddingAngle={3} dataKey="value" stroke="none">
                  {pieData.map((entry) => (
                    <Cell key={entry.name} fill={RISK_COLORS[entry.name] || '#6b7280'} />
                  ))}
                </Pie>
                <Tooltip contentStyle={{ background: 'var(--bg-secondary)', border: '1px solid var(--border-color)', borderRadius: '8px', fontSize: '0.8rem' }} />
              </PieChart>
            </ResponsiveContainer>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem' }}>
              {pieData.map(d => (
                <div key={d.name} style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                  <div style={{ width: 10, height: 10, borderRadius: '50%', background: RISK_COLORS[d.name] }} />
                  <span style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', textTransform: 'capitalize', minWidth: '60px' }}>{d.name}</span>
                  <span style={{ fontSize: '0.9rem', fontWeight: 600 }}>{d.value}</span>
                </div>
              ))}
            </div>
          </div>
        </div>

        {/* Top Risk Factors */}
        <div className="card">
          <h3 style={{ fontSize: '0.95rem', fontWeight: 600, marginBottom: '1rem' }}>Top Risk Factors (SHAP)</h3>
          <ResponsiveContainer width="100%" height={200}>
            <BarChart data={barData} layout="vertical" margin={{ left: 70, right: 10 }}>
              <XAxis type="number" tick={{ fill: 'var(--text-muted)', fontSize: 11 }} axisLine={false} tickLine={false} />
              <YAxis type="category" dataKey="name" tick={{ fill: 'var(--text-secondary)', fontSize: 11 }} axisLine={false} tickLine={false} width={65} />
              <Tooltip contentStyle={{ background: 'var(--bg-secondary)', border: '1px solid var(--border-color)', borderRadius: '8px', fontSize: '0.8rem' }} />
              <Bar dataKey="value" radius={[0, 4, 4, 0]} maxBarSize={18}>
                {barData.map((_, i) => (
                  <Cell key={i} fill={`hsl(${250 - i * 12}, 70%, ${55 + i * 2}%)`} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Quick Stats Row */}
      <div className="card">
        <h3 style={{ fontSize: '0.95rem', fontWeight: 600, marginBottom: '1rem' }}>Quick Summary</h3>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '1rem', textAlign: 'center' }}>
          {riskDist && Object.entries(riskDist).map(([level, count]) => (
            <div key={level} style={{
              padding: '1rem',
              borderRadius: 'var(--radius-sm)',
              background: `${RISK_COLORS[level]}11`,
              border: `1px solid ${RISK_COLORS[level]}22`,
            }}>
              <div style={{ fontSize: '1.5rem', fontWeight: 700, color: RISK_COLORS[level] }}>{count}</div>
              <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)', textTransform: 'capitalize', marginTop: '0.25rem' }}>{level} Risk</div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

function StatCard({ icon, value, label, color }) {
  return (
    <div className="card stat-card" style={{ position: 'relative', overflow: 'hidden' }}>
      <div style={{ position: 'absolute', top: 0, left: 0, right: 0, height: 3, background: color }} />
      <div className="stat-icon" style={{ color }}>{icon}</div>
      <div className="stat-value">{value}</div>
      <div className="stat-label">{label}</div>
    </div>
  );
}

function LoadingSkeleton() {
  return (
    <>
      <div className="page-header"><div className="skeleton" style={{ width: 200, height: 28 }} /><div className="skeleton" style={{ width: 300, height: 16, marginTop: 8 }} /></div>
      <div className="grid-4" style={{ marginBottom: '1.5rem' }}>
        {[1,2,3,4].map(i => <div key={i} className="skeleton" style={{ height: 100, borderRadius: 'var(--radius-md)' }} />)}
      </div>
      <div className="grid-2">
        {[1,2].map(i => <div key={i} className="skeleton" style={{ height: 240, borderRadius: 'var(--radius-md)' }} />)}
      </div>
    </>
  );
}
