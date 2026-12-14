// Copy into an ego nodejs script. Requires Node >= 18 with top-level await.
// `page` is the ego page handle. The callback runs in the page.
// This adapter collects raw facts only. Text/URL classification lives in classify.py.
// On a failed navigation, the adapter sets `window.__navError` (browser error code)
// before re-evaluating, so the classifier can return S_TRANSPORT instead of S_LOAD_ERROR.
const d = await page.evaluate(() => {
  // ===== SITE CONFIG: selectors only. No text or URL patterns here. =====
  const SITE = {
    cardLinks: 'a[href*="/detail/"], a[href*="/item/"], a[href*="/note/"]',
    home: '[class*="feed"], [class*="home"]',
    loginButtons: 'button, a',
    writeForm: '[contenteditable="true"], input[type=file]',
    detail: '#detailContainer, .detail-content, [class*="detail-content"]',
    captcha: '#captcha, iframe[src*="captcha"]',
    image: 'form img, [class*="upload"] img, [class*="image"] img',
    uploadRegion: '[class*="upload"]',
    titleInput: 'input[placeholder*="标题"]',
    bodyEditor: '[contenteditable="true"]',
    errorNodes: '[class*="error"], [class*="warn"]'
  };
  // =====================================================================

  const visible = (el) => {
    const r = el.getBoundingClientRect();
    return r.width > 0 && r.height > 0;
  };
  const notices = [...document.querySelectorAll('[role="alert"],[class*="toast"],[class*="notice"]')]
    .filter(visible)
    .map(e => (e.innerText || '').trim())
    .filter(Boolean)
    .join(' | ');

  const cardLinks = [...document.querySelectorAll(SITE.cardLinks)]
    .map(a => a.href)
    .filter(Boolean);

  const loginLabels = [...document.querySelectorAll(SITE.loginButtons)]
    .filter(visible)
    .map(e => (e.innerText || '').trim())
    .filter(t => t && t.length <= 20);

  const imageIds = [...document.querySelectorAll(SITE.image)]
    .filter(visible)
    .map(img => img.src || img.getAttribute('data-src'))
    .filter(Boolean);

  const titleEl = document.querySelector(SITE.titleInput);
  const editors = [...document.querySelectorAll(SITE.bodyEditor)]
    .filter(e => !e.closest('input') && (e.innerText || '').trim());
  const body = editors.length ? editors[editors.length - 1].innerText.trim() : '';
  const buttons = [...document.querySelectorAll('button')]
    .filter(b => visible(b));
  const btn = buttons[buttons.length - 1];
  const rect = btn ? btn.getBoundingClientRect() : null;
  const uploadEl = document.querySelector(SITE.uploadRegion);

  return {
    probe_version: 1,
    url: location.href,
    online: navigator.onLine,
    load_error: window.__navError || '',
    page_url: location.href,
    cards: new Set(cardLinks).size,
    card_links: cardLinks,
    home: !!document.querySelector(SITE.home),
    login_labels: [...new Set(loginLabels)],
    write_form: !!document.querySelector(SITE.writeForm),
    note_container: !!document.querySelector(SITE.detail),
    captcha: [...document.querySelectorAll(SITE.captcha)].some(visible),
    image_ids: imageIds,
    images: imageIds.length,
    notice: notices,
    upload_text: uploadEl ? (uploadEl.innerText || '').trim() : '',
    title: titleEl ? titleEl.value.trim() : '',
    body,
    publish_enabled: !!btn
      && !btn.disabled
      && btn.getAttribute('aria-disabled') !== 'true'
      && !/disabled/.test(btn.className || '')
      && getComputedStyle(btn).pointerEvents !== 'none',
    publish_visible: !!rect && rect.width > 0 && rect.height > 0,
    button_text: btn ? btn.textContent.trim() : '',
    errors: [...document.querySelectorAll(SITE.errorNodes)]
      .map(e => (e.innerText || '').trim()).filter(Boolean)
  };
});
console.log(JSON.stringify(d));
