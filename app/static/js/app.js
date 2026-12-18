document.addEventListener('DOMContentLoaded', () => {
  const csrfToken = document.querySelector('meta[name="csrf-token"]')?.content;
  if (csrfToken) {
    document.querySelectorAll('form[method="post" i]').forEach((form) => {
      if (form.querySelector('input[name="csrf_token"]')) return;
      const input = document.createElement('input');
      input.type = 'hidden';
      input.name = 'csrf_token';
      input.value = csrfToken;
      form.append(input);
    });
  }

  document.querySelectorAll('form[data-confirm]').forEach((form) => {
    form.addEventListener('submit', (event) => {
      if (!window.confirm(form.dataset.confirm)) event.preventDefault();
    });
  });

  const sidebar = document.getElementById('app-sidebar');
  const toggle = document.querySelector('[data-sidebar-toggle]');
  const backdrop = document.querySelector('[data-sidebar-backdrop]');
  const setSidebarOpen = (open) => {
    sidebar?.classList.toggle('is-open', open);
    toggle?.setAttribute('aria-expanded', String(open));
    if (backdrop) backdrop.hidden = !open;
  };
  toggle?.addEventListener('click', () => setSidebarOpen(!sidebar?.classList.contains('is-open')));
  backdrop?.addEventListener('click', () => setSidebarOpen(false));
  sidebar?.querySelectorAll('.side-link').forEach((link) => link.addEventListener('click', () => setSidebarOpen(false)));
  document.addEventListener('keydown', (event) => {
    if (event.key === 'Escape') setSidebarOpen(false);
  });

  const searchForm = document.querySelector('.catalog-toolbar');
  const searchInput = searchForm?.querySelector('input[name="q"]');
  const clearSearch = searchForm?.querySelector('.search-clear');
  searchForm?.querySelectorAll('select[name="category"], select[name="availability"]').forEach((select) => {
    select.addEventListener('change', () => searchForm.requestSubmit());
  });
  clearSearch?.addEventListener('click', () => {
    if (searchInput) searchInput.value = '';
    searchForm?.requestSubmit();
  });

  const toolSelect = document.getElementById('tool');
  const quantity = document.getElementById('quantity');
  const availability = document.getElementById('tool-availability');
  const updateAvailability = () => {
    const available = Number(toolSelect?.selectedOptions[0]?.dataset.available || 0);
    if (quantity && available > 0) quantity.max = String(available);
    else quantity?.removeAttribute('max');
    if (availability) availability.textContent = available > 0
      ? `${available} unit tersedia untuk alat yang dipilih.`
      : 'Pilih alat untuk melihat jumlah tersedia.';
  };
  toolSelect?.addEventListener('change', updateAvailability);
  updateAvailability();

  const metrics = document.getElementById('metric-valid');
  if (!metrics) return;
  const refreshMetrics = async () => {
    try {
      const response = await fetch('/metrics', { headers: { Accept: 'application/json' } });
      if (!response.ok) throw new Error('Metrics request failed');
      const data = await response.json();
      document.getElementById('metric-valid').textContent = data.valid_requests;
      document.getElementById('metric-errors').textContent = data.error_requests;
      document.getElementById('metric-success').textContent = data.success_rate_percent === null ? 'n/a' : `${data.success_rate_percent}%`;
      document.getElementById('metric-p95').textContent = `${data.p95_ms} ms`;
      document.getElementById('metrics-window').textContent = `${data.window}; alert: ${data.alert_window}; data age ${data.data_age_seconds ?? 'n/a'}s; 4xx bukan error layanan.`;
      const badge = document.getElementById('metrics-alert');
      document.getElementById('metrics-state-label').textContent = data.stale ? 'Data belum cukup' : (data.alert || 'Normal');
      badge?.classList.toggle('is-alert', Boolean(data.alert) && !data.stale);
      badge?.classList.toggle('is-stale', Boolean(data.stale));
    } catch (_) {
      document.getElementById('metrics-state-label').textContent = 'Metrik tidak tersedia';
      document.getElementById('metrics-alert')?.classList.add('is-stale');
    }
  };
  refreshMetrics();
  window.setInterval(refreshMetrics, 5000);
});
