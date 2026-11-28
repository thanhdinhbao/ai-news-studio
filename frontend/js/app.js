// Global App State
const AppState = {
  currentView: 'dashboard',
  selectedArticleId: null,
  activeProjectId: null,
  activeTaskId: null,
  theme: 'dark'
};

// Toast Notifications
function showToast(message, type = 'info') {
  const container = document.getElementById('toast-container');
  if (!container) return;
  const toast = document.createElement('div');
  toast.className = `toast toast-${type}`;
  toast.textContent = message;
  container.appendChild(toast);
  setTimeout(() => {
    toast.remove();
  }, 4000);
}

// Modal helper
function openModal(id) {
  const modal = document.getElementById(id);
  if (modal) modal.classList.add('active');
}

function closeModal(id) {
  const modal = document.getElementById(id);
  if (modal) modal.classList.remove('active');
}

// Navigation router
function switchView(viewName) {
  AppState.currentView = viewName;
  document.querySelectorAll('.nav-item').forEach(item => {
    item.classList.toggle('active', item.dataset.view === viewName);
  });
  document.querySelectorAll('.view-panel').forEach(panel => {
    panel.classList.toggle('active', panel.id === `view-${viewName}`);
  });

  const titles = {
    'dashboard': 'Dashboard',
    'hot-news': 'Tin tức Hot Trong Ngày',
    'rss-sources': 'Quản lý Nguồn RSS',
    'import-urls': 'Import URLs & Cào bài viết',
    'script-editor': 'AI Script Editor',
    'image-manager': 'Kho hình ảnh phân cảnh',
    'voice-studio': 'Voice Studio (TTS)',
    'video-composer': 'Dựng Video & Render',
    'batch-rendering': 'Sản xuất hàng loạt',
    'video-library': 'Thư viện Video hoàn chỉnh',
    'settings': 'Cài đặt hệ thống'
  };

  const titleElem = document.getElementById('view-title');
  if (titleElem) {
    titleElem.textContent = titles[viewName] || 'AI News Studio';
  }

  // Trigger view specific reloads
  if (viewName === 'dashboard') loadDashboardData();
  if (viewName === 'hot-news') loadHotNews();
  if (viewName === 'rss-sources') loadRSSSources();
  if (viewName === 'video-library') loadVideoLibrary();
  if (viewName === 'settings') loadSettings();

  lucide.createIcons();
}

// Initialize on DOM ready
document.addEventListener('DOMContentLoaded', async () => {
  lucide.createIcons();

  // Navigation clicks
  document.querySelectorAll('.nav-item').forEach(link => {
    link.addEventListener('click', (e) => {
      e.preventDefault();
      const view = link.dataset.view;
      switchView(view);
    });
  });

  // Theme toggle
  const btnTheme = document.getElementById('btn-theme-toggle');
  if (btnTheme) {
    btnTheme.addEventListener('click', () => {
      AppState.theme = AppState.theme === 'dark' ? 'light' : 'dark';
      document.documentElement.setAttribute('data-theme', AppState.theme);
      showToast(`Đã chuyển sang giao diện ${AppState.theme === 'dark' ? 'Tối' : 'Sáng'}`);
    });
  }

  // Fetch RSS header button
  const btnFetchRSS = document.getElementById('btn-fetch-rss');
  if (btnFetchRSS) {
    btnFetchRSS.addEventListener('click', async () => {
      showToast("Bắt đầu quét tất cả nguồn RSS...");
      const res = await StudioBridge.call('fetch_all_rss');
      if (res && res.success) {
        startTaskMonitor(res.task_id, () => {
          showToast("Đã quét xong tin tức mới!", "success");
          loadDashboardData();
          if (AppState.currentView === 'hot-news') loadHotNews();
        });
      }
    });
  }

  // Open output folder
  const btnOpenFolder = document.getElementById('btn-open-folder');
  if (btnOpenFolder) {
    btnOpenFolder.addEventListener('click', async () => {
      await StudioBridge.call('open_output_folder');
    });
  }

  // Wait for PyWebView ready then load initial dashboard
  await StudioBridge.ready();
  loadDashboardData();
  startLogStreamer();
});

// Periodic Task Monitor
function startTaskMonitor(taskId, onComplete) {
  AppState.activeTaskId = taskId;
  const interval = setInterval(async () => {
    const status = await StudioBridge.call('get_task_status', taskId);
    if (!status) return;

    // Update batch view progress if visible
    const fill = document.getElementById('batch-overall-progress');
    const stepText = document.getElementById('batch-step-text');
    const pctText = document.getElementById('batch-percent-text');
    if (fill) fill.style.width = `${status.progress}%`;
    if (stepText) stepText.textContent = status.step || status.name;
    if (pctText) pctText.textContent = `${status.progress}%`;

    if (status.status === 'completed') {
      clearInterval(interval);
      AppState.activeTaskId = null;
      if (typeof onComplete === 'function') onComplete(status);
    } else if (status.status === 'failed') {
      clearInterval(interval);
      AppState.activeTaskId = null;
      showToast(`Tác vụ thất bại: ${status.message || 'Lỗi không xác định'}`, 'error');
    }
  }, 1000);
}

// Log Streamer
function startLogStreamer() {
  const terminal = document.getElementById('terminal-log-console');
  let lastLogCount = 0;
  setInterval(async () => {
    const logs = await StudioBridge.call('get_recent_logs', 50);
    if (!logs || !terminal) return;
    if (logs.length !== lastLogCount) {
      terminal.innerHTML = '';
      logs.forEach(item => {
        const line = document.createElement('div');
        line.className = 'log-line';
        line.textContent = `> ${item.data}`;
        terminal.appendChild(line);
      });
      terminal.scrollTop = terminal.scrollHeight;
      lastLogCount = logs.length;
    }
  }, 1500);
}
