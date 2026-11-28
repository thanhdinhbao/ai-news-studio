let currentProjectData = null;

async function loadEditorForArticle(articleId) {
  const art = await StudioBridge.call('get_article_details', articleId);
  if (!art) return;

  document.getElementById('editor-article-title').textContent = art.title;
  document.getElementById('editor-article-source').textContent = art.source_name;
  document.getElementById('editor-article-content').innerHTML = `
    <p style="font-weight: 500; margin-bottom: 12px;">${art.summary || ''}</p>
    <div style="white-space: pre-wrap;">${art.content}</div>
  `;
}

// Generate script button
document.addEventListener('DOMContentLoaded', () => {
  const btnRegenFull = document.getElementById('btn-regen-full-script');
  if (btnRegenFull) {
    btnRegenFull.addEventListener('click', async () => {
      if (!AppState.selectedArticleId) {
        showToast("Vui lòng chọn một bài báo trước khi tạo kịch bản.", "warning");
        return;
      }
      const preset = document.getElementById('script-preset-select').value;
      const style = document.getElementById('script-style-select').value;

      showToast("Đang gửi yêu cầu đến Gemini AI để viết kịch bản video...");
      const res = await StudioBridge.call('generate_script', AppState.selectedArticleId, preset, style);
      if (res && res.success) {
        startTaskMonitor(res.task_id, async () => {
          showToast("Đã tạo kịch bản AI thành công!", "success");
          // Fetch project
          const proj = await StudioBridge.call('get_project', res.project_id || AppState.activeProjectId);
          if (proj) {
            AppState.activeProjectId = proj.id;
            renderProjectScript(proj);
          }
        });
      }
    });
  }

  // Start Render Video button in Composer
  const btnStartRender = document.getElementById('btn-start-render');
  if (btnStartRender) {
    btnStartRender.addEventListener('click', async () => {
      if (!AppState.activeProjectId) {
        showToast("Chưa có dự án kịch bản nào được chọn để render.", "warning");
        return;
      }
      showToast("Bắt đầu quá trình render video MP4 9:16...");
      switchView('batch-rendering');
      const res = await StudioBridge.call('render_video', AppState.activeProjectId);
      if (res && res.success) {
        startTaskMonitor(res.task_id, (status) => {
          showToast("Render video hoàn tất!", "success");
          switchView('video-library');
        });
      }
    });
  }

  // Voice Studio Preview Button
  const btnPreviewTTS = document.getElementById('btn-preview-tts');
  if (btnPreviewTTS) {
    btnPreviewTTS.addEventListener('click', async () => {
      const text = document.getElementById('tts-preview-text').value;
      const engine = document.getElementById('tts-engine-choice').value;
      const voice = document.getElementById('tts-voice-choice').value;
      const rateVal = document.getElementById('tts-rate-slider').value;
      const rateStr = `${rateVal >= 0 ? '+' : ''}${rateVal}%`;

      showToast("Đang tổng hợp giọng nói...");
      const res = await StudioBridge.call('preview_tts', text, engine, voice, rateStr);
      if (res && res.success) {
        const player = document.getElementById('audio-preview-player');
        if (player) {
          player.src = res.audio_path;
          player.style.display = 'block';
          player.play();
        }
      } else {
        showToast(`Lỗi TTS: ${res.error}`, "error");
      }
    });
  }

  // TTS Engine Choice Change
  const engineSelect = document.getElementById('tts-engine-choice');
  if (engineSelect) {
    engineSelect.addEventListener('change', updateTTSVoiceOptions);
  }

  // TTS Rate Slider
  const rateSlider = document.getElementById('tts-rate-slider');
  if (rateSlider) {
    rateSlider.addEventListener('input', (e) => {
      const val = e.target.value;
      document.getElementById('tts-rate-val').textContent = `${val >= 0 ? '+' : ''}${val}%`;
    });
  }
});

function renderProjectScript(project) {
  currentProjectData = project;
  document.getElementById('script-title-input').value = project.title || '';
  document.getElementById('script-est-duration').textContent = `${project.duration || 60}s`;

  const scenesContainer = document.getElementById('scenes-container');
  if (!scenesContainer || !project.scenes) return;

  let totalWords = 0;
  scenesContainer.innerHTML = project.scenes.map(sc => {
    totalWords += (sc.narration || '').split(/\s+/).length;
    const isLocked = sc.is_locked ? 'checked' : '';
    const imgThumb = (sc.images && sc.images[0]) ? sc.images[0].url : '';

    return `
      <div class="scene-block" id="scene-block-${sc.id}">
        <div class="scene-block-header">
          <span>Phân cảnh #${sc.scene_order} (${sc.duration}s)</span>
          <div style="display: flex; gap: 8px; align-items: center;">
            <label style="font-size: 0.75rem; display: flex; align-items: center; gap: 4px;">
              <input type="checkbox" ${isLocked} onchange="toggleSceneLock(${sc.id}, this.checked)"> Khóa
            </label>
            <button class="btn btn-secondary btn-sm" onclick="regenSingleScene(${sc.id})">
              <i data-lucide="refresh-cw"></i> Viết lại cảnh
            </button>
            <button class="btn btn-primary btn-sm" onclick="fetchSceneImages(${sc.id})">
              <i data-lucide="image"></i> Tìm ảnh
            </button>
          </div>
        </div>
        <div class="form-group mb-2">
          <label class="form-label font-sm">Lời đọc cảnh:</label>
          <textarea class="textarea-control" rows="2" id="scene-narration-${sc.id}" onchange="saveSceneChange(${sc.id})">${sc.narration}</textarea>
        </div>
        <div class="form-group mb-2">
          <label class="form-label font-sm">Mô tả hình ảnh:</label>
          <input type="text" class="input-control font-sm" id="scene-vis-${sc.id}" value="${sc.visual_description || ''}" onchange="saveSceneChange(${sc.id})">
        </div>
        <div class="scene-images-preview" id="scene-imgs-${sc.id}" style="display: flex; gap: 8px; margin-top: 8px;">
          ${(sc.images || []).map(img => `
            <div style="position: relative; width: 60px; height: 90px; border-radius: 4px; overflow: hidden; border: ${img.is_selected ? '2px solid var(--accent-primary)' : '1px solid var(--border-color)'};">
              <img src="${img.url}" style="width: 100%; height: 100%; object-fit: cover;" onclick="selectImage(${sc.id}, ${img.id})">
            </div>
          `).join('')}
        </div>
      </div>
    `;
  }).join('');

  document.getElementById('script-word-count').textContent = `${totalWords} từ`;
  lucide.createIcons();
}

async function saveSceneChange(sceneId) {
  const narration = document.getElementById(`scene-narration-${sceneId}`).value;
  const visualDesc = document.getElementById(`scene-vis-${sceneId}`).value;
  await StudioBridge.call('update_scene', sceneId, narration, visualDesc, narration, false);
}

async function regenSingleScene(sceneId) {
  showToast(`Đang dùng AI viết lại phân cảnh #${sceneId}...`);
  const res = await StudioBridge.call('regenerate_scene', sceneId);
  if (res && res.success) {
    showToast("Đã cập nhật phân cảnh mới!", "success");
    document.getElementById(`scene-narration-${sceneId}`).value = res.scene.narration;
    document.getElementById(`scene-vis-${sceneId}`).value = res.scene.visual_description;
  } else {
    showToast(res.error || "Không thể viết lại phân cảnh", "error");
  }
}

async function fetchSceneImages(sceneId) {
  showToast(`Đang tìm kiếm & tải hình ảnh cho phân cảnh #${sceneId}...`);
  const res = await StudioBridge.call('search_images_for_scene', sceneId);
  if (res && res.success) {
    showToast(`Đã tải ${res.images.length} ảnh minh họa!`, "success");
    const container = document.getElementById(`scene-imgs-${sceneId}`);
    if (container) {
      container.innerHTML = res.images.map(img => `
        <div style="position: relative; width: 60px; height: 90px; border-radius: 4px; overflow: hidden; border: ${img.is_selected ? '2px solid var(--accent-primary)' : '1px solid var(--border-color)'};">
          <img src="${img.image_url}" style="width: 100%; height: 100%; object-fit: cover;" onclick="selectImage(${sceneId}, ${img.id})">
        </div>
      `).join('');
    }
  }
}

async function selectImage(sceneId, imageId) {
  await StudioBridge.call('select_scene_image', sceneId, imageId);
  fetchSceneImages(sceneId);
}

async function updateTTSVoiceOptions() {
  const engine = document.getElementById('tts-engine-choice').value;
  const voiceSelect = document.getElementById('tts-voice-choice');
  if (!voiceSelect) return;

  const engines = await StudioBridge.call('get_tts_engines');
  const matched = (engines || []).find(e => e.id === engine);
  if (matched && matched.voices) {
    voiceSelect.innerHTML = matched.voices.map(v => `
      <option value="${v.id}">${v.name}</option>
    `).join('');
  }
}
