/* One form submission and one Checkout instance at a time. Verification is server-only. */
(() => {
  document.querySelectorAll('.dp-submit-once').forEach(form => {
    form.addEventListener('submit', event => {
      if (form.dataset.submitting === 'yes') { event.preventDefault(); return; }
      form.dataset.submitting = 'yes';
      // Preserve the clicked button's name/value before disabling controls.
      const submitter = event.submitter;
      if (submitter && submitter.name) {
        const value = document.createElement('input');
        value.type = 'hidden'; value.name = submitter.name; value.value = submitter.value; form.append(value);
      }
      form.querySelectorAll('button[type="submit"],button:not([type])').forEach(button => { button.disabled = true; });
    });
  });
  window.addEventListener('pageshow', () => {
    document.querySelectorAll('.dp-submit-once').forEach(form => {
      delete form.dataset.submitting;
      form.querySelectorAll('button').forEach(button => { button.disabled = false; });
    });
  });
  const button = document.getElementById('pay-now');
  if (!button) return;
  const feedback = document.getElementById('payment-feedback');
  let active = false, verifying = false;
  button.addEventListener('click', () => {
    if (active || verifying) return;
    if (!window.Razorpay) { feedback.textContent = 'Razorpay could not load. Check your connection and try again.'; return; }
    active = true; button.disabled = true;
    const reset = () => { if (!verifying) { active = false; button.disabled = false; } };
    const options = JSON.parse(document.getElementById('checkout-options').textContent);
    options.modal = { ondismiss: () => { feedback.textContent = 'Checkout closed. If money was debited, use Check payment status before trying again.'; reset(); } };
    options.handler = result => {
      if (verifying) return;
      verifying = true;
      feedback.textContent = 'Verifying your payment securely…';
      const form = document.getElementById('verify-form');
      form.elements.payment_id.value = result.razorpay_payment_id;
      form.elements.order_id.value = result.razorpay_order_id;
      form.elements.signature.value = result.razorpay_signature;
      form.submit();
    };
    try {
      const checkout = new window.Razorpay(options);
      checkout.on('payment.failed', () => {
        feedback.textContent = 'Payment attempt failed. Use Check payment status to confirm with Razorpay before retrying.';
      });
      checkout.open();
    } catch (_) { feedback.textContent = 'Checkout could not open. Please try again.'; reset(); }
  });
})();
