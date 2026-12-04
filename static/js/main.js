(function () {
  "use strict";

  /* Mobile navigation */
  var nav = document.querySelector(".site-nav");
  var toggle = document.querySelector("[data-nav-toggle]");

  if (nav && toggle) {
    var closeNav = function () {
      nav.classList.remove("is-open");
      toggle.setAttribute("aria-expanded", "false");
    };

    toggle.addEventListener("click", function () {
      var isOpen = nav.classList.toggle("is-open");
      toggle.setAttribute("aria-expanded", isOpen ? "true" : "false");
    });

    nav.querySelectorAll(".nav-links a").forEach(function (link) {
      link.addEventListener("click", closeNav);
    });

    document.addEventListener("click", function (event) {
      if (nav.classList.contains("is-open") && !nav.contains(event.target)) {
        closeNav();
      }
    });

    document.addEventListener("keydown", function (event) {
      if (event.key === "Escape") closeNav();
    });
  }

  /* Flash messages */
  document.querySelectorAll(".flash").forEach(function (flash) {
    var remove = function () {
      flash.classList.add("is-leaving");
      window.setTimeout(function () {
        flash.remove();
      }, 260);
    };

    var closeButton = flash.querySelector("[data-flash-close]");
    if (closeButton) closeButton.addEventListener("click", remove);
    window.setTimeout(remove, 8000);
  });

  /* Photo upload preview */
  var photoInput = document.querySelector("[data-photo-input]");
  if (photoInput) {
    var emptyState = document.querySelector("[data-upload-empty]");
    var preview = document.querySelector("[data-upload-preview]");
    var changeLabel = document.querySelector("[data-upload-change]");
    var objectUrl = null;

    photoInput.addEventListener("change", function () {
      var file = photoInput.files && photoInput.files[0];
      if (!file) return;

      if (!/^image\/(png|jpeg|webp|gif)$/.test(file.type)) {
        window.alert("Please choose a PNG, JPG, WEBP or GIF image.");
        photoInput.value = "";
        return;
      }

      if (file.size > 8 * 1024 * 1024) {
        window.alert("That photo is larger than 8 MB. Please choose a smaller image.");
        photoInput.value = "";
        return;
      }

      if (objectUrl) URL.revokeObjectURL(objectUrl);
      objectUrl = URL.createObjectURL(file);
      preview.src = objectUrl;
      preview.hidden = false;
      emptyState.hidden = true;
      changeLabel.hidden = false;
    });
  }

  /* Character counter */
  var counterInput = document.querySelector("[data-counter]");
  var counterOutput = document.querySelector("[data-counter-output]");
  if (counterInput && counterOutput) {
    var updateCounter = function () {
      counterOutput.textContent = counterInput.value.length + " / 2000";
    };
    counterInput.addEventListener("input", updateCounter);
    updateCounter();
  }

  /* Scroll reveal */
  var revealTargets = document.querySelectorAll(
    ".step-card, .cat-tile, .fixed-card, .issue-card, .insight-teaser, .builder-card, .cta-inner, .chart-card, .support-list, .auth-card"
  );

  if ("IntersectionObserver" in window && revealTargets.length) {
    var observer = new IntersectionObserver(
      function (entries) {
        entries.forEach(function (entry) {
          if (entry.isIntersecting) {
            entry.target.classList.add("is-visible");
            observer.unobserve(entry.target);
          }
        });
      },
      { threshold: 0.08, rootMargin: "0px 0px -30px 0px" }
    );

    revealTargets.forEach(function (element, index) {
      element.classList.add("js-reveal");
      element.style.transitionDelay = Math.min(index % 6, 5) * 60 + "ms";
      observer.observe(element);
    });
  }
})();
