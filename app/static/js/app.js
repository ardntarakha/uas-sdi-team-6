document.addEventListener('DOMContentLoaded', () => {
  const fields = ['metric-valid', 'metric-errors', 'metric-success', 'metric-p95'];
  if (!document.getElementById(fields[0])) return;
  const refresh = async () => {
    try {
      const response = await fetch('/metrics', { headers: { Accept: 'application/json' } });
      const m = await response.json();
      document.getElementById(fields[0]).textContent = m.valid_requests;
      document.getElementById(fields[1]).textContent = m.error_requests;
      document.getElementById(fields[2]).textContent = m.success_rate_percent === null ? 'n/a' : `${m.success_rate_percent}%`;
      document.getElementById(fields[3]).textContent = `${m.p95_ms} ms`;
      document.getElementById('metrics-window').textContent = `${m.window}; alert: ${m.alert_window}; data age ${m.data_age_seconds ?? 'n/a'}s; 4xx bukan gangguan layanan.`;
      const badge = document.getElementById('metrics-alert');
      badge.textContent = m.stale ? 'Data belum cukup' : (m.alert || 'Normal');
      badge.className = `badge ${m.alert ? 'text-bg-danger' : (m.stale ? 'text-bg-warning' : 'text-bg-success')}`;
    } catch (_) {
      document.getElementById('metrics-alert').textContent = 'Metrik tidak tersedia';
    }
  };
  refresh();
  setInterval(refresh, 5000);
});
