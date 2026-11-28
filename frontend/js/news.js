let selectedArticleIds = new Set();

async function loadHotNews() {
  const timeFilter = document.getElementById('filter-time').value;
  const category = document.getElementById('filter-category').value;
  const keyword = document.getElementById('filter-keyword').value;

  const container = document.getElementById('news-card-container');
  if (!container) return;
  container.innerHTML = '<p class="empty-text">Đang tải tin tức hot...</p>';

  const articles = await StudioBridge.call('get_hot_news', timeFilter, category, null, keyword, 50, 0);
  if (!articles || articles.length === 0) {
    container.innerHTML = '<p class="empty-text">Chưa có bài tin nào. Hãy nhấn "Quét RSS Mới" hoặc "Import URLs" để nạp tin tức.</p>';
    return;
  }

  container.innerHTML = articles.map(art => {
    const isChecked = selectedArticleIds.has(art.id) ? 'checked' : '';
    const thumb = art.thumbnail_url || 'https://images.unsplash.com/photo-1585829365295-ab7cd400c167?w=600&auto=format&fit=crop&q=60';
    return `
      <div class="news-card">
        <img class="news-card-thumb" src="${thumb}" onerror="this.src='https://images.unsplash.com/photo-1585829365295-ab7cd400c167?w=600&auto=format&fit=crop&q=60'" alt="">
        <div class="news-card-body">
          <div class="news-meta">
            <span class="badge">${art.source_name}</span>
            <span class="news-score-badge" title="Thuật toán News Score ước tính">${art.news_score} pts</span>
          </div>
          <h3 class="news-card-title" onclick="openArticleModal(${art.id})">${art.title}</h3>
          <p class="news-card-summary">${art.summary || art.content_preview}</p>
          <div class="news-card-footer">
            <label class="checkbox-label" style="font-size: 0.8rem; display: flex; align-items: center; gap: 6px;">
              <input type="checkbox" class="news-select-box" data-id="${art.id}" ${isChecked} onchange="toggleSelectNews(${art.id}, this.checked)">
              <span>Chọn bài</span>
            </label>
            <button class="btn btn-primary btn-sm" onclick="startSingleScriptGen(${art.id})">
              <i data-lucide="sparkles"></i> Tạo kịch bản
            </button>
          </div>
        </div>
      </div>
    `;
  }).join('');

  lucide.createIcons();
}

function toggleSelectNews(id, isSelected) {
  if (isSelected) {
    selectedArticleIds.add(id);
  } else {
    selectedArticleIds.delete(id);
  }
  updateSelectedCount();
}

function updateSelectedCount() {
  const countElem = document.getElementById('selected-news-count');
  if (countElem) {
    countElem.textContent = selectedArticleIds.size;
  }
}

// Article detail modal
async function openArticleModal(articleId) {
  const art = await StudioBridge.call('get_article_details', articleId);
  if (!art) return;

  AppState.selectedArticleId = art.id;
  document.getElementById('modal-article-title').textContent = art.title;
  document.getElementById('modal-article-body').innerHTML = `
    <div style="font-size: 0.8rem; color: var(--text-muted); margin-bottom: 12px;">
      Nguồn: <strong>${art.source_name}</strong> | Đăng lúc: ${art.published_at} | Điểm Hot: <strong>${art.news_score}</strong>
    </div>
    <div style="font-weight: 500; margin-bottom: 14px;">${art.summary || ''}</div>
    <div style="white-space: pre-wrap; line-height: 1.6; font-size: 0.9rem;">${art.content}</div>
  `;
  openModal('modal-article');
}

// Start script generation for single article
async function startSingleScriptGen(articleId) {
  AppState.selectedArticleId = articleId;
  switchView('script-editor');
  loadEditorForArticle(articleId);
}

// Batch production for selected articles
document.addEventListener('DOMContentLoaded', () => {
  const btnSelectAll = document.getElementById('btn-select-all-news');
  if (btnSelectAll) {
    btnSelectAll.addEventListener('click', () => {
      const boxes = document.querySelectorAll('.news-select-box');
      boxes.forEach(b => {
        b.checked = true;
        selectedArticleIds.add(parseInt(b.dataset.id));
      });
      updateSelectedCount();
    });
  }

  const btnBatchProduce = document.getElementById('btn-batch-produce-selected');
  if (btnBatchProduce) {
    btnBatchProduce.addEventListener('click', async () => {
      if (selectedArticleIds.size === 0) {
        showToast("Vui lòng chọn ít nhất 1 bài báo để sản xuất hàng loạt.", "warning");
        return;
      }
      showToast(`Đang khởi động quy trình sản xuất hàng loạt cho ${selectedArticleIds.size} bài...`);
      switchView('batch-rendering');
      const res = await StudioBridge.call('start_batch_production', Array.from(selectedArticleIds), '60s', 'Tin tức truyền hình');
      if (res && res.success) {
        startTaskMonitor(res.task_id, () => {
          showToast("Hoàn tất quy trình sản xuất video hàng loạt!", "success");
        });
      }
    });
  }

  // Filter change events
  ['filter-time', 'filter-category'].forEach(id => {
    const el = document.getElementById(id);
    if (el) el.addEventListener('change', loadHotNews);
  });
  const kw = document.getElementById('filter-keyword');
  if (kw) kw.addEventListener('keyup', (e) => {
    if (e.key === 'Enter') loadHotNews();
  });
});
