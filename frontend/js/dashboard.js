let articlesChart = null;

async function loadDashboardData() {
  const stats = await StudioBridge.call('get_dashboard_stats');
  if (!stats) return;

  document.getElementById('stat-total-articles').textContent = stats.total_articles || 0;
  document.getElementById('stat-hot-today').textContent = stats.hot_news_today || 0;
  document.getElementById('stat-total-videos').textContent = stats.total_videos || 0;
  document.getElementById('stat-active-tasks').textContent = stats.active_tasks || 0;

  // Render recent videos list
  const container = document.getElementById('dashboard-recent-videos');
  if (container) {
    if (stats.recent_videos && stats.recent_videos.length > 0) {
      container.innerHTML = stats.recent_videos.map(v => `
        <div class="recent-video-item" style="display: flex; justify-content: space-between; align-items: center; padding: 10px 0; border-bottom: 1px solid var(--border-color);">
          <div>
            <div style="font-weight: 600; font-size: 0.85rem;">${v.filename}</div>
            <div style="font-size: 0.75rem; color: var(--text-muted);">${v.duration ? v.duration.toFixed(1) + 's' : ''} | ${v.created_at}</div>
          </div>
          <button class="btn btn-secondary btn-sm" onclick="playVideo('${v.path.replace(/\\/g, '/')}')">
            <i data-lucide="play"></i> Phát
          </button>
        </div>
      `).join('');
      lucide.createIcons();
    } else {
      container.innerHTML = '<p class="empty-text">Chưa có video nào được render.</p>';
    }
  }

  initOrUpdateChart(stats);
}

function initOrUpdateChart(stats) {
  const ctx = document.getElementById('chart-articles');
  if (!ctx) return;

  if (articlesChart) {
    articlesChart.destroy();
  }

  articlesChart = new Chart(ctx, {
    type: 'line',
    data: {
      labels: ['T2', 'T3', 'T4', 'T5', 'T6', 'T7', 'CN'],
      datasets: [{
        label: 'Tin tức thu thập',
        data: [12, 19, 15, 25, 22, 30, stats.total_articles || 28],
        borderColor: '#3b82f6',
        backgroundColor: 'rgba(59, 130, 246, 0.1)',
        tension: 0.3,
        fill: true
      }]
    },
    options: {
      responsive: true,
      plugins: {
        legend: { display: false }
      },
      scales: {
        x: { grid: { color: 'rgba(255,255,255,0.05)' } },
        y: { grid: { color: 'rgba(255,255,255,0.05)' } }
      }
    }
  });
}

function playVideo(path) {
  StudioBridge.call('play_video', path);
}
