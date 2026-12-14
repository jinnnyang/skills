// Optional example, not runnable as-is. NOT normative.
// Copy the shape: a probe returns facts, never decisions. Replace YOUR_*
// selectors and define the schema in the generated skill.
//
// Requires an adapter that provides `page.evaluate(fn)` and top-level await.
// Set `window.__navError` before re-evaluating a failed navigation so the
// classifier can distinguish transport failure from an empty page.

const facts = await page.evaluate(() => {
  const visible = (el) => {
    const r = el.getBoundingClientRect();
    return r.width > 0 && r.height > 0;
  };
  const text = (sel) => {
    const el = document.querySelector(sel);
    return el ? (el.innerText || "").trim() : "";
  };
  const texts = (sel) => [...document.querySelectorAll(sel)]
    .filter(visible)
    .map((el) => (el.innerText || "").trim())
    .filter(Boolean);

  return {
    probe_version: 1,
    url: location.href,
    page_url: location.href,
    online: navigator.onLine,
    load_error: window.__navError || "",

    // Replace each YOUR_* selector with the target's own.
    cards: document.querySelectorAll("YOUR_CARD_SELECTOR").length,
    card_links: [...document.querySelectorAll("YOUR_CARD_LINK_SELECTOR")]
      .map((a) => a.href).filter(Boolean),
    home: Boolean(document.querySelector("YOUR_HOME_SELECTOR")),
    login_labels: texts("YOUR_LOGIN_SELECTOR"),
    write_form: Boolean(document.querySelector("YOUR_WRITE_FORM_SELECTOR")),
    note_container: Boolean(document.querySelector("YOUR_DETAIL_SELECTOR")),
    captcha: Boolean(document.querySelector("YOUR_CAPTCHA_SELECTOR")),

    // Publish facts: literal values, not inferred booleans.
    title: text("YOUR_TITLE_SELECTOR"),
    body: text("YOUR_BODY_SELECTOR"),
    image_ids: [...document.querySelectorAll("YOUR_IMAGE_SELECTOR")]
      .map((img) => img.src || img.getAttribute("data-src")).filter(Boolean),
    images: document.querySelectorAll("YOUR_IMAGE_SELECTOR").length,
    upload_text: text("YOUR_UPLOAD_SELECTOR"),
    publish_enabled: false,   // replace with a real button-state read
    publish_visible: false,   // replace with a real visibility read
    button_text: "",          // replace with the button's exact label

    notice: texts("YOUR_NOTICE_SELECTOR").join(" | "),
    errors: texts("YOUR_ERROR_SELECTOR"),
  };
});

console.log(JSON.stringify(facts));
