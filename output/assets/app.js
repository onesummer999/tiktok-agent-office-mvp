'use strict';

(function () {
  const $ = (s) => document.querySelector(s);

  function readJsonScript(id, fallback) {
    try {
      const el = document.getElementById(id);
      if (!el || !el.textContent) return fallback;
      const parsed = JSON.parse(el.textContent);
      return parsed != null ? parsed : fallback;
    } catch (_) {
      return fallback;
    }
  }

  const embeddedPostsDocument = readJsonScript('data-posts', {});
  const embeddedGraphDocument = readJsonScript('data-graph', {});
  const embeddedSignalsDocument = readJsonScript('data-signals', {});
  const embeddedVoiceDocument = readJsonScript('data-voice', {});
  const publicSafeMode = embeddedPostsDocument && embeddedPostsDocument.mode === 'public_safe';

  const postData = (embeddedPostsDocument && embeddedPostsDocument.post && typeof embeddedPostsDocument.post === 'object')
    ? embeddedPostsDocument.post : {};
  const teamBriefs = postData.team_briefs || {};
  const voiceFiles = Array.isArray(embeddedVoiceDocument && embeddedVoiceDocument.files) ? embeddedVoiceDocument.files : [];
  const signalsList = Array.isArray(embeddedSignalsDocument && embeddedSignalsDocument.items) ? embeddedSignalsDocument.items : [];
  const graphNodes = Array.isArray(embeddedGraphDocument && embeddedGraphDocument.nodes) ? embeddedGraphDocument.nodes : [];

  function clampCount(val, fallback) {
    const n = Number(val);
    return Number.isFinite(n) ? Math.max(0, Math.min(10, Math.round(n))) : fallback;
  }

  const teams = [
    { id: 'discover', short: 'D', name: '디스커버 팀장', badge: '디스커버', role: '참고 URL·스크린샷 훅 구조 분석', count: clampCount(teamBriefs.discover && teamBriefs.discover.recommended_managers, 3), icon: '⌁' },
    { id: 'writer', short: 'W', name: '라이터 팀장', badge: '라이터', role: '온톨로지 기반 30년차 집필', count: clampCount(teamBriefs.writer && teamBriefs.writer.recommended_managers, 2), icon: '✎' },
    { id: 'video', short: 'V', name: '영상 팀장', badge: '영상', role: '장면·모션·자막·음성 계획(렌더링 X)', count: clampCount(teamBriefs.video && teamBriefs.video.recommended_managers, 4), icon: '▧' },
    { id: 'finance', short: 'F', name: '재무 본부장', badge: '수익', role: '단가·전환·수익 시나리오', count: clampCount(teamBriefs.finance && teamBriefs.finance.recommended_managers, 1), icon: '◫' },
    { id: 'legal', short: 'L', name: '법률 RAG 본부장', badge: '법률', role: '권리·표시·촬영 주소 법적 게이트', count: clampCount(teamBriefs.legal && teamBriefs.legal.recommended_managers, 2), icon: '⚖' }
  ];

  const legalGateDefs = [
    { id: 'copyright_source', short: '저작권·출처', title: '1. 저작권·출처 확인', fallback: '모든 사진·글·참고 자료가 본인 촬영 원본이거나 적법한 출처·허락을 확보했음을 직접 확인했습니다.' },
    { id: 'portrait_privacy', short: '초상권·개인정보', title: '2. 초상권·개인정보 확인', fallback: '사진 내 얼굴·차량번호·전화번호·주거 상세 주소 등 개인정보 노출 여부를 사람이 직접 확인했습니다.' },
    { id: 'ad_sponsorship', short: '광고·협찬', title: '3. 광고·협찬 표시 확인', fallback: '광고·협찬·경제적 이해관계 여부 및 필요한 표시 사항을 사람이 직접 확인했습니다.' },
    { id: 'ai_disclosure', short: 'AI 합성', title: '4. AI 합성 표시 확인', fallback: 'AI 생성·합성 요소 포함 여부 및 필요한 표시 사항을 사람이 직접 확인했습니다.' },
    { id: 'trademark_location', short: '상표·장소', title: '5. 상표·촬영 주소 규정 확인', fallback: '보내는 사람이 직접 입력한 촬영 주소·장소의 촬영 허용 여부 및 타인 상표·사유지 규정 위반 없음을 직접 확인했습니다.' }
  ];

  let selected = 0;
  let assetUrl = null;
  let attachedPhotos = [];
  let tasks = [];
  let drawerMode = null;
  let dataTab = 'scenes';
  let reviewerName = '';
  let reviewerNote = '';
  const legalChecks = {
    copyright_source: false,
    portrait_privacy: false,
    ad_sponsorship: false,
    ai_disclosure: false,
    trademark_location: false
  };
  let contentRevision = 0;

  function invalidateLegalChecks(reason) {
    const hadConfirmed = legalGateDefs.some((g) => legalChecks[g.id]);
    legalGateDefs.forEach((g) => { legalChecks[g.id] = false; });
    contentRevision += 1;
    if (hadConfirmed) {
      renderOverviewLegalTags();
      updateStats();
      if (drawerMode === 'legal') renderDrawerContent();
      toast((reason || '콘텐츠 변경') + '으로 법적 확인을 초기화했습니다.');
    }
  }

  const ALLOWED_IMAGE_MIMES = new Set(['image/jpeg', 'image/png', 'image/webp', 'image/gif', 'image/avif']);
  const MAX_IMAGE_BYTES = 25 * 1024 * 1024;
  const MAX_JSON_BYTES = 2 * 1024 * 1024;

  function formatBytes(b) {
    const n = Number(b) || 0;
    if (n < 1024) return n + ' B';
    if (n < 1048576) return (n / 1024).toFixed(1) + ' KB';
    return (n / 1048576).toFixed(2) + ' MB';
  }

  function fileStamp() {
    const d = new Date();
    const p = (x) => String(x).padStart(2, '0');
    return d.getFullYear() + p(d.getMonth() + 1) + p(d.getDate()) + '_' + p(d.getHours()) + p(d.getMinutes()) + p(d.getSeconds());
  }

  let toastTimer = null;
  function toast(message) {
    const t = $('#toast');
    t.textContent = String(message || '');
    t.classList.add('show');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => t.classList.remove('show'), 2200);
  }

  function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text != null) node.textContent = String(text);
    return node;
  }

  function totalWorkers() {
    return teams.reduce((sum, t) => sum + t.count, 0);
  }

  function checkedLegalCount() {
    return legalGateDefs.filter((g) => legalChecks[g.id]).length;
  }

  function getShootingAddress() {
    const inp = $('#shooting-address');
    return inp ? inp.value.trim().slice(0, 160) : '';
  }

  function updateStats() {
    const total = totalWorkers();
    const gateCount = checkedLegalCount();
    const allPassed = gateCount === legalGateDefs.length;
    $('#active-total').textContent = String(total);
    $('#stat-workers').textContent = String(total);
    $('#stat-tasks').textContent = String(tasks.length);
    $('#stat-assets').textContent = attachedPhotos.length + ' / ' + voiceFiles.length;
    $('#stat-token-mode').textContent = (postData.finance_memo && postData.finance_memo.token_mode) || '절약';
    $('#queue-count').textContent = tasks.length + '건';
    $('#worker-bar').style.width = Math.min(100, (total / 50) * 100) + '%';
    $('#top-gate-count').textContent = gateCount + '/5';

    const kpi = $('#overview-gate-kpi');
    kpi.textContent = allPassed ? '통과 5/5' : '게이트 ' + gateCount + '/5';
    kpi.classList.toggle('ok-kpi', allPassed);
    kpi.classList.toggle('warn-kpi', !allPassed);

    const expBtn = $('#btn-export-reviewed');
    expBtn.disabled = !allPassed;
    expBtn.textContent = allPassed ? '검수본 JSON 내보내기' : '검수본 내보내기 (' + (5 - gateCount) + '개 남음)';

    if (publicSafeMode) {
      $('#local-status-pill').textContent = '공개 안전 모드 · 서버 저장 없음';
    } else if (embeddedPostsDocument && typeof embeddedPostsDocument.generated_at === 'string') {
      $('#local-status-pill').textContent = '로컬 갱신 · ' + embeddedPostsDocument.generated_at.slice(5, 16);
    }
  }

  function renderOverviewLegalTags() {
    const container = $('#overview-legal-tags');
    container.replaceChildren();
    legalGateDefs.forEach((g) => {
      const btn = el('button', 'tag ' + (legalChecks[g.id] ? 'ok' : 'warn'), (legalChecks[g.id] ? '✓ ' : '') + g.short);
      btn.type = 'button';
      btn.title = '클릭해 사람이 직접 확인 완료 표시';
      btn.addEventListener('click', () => {
        legalChecks[g.id] = !legalChecks[g.id];
        renderOverviewLegalTags();
        updateStats();
        if (drawerMode === 'legal') renderDrawerContent();
        toast(g.short + (legalChecks[g.id] ? ' 확인 완료' : ' 확인 해제'));
      });
      container.appendChild(btn);
    });
  }

  function selectTeam(index) {
    selected = index;
    renderTeams();
    const t = teams[index];
    const brief = teamBriefs[t.id] || {};
    const badge = $('#selected-badge');
    badge.textContent = t.badge;
    badge.className = 'panel-kpi badge-' + t.id;

    const orb = $('#target-orb');
    orb.textContent = t.short;
    orb.className = 'target-orb badge-' + t.id;

    $('#target-name').textContent = t.name + ' · 과장 ' + t.count + '명';
    $('#target-role').textContent = t.role;
    $('#target-brief').textContent = brief.focus ? ('지시 요약: ' + brief.focus) : '';
    $('#command-box').placeholder = '예: ' + t.name + '에게 구체적인 결과물과 조건을 지시하세요.';
  }

  function changeCount(index, delta, event) {
    event.stopPropagation();
    teams[index].count = Math.max(0, Math.min(10, teams[index].count + delta));
    selectTeam(index);
    updateStats();
    toast(teams[index].name + ' 과장 ' + teams[index].count + '명 활성');
  }

  function renderTeams() {
    const layer = $('#leader-layer');
    layer.replaceChildren();
    teams.forEach((team, index) => {
      const slot = el('div', 'leader team-' + team.id + (selected === index ? ' selected' : ''));
      slot.setAttribute('role', 'button');
      slot.tabIndex = 0;
      slot.setAttribute('aria-label', team.name + ' 선택');
      slot.addEventListener('click', () => selectTeam(index));
      slot.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' || e.key === ' ') {
          e.preventDefault();
          selectTeam(index);
        }
      });

      const control = el('div', 'leader-control');
      const titleRow = el('div', 'leader-title');
      titleRow.appendChild(el('span', '', team.name));
      titleRow.appendChild(el('span', '', team.count + '/10'));

      const roleDiv = el('div', 'leader-role', team.role);
      const workerRow = el('div', 'worker-row');

      const minusBtn = el('button', 'counter-btn minus', '−');
      minusBtn.type = 'button';
      minusBtn.setAttribute('aria-label', team.name + ' 과장 줄이기');
      minusBtn.addEventListener('click', (e) => changeCount(index, -1, e));

      const countSpan = el('span', 'count', String(team.count));
      const dotsDiv = el('div', 'dots');
      for (let i = 0; i < 10; i++) {
        dotsDiv.appendChild(el('i', 'dot' + (i < team.count ? ' on' : '')));
      }

      const plusBtn = el('button', 'counter-btn plus', '+');
      plusBtn.type = 'button';
      plusBtn.setAttribute('aria-label', team.name + ' 과장 늘리기');
      plusBtn.addEventListener('click', (e) => changeCount(index, 1, e));

      workerRow.append(minusBtn, countSpan, dotsDiv, plusBtn);
      control.append(titleRow, roleDiv, workerRow);
      slot.appendChild(control);
      layer.appendChild(slot);
    });
  }

  function addTask(message, source, photoMeta, shootingAddress) {
    const team = teams[selected];
    invalidateLegalChecks('명령·자료 변경');
    tasks.unshift({
      teamId: team.id,
      team: team.name,
      icon: team.icon,
      activeCount: clampCount(team.count, 0),
      message: String(message || '').slice(0, 1000),
      source: String(source || 'command').slice(0, 30),
      shootingAddress: String(shootingAddress || '').slice(0, 160),
      photos: Array.isArray(photoMeta) ? photoMeta.slice(0, 20) : [],
      time: new Date().toLocaleTimeString('ko-KR', { hour: '2-digit', minute: '2-digit' })
    });
    tasks = tasks.slice(0, 20);
    renderQueue();
    updateStats();
    toast(team.name + '에게 전달했습니다.');
  }

  function renderQueue() {
    const body = $('#queue-body');
    body.replaceChildren();
    if (!tasks.length) {
      const empty = el('div', 'task');
      empty.appendChild(el('div', 'task-icon', '✦'));
      const mid = el('div');
      mid.appendChild(el('strong', '', '아직 명령이 없습니다'));
      mid.appendChild(el('p', '', '팀장을 선택하고 본인이 촬영한 주소·사진·글을 전달하세요.'));
      empty.appendChild(mid);
      empty.appendChild(el('span', 'task-state', '대기'));
      body.appendChild(empty);
      return;
    }

    tasks.forEach((task) => {
      const item = el('div', 'task');
      const iconBox = el('div', 'task-icon badge-' + (task.teamId || 'discover'), task.icon || '✦');
      const mid = el('div');
      const photoSuffix = task.photos.length ? (' · 사진 ' + task.photos.length + '장') : '';
      const heading = task.team + ' (과장 ' + clampCount(task.activeCount, 0) + '명) · ' + task.time + photoSuffix;
      mid.appendChild(el('strong', '', heading));
      mid.appendChild(el('p', '', task.message));
      if (task.shootingAddress) {
        mid.appendChild(el('div', 'task-addr', '촬영 주소(직접 입력): ' + task.shootingAddress));
      }
      const st = el('span', 'task-state', '전달됨');
      item.append(iconBox, mid, st);
      body.appendChild(item);
    });
  }

  function buildExportPayload(isReviewed) {
    return {
      export_type: isReviewed ? 'reviewed_release_package' : 'unreviewed_session_draft',
      review_status: isReviewed ? 'CLIENT_SIDE_SELF_ATTESTED' : 'UNREVIEWED_CLIENT_DRAFT',
      exported_at: new Date().toISOString(),
      sender_shooting_address: getShootingAddress() || (postData.shooting_address || null),
      disclaimer: '브라우저의 자기확인 값이며 서버 서명이나 법률 자문이 아닙니다. 파일은 수정될 수 있으므로 법적 무결성의 증거로 사용할 수 없습니다.',
      content_revision: contentRevision,
      ai_voice_notice: 'AI 합성 음성을 나중에 사용한다면 본인 음성·명시적 동의·합성 사실 표시를 별도로 확인해야 합니다. 현재 MVP는 실제 녹음 파일 관리만 지원합니다.',
      reviewer: { name: reviewerName || null, note: reviewerNote || null },
      legal_gate: {
        all_confirmed: checkedLegalCount() === legalGateDefs.length,
        checks: { ...legalChecks }
      },
      team_activation: {
        total_active_managers: totalWorkers(),
        selected_team: teams[selected].id,
        teams: teams.map((t) => ({ id: t.id, name: t.name, active_managers: t.count }))
      },
      command_queue: tasks.map((t) => ({
        team_id: t.teamId,
        team_name: t.team,
        active_managers_snapshot: clampCount(t.activeCount, 0),
        source: t.source,
        shooting_address: t.shootingAddress || null,
        message: t.message,
        attached_photos_metadata: t.photos,
        time: t.time
      })),
      voice_manifest: voiceFiles,
      post_plan: publicSafeMode ? null : postData
    };
  }

  function downloadJson(obj, filename) {
    const blob = new Blob([JSON.stringify(obj, null, 2)], { type: 'application/json;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  function exportReviewed() {
    if (checkedLegalCount() !== legalGateDefs.length) {
      toast('법적 게이트 5개 항목을 모두 확인해야 검수본을 내보낼 수 있습니다.');
      openDrawer('legal');
      return;
    }
    downloadJson(buildExportPayload(true), 'studio_reviewed_package_' + fileStamp() + '.json');
    toast('검수본 JSON을 다운로드했습니다.');
  }

  function exportDraft() {
    downloadJson(buildExportPayload(false), 'studio_session_draft_' + fileStamp() + '.json');
    toast('미검수 변경분 JSON을 다운로드했습니다.');
  }

  function openDrawer(mode) {
    drawerMode = mode;
    $('#drawer-backdrop').classList.add('open');
    $('#drawer').classList.add('open');
    $('#drawer').setAttribute('aria-hidden', 'false');
    setActiveNav(mode === 'data' ? 'data' : mode === 'legal' ? 'legal' : 'settings');
    renderDrawerContent();
  }

  function closeDrawer() {
    drawerMode = null;
    $('#drawer-backdrop').classList.remove('open');
    $('#drawer').classList.remove('open');
    $('#drawer').setAttribute('aria-hidden', 'true');
  }

  function setActiveNav(key) {
    document.querySelectorAll('.nav-btn').forEach((b) => b.classList.toggle('active', b.dataset.nav === key));
  }

  function makeCard(titleText, bodyNodes) {
    const card = el('div', 'card');
    if (titleText) card.appendChild(el('h4', '', titleText));
    bodyNodes.forEach((n) => card.appendChild(n));
    return card;
  }

  function makeLabeledParagraph(lines) {
    const p = el('p');
    lines.forEach(([label, value], idx) => {
      if (idx > 0) p.appendChild(document.createElement('br'));
      p.appendChild(el('strong', '', label + ': '));
      p.appendChild(document.createTextNode(String(value || '-')));
    });
    return p;
  }

  function renderDrawerContent() {
    const title = $('#drawer-title');
    const sub = $('#drawer-subtitle');
    const tabsEl = $('#drawer-tabs');
    const body = $('#drawer-body');
    body.replaceChildren();

    if (drawerMode === 'data') {
      title.textContent = postData.project_title || '기획·음성 자료 (input/)';
      sub.textContent = 'input/generated_post.json 및 input/voice/ 메타데이터 · 영상 렌더링/크롤링 없음';
      tabsEl.hidden = false;
      tabsEl.replaceChildren();

      const tabs = [
        { id: 'scenes', label: '장면·모션·자막·음성 (' + ((postData.scenes || []).length) + ')' },
        { id: 'analysis', label: '촬영 주소·구조 & 캡션' },
        { id: 'graph', label: '온톨로지 & 재무' },
        { id: 'voice', label: '음성 목록 (' + voiceFiles.length + ')' }
      ];
      tabs.forEach((tb) => {
        const b = el('button', 'drawer-tab' + (dataTab === tb.id ? ' active' : ''), tb.label);
        b.type = 'button';
        b.addEventListener('click', () => { dataTab = tb.id; renderDrawerContent(); });
        tabsEl.appendChild(b);
      });

      if (embeddedPostsDocument && embeddedPostsDocument.error) {
        body.appendChild(el('div', 'notice-red', 'JSON 로드 경고: ' + embeddedPostsDocument.error));
        return;
      }

      if (dataTab === 'scenes') {
        const voiceSet = new Set(voiceFiles.map((v) => v.name));
        const scenes = Array.isArray(postData.scenes) ? postData.scenes : [];
        const activeAddr = getShootingAddress() || postData.shooting_address || '(발신자 직접 입력 예정)';
        body.appendChild(makeCard(
          (postData.project_title || '제목 없음') + ' (' + (postData.estimated_duration_sec || '-') + '초)',
          [
            el('p', '', postData.concept_summary || ''),
            el('p', 'mt-6', '촬영 주소(발신자 입력): ' + activeAddr)
          ]
        ));
        body.appendChild(el('div', 'notice-amber', '사진을 실제 영상으로 렌더링하지 않습니다. MVP에서는 장면·모션·자막·실제 녹음 음성 계획만 작성합니다.'));

        if (!scenes.length) {
          body.appendChild(makeCard('', [el('p', '', '등록된 장면 계획이 없습니다.')]));
        } else {
          scenes.forEach((sc, i) => {
            const card = el('div', 'scene-item');
            const top = el('div', 'scene-top');
            top.appendChild(el('span', '', 'SCENE ' + (sc.scene_no != null ? sc.scene_no : (i + 1)) + ' · ' + (sc.time_range || '-')));
            if (sc.voice_file_ref) {
              const matched = voiceSet.has(sc.voice_file_ref);
              top.appendChild(el('span', 'tag ' + (matched ? 'ok' : 'warn'), (matched ? '녹음 매칭됨: ' : '미발견: ') + sc.voice_file_ref));
            }
            const meta = el('div', 'scene-meta');
            const makeBox = (label, text, subText) => {
              const box = el('div', 'scene-box');
              box.appendChild(el('b', '', label));
              box.appendChild(document.createTextNode(String(text || '-')));
              if (subText) {
                box.appendChild(document.createElement('br'));
                box.appendChild(el('span', 'muted-note', '(' + subText + ')'));
              }
              return box;
            };
            meta.append(
              makeBox('사진 슬롯', sc.photo_slot),
              makeBox('모션 계획 (렌더링 X)', sc.motion_plan),
              makeBox('화면 자막', sc.subtitle),
              makeBox('실제 녹음 대사 & 톤', sc.voice_script, sc.voice_direction)
            );
            card.append(top, meta);
            body.appendChild(card);
          });
        }
      } else if (dataTab === 'analysis') {
        const ref = postData.reference_analysis || {};
        const tags = Array.isArray(postData.hashtags) ? postData.hashtags : [];
        body.appendChild(el('div', 'notice-amber', '틱톡 인기순위를 자동 방문하거나 크롤링하지 않습니다. 발신자가 직접 입력한 촬영 주소·URL·스크린샷 분석 결과만 표시합니다.'));
        body.appendChild(makeCard('발신자 촬영 주소 및 원출처', [
          makeLabeledParagraph([
            ['직접 촬영 주소', getShootingAddress() || postData.shooting_address || '-'],
            ['참고 URL', ref.source_url],
            ['원출처·권리 메모', ref.source_attribution]
          ])
        ]));
        body.appendChild(makeCard('구조 분석', [
          makeLabeledParagraph([
            ['0~3초 훅', ref.hook_pattern],
            ['리텐션', ref.retention_pattern],
            ['CTA', ref.cta_pattern],
            ['촬영자 차별화 포인트', ref.creator_angle]
          ])
        ]));
        const capCard = el('div', 'card');
        const capHead = el('div', 'card-head-row');
        capHead.appendChild(el('h4', '', '캡션 초안 & 해시태그'));
        const copyBtn = el('button', 'action sm ghost', '복사');
        copyBtn.type = 'button';
        copyBtn.addEventListener('click', () => {
          const txt = (postData.caption_draft || '') + (tags.length ? '\n\n' + tags.join(' ') : '');
          if (navigator.clipboard) navigator.clipboard.writeText(txt).then(() => toast('캡션과 해시태그를 복사했습니다.'));
        });
        capHead.appendChild(copyBtn);
        capCard.appendChild(capHead);
        capCard.appendChild(el('p', 'pre-wrap', postData.caption_draft || '-'));
        const tagRow = el('div', 'tags mt-8');
        tags.forEach((t) => tagRow.appendChild(el('span', 'tag ok', t)));
        capCard.appendChild(tagRow);
        body.appendChild(capCard);

        if (signalsList.length) {
          body.appendChild(makeCard('입력 신호 메모', signalsList.map((s) =>
            makeLabeledParagraph([['[' + (s.signal_type || '메모') + ']', s.note]])
          )));
        }
      } else if (dataTab === 'graph') {
        const fin = postData.finance_memo || {};
        body.appendChild(makeCard('핵심 온톨로지 테마', [
          el('p', '', (embeddedGraphDocument && embeddedGraphDocument.core_theme) || postData.project_title || '-')
        ]));
        if (!graphNodes.length) {
          body.appendChild(makeCard('', [el('p', '', '온톨로지 노드 데이터가 없습니다.')]));
        } else {
          graphNodes.forEach((n) => {
            const row = el('div', 'tags');
            (Array.isArray(n.items) ? n.items : []).forEach((it) => row.appendChild(el('span', 'tag', it)));
            body.appendChild(makeCard(n.label || n.id || '노드', [row]));
          });
        }
        body.appendChild(makeCard('재무·운영 메모', [
          makeLabeledParagraph([
            ['목표', fin.goal],
            ['전환 메모', fin.conversion_note],
            ['토큰 모드', fin.token_mode || '절약']
          ])
        ]));
      } else if (dataTab === 'voice') {
        body.appendChild(el('div', 'notice-amber', 'input/voice/ 메타데이터 전용: 음성은 파일명·크기·SHA-256 해시만 목록화합니다. 음성 복제나 외부 전송은 하지 않습니다.'));
        const wrap = el('div', 'table-wrap');
        const tbl = el('table');
        const thead = el('thead');
        const hr = el('tr');
        ['파일명', '크기', 'SHA-256 해시', '수정 시각'].forEach((h) => hr.appendChild(el('th', '', h)));
        thead.appendChild(hr);
        const tbody = el('tbody');
        if (!voiceFiles.length) {
          const tr = el('tr');
          const td = el('td', 'center-empty', 'input/voice/ 폴더에 음성 파일이 없습니다.');
          td.colSpan = 4;
          tr.appendChild(td);
          tbody.appendChild(tr);
        } else {
          voiceFiles.forEach((v) => {
            const tr = el('tr');
            const td1 = el('td');
            td1.appendChild(el('strong', '', v.name || ''));
            tr.append(
              td1,
              el('td', 'mono', formatBytes(v.size_bytes)),
              el('td', 'mono', v.sha256 || ''),
              el('td', 'mono', v.modified_at || '-')
            );
            tbody.appendChild(tr);
          });
        }
        tbl.append(thead, tbody);
        wrap.appendChild(tbl);
        body.appendChild(wrap);
        body.appendChild(el('div', 'notice-red', 'AI 합성 음성을 나중에 사용한다면 본인 음성·명시적 동의·합성 사실 표시를 별도로 확인해야 합니다. 현재 MVP는 실제 녹음 파일 관리만 지원합니다.'));
      }
    } else if (drawerMode === 'legal') {
      const notes = postData.legal_gate_notes || {};
      const count = checkedLegalCount();
      const allOk = count === legalGateDefs.length;
      title.textContent = '법적 게이트 & 검수본 내보내기 (' + count + '/5)';
      sub.textContent = '브라우저 자기확인 5개 항목입니다. 서버 서명·법률 판정이 아니며 콘텐츠 변경 시 초기화됩니다.';
      tabsEl.hidden = true;

      legalGateDefs.forEach((g) => {
        const ok = legalChecks[g.id];
        const row = el('label', 'gate-row' + (ok ? ' ok' : ''));
        const cb = el('input');
        cb.type = 'checkbox';
        cb.checked = ok;
        cb.addEventListener('change', (e) => {
          legalChecks[g.id] = e.target.checked;
          renderOverviewLegalTags();
          updateStats();
          renderDrawerContent();
        });
        const info = el('div');
        info.appendChild(el('strong', '', g.title));
        info.appendChild(el('small', '', notes[g.id] || g.fallback));
        row.append(cb, info);
        body.appendChild(row);
      });

      body.appendChild(el('div', 'notice-amber', 'AI 합성 음성 별도 확인: AI 합성 음성을 나중에 사용한다면 본인 음성·명시적 동의·합성 사실 표시를 별도로 확인해야 합니다. 현재 MVP는 실제 녹음 파일 관리만 지원합니다.'));
      body.appendChild(el('div', 'notice-red', '법적 고지: 클라이언트에서 누구나 변경할 수 있는 자기확인입니다. 서버 서명·법률 판정·무결성 증거가 아니며, 게시 전 운영자가 원본과 권리를 다시 확인해야 합니다.'));

      const revGrid = el('div', 'grid-gap-8 mt-6');
      const nameInp = el('input', 'field-input');
      nameInp.placeholder = '검수자 이름 또는 이니셜';
      nameInp.maxLength = 80;
      nameInp.value = reviewerName;
      nameInp.addEventListener('input', (e) => { reviewerName = e.target.value; });

      const noteTa = el('textarea', 'field-input');
      noteTa.rows = 2;
      noteTa.maxLength = 500;
      noteTa.placeholder = '검수 메모 (예: 본인 촬영 주소 확인, 행인 얼굴 블러 예정)';
      noteTa.value = reviewerNote;
      noteTa.addEventListener('input', (e) => { reviewerNote = e.target.value; });

      revGrid.append(nameInp, noteTa);
      body.appendChild(makeCard('검수자 정보 (선택)', [revGrid]));

      const btnRow = el('div', 'flex-gap-8');
      const b1 = el('button', 'action mint flex-1', allOk ? '검수본 JSON 내보내기' : '검수본 내보내기 (' + (5 - count) + '개 미확인)');
      b1.type = 'button';
      b1.disabled = !allOk;
      b1.addEventListener('click', exportReviewed);

      const b2 = el('button', 'action ghost flex-1', '모바일 변경분 초안 JSON');
      b2.type = 'button';
      b2.addEventListener('click', exportDraft);
      btnRow.append(b1, b2);
      body.appendChild(btnRow);
    } else if (drawerMode === 'settings') {
      title.textContent = 'MVP 안내 · 보안 정책 & 세션 JSON';
      sub.textContent = '외부 전송 차단(CSP connect-src none) · 모바일 변경 내용은 JSON으로 전달합니다.';
      tabsEl.hidden = true;

      const sBtns = el('div', 'flex-gap-8 mt-10');
      const bExp = el('button', 'action sm', '현재 세션 JSON 다운로드');
      bExp.type = 'button';
      bExp.addEventListener('click', exportDraft);
      const bImp = el('button', 'action sm ghost', '세션 JSON 불러오기');
      bImp.type = 'button';
      bImp.addEventListener('click', () => $('#import-session-input').click());
      sBtns.append(bExp, bImp);

      body.appendChild(makeCard('세션 JSON 내보내기 / 불러오기', [
        el('p', '', '모바일에서 입력한 촬영 주소, 과장 인원, 명령 대기열, 법적 게이트 상태를 JSON으로 내려받아 PC 브라우저에서 불러올 수 있습니다.'),
        sBtns
      ]));
      body.appendChild(makeCard('보안 및 권리 원칙 (2026 KISA 기준 반영)', [
        el('p', 'pre-wrap',
          '• 외부 네트워크 전송 원천 차단 (CSP connect-src none, script-src self, style-src self)\n' +
          '• 사진 미리보기는 허용 이미지(JPG/PNG/WebP/GIF/AVIF)만 브라우저 메모리에서 처리 (SVG 차단)\n' +
          '• 특정 지역명·상호를 하드코딩하지 않으며 발신자가 직접 촬영한 주소와 출처를 입력·검수\n' +
          '• input/voice/는 파일명·크기·SHA-256 해시만 목록화 (음성 복제·외부 전송 없음)')
      ]));
      body.appendChild(makeCard('사용 순서', [
        el('p', 'pre-wrap',
          '1. input/에 참고 틱톡 URL·스크린샷, 직접 촬영 사진, 촬영 주소·원출처 메모를 넣습니다.\n' +
          '2. 휴대폰 GPT에서 prompt_stage1.md, prompt_stage2.md 순서로 실행합니다.\n' +
          '3. 2단계 결과 JSON만 input/generated_post.json으로 저장합니다.\n' +
          '4. powershell -NoProfile -ExecutionPolicy Bypass -File .\\run_mvp.ps1 실행\n' +
          '5. output/dashboard.html을 열거나 보안 강화 로컬 서버(serve_local.ps1)로 확인합니다.')
      ]));
    }
  }

  // Fallback artwork binding (no inline onerror handler)
  const artImg = $('#agent-art-img');
  if (artImg) {
    artImg.addEventListener('error', () => {
      artImg.hidden = true;
      const fb = $('#agent-art-fallback');
      if (fb) fb.hidden = false;
    });
  }

  // Prefill shooting address from JSON if provided
  if (postData.shooting_address && typeof postData.shooting_address === 'string') {
    const addrInput = $('#shooting-address');
    if (addrInput) addrInput.value = postData.shooting_address.slice(0, 160);
  }

  $('#send-command').addEventListener('click', () => {
    const value = $('#command-box').value.trim();
    if (!value) { toast('명령을 입력하세요.'); return; }
    addTask(value, 'command', [], getShootingAddress());
    $('#command-box').value = '';
  });

  $('#clear-command').addEventListener('click', () => {
    $('#command-box').value = '';
    $('#command-box').focus();
  });

  $('#brief-send').addEventListener('click', () => {
    const value = $('#brief').value.trim();
    const addr = getShootingAddress();
    if (!value && !attachedPhotos.length && !addr) {
      toast('촬영 주소, 사진 또는 글을 먼저 입력해 주세요.');
      return;
    }
    addTask(value || (attachedPhotos.length ? ('사진 ' + attachedPhotos.length + '장 검토 요청') : '촬영 주소 기록'), 'brief', attachedPhotos.slice(), addr);
    $('#brief').value = '';
  });

  $('#asset-input').addEventListener('change', (event) => {
    const rawFiles = Array.from(event.target.files || []).slice(0, 20);
    const validFiles = rawFiles.filter((f) => ALLOWED_IMAGE_MIMES.has(f.type) && f.size > 0 && f.size <= MAX_IMAGE_BYTES);
    if (rawFiles.length && validFiles.length < rawFiles.length) {
      toast('허용 이미지(JPG/PNG/WebP/GIF/AVIF, 25MB 이하)만 미리봅니다. SVG 등 실행 가능 형식은 차단됩니다.');
    }
    invalidateLegalChecks('사진 변경');
    attachedPhotos = validFiles.map((f) => ({ name: String(f.name || '').slice(0, 120), size_bytes: Number(f.size) || 0 }));
    updateStats();
    if (!validFiles.length) return;
    if (assetUrl) URL.revokeObjectURL(assetUrl);
    assetUrl = URL.createObjectURL(validFiles[0]);
    $('#asset-preview').src = assetUrl;
    $('#asset-preview').hidden = false;
    $('#drop-copy').hidden = true;
    toast('사진 ' + validFiles.length + '장을 브라우저 메모리에서 미리봅니다.');
  });

  $('#shooting-address').addEventListener('input', () => invalidateLegalChecks('촬영 장소 변경'));
  $('#brief').addEventListener('input', () => invalidateLegalChecks('기획 내용 변경'));

  $('#btn-open-plan').addEventListener('click', () => openDrawer('data'));
  $('#btn-open-legal').addEventListener('click', () => openDrawer('legal'));
  $('#btn-legal-detail').addEventListener('click', () => openDrawer('legal'));
  $('#btn-export-reviewed').addEventListener('click', exportReviewed);
  $('#btn-export-draft').addEventListener('click', exportDraft);
  $('#drawer-close').addEventListener('click', closeDrawer);
  $('#drawer-backdrop').addEventListener('click', closeDrawer);
  document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && drawerMode) closeDrawer(); });

  document.querySelectorAll('.nav-btn').forEach((btn) => btn.addEventListener('click', () => {
    const key = btn.dataset.nav;
    setActiveNav(key);
    if (key === 'teams') { closeDrawer(); $('#panel-teams').scrollIntoView({ behavior: 'smooth', inline: 'center', block: 'nearest' }); }
    else if (key === 'command') { closeDrawer(); $('#panel-command').scrollIntoView({ behavior: 'smooth', inline: 'center', block: 'nearest' }); $('#command-box').focus(); }
    else if (key === 'data') { openDrawer('data'); }
    else if (key === 'legal') { openDrawer('legal'); }
    else if (key === 'settings') { openDrawer('settings'); }
  }));

  $('#import-session-input').addEventListener('change', (e) => {
    const file = e.target.files && e.target.files[0];
    if (!file) return;
    if (file.size > MAX_JSON_BYTES) {
      toast('세션 JSON은 2MB 이하 파일만 불러올 수 있습니다.');
      e.target.value = '';
      return;
    }
    const reader = new FileReader();
    reader.onload = () => {
      try {
        const parsed = JSON.parse(String(reader.result || '{}'));
        if (!parsed || typeof parsed !== 'object' || Array.isArray(parsed)) throw new Error('invalid');
        legalGateDefs.forEach((g) => { legalChecks[g.id] = false; });
        contentRevision += 1;
        if (typeof parsed.sender_shooting_address === 'string') {
          const addrInput = $('#shooting-address');
          if (addrInput) addrInput.value = parsed.sender_shooting_address.slice(0, 160);
        }
        if (parsed.team_activation && Array.isArray(parsed.team_activation.teams)) {
          parsed.team_activation.teams.forEach((item) => {
            if (!item || typeof item !== 'object') return;
            const t = teams.find((x) => x.id === item.id);
            if (t && item.active_managers != null) t.count = clampCount(item.active_managers, t.count);
          });
        }
        // Imported files are untrusted. Legal confirmations are never restored without a server signature.
        if (parsed.reviewer && typeof parsed.reviewer === 'object') {
          reviewerName = typeof parsed.reviewer.name === 'string' ? parsed.reviewer.name.slice(0, 80) : '';
          reviewerNote = typeof parsed.reviewer.note === 'string' ? parsed.reviewer.note.slice(0, 500) : '';
        }
        if (Array.isArray(parsed.command_queue)) {
          tasks = parsed.command_queue.slice(0, 20).map((q) => {
            const safeQ = (q && typeof q === 'object') ? q : {};
            const t = teams.find((x) => x.id === safeQ.team_id) || teams[0];
            const safePhotos = Array.isArray(safeQ.attached_photos_metadata)
              ? safeQ.attached_photos_metadata.slice(0, 20).map((p) => ({ name: String(p && p.name || '').slice(0, 120), size_bytes: Math.max(0, Number(p && p.size_bytes) || 0) }))
              : [];
            return {
              teamId: t.id,
              team: t.name,
              icon: t.icon,
              activeCount: clampCount(safeQ.active_managers_snapshot, t.count),
              shootingAddress: typeof safeQ.shooting_address === 'string' ? safeQ.shooting_address.slice(0, 160) : '',
              message: typeof safeQ.message === 'string' ? safeQ.message.slice(0, 1000) : '',
              source: typeof safeQ.source === 'string' ? safeQ.source.slice(0, 30) : 'import',
              photos: safePhotos,
              time: typeof safeQ.time === 'string' ? safeQ.time.slice(0, 30) : ''
            };
          });
        }
        renderTeams();
        selectTeam(selected);
        renderQueue();
        renderOverviewLegalTags();
        updateStats();
        if (drawerMode) renderDrawerContent();
        toast('세션을 불러왔습니다. 법적 확인은 보안을 위해 초기화되었습니다.');
      } catch (_) {
        toast('유효한 JSON 파일이 아닙니다.');
      }
    };
    reader.readAsText(file, 'utf-8');
    e.target.value = '';
  });

  window.addEventListener('beforeunload', () => { if (assetUrl) URL.revokeObjectURL(assetUrl); });
  renderTeams();
  selectTeam(0);
  renderQueue();
  renderOverviewLegalTags();
  updateStats();
})();
