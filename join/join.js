'use strict';
(() => {
  const form = document.getElementById('draft');
  const track = document.getElementById('track');
  const applicant = document.getElementById('applicant');
  const intro = document.getElementById('intro');
  const status = document.getElementById('response');
  const manual = document.getElementById('manual');
  const message = document.getElementById('message');
  const address = 'work@sirawit.space';

  function resetFeedback() {
    status.textContent = '';
    manual.hidden = true;
    message.value = '';
  }

  function draft() {
    applicant.setCustomValidity(applicant.value.trim() ? '' : 'Please add your name.');
    intro.setCustomValidity(intro.value.trim() ? '' : 'Please add a short introduction.');
    if (!form.reportValidity()) return;
    const subject = 'LVR application — ' + track.value;
    const body = ['Hi Sirawit,', '', intro.value.trim(), '', applicant.value.trim()]
      .join('\n').replace(/\r?\n/g, '\r\n');
    return {subject, body};
  }

  form.addEventListener('input', e => {
    e.target.setCustomValidity('');
    resetFeedback();
  });
  form.addEventListener('submit', e => {
    e.preventDefault();
    const data = draft();
    if (!data) return;
    resetFeedback();
    status.textContent = 'Send the draft in your email app. If it didn’t open or the text is incomplete, use Copy draft.';
    window.location.href = 'mailto:' + address + '?subject=' + encodeURIComponent(data.subject)
      + '&body=' + encodeURIComponent(data.body);
  });
  document.getElementById('copy').addEventListener('click', async () => {
    const data = draft();
    if (!data) return;
    resetFeedback();
    const text = ['To: ' + address, 'Subject: ' + data.subject, '', data.body].join('\r\n');
    try {
      await navigator.clipboard.writeText(text);
      status.textContent = 'Draft copied. Paste it into your mail app and send it to ' + address + '.';
    } catch {
      manual.hidden = false;
      message.value = text;
      message.focus();
      message.select();
      status.textContent = 'Copy the selected text and send it to ' + address + '.';
    }
  });
  form.hidden = false;
  for (const link of document.querySelectorAll('[data-track]')) {
    link.addEventListener('click', () => {
      track.value = link.dataset.track;
      resetFeedback();
      applicant.focus({preventScroll:true});
    });
    link.hidden = false;
  }
})();
