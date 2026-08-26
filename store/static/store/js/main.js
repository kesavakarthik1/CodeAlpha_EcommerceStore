/**
 * CodeAlpha E-commerce Store — main.js
 * Vanilla JavaScript only. No frameworks.
 *
 * Sections:
 *  1. Utility helpers
 *  2. Navigation (hamburger, dropdown)
 *  3. Flash messages (auto-dismiss)
 *  4. Quantity controls
 *  5. AJAX cart (add, update, remove, clear)
 *  6. Filter sidebar (mobile)
 *  7. Password visibility toggle
 *  8. Form validation feedback
 *  9. Checkout confirmation
 * 10. UI notifications (toast)
 * 11. Init
 */

'use strict';

/* ==========================================================================
   1. Utility helpers
   ========================================================================== */

/**
 * Shorthand querySelector on a given root (default: document).
 */
function $(selector, root) {
  return (root || document).querySelector(selector);
}

/**
 * Shorthand querySelectorAll — returns an Array.
 */
function $$(selector, root) {
  return Array.from((root || document).querySelectorAll(selector));
}

/**
 * Get the CSRF token from the cookie (required for Django POST requests).
 */
function getCsrfToken() {
  var name = 'csrftoken';
  var cookies = document.cookie.split(';');
  for (var i = 0; i < cookies.length; i++) {
    var cookie = cookies[i].trim();
    if (cookie.startsWith(name + '=')) {
      return decodeURIComponent(cookie.slice(name.length + 1));
    }
  }
  // Fallback: read from a hidden input if present
  var input = document.querySelector('[name=csrfmiddlewaretoken]');
  return input ? input.value : '';
}

/**
 * Simple fetch POST wrapper that includes CSRF token and returns parsed JSON.
 */
function postJson(url, formData) {
  return fetch(url, {
    method: 'POST',
    headers: {
      'X-Requested-With': 'XMLHttpRequest',
      'X-CSRFToken': getCsrfToken(),
    },
    body: formData,
  }).then(function (res) {
    return res.json().then(function (data) {
      data._status = res.status;
      return data;
    });
  });
}

/* ==========================================================================
   2. Navigation — hamburger toggle & user dropdown
   ========================================================================== */

function initNavigation() {
  var hamburger = $('#hamburger');
  var navLinks  = $('#nav-links');

  if (hamburger && navLinks) {
    hamburger.addEventListener('click', function () {
      var isOpen = navLinks.classList.toggle('open');
      hamburger.classList.toggle('open', isOpen);
      hamburger.setAttribute('aria-expanded', String(isOpen));
    });

    // Close menu when a nav link is clicked (mobile UX)
    $$('.nav-link', navLinks).forEach(function (link) {
      link.addEventListener('click', function () {
        navLinks.classList.remove('open');
        hamburger.classList.remove('open');
        hamburger.setAttribute('aria-expanded', 'false');
      });
    });

    // Close on outside click
    document.addEventListener('click', function (e) {
      if (!hamburger.contains(e.target) && !navLinks.contains(e.target)) {
        navLinks.classList.remove('open');
        hamburger.classList.remove('open');
        hamburger.setAttribute('aria-expanded', 'false');
      }
    });
  }

  // User dropdown toggle
  $$('.nav-dropdown').forEach(function (dropdown) {
    var toggle = $('.dropdown-toggle', dropdown);
    var menu   = $('.dropdown-menu', dropdown);
    if (!toggle || !menu) return;

    toggle.addEventListener('click', function (e) {
      e.stopPropagation();
      var isOpen = dropdown.classList.toggle('open');
      toggle.setAttribute('aria-expanded', String(isOpen));
    });

    // Close on outside click
    document.addEventListener('click', function () {
      dropdown.classList.remove('open');
      toggle.setAttribute('aria-expanded', 'false');
    });

    // Close on Escape key
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape') {
        dropdown.classList.remove('open');
        toggle.setAttribute('aria-expanded', 'false');
      }
    });
  });
}

/* ==========================================================================
   3. Flash messages — auto-dismiss after 5 seconds
   ========================================================================== */

function initMessages() {
  $$('.message[data-auto-dismiss]').forEach(function (msg) {
    // Close button
    var closeBtn = $('.message-close', msg);
    if (closeBtn) {
      closeBtn.addEventListener('click', function () {
        dismissMessage(msg);
      });
    }

    // Auto-dismiss after 5 s
    setTimeout(function () {
      dismissMessage(msg);
    }, 5000);
  });
}

function dismissMessage(el) {
  el.style.animation = 'fadeOut 0.3s ease forwards';
  setTimeout(function () {
    if (el.parentNode) el.parentNode.removeChild(el);
  }, 300);
}

/* ==========================================================================
   4. Quantity controls (+/− buttons)
   ========================================================================== */

function initQuantityControls() {
  // Handles both product detail and cart quantity inputs
  document.addEventListener('click', function (e) {
    var btn = e.target.closest('.qty-btn');
    if (!btn) return;

    var controls = btn.closest('.quantity-controls');
    if (!controls) return;

    var input = controls.querySelector('.qty-input');
    if (!input) return;

    var current = parseInt(input.value, 10) || 1;
    var min     = parseInt(input.min, 10);
    var max     = parseInt(input.max, 10);

    if (btn.classList.contains('qty-minus')) {
      var newVal = current - 1;
      if (!isNaN(min)) newVal = Math.max(min, newVal);
      input.value = newVal;
    } else if (btn.classList.contains('qty-plus')) {
      var newVal = current + 1;
      if (!isNaN(max) && max > 0) newVal = Math.min(max, newVal);
      input.value = newVal;
    }

    // Trigger change so AJAX cart update can pick it up
    input.dispatchEvent(new Event('change', { bubbles: true }));
  });

  // Prevent non-numeric input in quantity fields
  document.addEventListener('keydown', function (e) {
    if (!e.target.classList.contains('qty-input')) return;
    var allowed = ['Backspace','Delete','ArrowLeft','ArrowRight','Tab','Enter'];
    if (allowed.includes(e.key)) return;
    if (e.key >= '0' && e.key <= '9') return;
    e.preventDefault();
  });
}

/* ==========================================================================
   5. AJAX cart interactions
   ========================================================================== */

/**
 * Update the cart badge count in the navbar.
 */
function updateCartBadge(count) {
  var badge = $('.cart-badge');
  var icon  = $('.cart-icon');

  if (count > 0) {
    if (badge) {
      badge.textContent = count;
    } else if (icon) {
      var newBadge = document.createElement('span');
      newBadge.className = 'cart-badge';
      newBadge.setAttribute('aria-live', 'polite');
      newBadge.textContent = count;
      icon.appendChild(newBadge);
    }
  } else {
    if (badge) badge.remove();
  }
}

/**
 * AJAX Add-to-cart — intercept forms with class .add-to-cart-form.
 * Falls back to standard form POST on any error.
 */
function initAjaxAddToCart() {
  document.addEventListener('submit', function (e) {
    var form = e.target.closest('.add-to-cart-form');
    if (!form) return;

    e.preventDefault();

    var url      = form.action;
    var formData = new FormData(form);

    // Optimistic UI — disable button while posting
    var btn = form.querySelector('button[type=submit]');
    if (btn) {
      btn.disabled = true;
      btn.textContent = 'Adding…';
    }

    postJson(url, formData)
      .then(function (data) {
        if (data.success) {
          updateCartBadge(data.cart_count);
          showToast(data.message || 'Added to cart!', 'success');
        } else {
          showToast(data.message || 'Could not add to cart.', 'error');
        }
      })
      .catch(function () {
        // Network error — fall back to normal form submission
        form.submit();
      })
      .finally(function () {
        if (btn) {
          btn.disabled = false;
          btn.textContent = 'Add to Cart';
        }
      });
  });
}

/**
 * AJAX cart quantity update — intercept .cart-qty-form submissions.
 */
function initAjaxCartUpdate() {
  document.addEventListener('submit', function (e) {
    var form = e.target.closest('.cart-qty-form');
    if (!form) return;

    e.preventDefault();

    var url       = form.action;
    var formData  = new FormData(form);
    var productId = form.dataset.productId;

    postJson(url, formData)
      .then(function (data) {
        if (data.success) {
          updateCartBadge(data.cart_count);
          updateCartTotals(data, productId);
          showToast(data.message || 'Cart updated.', 'success');
        } else {
          showToast(data.message || 'Could not update cart.', 'error');
        }
      })
      .catch(function () {
        form.submit();
      });
  });
}

/**
 * AJAX cart remove — intercept .cart-remove-form submissions.
 */
function initAjaxCartRemove() {
  document.addEventListener('submit', function (e) {
    var form = e.target.closest('.cart-remove-form');
    if (!form) return;

    e.preventDefault();

    var url       = form.action;
    var formData  = new FormData(form);
    var productId = form.dataset.productId;

    postJson(url, formData)
      .then(function (data) {
        if (data.success) {
          // Remove the row from the DOM
          var row = document.getElementById('cart-row-' + productId);
          if (row) {
            row.style.transition = 'opacity 0.3s, transform 0.3s';
            row.style.opacity = '0';
            row.style.transform = 'translateX(-20px)';
            setTimeout(function () { row.remove(); checkEmptyCart(); }, 300);
          }
          updateCartBadge(data.cart_count);
          updateCartTotal(data.cart_total);
          showToast(data.message || 'Item removed.', 'success');
        } else {
          showToast(data.message || 'Could not remove item.', 'error');
        }
      })
      .catch(function () {
        form.submit();
      });
  });
}

/**
 * Update individual row subtotal and overall cart total after AJAX update.
 */
function updateCartTotals(data, productId) {
  if (data.item_subtotal !== undefined) {
    var subtotalEl = document.getElementById('subtotal-' + productId);
    if (subtotalEl) subtotalEl.textContent = '$' + parseFloat(data.item_subtotal).toFixed(2);
  }
  if (data.cart_total !== undefined) {
    updateCartTotal(data.cart_total);
  }
  // If quantity was reduced to 0, remove the row
  if (data.item_quantity === 0) {
    var row = document.getElementById('cart-row-' + productId);
    if (row) {
      row.style.transition = 'opacity 0.3s';
      row.style.opacity = '0';
      setTimeout(function () { row.remove(); checkEmptyCart(); }, 300);
    }
  }
}

function updateCartTotal(total) {
  var totalEl = document.getElementById('cart-total');
  if (totalEl) totalEl.textContent = '$' + parseFloat(total).toFixed(2);
}

/**
 * If all cart rows are gone, reload the page to show the empty-cart state.
 */
function checkEmptyCart() {
  var rows = $$('.cart-row');
  if (rows.length === 0) {
    setTimeout(function () { window.location.reload(); }, 400);
  }
}

/**
 * Cart clear confirmation.
 */
function initCartClearConfirm() {
  var clearBtn = $('#clear-cart-btn');
  if (!clearBtn) return;

  clearBtn.addEventListener('click', function (e) {
    if (!confirm('Are you sure you want to clear your entire cart?')) {
      e.preventDefault();
    }
  });
}

/* ==========================================================================
   6. Filter sidebar — mobile open/close
   ========================================================================== */

function initFilterSidebar() {
  var toggleBtn = $('#filter-toggle');
  var sidebar   = $('#filter-sidebar');
  var closeBtn  = $('#filter-close');

  if (!toggleBtn || !sidebar) return;

  toggleBtn.addEventListener('click', function () {
    sidebar.classList.toggle('open');
  });

  if (closeBtn) {
    closeBtn.addEventListener('click', function () {
      sidebar.classList.remove('open');
    });
  }

  // Close on outside click (mobile overlay)
  document.addEventListener('click', function (e) {
    if (
      sidebar.classList.contains('open') &&
      !sidebar.contains(e.target) &&
      e.target !== toggleBtn
    ) {
      sidebar.classList.remove('open');
    }
  });

  // Close on Escape
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape') sidebar.classList.remove('open');
  });
}

/* ==========================================================================
   7. Password visibility toggle
   ========================================================================== */

function initPasswordToggle() {
  $$('.password-toggle').forEach(function (btn) {
    btn.addEventListener('click', function () {
      var targetId = btn.dataset.target;
      var input    = document.getElementById(targetId);
      if (!input) return;

      if (input.type === 'password') {
        input.type = 'text';
        btn.textContent = '🙈';
        btn.setAttribute('aria-label', 'Hide password');
      } else {
        input.type = 'password';
        btn.textContent = '👁';
        btn.setAttribute('aria-label', 'Show password');
      }
    });
  });
}

/* ==========================================================================
   8. Client-side form validation feedback (registration & checkout)
   ========================================================================== */

function initFormValidation() {
  // Registration form — live password match check
  var pw1 = document.getElementById('id_password1');
  var pw2 = document.getElementById('id_password2');

  if (pw1 && pw2) {
    function checkPasswordMatch() {
      var existingErr = pw2.parentNode.querySelector('.js-pw-error');
      if (pw2.value && pw1.value !== pw2.value) {
        pw2.style.borderColor = 'var(--clr-danger)';
        if (!existingErr) {
          var err = document.createElement('span');
          err.className  = 'field-error js-pw-error';
          err.textContent = 'Passwords do not match.';
          pw2.parentNode.appendChild(err);
        }
      } else {
        pw2.style.borderColor = '';
        if (existingErr) existingErr.remove();
      }
    }
    pw2.addEventListener('input', checkPasswordMatch);
    pw1.addEventListener('input', checkPasswordMatch);
  }

  // Highlight empty required fields on submit attempt
  $$('form[novalidate]').forEach(function (form) {
    form.addEventListener('submit', function () {
      $$('[required]', form).forEach(function (field) {
        if (!field.value.trim()) {
          field.style.borderColor = 'var(--clr-danger)';
          field.addEventListener('input', function () {
            field.style.borderColor = '';
          }, { once: true });
        }
      });
    });
  });
}

/* ==========================================================================
   9. Checkout — Place Order button feedback
   ========================================================================== */

function initCheckoutForm() {
  var form = document.getElementById('checkout-form');
  if (!form) return;

  form.addEventListener('submit', function () {
    var btn = document.getElementById('place-order-btn');
    if (btn) {
      btn.disabled     = true;
      btn.textContent  = '⏳ Processing…';
    }
  });
}

/* ==========================================================================
   10. Toast notifications
   ========================================================================== */

function showToast(message, type) {
  type = type || 'info';

  var container = $('.messages-container');
  if (!container) {
    container = document.createElement('div');
    container.className = 'messages-container';
    container.setAttribute('role', 'alert');
    container.setAttribute('aria-live', 'polite');
    document.body.appendChild(container);
  }

  var toast = document.createElement('div');
  toast.className = 'message message-' + type;
  toast.setAttribute('data-auto-dismiss', '');
  toast.innerHTML =
    '<span class="message-text">' + escapeHtml(message) + '</span>' +
    '<button class="message-close" aria-label="Dismiss">&times;</button>';

  container.appendChild(toast);

  // Close button
  toast.querySelector('.message-close').addEventListener('click', function () {
    dismissMessage(toast);
  });

  // Auto-dismiss after 4 s
  setTimeout(function () { dismissMessage(toast); }, 4000);
}

function escapeHtml(text) {
  var div = document.createElement('div');
  div.appendChild(document.createTextNode(text));
  return div.innerHTML;
}

/* ==========================================================================
   11. Product detail — Add to cart button loading state
   ========================================================================== */

function initProductDetailForm() {
  var form = document.getElementById('add-to-cart-form');
  if (!form) return;

  form.addEventListener('submit', function (e) {
    // Validate quantity before submitting
    var input = form.querySelector('#quantity');
    if (!input) return;

    var qty  = parseInt(input.value, 10);
    var max  = parseInt(input.max,   10);
    var min  = parseInt(input.min,   10) || 1;

    if (isNaN(qty) || qty < min) {
      e.preventDefault();
      showToast('Please enter a valid quantity (minimum ' + min + ').', 'error');
      return;
    }
    if (!isNaN(max) && max > 0 && qty > max) {
      e.preventDefault();
      showToast('Only ' + max + ' unit(s) available.', 'error');
      return;
    }
  });
}

/* ==========================================================================
   12. Smooth scroll for anchor links
   ========================================================================== */

function initSmoothScroll() {
  $$('a[href^="#"]').forEach(function (link) {
    link.addEventListener('click', function (e) {
      var target = document.querySelector(link.getAttribute('href'));
      if (target) {
        e.preventDefault();
        target.scrollIntoView({ behavior: 'smooth', block: 'start' });
      }
    });
  });
}

/* ==========================================================================
   13. Lazy image placeholder fade-in
   ========================================================================== */

function initImageFadeIn() {
  $$('img[loading="lazy"]').forEach(function (img) {
    img.style.opacity = '0';
    img.style.transition = 'opacity 0.4s ease';
    img.addEventListener('load', function () {
      img.style.opacity = '1';
    });
    // If already loaded (cached)
    if (img.complete) img.style.opacity = '1';
  });
}

/* ==========================================================================
   Init — run everything on DOMContentLoaded
   ========================================================================== */

document.addEventListener('DOMContentLoaded', function () {
  initNavigation();
  initMessages();
  initQuantityControls();
  initAjaxAddToCart();
  initAjaxCartUpdate();
  initAjaxCartRemove();
  initCartClearConfirm();
  initFilterSidebar();
  initPasswordToggle();
  initFormValidation();
  initCheckoutForm();
  initProductDetailForm();
  initSmoothScroll();
  initImageFadeIn();
});
