// Qianwen audioread DOM probe. Facts only; no text/URL classification.
// Usage in an ego nodejs script:
//   const { PROBE } = await import("<SKILL PATH>/scripts/probe.js");
//   const d = await page.evaluate(PROBE);
//   console.log(JSON.stringify(d));
// Selectors live here; state patterns live in qianwen_state.py.

export const PROBE = () => {
  const vis = (el) => {
    if (!el) return false;
    const r = el.getBoundingClientRect();
    return r.width > 0 && r.height > 0;
  };
  const text = (el) => ((el && el.innerText) || "").trim();
  const oneLine = (el) => text(el).split("\n").map((s) => s.trim()).filter(Boolean)[0] || "";
  const first = (sel, root = document) => root.querySelector(sel);

  const toasts = [...document.querySelectorAll(".ant-message-notice")]
    .filter(vis).map(text).filter(Boolean).slice(-5);

  const login = {
    frame: [...document.querySelectorAll('iframe[src*="passport"]')].some(vis),
    dialog: [...document.querySelectorAll(".ant-modal, .ant-modal-root, [role=dialog]")]
      .some((e) => vis(e) && /登录解锁完整功能|扫码登录|手机号登录/.test(text(e))),
  };

  // --- record rows (list page) ---
  const rows = [...document.querySelectorAll(".row-box-line")]
    .filter((row) => row.querySelector(".titleContent"))
    .slice(0, 50).map((row) => {
    const cells = [...row.children];
    const cellTexts = cells.map(text);
    const title = oneLine(row.querySelector(".titleContent"));
    const firstLines = text(cells[0]).split("\n").map((s) => s.trim()).filter(Boolean);
    const status = firstLines.find((line) => line !== title) || "";
    const isDuration = (t) => /^\d{1,3}:\d{2}(:\d{2})?$/.test(t);
    const isSize = (t) => /^\d+(\.\d+)?\s*(B|K|M|G|KB|MB|GB)$/i.test(t);
    const isTime = (t) => /^\d{1,2}\/\d{1,2}\s+\d{1,2}:\d{2}$/.test(t);
    return {
      title,
      status,
      keywords: (cellTexts[1] || "").split("\n").map((s) => s.trim()).filter(Boolean).slice(0, 30),
      duration: cellTexts.find(isDuration) || "",
      size: cellTexts.find(isSize) || "",
      time: cellTexts.find(isTime) || "",
    };
  });

  // --- upload form ---
  const fileInput = first('input[type=file]');
  const countMatch = (document.body.innerText || "").match(/文件数量：\s*(\d+)\s*\/\s*50/);
  const confirm = [...document.querySelectorAll("button")]
    .find((b) => vis(b) && (b.innerText || "").replace(/\s/g, "") === "确认");
  const file = {
    selected: fileInput ? (fileInput.files ? fileInput.files.length : 0) : 0,
    count_text: countMatch ? countMatch[1] : "",
    confirm_text: confirm ? text(confirm) : "",
    confirm_enabled: !!confirm && !confirm.disabled
      && confirm.getAttribute("aria-disabled") !== "true"
      && !/disabled/.test(confirm.className || ""),
  };

  // --- export popover ---
  const panel = [...document.querySelectorAll(".ant-popover")]
    .find((p) => vis(p) && (p.innerText || "").includes("文档格式"));
  const exportItems = panel
    ? [...panel.querySelectorAll(".PanelBodyCompo__Item")].map((it) => ({
        title: oneLine(it.querySelector(".PanelBodyCompo__Title")),
        checked: it.querySelector("[role=checkbox]")?.getAttribute("aria-checked") === "true",
        format: oneLine(it.querySelector(".PanelBodyCompo__SelectSingle")),
      }))
    : [];
  const exportPanel = { visible: !!panel, items: exportItems };

  const rowMenuItems = [...document.querySelectorAll(
    ".ant-dropdown:not(.ant-dropdown-hidden) .ant-dropdown-menu-item")]
    .filter(vis).map(text).filter(Boolean);

  const renameEl = first("textarea.cardTitleTextArea");
  const renameInput = { visible: vis(renameEl), value: renameEl ? renameEl.value : "" };

  const modalEl = [...document.querySelectorAll(".ant-modal-root, .ant-modal-wrap")]
    .find((m) => vis(m) && text(m).includes("确定删除本记录吗"));
  const deleteModal = { visible: !!modalEl, text: modalEl ? text(modalEl).slice(0, 300) : "" };

  // --- detail page ---
  const url = location.href;
  const tabLabels = ["导读", "脑图", "笔记"];
  let activeTab = "";
  for (const label of tabLabels) {
    const els = [...document.querySelectorAll("*")].filter((e) => text(e) === label);
    for (const el of els) {
      if (!vis(el)) continue;
      const r = el.getBoundingClientRect();
      if (r.y > 140 || r.x < 500) continue;               // tab bar only
      const color = getComputedStyle(el).color;
      if (el.childElementCount > 0 || color === "rgb(34, 34, 34)") {
        activeTab = label;
        break;
      }
    }
    if (activeTab) break;
  }

  // Edit mode shows a speaker-name input. The title input
  // (.editing-title-input) is always present, so it is not an edit signal.
  const editMode = [...document.querySelectorAll("input")].some(
    (i) => vis(i) && (i.placeholder || "").includes("请输入发言人"));

  const searchOpen = [...document.querySelectorAll("input")]
    .some((i) => vis(i) && (i.placeholder || "").includes("输入内容回车进行搜索"));

  const paras = [...document.querySelectorAll("div")].filter((el) => {
    const t = el.innerText || "";
    if (!/^发言人[^\n]*\n\d{1,2}:\d{2}\n/.test(t) || t.length > 5000) return false;
    return ![...el.children].some((c) => /^发言人[^\n]*\n\d{1,2}:\d{2}\n/.test(c.innerText || ""));
  }).slice(0, 300).map((el) => {
    const lines = (el.innerText || "").split("\n").map((s) => s.trim());
    return { speaker: lines[0], time: lines[1], text: lines.slice(2).join("\n") };
  });

  const rightPane = [...document.querySelectorAll("div")].find((d) => {
    const r = d.getBoundingClientRect();
    return r.x > 600 && r.width > 300 && r.height > 300 && vis(d)
      && /导读|脑图|笔记/.test(text(d));
  });

  const notesEl = first(".note-editor");
  const saveBtn = [...document.querySelectorAll("button")]
    .find((b) => b.querySelector('use[href="#extend-save-line"], use[xlink\\:href="#extend-save-line"]'));

  const detailPresent = !!first(".note-editor") || paras.length > 0 || editMode
    || searchOpen || !!activeTab;

  return {
    probe_version: 1,
    url,
    page_url: url,
    page: /discover\/audioread/.test(url) ? "audioread"
      : /efficiency\/doc\/transcripts\//.test(url) ? "detail" : "other",
    title: document.title,
    workspace: /creations\//.test(url),
    login,
    rows,
    file,
    export_panel: exportPanel,
    row_menu_items: rowMenuItems,
    rename_input: renameInput,
    delete_modal: deleteModal,
    detail: {
      present: detailPresent,
      active_tab: activeTab,
      notes_active: activeTab === "笔记",
      mindmap_active: activeTab === "脑图",
      edit_mode: editMode,
      search_open: searchOpen,
      save_enabled: !!saveBtn && !saveBtn.disabled,
      paragraphs: paras,
      guide_text: rightPane ? text(rightPane).slice(0, 5000) : "",
      notes_text: notesEl ? text(notesEl).slice(0, 5000) : "",
    },
    toasts,
    errors: [],
  };
};
