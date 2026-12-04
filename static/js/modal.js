(() => {
  const dialogs = new Map();

  const focusFirst = (dialog) => {
    const preferred = dialog.querySelector('[data-autofocus], input:not([type="hidden"]):not([disabled]), select:not([disabled]), textarea:not([disabled])');
    if (preferred) {
      window.setTimeout(() => preferred.focus(), 40);
    } else {
      const closeButton = dialog.querySelector('[data-modal-close]');
      if (closeButton) window.setTimeout(() => closeButton.focus(), 40);
    }
  };

  const open = (id) => {
    const dialog = dialogs.get(id);
    if (!dialog || dialog.open) return;
    if (typeof dialog.showModal === 'function') {
      dialog.showModal();
    } else {
      dialog.setAttribute('open', '');
    }
    document.body.classList.add('has-modal');
    focusFirst(dialog);
  };

  const close = (dialog) => {
    if (!dialog) return;
    if (typeof dialog.close === 'function' && dialog.open) {
      dialog.close();
    } else {
      dialog.removeAttribute('open');
    }
    document.body.classList.remove('has-modal');
  };

  document.querySelectorAll('dialog').forEach((dialog) => {
    if (dialog.id) dialogs.set(dialog.id, dialog);
    dialog.addEventListener('click', (event) => {
      if (event.target === dialog) close(dialog);
    });
    dialog.addEventListener('close', () => {
      if (!document.querySelector('dialog[open]')) {
        document.body.classList.remove('has-modal');
      }
    });
    dialog.querySelectorAll('[data-modal-close]').forEach((button) => {
      button.addEventListener('click', () => close(dialog));
    });
    if (dialog.hasAttribute('data-auto-open')) open(dialog.id);
  });

  document.addEventListener('click', (event) => {
    const opener = event.target.closest('[data-modal-open]');
    if (opener) {
      event.preventDefault();
      open(opener.getAttribute('data-modal-open'));
      return;
    }
    const closer = event.target.closest('[data-modal-close]');
    if (closer) {
      event.preventDefault();
      close(closer.closest('dialog'));
    }
  });

  document.querySelectorAll('form[data-confirm]').forEach((form) => {
    form.addEventListener('submit', (event) => {
      if (!window.confirm(form.getAttribute('data-confirm'))) {
        event.preventDefault();
      }
    });
  });

  document.querySelectorAll('[data-auto-submit]').forEach((field) => {
    field.addEventListener('change', () => field.form?.submit());
  });
})();
