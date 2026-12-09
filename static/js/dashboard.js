/* local-to-global-previs — dashboard logic.
 *
 * Security rule: every string that originates from the user or an agent is
 * written with textContent (or a text node). innerHTML is never used for data,
 * which keeps the dashboard XSS-safe even if a report contains HTML.
 */
(function () {
  "use strict";

  const $ = (selector, root) => (root || document).querySelector(selector);
  const $$ = (selector, root) => Array.from((root || document).querySelectorAll(selector));
  const STAGES = ["discovery", "video", "writer", "finance", "legal_security"];
  const NUMBER = new Intl.NumberFormat("en-US");

  const state = { file: null, data: null, objectUrl: null, timer: null, stageIndex: 0 };

  const els = {
    form: $("#analyze-form"),
    input: $("#photo-input"),
    dropzone: $("#dropzone"),
    dropInner: $("#dropzone-inner"),
    previewWrap: $("#preview-wrap"),
    preview: $("#preview"),
    memo: $("#memo"),
    memoCount: $("#memo-count"),
    error: $("#error-box"),
    submit: $("#submit-btn"),
    submitLabel: $(".primary-label"),
    spinner: $("#spinner"),
    stepper: $("#stepper"),
    empty: $("#empty-state"),
    workspace: $("#workspace"),
    title: $("#result-title"),
    meta: $("#result-meta"),
    eyebrow: $("#result-eyebrow"),
    downloadMd: $("#download-md"),
    downloadJson: $("#download-json"),
    deleteSession: $("#delete-session"),
    tabs: $$(".tab"),
    panels: $$(".tab-panel"),
  };

  /* ------------------------------------------------------------- helpers */
  function node(tag, className, text) {
    const el = document.createElement(tag);
    if (className) el.className = className;
    if (text !== undefined && text !== null) el.textContent = String(text);
    return el;
  }

  function clean(value) {
    return value === undefined || value === null || value === "" ? "—" : String(value);
  }

  function table(headers, rows, options) {
    const opts = options || {};
    const wrap = node("div", "table-wrap");
    const t = document.createElement("table");
    const thead = document.createElement("thead");
    const headRow = document.createElement("tr");
    headers.forEach((h) => headRow.appendChild(node("th", "", h)));
    thead.appendChild(headRow);
    t.appendChild(thead);

    const tbody = document.createElement("tbody");
    rows.forEach((row) => {
      const tr = document.createElement("tr");
      row.forEach((cell, index) => {
        const td = document.createElement("td");
        if (cell instanceof Node) {
          td.appendChild(cell);
        } else {
          td.textContent = clean(cell);
        }
        if (opts.mono && opts.mono.indexOf(index) !== -1) td.classList.add("mono");
        tr.appendChild(td);
      });
      tbody.appendChild(tr);
    });
    t.appendChild(tbody);
    wrap.appendChild(t);
    return wrap;
  }

  function listBlock(items) {
    const ul = node("ul", "clean");
    (items || []).forEach((item) => ul.appendChild(node("li", "", item)));
    return ul;
  }

  function kv(rows) {
    const box = node("div", "kv");
    rows.forEach((pair) => {
      box.appendChild(node("div", "", pair[0]));
      box.appendChild(node("div", "", clean(pair[1])));
    });
    return box;
  }

  function pill(status) {
    const map = { pass: "pass", partial: "partial", fail: "fail" };
    return node("span", "pill " + (map[status] || "review"), status);
  }

  function block(title, note, children) {
    const wrap = node("div", "block");
    const head = node("div", "block-head");
    head.appendChild(node("h3", "", title));
    if (note) head.appendChild(node("span", "note", note));
    wrap.appendChild(head);
    (Array.isArray(children) ? children : [children]).forEach((child) => {
      if (child) wrap.appendChild(child);
    });
    return wrap;
  }

  function summaryBlock(ko, en) {
    const wrap = node("div", "summary");
    if (ko) wrap.appendChild(node("p", "ko", ko));
    if (en) wrap.appendChild(node("p", "en", en));
    return wrap;
  }

  function stats(items) {
    const grid = node("div", "cards");
    items.forEach((item) => {
      const card = node("div", "stat");
      card.appendChild(node("span", "k", item[0]));
      const v = node("span", "v");
      if (item[2]) {
        v.appendChild(document.createTextNode(String(item[1])));
        v.appendChild(node("small", "", " " + item[2]));
      } else {
        v.textContent = String(item[1]);
      }
      card.appendChild(v);
      grid.appendChild(card);
    });
    return grid;
  }

  /* --------------------------------------------------------- file preview */
  function setFile(file) {
    hideError();
    if (!file) return;
    const ext = (file.name.split(".").pop() || "").toLowerCase();
    if (["jpg", "jpeg", "png", "webp"].indexOf(ext) === -1) {
      showError("unsupported_extension", "JPG · PNG · WEBP 사진만 올릴 수 있습니다.");
      state.file = null;
      return;
    }
    const limitMb = Number(els.input.dataset.maxMb || window.PREVIS_MAX_MB || 8);
    if (file.size > limitMb * 1024 * 1024) {
      showError("file_too_large", "사진이 " + limitMb + "MB를 넘습니다.");
      state.file = null;
      return;
    }
    state.file = file;
    if (state.objectUrl) URL.revokeObjectURL(state.objectUrl);
    state.objectUrl = URL.createObjectURL(file);
    els.preview.src = state.objectUrl;
    els.previewWrap.hidden = false;
    els.dropInner.hidden = true;
  }

  /* ------------------------------------------------------------- errors */
  function showError(code, message) {
    els.error.hidden = false;
    els.error.replaceChildren();
    els.error.appendChild(node("strong", "", code || "ERROR"));
    els.error.appendChild(document.createTextNode(message || "요청을 처리하지 못했습니다."));
  }

  function hideError() {
    els.error.hidden = true;
    els.error.replaceChildren();
  }

  /* ------------------------------------------------------------ stepper */
  function resetStepper() {
    clearInterval(state.timer);
    state.timer = null;
    state.stageIndex = 0;
    $$("li", els.stepper).forEach((li) => {
      li.classList.remove("is-running", "is-done", "is-error");
      const ms = $(".stage-ms", li);
      if (ms) ms.textContent = "";
    });
  }

  function startStepper() {
    resetStepper();
    const items = $$("li", els.stepper);
    items[0].classList.add("is-running");
    state.timer = setInterval(() => {
      const current = items[state.stageIndex];
      if (!current) {
        clearInterval(state.timer);
        return;
      }
      current.classList.remove("is-running");
      current.classList.add("is-done");
      state.stageIndex += 1;
      if (items[state.stageIndex]) items[state.stageIndex].classList.add("is-running");
      else clearInterval(state.timer);
    }, 320);
  }

  function finishStepper(runs) {
    clearInterval(state.timer);
    state.timer = null;
    const byAgent = {};
    (runs || []).forEach((run) => {
      byAgent[run.agent] = run;
    });
    $$("li", els.stepper).forEach((li) => {
      li.classList.remove("is-running");
      li.classList.add("is-done");
      const run = byAgent[li.dataset.stage];
      const ms = $(".stage-ms", li);
      if (ms) ms.textContent = run ? run.duration_ms + "ms" : "";
    });
  }

  function failStepper() {
    clearInterval(state.timer);
    state.timer = null;
    const items = $$("li", els.stepper);
    items.forEach((li) => li.classList.remove("is-running"));
    if (items[state.stageIndex]) items[state.stageIndex].classList.add("is-error");
  }

  function setLoading(loading) {
    els.submit.disabled = loading;
    els.spinner.hidden = !loading;
    els.submitLabel.textContent = loading ? "에이전트 실행 중…" : "프리비즈 생성";
  }

  /* ------------------------------------------------------------- render */
  function render(data) {
    const report = data.report;
    const d = report.discovery;
    const meta = report.meta;

    els.eyebrow.textContent = "PREVIS REPORT · " + clean(data.report_id).toUpperCase();
    els.title.textContent = d.scene_category_ko + " · " + d.scene_category.replace(/_/g, " ");
    els.meta.textContent =
      meta.markets.map((m) => m.code || m).join(" · ") +
      "  /  " + meta.purpose +
      "  /  " + meta.total_ms + "ms" +
      (meta.cache_hit ? "  /  cache hit" : "") +
      "  /  " + new Date(meta.created_at).toLocaleString("ko-KR");

    els.downloadMd.href = data.markdown_url + "?download=1";
    els.downloadJson.href = data.json_url + "?download=1";

    renderOverview(report);
    renderDirection(report);
    renderStory(report);
    renderRevenue(report);
    renderLegal(report);

    els.empty.hidden = true;
    els.workspace.hidden = false;
    switchTab("overview");
    if (window.matchMedia("(max-width: 1080px)").matches) {
      els.workspace.scrollIntoView({ behavior: "smooth", block: "start" });
    }
  }

  function panelFor(name) {
    return $('.tab-panel[data-panel="' + name + '"]');
  }

  function renderOverview(report) {
    const d = report.discovery;
    const input = report.meta.input;
    const host = panelFor("overview");
    host.replaceChildren();

    host.appendChild(summaryBlock(d.summary_ko, d.summary_en));
    host.appendChild(
      stats([
        ["category", d.scene_category_ko, d.category_confidence.toFixed(2) + " conf"],
        ["narrative load", d.narrative_load],
        ["runtime", d.suggested_runtime_range[0] + "–" + d.suggested_runtime_range[1], "sec"],
        ["hook window", d.hook_window_sec, "sec"],
        ["keywords", d.global_curiosity_keywords.length],
        ["markets", report.meta.markets.map((m) => m.code || m).join(" ")],
      ])
    );

    host.appendChild(
      block("온톨로지", "agent 01", [
        kv([
          ["core object", d.ontology.core_object],
          ["cultural point", d.ontology.cultural_point],
          ["tension", d.ontology.tension],
          ["payoff", d.ontology.payoff],
          ["universal emotion", d.ontology.universal_emotion],
          ["localisation bridge", d.ontology.localisation_bridge],
          ["scene read", d.scene_read],
        ]),
      ])
    );

    host.appendChild(
      block("0.3초 오프닝 타임라인", d.hook_window_sec + "s", [
        table(
          ["t", "visual stimulus", "emotion", "curiosity", "transition"],
          d.hook_timeline.map((b) => [
            b.t_start.toFixed(1) + "–" + b.t_end.toFixed(1) + "s",
            b.visual_stimulus,
            b.emotion_shift,
            b.curiosity_trigger,
            b.transition,
          ]),
          { mono: [0] }
        ),
      ])
    );

    host.appendChild(
      block("레퍼런스 구조 (구조만 차용)", d.reference_patterns.map((p) => p.view_band).join(" / "), [
        table(
          ["pattern", "borrowed element", "why it travels", "guardrail"],
          d.reference_patterns.map((p) => [p.name, p.borrowed_element, p.why_it_travels, p.guardrail])
        ),
      ])
    );

    host.appendChild(
      block("글로벌 호기심 키워드", "PH · TW · EU", [
        table(
          ["market", "keyword", "search intent", "capture hint"],
          d.global_curiosity_keywords.map((k) => [k.market, k.keyword, k.search_intent, k.capture_hint]),
          { mono: [0] }
        ),
      ])
    );

    if (d.ip_flags && d.ip_flags.length) {
      host.appendChild(block("IP 경고 — 촬영 전 제거", "idol / celebrity", [listBlock(d.ip_flags)]));
    }

    host.appendChild(
      block("입력 신호", "photo + memo", [
        kv([
          ["frame", input.photo.width + "×" + input.photo.height + " (" + input.photo.orientation + ")"],
          ["light", input.photo.light_profile],
          ["palette", input.photo.color_names.join(", ")],
          ["composition", input.photo.composition_hint],
          ["memo", input.memo_chars + " chars · " + input.memo_words + " words · " + input.memo_language],
          ["masked entities", input.masked_entities.length ? input.masked_entities.join(", ") : "none detected"],
          ["memo (masked)", input.memo_masked],
        ]),
      ])
    );
  }

  function renderDirection(report) {
    const v = report.video;
    const host = panelFor("direction");
    host.replaceChildren();

    host.appendChild(summaryBlock(v.summary_ko, v.summary_en));
    host.appendChild(
      stats([
        ["runtime", v.total_runtime_sec, "sec"],
        ["cuts", v.cuts.length],
        ["beat sync", v.beat_sync_bpm, "bpm"],
        ["aspect", v.aspect_ratio],
        ["fps", v.fps],
      ])
    );
    host.appendChild(block("러닝타임 근거", "agent 02", [node("p", "mono-line", v.runtime_rationale)]));

    host.appendChild(
      block("컷별 연출 시트", v.cuts.length + " cuts", [
        table(
          ["#", "time", "dur", "shot", "camera", "angle / composition", "action", "transition", "audio", "on-screen"],
          v.cuts.map((c) => [
            c.cut_no,
            c.t_start.toFixed(1) + "–" + c.t_end.toFixed(1),
            c.duration_sec.toFixed(1) + "s",
            c.shot_size,
            c.camera_move,
            c.angle_composition,
            c.subject_action,
            c.transition,
            c.audio_sfx,
            c.on_screen_text,
          ]),
          { mono: [0, 1, 2] }
        ),
      ])
    );

    host.appendChild(block("편집 리듬", "beat map", [listBlock(v.editing_rhythm_map)]));
    host.appendChild(block("카메라 문법", null, [listBlock(v.camera_grammar)]));
    host.appendChild(
      block("최소 장비", null, [node("p", "mono-line", v.equipment_min.join(" · "))])
    );
    host.appendChild(block("촬영 체크리스트", null, [listBlock(v.shooting_checklist)]));
  }

  function renderStory(report) {
    const w = report.writer;
    const host = panelFor("story");
    host.replaceChildren();

    host.appendChild(summaryBlock(w.summary_ko, w.summary_en));
    host.appendChild(kv([["logline", w.logline], ["story core", w.story_core]]));

    const cards = node("div", "panel-grid");
    w.webtoon_panels.forEach((p) => {
      const card = node("div", "panel-card");
      const head = node("header");
      head.appendChild(node("span", "idx", "CUT " + p.panel_index));
      head.appendChild(node("span", "layout", p.layout));
      card.appendChild(head);
      card.appendChild(node("p", "line", p.dialogue || "—"));
      card.appendChild(node("p", "vis", p.visual_description));
      card.appendChild(node("p", "sub", p.subtitle_en));
      card.appendChild(node("p", "sub", "NAR: " + p.narration));
      card.appendChild(node("p", "sfx", "SFX · " + p.sound_fx));
      cards.appendChild(card);
    });
    host.appendChild(block("4컷 웹툰", "panels", [cards]));

    host.appendChild(
      block("숏폼 프리비즈 스크립트", "timecoded", [
        table(
          ["beat", "time", "voice-over", "caption", "localised"],
          w.shortform_script.map((b) => [
            b.beat,
            b.t_start.toFixed(1) + "–" + b.t_end.toFixed(1),
            b.voiceover,
            b.on_screen_caption,
            Object.keys(b.localized_lines)
              .map((k) => k + ": " + b.localized_lines[k])
              .join(" · "),
          ]),
          { mono: [0, 1] }
        ),
      ])
    );

    host.appendChild(
      block("시장별 로컬라이제이션", null, [
        kv(Object.keys(w.localisation_notes).map((k) => [k, w.localisation_notes[k].join(" ")])),
      ])
    );

    host.appendChild(
      block("감정 아크", null, [node("p", "mono-line", w.emotional_arc.join("  →  "))])
    );
    host.appendChild(block("연속성 노트", null, [listBlock(w.continuity_notes)]));
    host.appendChild(block("쓰지 말 것", "compliance", [listBlock(w.do_not_say)]));
  }

  function renderRevenue(report) {
    const f = report.finance;
    const host = panelFor("revenue");
    host.replaceChildren();

    host.appendChild(summaryBlock(f.summary_ko, f.summary_en));
    host.appendChild(kv([["hook point", f.hook_point], ["wow point", f.wow_point]]));

    host.appendChild(
      block("OSMU 재가공", f.osmu.length + " channels", [
        table(
          ["channel", "format", "asset", "spec", "reuse", "effort", "reach"],
          f.osmu.map((s) => [s.channel, s.format, s.asset, s.spec, s.reuse_of, s.effort, s.reach_score + "/5"]),
          { mono: [5, 6] }
        ),
      ])
    );

    host.appendChild(
      block("수익화 지점", "planning estimates", [
        table(
          ["point", "mechanism", "est. band (USD)", "requirement", "risk"],
          f.monetization.map((m) => [m.point, m.mechanism, m.est_revenue_band_usd, m.requirement, m.risk])
        ),
      ])
    );

    host.appendChild(
      block("토큰 절감 전략", null, [
        table(
          ["technique", "where", "savings", "implementation"],
          f.token_strategy.map((t) => [t.technique, t.applied_where, t.est_savings_pct + "%", t.implementation]),
          { mono: [2] }
        ),
      ])
    );

    const l = f.token_ledger;
    host.appendChild(
      block("토큰 원장", "measured", [
        kv([
          ["input tokens", NUMBER.format(l.measured_input_tokens || 0)],
          ["output tokens", NUMBER.format(l.measured_output_tokens || 0)],
          ["context chars saved", NUMBER.format(l.context_chars_saved || 0)],
          ["actual cost", "$" + Number(l.actual_cost_usd || 0).toFixed(4)],
          ["hosted-model equivalent", "$" + Number(l.hypothetical_cost_usd || 0).toFixed(4)],
          ["cache policy", l.cache_policy],
        ]),
      ])
    );

    host.appendChild(block("우선 실행", "next", [listBlock(f.priority_actions)]));
  }

  function renderLegal(report) {
    const ls = report.legal_security;
    const host = panelFor("legal");
    host.replaceChildren();

    host.appendChild(summaryBlock(ls.summary_ko, ls.summary_en));

    host.appendChild(
      block("보안 통제", "live evidence", [
        table(
          ["control", "status", "evidence", "residual risk"],
          ls.security_checks.map((c) => [c.control, pill(c.status), c.evidence, c.residual_risk])
        ),
      ])
    );

    host.appendChild(block("PII 처리", "masking", [listBlock(ls.pii_masking_report)]));

    host.appendChild(
      block("법률 체크리스트", ls.legal_checklist.length + " items", [
        table(
          ["area", "item", "scope", "status", "action"],
          ls.legal_checklist.map((i) => [i.area, i.item, i.scope, pill(i.status), i.action])
        ),
      ])
    );

    const marketRows = Object.keys(ls.market_compliance).map((k) => [k, ls.market_compliance[k].join(" · ")]);
    host.appendChild(block("시장별 컴플라이언스", null, [kv(marketRows)]));

    const gate = node("div", "gate");
    ls.pre_publish_gate.forEach((line) => gate.appendChild(node("p", "", line)));
    host.appendChild(block("공개 전 게이트", "순서대로", [gate]));

    host.appendChild(node("p", "disclaimer", ls.disclaimer));
  }

  /* ---------------------------------------------------------------- tabs */
  function switchTab(name) {
    els.tabs.forEach((tab) => tab.classList.toggle("is-active", tab.dataset.tab === name));
    els.panels.forEach((panel) => panel.classList.toggle("is-active", panel.dataset.panel === name));
  }

  els.tabs.forEach((tab) => {
    tab.addEventListener("click", () => switchTab(tab.dataset.tab));
  });

  /* --------------------------------------------------------------- events */
  function clearResult() {
    state.data = null;
    els.workspace.hidden = true;
    els.empty.hidden = false;
    resetStepper();
    hideError();
  }

  function resetForm() {
    els.form.reset();
    state.file = null;
    if (state.objectUrl) URL.revokeObjectURL(state.objectUrl);
    state.objectUrl = null;
    els.preview.removeAttribute("src");
    els.previewWrap.hidden = true;
    els.dropInner.hidden = false;
    els.memoCount.textContent = "0";
    els.memoCount.classList.remove("is-near");
  }

  els.input.addEventListener("change", () => {
    if (els.input.files && els.input.files[0]) setFile(els.input.files[0]);
  });

  ["dragenter", "dragover"].forEach((eventName) => {
    els.dropzone.addEventListener(eventName, (event) => {
      event.preventDefault();
      els.dropzone.classList.add("is-drag");
    });
  });

  ["dragleave", "drop"].forEach((eventName) => {
    els.dropzone.addEventListener(eventName, (event) => {
      event.preventDefault();
      els.dropzone.classList.remove("is-drag");
    });
  });

  els.dropzone.addEventListener("drop", (event) => {
    const files = event.dataTransfer && event.dataTransfer.files;
    if (files && files[0]) setFile(files[0]);
  });

  els.memo.addEventListener("input", () => {
    const length = els.memo.value.length;
    els.memoCount.textContent = String(length);
    els.memoCount.classList.toggle("is-near", length > 520);
  });

  els.form.addEventListener("submit", async (event) => {
    event.preventDefault();
    hideError();

    if (!state.file) {
      showError("missing_photo", "사진을 먼저 선택해 주세요.");
      return;
    }
    const memo = els.memo.value.trim();
    if (memo.length < 2) {
      showError("memo_too_short", "상황 메모를 두 글자 이상 적어 주세요.");
      return;
    }
    const markets = $$('input[name="market"]:checked').map((input) => input.value);
    if (!markets.length) {
      showError("missing_market", "타깃 시장을 하나 이상 선택해 주세요.");
      return;
    }

    const form = new FormData();
    form.append("photo", state.file, state.file.name);
    form.append("memo", memo);
    form.append("markets", markets.join(","));
    form.append("purpose", $("#purpose").value);

    setLoading(true);
    startStepper();

    try {
      const response = await fetch("/api/analyze", { method: "POST", body: form });
      let body = null;
      try {
        body = await response.json();
      } catch (parseError) {
        body = null;
      }
      if (!response.ok || !body || body.ok !== true) {
        const detail = body && body.error ? body.error : { code: "http_" + response.status, message: "서버가 요청을 처리하지 못했습니다." };
        throw new Error(detail.code + "|" + detail.message);
      }
      state.data = body;
      finishStepper(body.report.meta.runs);
      render(body);
    } catch (error) {
      const parts = String(error.message || error).split("|");
      showError(parts[0], parts[1] || parts[0]);
      failStepper();
    } finally {
      setLoading(false);
    }
  });

  els.deleteSession.addEventListener("click", async () => {
    if (!state.data || !state.data.session_id) return;
    const confirmed = window.confirm("이 세션의 사진과 리포트를 지금 삭제할까요?");
    if (!confirmed) return;
    try {
      const response = await fetch("/api/session/" + encodeURIComponent(state.data.session_id), { method: "DELETE" });
      if (!response.ok && response.status !== 404) throw new Error("삭제하지 못했습니다.");
      clearResult();
      resetForm();
    } catch (error) {
      showError("delete_failed", "세션을 삭제하지 못했습니다. 잠시 후 다시 시도해 주세요.");
    }
  });

  $("#download-md").addEventListener("click", (event) => {
    if (!state.data) event.preventDefault();
  });

  window.addEventListener("beforeunload", () => {
    if (state.objectUrl) URL.revokeObjectURL(state.objectUrl);
  });
})();
