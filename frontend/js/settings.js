function parseCookieInput(raw) {
  if (!raw) return { psid: '', psidts: '' };
  let psid = '';
  let psidts = '';

  const matchPsid = raw.match(/(?:^|;\s*)__Secure-1PSID=([^;\s]+)/);
  if (matchPsid) {
    psid = matchPsid[1].trim();
  } else if (!raw.includes(';') && !raw.startsWith('__Secure')) {
    psid = raw.trim();
  }

  const matchPsidts = raw.match(/(?:^|;\s*)__Secure-1PSIDTS=([^;\s]+)/);
  if (matchPsidts) {
    psidts = matchPsidts[1].trim();
  }

  return { psid, psidts };
}

// Settings Logic
async function loadSettings() {
  const settings = await StudioBridge.call('get_settings');
  if (!settings) return;

  document.getElementById('setting-ai-provider').value = settings.ai_provider || 'google_genai';
  document.getElementById('setting-gemini-key').value = settings.gemini_api_key || '';
  document.getElementById('setting-psid').value = settings.gemini_secure_1psid || '';
  document.getElementById('setting-psidts').value = settings.gemini_secure_1psidts || '';
  
  const rawCookieElem = document.getElementById('setting-cookie-raw');
  if (rawCookieElem) {
    if (settings.gemini_secure_1psid) {
      rawCookieElem.value = `__Secure-1PSID=${settings.gemini_secure_1psid}${settings.gemini_secure_1psidts ? '; __Secure-1PSIDTS=' + settings.gemini_secure_1psidts : ''}`;
      updateCookiePreview(settings.gemini_secure_1psid, settings.gemini_secure_1psidts);
    }
  }

  document.getElementById('setting-ai-model').value = settings.ai_model || 'gemini-2.5-flash';
  document.getElementById('setting-google-search-key').value = settings.google_custom_search_api_key || '';
  document.getElementById('setting-google-search-cx').value = settings.google_custom_search_cx || '';

  toggleAIProviderFields();
}

function updateCookiePreview(psid, psidts) {
  const p1 = document.getElementById('preview-parsed-psid');
  const p2 = document.getElementById('preview-parsed-psidts');
  if (p1) p1.textContent = psid ? (psid.slice(0, 10) + '...' + psid.slice(-6)) : 'Chưa phát hiện';
  if (p2) p2.textContent = psidts ? (psidts.slice(0, 8) + '...' + psidts.slice(-4)) : 'Không có (vẫn chạy được)';
}

function toggleAIProviderFields() {
  const provider = document.getElementById('setting-ai-provider').value;
  document.getElementById('setting-block-genai').style.display = (provider === 'google_genai') ? 'block' : 'none';
  document.getElementById('setting-block-webapi').style.display = (provider === 'gemini_webapi') ? 'block' : 'none';
}

document.addEventListener('DOMContentLoaded', () => {
  const providerSelect = document.getElementById('setting-ai-provider');
  if (providerSelect) {
    providerSelect.addEventListener('change', toggleAIProviderFields);
  }

  // Test AI Connection
  const btnTestAI = document.getElementById('btn-test-ai');
  if (btnTestAI) {
    btnTestAI.addEventListener('click', async () => {
      const statusText = document.getElementById('ai-test-status');
      statusText.textContent = "Đang kiểm tra kết nối...";
      statusText.style.color = "var(--text-muted)";

      const res = await StudioBridge.call('test_ai_connection');
      if (res && res.success) {
        statusText.textContent = res.message || "Kết nối AI thành công!";
        statusText.style.color = "var(--accent-green)";
      } else {
        statusText.textContent = res ? res.error : "Thất bại";
        statusText.style.color = "var(--accent-red)";
      }
    });
  }

  const cookieRawInput = document.getElementById('setting-cookie-raw');
  if (cookieRawInput) {
    cookieRawInput.addEventListener('input', (e) => {
      const { psid, psidts } = parseCookieInput(e.target.value);
      document.getElementById('setting-psid').value = psid;
      document.getElementById('setting-psidts').value = psidts;
      updateCookiePreview(psid, psidts);
    });
  }

  // Save Settings
  const btnSaveSettings = document.getElementById('btn-save-settings');
  if (btnSaveSettings) {
    btnSaveSettings.addEventListener('click', async () => {
      const rawCookie = document.getElementById('setting-cookie-raw').value;
      const { psid, psidts } = parseCookieInput(rawCookie);

      const payload = {
        ai_provider: document.getElementById('setting-ai-provider').value,
        gemini_api_key: document.getElementById('setting-gemini-key').value,
        gemini_secure_1psid: psid || document.getElementById('setting-psid').value,
        gemini_secure_1psidts: psidts || document.getElementById('setting-psidts').value,
        ai_model: document.getElementById('setting-ai-model').value,
        google_custom_search_api_key: document.getElementById('setting-google-search-key').value,
        google_custom_search_cx: document.getElementById('setting-google-search-cx').value
      };

      const ok = await StudioBridge.call('save_settings', payload);
      if (ok) {
        showToast("Đã lưu cấu hình cài đặt!", "success");
      } else {
        showToast("Lỗi khi lưu cài đặt", "error");
      }
    });
  }

  // RSS Sources Manager
  const formAddRSS = document.getElementById('form-add-rss');
  if (formAddRSS) {
    formAddRSS.addEventListener('submit', async (e) => {
      e.preventDefault();
      const name = document.getElementById('rss-name').value;
      const url = document.getElementById('rss-url').value;
      const cat = document.getElementById('rss-category').value;

      showToast(`Đang xác thực RSS: ${name}...`);
      const res = await StudioBridge.call('add_rss_source', name, url, cat);
      if (res && res.success) {
        showToast("Đã thêm nguồn RSS mới!", "success");
        formAddRSS.reset();
        loadRSSSources();
      } else {
        showToast(res.error || "Không thể thêm RSS", "error");
      }
    });
  }

  // Import URLs Start
  const btnImportURLs = document.getElementById('btn-import-urls-start');
  if (btnImportURLs) {
    btnImportURLs.addEventListener('click', async () => {
      const content = document.getElementById('import-urls-input').value;
      if (!content || !content.trim()) {
        showToast("Vui lòng nhập ít nhất một URL bài báo.", "warning");
        return;
      }
      showToast("Bắt đầu trích xuất bài viết từ URL...");
      const res = await StudioBridge.call('import_urls', content, 'text');
      if (res && res.success) {
        startTaskMonitor(res.task_id, (status) => {
          showToast("Hoàn tất cào bài viết!", "success");
          loadHotNews();
        });
      }
    });
  }
});

async function loadRSSSources() {
  const sources = await StudioBridge.call('get_rss_sources');
  const tbody = document.querySelector('#table-rss-sources tbody');
  if (!tbody || !sources) return;

  tbody.innerHTML = sources.map(s => `
    <tr>
      <td>
        <input type="checkbox" ${s.enabled ? 'checked' : ''} onchange="toggleRSSSource(${s.id}, this.checked)">
      </td>
      <td><strong>${s.name}</strong></td>
      <td><span class="badge">${s.category}</span></td>
      <td style="font-size: 0.75rem; color: var(--text-muted); max-width: 280px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;">${s.url}</td>
      <td>${s.last_fetched_at}</td>
      <td>${s.fetch_count}</td>
      <td>
        <button class="btn btn-secondary btn-sm" onclick="deleteRSSSource(${s.id})">
          <i data-lucide="trash-2"></i> Xóa
        </button>
      </td>
    </tr>
  `).join('');
  lucide.createIcons();
}

async function toggleRSSSource(id, enabled) {
  await StudioBridge.call('toggle_rss_source', id, enabled);
}

async function deleteRSSSource(id) {
  if (confirm("Bạn có chắc chắn muốn xóa nguồn RSS này không?")) {
    await StudioBridge.call('delete_rss_source', id);
    loadRSSSources();
  }
}

async function loadVideoLibrary() {
  const videos = await StudioBridge.call('get_rendered_videos');
  const tbody = document.querySelector('#table-video-library tbody');
  if (!tbody || !videos) return;

  if (videos.length === 0) {
    tbody.innerHTML = '<tr><td colspan="6" class="empty-text">Chưa có video nào trong thư viện.</td></tr>';
    return;
  }

  tbody.innerHTML = videos.map(v => `
    <tr>
      <td><strong>${v.filename}</strong></td>
      <td>${v.duration ? v.duration.toFixed(1) + 's' : '0s'}</td>
      <td>${v.size_mb} MB</td>
      <td><span class="badge">${v.template}</span></td>
      <td>${v.created_at}</td>
      <td>
        <button class="btn btn-primary btn-sm" onclick="playVideo('${v.path.replace(/\\/g, '/')}')">
          <i data-lucide="play"></i> Xem
        </button>
      </td>
    </tr>
  `).join('');
  lucide.createIcons();
}
