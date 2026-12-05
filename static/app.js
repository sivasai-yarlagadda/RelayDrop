(function () {
  "use strict";

  function safeStoreGet(store, key, fallback) {
    try { return store.getItem(key) || fallback; } catch { return fallback; }
  }
  function safeStoreSet(store, key, val) {
    try { store.setItem(key, val); } catch {}
  }
  function safeStoreRemove(store, key) {
    try { store.removeItem(key); } catch {}
  }

  const state = {
    info: null,
    quickFiles: [],
    officeFiles: [],
    reviewerPin: safeStoreGet(window.sessionStorage, "relaydrop_pin", ""),
    reviewerName: safeStoreGet(window.sessionStorage, "relaydrop_reviewer", "Reviewer"),
    adminToken: safeStoreGet(window.sessionStorage, "relaydrop_admin_token", ""),
    adminUser: safeStoreGet(window.sessionStorage, "relaydrop_admin_user", "admin"),
    appMode: "office",
    pickedMode: "office",
  };

  function $(id) { return document.getElementById(id); }

  function showToast(msg) {
    const el = $("toast");
    el.textContent = msg;
    el.classList.add("show");
    clearTimeout(el._timer);
    el._timer = setTimeout(() => el.classList.remove("show"), 3200);
  }

  function esc(str) {
    return String(str || "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function fmtBytes(b) {
    if (b < 1024) return b + " B";
    if (b < 1024 * 1024) return (b / 1024).toFixed(1) + " KB";
    return (b / (1024 * 1024)).toFixed(2) + " MB";
  }

  function getExt(name) {
    const parts = String(name || "").split(".");
    return parts.length > 1 ? parts.pop().slice(0, 5) : "FILE";
  }

  function fmtDate(iso) {
    if (!iso) return "-";
    try { return new Date(iso).toLocaleString(); } catch { return iso; }
  }

  function badgeClass(status) {
    return "badge badge-" + String(status || "").replace(/\s+/g, "-");
  }

  function copyText(text, label) {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(() => showToast(label || "Copied!")).catch(() => showToast(text));
    } else {
      const ta = document.createElement("textarea");
      ta.value = text;
      document.body.appendChild(ta);
      ta.select();
      document.execCommand("copy");
      document.body.removeChild(ta);
      showToast(label || "Copied!");
    }
  }

  // ---------- THEME TOGGLE ----------
  function applyTheme(theme) {
    document.documentElement.setAttribute("data-theme", theme);
    safeStoreSet(window.localStorage, "relaydrop_theme", theme);
    const icon = $("themeIcon");
    if (icon) {
      icon.innerHTML =
        theme === "dark"
          ? '<circle cx="12" cy="12" r="5"/><line x1="12" y1="1" x2="12" y2="3"/><line x1="12" y1="21" x2="12" y2="23"/><line x1="4.22" y1="4.22" x2="5.64" y2="5.64"/><line x1="18.36" y1="18.36" x2="19.78" y2="19.78"/><line x1="1" y1="12" x2="3" y2="12"/><line x1="21" y1="12" x2="23" y2="12"/><line x1="4.22" y1="19.78" x2="5.64" y2="18.36"/><line x1="18.36" y1="5.64" x2="19.78" y2="4.22"/>'
          : '<path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/>';
    }
  }

  const savedTheme = safeStoreGet(window.localStorage, "relaydrop_theme", "") ||
    (window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");
  applyTheme(savedTheme);

  $("themeToggle").addEventListener("click", () => {
    const cur = document.documentElement.getAttribute("data-theme") || "light";
    applyTheme(cur === "dark" ? "light" : "dark");
  });

  function getShareBaseUrl() {
    if (state.info) {
      if (state.info.mdns_active && state.info.local_domain_url) return state.info.local_domain_url;
      if (state.info.interfaces && state.info.interfaces.length > 0) return state.info.interfaces[0].url;
    }
    return window.location.origin;
  }

  // ---------- TABS ----------
  function switchTab(tabName) {
    document.querySelectorAll(".tab-btn").forEach((b) => b.classList.toggle("active", b.dataset.tab === tabName));
    document.querySelectorAll(".panel").forEach((p) => p.classList.toggle("active", p.id === "tab-" + tabName));
    if (tabName === "reviewer" && state.reviewerPin) loadQueue();
    if (tabName === "admin" && state.adminToken) loadAdminTracks();
  }

  document.querySelectorAll(".tab-btn").forEach((btn) => {
    btn.addEventListener("click", () => switchTab(btn.dataset.tab));
  });


  // ---------- HOME / OFFICE MODE & STARTUP SETUP ----------
  function applyAppMode(mode, switchToDefaultTab) {
    const clean = mode === "home" ? "home" : "office";
    state.appMode = clean;
    document.documentElement.setAttribute("data-mode", clean);

    const badge = $("modeBadge");
    if (badge) badge.textContent = clean === "home" ? "Home" : "Office";
    const sub = $("brandSubtitle");
    if (sub) {
      sub.textContent =
        clean === "home"
          ? "Fast Offline Wi-Fi & LAN File Sharing"
          : "Office Document Handoff & Approval Hub";
    }
    const trackSub = $("trackSubtitle");
    if (trackSub) {
      trackSub.innerHTML =
        clean === "home"
          ? "Enter your share code (e.g., <code>QCK-9M4R</code>) to preview or download files."
          : "Enter a Tracking ID (e.g., <code>DOC-7K2P</code> or <code>QCK-9M4R</code>) to download files, preview documents, or submit revisions.";
    }
    document.title =
      clean === "home"
        ? "RelayDrop Home — Local File Sharing"
        : "RelayDrop Office — Document Handoff & Approval";
    const qTab = $("quickTabLabel");
    if (qTab) qTab.textContent = clean === "home" ? "Quick Share" : "Instant Share";
    const qHead = $("quickHeading");
    if (qHead) qHead.textContent = clean === "home" ? "Quick Share" : "Instant Share";
    const qName = $("quickName");
    if (qName) qName.placeholder = clean === "home" ? "e.g., Living Room Laptop" : "e.g., Workstation PC";
    const qNote = $("quickNote");
    if (qNote) qNote.placeholder = clean === "home" ? "e.g., Weekend photos" : "e.g., Meeting slides or archive";

    const nav = $("tabsNav");
    const officeTabBtn = document.querySelector('.tab-btn[data-tab="office"]');
    const reviewerTabBtn = document.querySelector('.tab-btn[data-tab="reviewer"]');

    if (clean === "home") {
      nav.classList.add("home-tabs");
      if (officeTabBtn) officeTabBtn.classList.add("hidden");
      if (reviewerTabBtn) reviewerTabBtn.classList.add("hidden");
      if (switchToDefaultTab) switchTab("quick");
    } else {
      nav.classList.remove("home-tabs");
      if (officeTabBtn) officeTabBtn.classList.remove("hidden");
      if (reviewerTabBtn) reviewerTabBtn.classList.remove("hidden");
      if (switchToDefaultTab) switchTab("office");
    }
  }

  function setPickedSetupMode(mode) {
    state.pickedMode = mode === "home" ? "home" : "office";
    $("pickHomeBtn").classList.toggle("selected", state.pickedMode === "home");
    $("pickOfficeBtn").classList.toggle("selected", state.pickedMode === "office");
    // Live theme preview while choosing!
    document.documentElement.setAttribute("data-mode", state.pickedMode);
  }

  function openSetupModal(allowCancel) {
    const info = state.info || {};
    const curDomain = String(info.local_domain || "relaydrop.local").replace(/\.local$/i, "");
    $("setupDomain").value = curDomain;
    $("setupPort").value = String(info.port || 8000);
    $("setupPort").disabled = Boolean(info.in_docker);
    $("setupPort").title = info.in_docker ? "Port is set by Docker (use start_docker.bat or docker-compose.yml)" : "Enter any port 1-65535";
    setPickedSetupMode(info.app_mode || state.appMode || "office");
    $("setupErr").classList.add("hidden");
    $("cancelSetupBtn").classList.toggle("hidden", !allowCancel);
    $("setupOverlay").classList.remove("hidden");
  }

  $("pickHomeBtn").addEventListener("click", () => setPickedSetupMode("home"));
  $("pickOfficeBtn").addEventListener("click", () => setPickedSetupMode("office"));
  $("openSetupBtn").addEventListener("click", () => openSetupModal(true));
  $("cancelSetupBtn").addEventListener("click", () => {
    $("setupOverlay").classList.add("hidden");
    document.documentElement.setAttribute("data-mode", state.appMode);
  });

  $("setupForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const errEl = $("setupErr");
    errEl.classList.add("hidden");
    const btn = $("launchWorkspaceBtn");
    btn.disabled = true;
    btn.textContent = "Launching...";

    const local_domain = $("setupDomain").value.trim() || "relaydrop";
    const port = parseInt($("setupPort").value.trim(), 10);
    if (isNaN(port) || port < 1 || port > 65535) {
      errEl.textContent = "Please enter a valid port number between 1 and 65535.";
      errEl.classList.remove("hidden");
      btn.disabled = false;
      btn.textContent = "Launch Workspace";
      return;
    }

    try {
      const headers = { "Content-Type": "application/json" };
      if (state.adminToken) headers["X-Admin-Token"] = state.adminToken;
      const res = await fetch("/api/setup", {
        method: "POST",
        credentials: "same-origin",
        headers,
        body: JSON.stringify({ app_mode: state.pickedMode, local_domain, port }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || "Could not save setup");

      if (data.restarting && data.redirect_url) {
        const delayMs = (state.info && state.info.in_docker) ? 3500 : 1300;
        showToast("Switching to port " + port + "... Redirecting...");
        setTimeout(() => { window.location.href = data.redirect_url; }, delayMs);
        return;
      }

      $("setupOverlay").classList.add("hidden");
      applyAppMode(data.app_mode, !new URLSearchParams(window.location.search).get("code"));
      await loadInfo(false);
      showToast((data.app_mode === "home" ? "Home" : "Office") + " workspace active (" + data.local_domain + ")");
    } catch (err) {
      errEl.textContent = err.message;
      errEl.classList.remove("hidden");
    } finally {
      btn.disabled = false;
      btn.textContent = "Launch Workspace";
    }
  });

  // ---------- NETWORK INFO ----------
  async function loadInfo(isInitial) {
    try {
      const res = await fetch("/api/info");
      const data = await res.json();
      state.info = data;
      const pills = [];
      if (!data.in_docker && data.local_domain_url) {
        pills.push(
          `<span class="pill" data-copy="${esc(data.local_domain_url)}" title="Click to copy local domain">Local: <strong>${esc(data.local_domain_url)}</strong></span>`
        );
      }
      const wifiList = (data.interfaces || []).filter((i) => i.kind === "wifi");
      const lanList = (data.interfaces || []).filter((i) => i.kind !== "wifi");
      if (wifiList.length) {
        pills.push(
          `<span class="pill" data-copy="${esc(wifiList[0].url)}" title="Click to copy Wi-Fi URL">Wi-Fi: <strong>${esc(wifiList[0].url)}</strong></span>`
        );
      }
      lanList.forEach((iface, idx) => {
        const label = lanList.length > 1 ? `LAN ${idx + 1}` : "LAN";
        pills.push(
          `<span class="pill" data-copy="${esc(iface.url)}" title="Click to copy Ethernet URL">${label}: <strong>${esc(iface.url)}</strong></span>`
        );
      });
      const container = $("networkPills");
      container.innerHTML = pills.join("") || `<span class="pill">${esc(window.location.origin)}</span>`;
      container.querySelectorAll("[data-copy]").forEach((el) => {
        el.addEventListener("click", () => copyText(el.dataset.copy, "Copied URL: " + el.dataset.copy));
      });
      $("quickLimitHint").textContent = `Max upload size: ${data.max_file_size_mb} MB`;
      if (state.adminToken) {
        $("openSetupBtn").classList.remove("hidden");
      } else {
        $("openSetupBtn").classList.add("hidden");
      }
      const compEl = $("companionLink");
      if (compEl) {
        if (data.in_docker && data.companion_label && data.companion_port) {
          const proto = window.location.protocol || "http:";
          const host = window.location.hostname || "localhost";
          compEl.href = `${proto}//${host}:${data.companion_port}`;
          compEl.textContent = `Open ${data.companion_label} (:${data.companion_port}) ↗`;
          compEl.classList.remove("hidden");
        } else {
          compEl.classList.add("hidden");
        }
      }
      const hasUrlCode = Boolean(new URLSearchParams(window.location.search).get("code"));
      applyAppMode(data.app_mode || "office", Boolean(isInitial && !hasUrlCode));
      if (isInitial && data.setup_required && (data.is_host_client || data.in_docker) && !hasUrlCode) {
        openSetupModal(false);
      }
    } catch {
      $("networkPills").innerHTML = `<span class="pill">Offline LAN Ready</span>`;
    }
  }

  // ---------- DROPZONE HELPER ----------
  function setupDropzone(zoneId, inputId, listId, key) {
    const zone = $(zoneId);
    const input = $(inputId);
    const list = $(listId);

    function renderFiles() {
      const files = state[key];
      if (!files.length) { list.innerHTML = ""; return; }
      list.innerHTML = files
        .map(
          (f, idx) =>
            `<li><span class="file-name-wrap"><span class="file-ext">${esc(getExt(f.name))}</span><span><strong>${esc(f.name)}</strong> <small style="color:var(--muted);">(${fmtBytes(f.size)})</small></span></span>` +
            `<button type="button" class="btn btn-secondary btn-sm" data-rm="${idx}">Remove</button></li>`
        )
        .join("");
      list.querySelectorAll("[data-rm]").forEach((btn) => {
        btn.addEventListener("click", () => {
          state[key].splice(Number(btn.dataset.rm), 1);
          renderFiles();
        });
      });
    }

    function addFiles(fileList) {
      for (const f of fileList) state[key].push(f);
      renderFiles();
    }

    zone.addEventListener("click", () => input.click());
    input.addEventListener("change", () => { addFiles(input.files); input.value = ""; });
    zone.addEventListener("dragover", (e) => { e.preventDefault(); zone.classList.add("dragover"); });
    zone.addEventListener("dragleave", () => zone.classList.remove("dragover"));
    zone.addEventListener("drop", (e) => {
      e.preventDefault();
      zone.classList.remove("dragover");
      addFiles(e.dataTransfer.files);
    });

    return renderFiles;
  }

  const renderQuickFiles = setupDropzone("quickDropzone", "quickFiles", "quickFileList", "quickFiles");
  const renderOfficeFiles = setupDropzone("officeDropzone", "officeFiles", "officeFileList", "officeFiles");

  // ---------- UPLOAD RESULT RENDERER ----------
  function renderUploadSuccess(containerId, code, mode) {
    const box = $(containerId);
    const shareUrl = `${getShareBaseUrl()}/?code=${encodeURIComponent(code)}`;
    const ipUrl =
      state.info && state.info.interfaces && state.info.interfaces.length > 0
        ? `${state.info.interfaces[0].url}/?code=${encodeURIComponent(code)}`
        : shareUrl;

    box.classList.remove("hidden");
    box.innerHTML = `
      <div class="qr-wrap">
        <canvas id="${containerId}-qr"></canvas>
        <small>Scan on Wi-Fi</small>
      </div>
      <div style="flex:1;min-width:220px;">
        <span class="badge badge-Approved">${mode === "office" ? "Submitted for Approval" : "Ready to Share"}</span>
        <div class="code-display">${esc(code)}</div>
        <p style="margin:0 0 12px;font-size:13px;color:var(--text-secondary);">
          Share code or direct link: <code>${esc(shareUrl)}</code>
          ${ipUrl !== shareUrl ? `<br/><small style="color:var(--muted);">Direct IP: <code>${esc(ipUrl)}</code></small>` : ""}
        </p>
        <div style="display:flex;gap:8px;flex-wrap:wrap;">
          <button type="button" class="btn btn-primary btn-sm" id="${containerId}-copy-code">Copy Code</button>
          <button type="button" class="btn btn-secondary btn-sm" id="${containerId}-copy-link">Copy Link</button>
          <button type="button" class="btn btn-secondary btn-sm" id="${containerId}-open">Open Tracker</button>
        </div>
      </div>
    `;

    if (window.RelayDropQR) {
      window.RelayDropQR.render($(`${containerId}-qr`), ipUrl, 160);
    }

    $(`${containerId}-copy-code`).addEventListener("click", () => copyText(code, "Copied code: " + code));
    $(`${containerId}-copy-link`).addEventListener("click", () => copyText(shareUrl, "Copied link!"));
    $(`${containerId}-open`).addEventListener("click", () => {
      $("trackCodeInput").value = code;
      switchTab("track");
      lookupCode(code);
    });
  }

  // ---------- QUICK SHARE SUBMIT ----------
  $("quickForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    if (!state.quickFiles.length) return showToast("Please attach at least one file.");
    const btn = $("quickSubmitBtn");
    btn.disabled = true;
    btn.textContent = "Uploading...";
    try {
      const fd = new FormData();
      fd.append("mode", "quick");
      fd.append("name", $("quickName").value);
      fd.append("expiry_hours", $("quickExpiry").value);
      fd.append("allowed_network", $("quickNetwork").value);
      fd.append("note", $("quickNote").value);
      fd.append("one_time", $("quickOneTime").checked ? "true" : "false");
      state.quickFiles.forEach((f) => fd.append("files", f));

      const res = await fetch("/api/upload", { method: "POST", body: fd });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || "Upload failed");

      state.quickFiles = [];
      renderQuickFiles();
      $("quickForm").reset();
      renderUploadSuccess("quickResult", data.code, "quick");
      showToast("Ready! Code: " + data.code);
    } catch (err) {
      showToast(err.message);
    } finally {
      btn.disabled = false;
      btn.textContent = "Upload & Generate Code";
    }
  });

  // ---------- OFFICE HANDOFF SUBMIT ----------
  $("officeForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    if (!state.officeFiles.length) return showToast("Please attach at least one document.");
    const btn = $("officeSubmitBtn");
    btn.disabled = true;
    btn.textContent = "Submitting...";
    try {
      const fd = new FormData();
      fd.append("mode", "office");
      fd.append("name", $("officeName").value);
      fd.append("employee_id", $("officeEmpId").value);
      fd.append("department", $("officeDept").value);
      fd.append("urgency", $("officeUrgency").value);
      fd.append("expiry_hours", $("officeExpiry").value);
      fd.append("allowed_network", $("officeNetwork").value);
      fd.append("note", $("officeNote").value);
      state.officeFiles.forEach((f) => fd.append("files", f));

      const res = await fetch("/api/upload", { method: "POST", body: fd });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || "Submission failed");

      state.officeFiles = [];
      renderOfficeFiles();
      $("officeForm").reset();
      renderUploadSuccess("officeResult", data.code, "office");
      showToast("Submitted! Tracking ID: " + data.code);
    } catch (err) {
      showToast(err.message);
    } finally {
      btn.disabled = false;
      btn.textContent = "Submit for Approval";
    }
  });

  // ---------- TRACK & DOWNLOAD ----------
  async function lookupCode(code) {
    const clean = (code || "").trim().toUpperCase();
    if (!clean) return;
    const card = $("trackResultCard");
    card.classList.remove("hidden");
    card.innerHTML = `<p class="subtext">Looking up ${esc(clean)}...</p>`;

    try {
      const res = await fetch(`/api/track/${encodeURIComponent(clean)}`);
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || "Tracking ID not found");
      renderTrackCard(data.meta);
    } catch (err) {
      card.innerHTML = `<p style="color:var(--danger);font-weight:600;margin:0;">${esc(err.message)}</p>`;
    }
  }

  function renderStepper(meta) {
    if (meta.mode !== "office") return "";
    const st = meta.status;
    const s1 = "done";
    const s2 = st === "Pending" ? "current" : st === "In Review" ? "current" : "done";
    const s3 = st === "Approved" ? "done" : st === "Needs Revision" ? "warn" : "";
    const s3Label = st === "Needs Revision" ? "Needs Revision" : "Approved";
    return `
      <div class="stepper">
        <div class="step-pill ${s1}"><span class="dot">1</span>Submitted (v${meta.current_version})</div>
        <div class="step-pill ${s2}"><span class="dot">2</span>${st === "In Review" ? "In Review" : "Reviewer Queue"}</div>
        <div class="step-pill ${s3}"><span class="dot">3</span>${s3Label}</div>
      </div>`;
  }

  function renderTrackCard(meta) {
    const card = $("trackResultCard");
    const u = meta.uploader || {};
    const versionsHtml = (meta.versions || [])
      .slice()
      .reverse()
      .map((ver) => {
        const filesHtml = (ver.files || [])
          .map((f) => {
            const dlUrl = `/api/download/${encodeURIComponent(meta.code)}/${ver.version}/${encodeURIComponent(f.stored_name)}`;
            const previewUrl = `${dlUrl}?inline=1`;
            return `
              <li>
                <span class="file-name-wrap">
                  <span class="file-ext">${esc(getExt(f.original_name))}</span>
                  <span><strong>${esc(f.original_name)}</strong> <small style="color:var(--muted);">(${fmtBytes(f.size)})</small></span>
                </span>
                <span style="display:flex;gap:6px;flex-shrink:0;">
                  <a class="btn btn-secondary btn-sm" href="${previewUrl}" target="_blank" rel="noopener">Preview</a>
                  <a class="btn btn-primary btn-sm" href="${dlUrl}">Download</a>
                </span>
              </li>`;
          })
          .join("");
        return `
          <div style="margin-bottom:14px;">
            <div style="font-size:13px;font-weight:700;margin-bottom:8px;">
              Version v${ver.version} <small style="color:var(--muted);font-weight:400;">(${fmtDate(ver.uploaded_at)})</small>
            </div>
            <ul class="file-list">${filesHtml}</ul>
          </div>`;
      })
      .join("");

    const historyHtml = (meta.history || [])
      .slice()
      .reverse()
      .map(
        (h) => `
        <div class="timeline-item">
          <span class="${badgeClass(h.status)}">${esc(h.status)}</span>
          <strong>${esc(h.actor)}</strong> — ${esc(h.comment)}
          <small>${fmtDate(h.timestamp)}</small>
        </div>`
      )
      .join("");

    const needsRev = meta.mode === "office" && meta.status === "Needs Revision";
    const revisionBox = needsRev
      ? `
      <div class="revision-alert">
        <h3 style="margin:0 0 6px;font-size:15px;">Upload Revised Version (v${meta.current_version + 1})</h3>
        <p style="margin:0 0 12px;font-size:13.5px;">Reviewer feedback: <strong>${esc(meta.reviewer_comment)}</strong></p>
        <form id="reviseForm">
          <div class="field"><input type="file" id="reviseFiles" multiple required /></div>
          <div class="field"><input type="text" id="reviseNote" placeholder="Short summary of what you updated..." /></div>
          <button type="submit" class="btn btn-warn btn-sm">Upload Revision</button>
        </form>
      </div>`
      : "";

    card.innerHTML = `
      <div class="queue-head">
        <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;">
          <span class="code-display" style="font-size:24px;margin:0;">${esc(meta.code)}</span>
          <span class="${badgeClass(meta.status)}">${esc(meta.status)}</span>
          ${meta.mode === "office" ? `<span class="${badgeClass(meta.urgency)}">${esc(meta.urgency)}</span>` : `<span class="badge badge-Low">Instant Share</span>`}
        </div>
        <button class="btn btn-secondary btn-sm" id="refreshTrackBtn">Refresh Status</button>
      </div>
      <div class="meta-line">
        Submitted by <strong>${esc(u.name || "Guest")}</strong>
        ${u.employee_id ? `(${esc(u.employee_id)})` : ""}
        ${u.department ? ` &bull; Dept: <strong>${esc(u.department)}</strong>` : ""}
        &bull; Downloads: <strong>${meta.download_count || 0}</strong>
        &bull; Expires: ${fmtDate(meta.expires_at)}
        ${meta.one_time ? ` &bull; <strong style="color:var(--danger);">One-time download</strong>` : ""}
      </div>
      ${renderStepper(meta)}
      ${meta.note ? `<p style="font-size:14px;margin:0 0 14px;color:var(--text-secondary);">${esc(meta.note)}</p>` : ""}
      ${versionsHtml}
      ${revisionBox}
      <h3 style="margin:18px 0 8px;font-size:14px;text-transform:uppercase;letter-spacing:0.4px;color:var(--muted);">Activity Timeline</h3>
      <div class="timeline">${historyHtml}</div>
    `;

    $("refreshTrackBtn").addEventListener("click", () => lookupCode(meta.code));

    if (needsRev) {
      $("reviseForm").addEventListener("submit", async (e) => {
        e.preventDefault();
        const files = $("reviseFiles").files;
        if (!files.length) return showToast("Attach revised file(s).");
        const fd = new FormData();
        fd.append("note", $("reviseNote").value);
        for (const f of files) fd.append("files", f);
        try {
          const res = await fetch(`/api/revise/${encodeURIComponent(meta.code)}`, { method: "POST", body: fd });
          const data = await res.json();
          if (!res.ok) throw new Error(data.error || "Revision upload failed");
          showToast(`Uploaded v${data.meta.current_version}! Status reset to Pending.`);
          renderTrackCard(data.meta);
        } catch (err) {
          showToast(err.message);
        }
      });
    }
  }

  $("trackForm").addEventListener("submit", (e) => {
    e.preventDefault();
    lookupCode($("trackCodeInput").value);
  });

  // ---------- REVIEWER QUEUE ----------
  function showReviewerDashboard() {
    $("reviewerGate").classList.add("hidden");
    $("reviewerDashboard").classList.remove("hidden");
    loadQueue();
  }

  $("pinForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const pin = $("pinInput").value.trim();
    const rName = $("reviewerNameInput").value.trim() || "Reviewer";
    try {
      const res = await fetch("/api/reviewer/auth", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ pin }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || "Invalid PIN");
      state.reviewerPin = pin;
      state.reviewerName = rName;
      safeStoreSet(window.sessionStorage, "relaydrop_pin", pin);
      safeStoreSet(window.sessionStorage, "relaydrop_reviewer", rName);
      showReviewerDashboard();
      showToast("Reviewer Queue unlocked");
    } catch (err) {
      showToast(err.message);
    }
  });

  $("lockQueueBtn").addEventListener("click", () => {
    state.reviewerPin = "";
    safeStoreRemove(window.sessionStorage, "relaydrop_pin");
    $("reviewerDashboard").classList.add("hidden");
    $("reviewerGate").classList.remove("hidden");
    $("pinInput").value = "";
  });

  async function loadQueue() {
    if (!state.reviewerPin) return;
    const params = new URLSearchParams({
      mode: $("filterMode").value,
      status: $("filterStatus").value,
      urgency: $("filterUrgency").value,
      q: $("filterSearch").value.trim(),
    });
    try {
      const res = await fetch("/api/reviewer/queue?" + params.toString(), {
        headers: { "X-Reviewer-Pin": state.reviewerPin },
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || "Failed to load queue");

      const c = data.counts || {};
      $("queueStats").innerHTML = `
        <div class="stat-card"><div class="num" style="color:var(--primary);">${c.Pending || 0}</div><div class="lbl">Pending</div></div>
        <div class="stat-card"><div class="num" style="color:var(--purple);">${c["In Review"] || 0}</div><div class="lbl">In Review</div></div>
        <div class="stat-card"><div class="num" style="color:var(--warn);">${c["Needs Revision"] || 0}</div><div class="lbl">Needs Revision</div></div>
        <div class="stat-card"><div class="num" style="color:var(--success);">${c.Approved || 0}</div><div class="lbl">Approved</div></div>
      `;

      const list = $("queueList");
      if (!data.items || !data.items.length) {
        list.innerHTML = `<p class="subtext">No uploads match the current filters.</p>`;
        return;
      }

      list.innerHTML = data.items
        .map((m) => {
          const u = m.uploader || {};
          const latestVer = m.versions[m.versions.length - 1];
          const filesHtml = (latestVer.files || [])
            .map((f) => {
              const dlUrl = `/api/download/${encodeURIComponent(m.code)}/${latestVer.version}/${encodeURIComponent(f.stored_name)}`;
              return `<a class="btn btn-secondary btn-sm" href="${dlUrl}?inline=1" target="_blank" rel="noopener">Preview ${esc(f.original_name)}</a> ` +
                     `<a class="btn btn-secondary btn-sm" href="${dlUrl}">Download</a>`;
            })
            .join(" ");

          return `
            <div class="queue-item" data-code="${esc(m.code)}">
              <div class="queue-head">
                <div style="display:flex;align-items:center;gap:6px;flex-wrap:wrap;">
                  <strong style="font-family:ui-monospace,Consolas,monospace;font-size:15px;">${esc(m.code)}</strong>
                  <span class="${badgeClass(m.status)}">${esc(m.status)}</span>
                  ${m.mode === "office" ? `<span class="${badgeClass(m.urgency)}">${esc(m.urgency)}</span>` : `<span class="badge badge-Low">Instant Share</span>`}
                  <small style="color:var(--muted);">v${m.current_version}</small>
                </div>
                <small style="color:var(--muted);">${fmtDate(m.created_at)}</small>
              </div>
              <div class="meta-line">
                <strong>${esc(u.name || "Guest")}</strong>
                ${u.employee_id ? `(${esc(u.employee_id)})` : ""}
                ${u.department ? ` &bull; ${esc(u.department)}` : ""}
                ${m.note ? ` &bull; "${esc(m.note)}"` : ""}
              </div>
              <div style="display:flex;flex-wrap:wrap;gap:6px;margin-bottom:8px;">${filesHtml}</div>
              ${
                m.mode === "office"
                  ? `
                <div class="review-actions">
                  <input type="text" class="rev-comment" placeholder="Reviewer comment (required for Needs Revision)..." value="${esc(m.reviewer_comment || "")}" />
                  <button class="btn btn-secondary btn-sm" data-act="In Review">In Review</button>
                  <button class="btn btn-success btn-sm" data-act="Approved">Approve</button>
                  <button class="btn btn-warn btn-sm" data-act="Needs Revision">Needs Revision</button>
                  <button class="btn btn-danger btn-sm" data-del="1">Delete</button>
                </div>`
                  : `
                <div class="review-actions">
                  <button class="btn btn-danger btn-sm" data-del="1">Delete</button>
                </div>`
              }
            </div>`;
        })
        .join("");

      list.querySelectorAll(".queue-item").forEach((cardEl) => {
        const code = cardEl.dataset.code;
        cardEl.querySelectorAll("[data-act]").forEach((btn) => {
          btn.addEventListener("click", async () => {
            const status = btn.dataset.act;
            const comment = cardEl.querySelector(".rev-comment")?.value.trim() || "";
            try {
              const r = await fetch(`/api/reviewer/decide/${encodeURIComponent(code)}`, {
                method: "POST",
                headers: {
                  "Content-Type": "application/json",
                  "X-Reviewer-Pin": state.reviewerPin,
                },
                body: JSON.stringify({ status, comment, reviewer_name: state.reviewerName }),
              });
              const d = await r.json();
              if (!r.ok) throw new Error(d.error || "Update failed");
              showToast(`${code} marked as ${status}`);
              loadQueue();
            } catch (err) {
              showToast(err.message);
            }
          });
        });

        const delBtn = cardEl.querySelector("[data-del]");
        if (delBtn) {
          delBtn.addEventListener("click", async () => {
            if (!confirm(`Delete ${code} and all its files from disk?`)) return;
            try {
              const r = await fetch(`/api/reviewer/delete/${encodeURIComponent(code)}`, {
                method: "DELETE",
                headers: { "X-Reviewer-Pin": state.reviewerPin },
              });
              const d = await r.json();
              if (!r.ok) throw new Error(d.error || "Delete failed");
              showToast(`${code} deleted`);
              loadQueue();
            } catch (err) {
              showToast(err.message);
            }
          });
        }
      });
    } catch (err) {
      showToast(err.message);
    }
  }

  $("refreshQueueBtn").addEventListener("click", loadQueue);
  ["filterMode", "filterStatus", "filterUrgency"].forEach((id) => $(id).addEventListener("change", loadQueue));
  $("filterSearch").addEventListener("input", loadQueue);

  $("downloadLogsBtn").addEventListener("click", async () => {
    try {
      const res = await fetch("/api/reviewer/logs", { headers: { "X-Reviewer-Pin": state.reviewerPin } });
      if (!res.ok) throw new Error("Failed to download logs");
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = "activity_log.csv";
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      showToast(err.message);
    }
  });


  // ---------- ADMIN CONSOLE ----------
  function showAdminDashboard() {
    $("adminGate").classList.add("hidden");
    $("adminDashboard").classList.remove("hidden");
    $("adminNewUser").value = state.adminUser || "admin";
    $("openSetupBtn").classList.remove("hidden");
    loadAdminTracks();
  }

  $("adminLoginForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const errEl = $("adminLoginErr");
    errEl.classList.add("hidden");
    const username = $("adminUserInput").value.trim();
    const password = $("adminPassInput").value;
    try {
      const res = await fetch("/api/admin/auth", {
        method: "POST",
        credentials: "same-origin",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ username, password }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || "Sign in failed");
      state.adminToken = data.token;
      state.adminUser = data.username || username;
      safeStoreSet(window.sessionStorage, "relaydrop_admin_token", state.adminToken);
      safeStoreSet(window.sessionStorage, "relaydrop_admin_user", state.adminUser);
      $("adminPassInput").value = "";
      if (data.allow_password_change_in_ui === false) {
        $("adminPasswordCard").classList.add("hidden");
      } else {
        $("adminPasswordCard").classList.remove("hidden");
      }
      showAdminDashboard();
      showToast("Admin Console unlocked");
    } catch (err) {
      errEl.textContent = err.message;
      errEl.classList.remove("hidden");
      showToast(err.message);
    }
  });

  $("adminLogoutBtn").addEventListener("click", () => {
    state.adminToken = "";
    safeStoreRemove(window.sessionStorage, "relaydrop_admin_token");
    $("adminDashboard").classList.add("hidden");
    $("adminGate").classList.remove("hidden");
    $("openSetupBtn").classList.add("hidden");
  });

  async function loadAdminTracks() {
    if (!state.adminToken) return;
    const params = new URLSearchParams({
      mode: $("adminFilterMode").value,
      status: $("adminFilterStatus").value,
      q: $("adminFilterSearch").value.trim(),
    });
    try {
      const res = await fetch("/api/admin/tracks?" + params.toString(), {
        credentials: "same-origin",
        headers: { "X-Admin-Token": state.adminToken },
      });
      if (res.status === 401) {
        $("adminLogoutBtn").click();
        showToast("Admin session expired. Please sign in again.");
        return;
      }
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || "Failed to load tracks");

      const c = data.counts || {};
      $("adminStats").innerHTML = `
        <div class="stat-card"><div class="num" style="color:var(--primary);">${c.total || 0}</div><div class="lbl">Total Tracks</div></div>
        <div class="stat-card"><div class="num" style="color:var(--purple);">${c.office || 0}</div><div class="lbl">Office Docs</div></div>
        <div class="stat-card"><div class="num" style="color:var(--success);">${c.quick || 0}</div><div class="lbl">Instant Shares</div></div>
        <div class="stat-card"><div class="num">${fmtBytes(data.total_bytes || 0)}</div><div class="lbl">Disk Used</div></div>
      `;

      const tbody = $("adminTracksBody");
      if (!data.items || !data.items.length) {
        tbody.innerHTML = `<tr><td colspan="8" style="text-align:center;color:var(--muted);padding:24px;">No active tracks found.</td></tr>`;
        return;
      }

      tbody.innerHTML = data.items
        .map((m) => {
          const u = m.uploader || {};
          const fileCount = (m.versions || []).reduce((acc, v) => acc + (v.files || []).length, 0);
          return `
            <tr>
              <td><strong style="font-family:ui-monospace,Consolas,monospace;">${esc(m.code)}</strong><br/><small style="color:var(--muted);">v${m.current_version}</small></td>
              <td>${m.mode === "office" ? `<span class="badge badge-In-Review">Office</span>` : `<span class="badge badge-Low">Instant</span>`}</td>
              <td><strong>${esc(u.name || "Guest")}</strong>${u.employee_id ? ` <small style="color:var(--muted);">(${esc(u.employee_id)})</small>` : ""}${u.department ? `<br/><small style="color:var(--muted);">${esc(u.department)}</small>` : ""}</td>
              <td><span class="${badgeClass(m.status)}">${esc(m.status)}</span></td>
              <td>${fileCount} file(s)<br/><small style="color:var(--muted);">${fmtBytes(m.total_size_bytes || 0)}</small></td>
              <td>${m.download_count || 0}${m.one_time ? `<br/><small style="color:var(--danger);">1-time</small>` : ""}</td>
              <td><small>${fmtDate(m.created_at)}</small></td>
              <td>
                <div style="display:flex;gap:6px;">
                  <button class="btn btn-secondary btn-sm" data-admin-open="${esc(m.code)}">Open</button>
                  <button class="btn btn-danger btn-sm" data-admin-del="${esc(m.code)}">Delete</button>
                </div>
              </td>
            </tr>`;
        })
        .join("");

      tbody.querySelectorAll("[data-admin-open]").forEach((btn) => {
        btn.addEventListener("click", () => {
          const code = btn.dataset.adminOpen;
          $("trackCodeInput").value = code;
          switchTab("track");
          lookupCode(code);
        });
      });

      tbody.querySelectorAll("[data-admin-del]").forEach((btn) => {
        btn.addEventListener("click", async () => {
          const code = btn.dataset.adminDel;
          if (!confirm(`Delete ${code} and all its files permanently?`)) return;
          try {
            const r = await fetch(`/api/admin/delete/${encodeURIComponent(code)}`, {
              method: "DELETE",
              headers: { "X-Admin-Token": state.adminToken },
            });
            const d = await r.json();
            if (!r.ok) throw new Error(d.error || "Delete failed");
            showToast(`${code} deleted`);
            loadAdminTracks();
          } catch (err) {
            showToast(err.message);
          }
        });
      });
    } catch (err) {
      showToast(err.message);
    }
  }

  $("adminRefreshBtn").addEventListener("click", loadAdminTracks);
  ["adminFilterMode", "adminFilterStatus"].forEach((id) => $(id).addEventListener("change", loadAdminTracks));
  $("adminFilterSearch").addEventListener("input", loadAdminTracks);

  $("adminLogsBtn").addEventListener("click", async () => {
    try {
      const res = await fetch("/api/admin/logs", { headers: { "X-Admin-Token": state.adminToken } });
      if (!res.ok) throw new Error("Failed to download CSV log");
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = "activity_log.csv";
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      showToast(err.message);
    }
  });

  $("adminChangePassForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const new_username = $("adminNewUser").value.trim();
    const current_password = $("adminCurPass").value;
    const new_password = $("adminNewPass").value;
    const confirm_pw = $("adminConfirmPass").value;
    if (new_password !== confirm_pw) return showToast("New passwords do not match.");
    if (new_password.length < 4) return showToast("New password must be at least 4 characters.");
    try {
      const res = await fetch("/api/admin/change-password", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-Admin-Token": state.adminToken,
        },
        body: JSON.stringify({ new_username, current_password, new_password }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || "Failed to update password");
      state.adminUser = data.username || new_username;
      safeStoreSet(window.sessionStorage, "relaydrop_admin_user", state.adminUser);
      $("adminCurPass").value = "";
      $("adminNewPass").value = "";
      $("adminConfirmPass").value = "";
      showToast("Admin password updated in adminconfig.json!");
    } catch (err) {
      showToast(err.message);
    }
  });

  // ---------- INIT ----------
  loadInfo(true);
  if (state.reviewerPin) {
    $("reviewerGate").classList.add("hidden");
    $("reviewerDashboard").classList.remove("hidden");
  }
  if (state.adminToken) {
    $("adminGate").classList.add("hidden");
    $("adminDashboard").classList.remove("hidden");
    $("adminNewUser").value = state.adminUser || "admin";
  }

  const urlCode = new URLSearchParams(window.location.search).get("code");
  if (urlCode) {
    $("trackCodeInput").value = urlCode.toUpperCase();
    switchTab("track");
    lookupCode(urlCode);
  }
})();
