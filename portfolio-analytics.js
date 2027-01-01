(function () {
  "use strict";

  var consentKey = "portfolio-analytics-consent";
  var alreadyLoaded = false;
  var caseViewTracked = false;

  function hasConsent() {
    try {
      return window.localStorage.getItem(consentKey) === "accepted" ||
        window.portfolioConsentChoice === "accepted";
    } catch (error) {
      return window.portfolioConsentChoice === "accepted";
    }
  }

  function trackEvent(name, parameters) {
    if (!hasConsent() || typeof window.gtag !== "function") return;
    window.gtag("event", name, parameters || {});
  }

  function pageLanguage() {
    return (document.documentElement.lang || "pt-BR").toLowerCase().indexOf("en") === 0 ? "en" : "pt";
  }

  function currentCaseId() {
    var path = window.location.pathname || "";
    if (!/(^|\/)(cases\/|case|projeto-|project-)/i.test(path)) return "";
    var filename = path.split("/").filter(Boolean).pop() || "";
    return filename.replace(/\.html?$/i, "").replace(/[^a-zA-Z0-9_-]/g, "_").slice(0, 100);
  }

  function trackCaseView() {
    var caseId = currentCaseId();
    if (!caseId || caseViewTracked) return;
    trackEvent("portfolio_case_view", {
      case_id: caseId,
      page_language: pageLanguage()
    });
    caseViewTracked = true;
  }

  function loadAnalytics() {
    if (alreadyLoaded || !hasConsent()) return;
    alreadyLoaded = true;

    var provider = window.PORTFOLIO_ANALYTICS_PROVIDER;
    var ga4Id = window.PORTFOLIO_GA4_MEASUREMENT_ID;
    var counterId = window.PORTFOLIO_COUNTER_ID;

    if (ga4Id) window["ga-disable-" + ga4Id] = false;

    if (provider === "ga4" && ga4Id) {
      var gaScript = document.createElement("script");
      gaScript.async = true;
      gaScript.src = "https://www.googletagmanager.com/gtag/js?id=" + encodeURIComponent(ga4Id);
      document.head.appendChild(gaScript);
      window.dataLayer = window.dataLayer || [];
      window.gtag = window.gtag || function () { window.dataLayer.push(arguments); };
      window.gtag("js", new Date());
      window.gtag("config", ga4Id, { anonymize_ip: true, transport_type: "beacon" });
      trackCaseView();
      return;
    }

    if (counterId) {
      var counterScript = document.createElement("script");
      counterScript.src = "https://cdn.counter.dev/script.js";
      counterScript.dataset.id = counterId;
      counterScript.dataset.utcoffset = "-3";
      counterScript.async = true;
      document.head.appendChild(counterScript);
    }
  }

  document.addEventListener("click", function (event) {
    var link = event.target && event.target.closest ? event.target.closest("a") : null;
    if (!link || !hasConsent()) return;

    var href = link.getAttribute("href") || "";
    var normalizedHref = href.toLowerCase();
    var sourceSection = (link.closest("section[id]") && link.closest("section[id]").id) || "page";

    if (link.hasAttribute("data-lang")) {
      trackEvent("portfolio_language_switch", {
        target_language: link.getAttribute("data-lang") === "en" ? "en" : "pt",
        source_language: pageLanguage()
      });
      return;
    }

    if (/\.pdf(?:$|[?#])/i.test(href)) {
      var filename = href.split("/").pop().split(/[?#]/)[0];
      var isResume = /(curriculo|curriculum|resume|cv)/i.test(filename);
      var documentLanguage = /-en(?:\.|$)/i.test(filename) || /resume/i.test(filename) ? "en" :
        /-pt(?:\.|$)/i.test(filename) || /curriculo/i.test(filename) ? "pt" : pageLanguage();
      trackEvent("portfolio_document_download", {
        document_type: isResume ? "resume" : "portfolio_artifact",
        document_language: documentLanguage,
        source_section: sourceSection
      });
      return;
    }

    if (/^(mailto:|https?:\/\/wa\.me\/|https?:\/\/api\.whatsapp\.com\/)/i.test(href) ||
        /linkedin\.com\//i.test(normalizedHref)) {
      var channel = normalizedHref.indexOf("mailto:") === 0 ? "email" :
        /linkedin\.com\//i.test(normalizedHref) ? "linkedin" : "whatsapp";
      trackEvent("portfolio_contact_click", {
        contact_channel: channel,
        link_placement: link.classList.contains("sticky-cta") ? "floating" :
          sourceSection === "page" ? "navigation_or_other" : sourceSection
      });
      return;
    }

    if (/(^|\/)(cases\/|case|projeto-|project-)/i.test(href)) {
      var caseId = href.split("/").pop().split(/[?#]/)[0].replace(/\.html?$/i, "");
      trackEvent("portfolio_case_open", {
        case_id: caseId.slice(0, 100),
        source_section: sourceSection,
        page_language: pageLanguage()
      });
    }
  }, true);

  window.portfolioTrackEvent = trackEvent;
  window.portfolioLoadAnalytics = loadAnalytics;
  window.portfolioRevokeAnalytics = function () {
    alreadyLoaded = false;
    var ga4Id = window.PORTFOLIO_GA4_MEASUREMENT_ID;
    if (ga4Id) window["ga-disable-" + ga4Id] = true;
  };

  if (hasConsent()) loadAnalytics();
})();