'use strict';
(() => {
  const form = document.getElementById('apply');
  const answers = document.getElementById('answers');
  const track = document.getElementById('track');
  const applicant = document.getElementById('applicant');
  const send = document.getElementById('send');
  const status = document.getElementById('response');
  const fallback = document.getElementById('fallback');
  const section = document.getElementById('application');
  const check = form.elements.namedItem('botcheck');
  const defaultLabel = send.firstChild.textContent;
  let state = 'ready';

  function feedback(next, text) {
    state = next;
    status.dataset.state = next;
    status.textContent = text;
    fallback.hidden = next !== 'error';
    if (next === 'error' || next === 'sent') status.focus();
  }

  function validateText(field) {
    field.setCustomValidity(field.value.trim() ? '' : 'Please enter a few words.');
  }

  for (const field of form.querySelectorAll('textarea, #applicant')) {
    field.addEventListener('input', () => validateText(field));
  }
  form.addEventListener('input', () => {
    if (state === 'error') feedback('ready', '');
  });

  form.addEventListener('submit', async event => {
    event.preventDefault();
    if (state === 'sending' || state === 'sent' || check.checked) return;
    for (const field of form.querySelectorAll('textarea, #applicant')) validateText(field);
    if (!form.reportValidity()) return;

    // Build the payload before disabling the fieldset. Never log applicant data.
    const data = Object.fromEntries(new FormData(form));
    for (const key of Object.keys(data)) data[key] = data[key].trim();
    data.subject = 'LVR application — ' + track.value;
    data.from_name = 'LVR Research';
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), 20000);
    feedback('sending', 'Sending your application…');
    answers.disabled = true;
    form.setAttribute('aria-busy', 'true');
    send.firstChild.textContent = 'Sending…';

    try {
      const response = await fetch(form.action, {
        method: 'POST',
        headers: {'Content-Type': 'application/json', 'Accept': 'application/json'},
        credentials: 'omit',
        redirect: 'error',
        body: JSON.stringify(data),
        signal: controller.signal
      });
      if (!response.ok) {
        feedback('error', response.status === 429
          ? 'Too many requests. Please wait a few minutes or apply by email. Your answers are still here.'
          : 'We couldn’t submit your application. Your answers are still here. Please try again or apply by email.');
        return;
      }
      const result = await response.json();
      if (result.success !== true) {
        feedback('error', 'We couldn’t confirm submission. Check your answers and try again, or apply by email.');
        return;
      }

      form.reset();
      form.hidden = true;
      feedback('sent', 'Thank you! Your application has been submitted. Sirawit will review it and can reply to the email address you provided.');
    } catch {
      feedback('error', 'We couldn’t confirm whether your application arrived. Your answers are still here. Check your connection or contact Sirawit by email.');
    } finally {
      clearTimeout(timer);
      form.removeAttribute('aria-busy');
      answers.disabled = false;
      send.firstChild.textContent = defaultLabel;
    }
  });

  // Until the form is ready, the original links open track-specific email drafts.
  form.hidden = false;
  for (const link of document.querySelectorAll('[data-track]')) {
    link.href = '#application';
    link.querySelector('span').textContent = '↓';
    link.addEventListener('click', event => {
      event.preventDefault();
      if (state === 'sending' || state === 'sent') {
        status.focus();
        return;
      }
      track.value = link.dataset.track;
      section.scrollIntoView({block: 'start'});
      (applicant.value ? track : applicant).focus({preventScroll: true});
    });
  }
})();
