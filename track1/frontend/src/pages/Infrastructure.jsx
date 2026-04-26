import { useApi } from '../api/useApi'
export default function Infrastructure() {
  const rooms = useApi('/api/infrastructure/rooms')
  const equip = useApi('/api/infrastructure/equipment')
  return (
    <div>
      <div className="page-header"><h2>🏛️ Infrastructure KPIs</h2><p>Occupancy · IT equipment · Maintenance</p></div>
      <div className="chart-grid">
        <div className="data-table-wrap">
          <h3>🚪 Rooms Inventory</h3>
          {rooms.loading ? <div className="loading"><div className="spinner"/></div> : (
            <table className="data-table">
              <thead><tr><th>Code</th><th>Type</th><th>Capacity</th><th>Projector</th><th>AC</th><th>Accessible</th></tr></thead>
              <tbody>
                {(rooms.data||[]).slice(0,20).map((r,i)=>(
                  <tr key={i}>
                    <td style={{fontFamily:'monospace',color:'#67e8f9'}}>{r.room_code}</td>
                    <td><span className="pill pill-violet">{r.room_type}</span></td>
                    <td>{r.capacity}</td>
                    <td><span className={`pill ${r.has_projector?'pill-green':'pill-red'}`}>{r.has_projector?'Yes':'No'}</span></td>
                    <td><span className={`pill ${r.has_ac?'pill-green':'pill-red'}`}>{r.has_ac?'Yes':'No'}</span></td>
                    <td><span className={`pill ${r.is_accessible?'pill-green':'pill-red'}`}>{r.is_accessible?'Yes':'No'}</span></td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      </div>
    </div>
  )
}
