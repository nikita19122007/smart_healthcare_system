/**
 * Smart Healthcare Portal - Interactive Helpers
 * Handles symptom quick-chips, hospital comparison tray, and Leaflet/OpenStreetMap rendering.
 */

(function () {
  "use strict";

  // 1. Symptom Quick-Chip buttons populate target input & optionally submit
  document.querySelectorAll("[data-symptom-chip]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const query = btn.getAttribute("data-symptom-chip") || "";
      const targetId = btn.getAttribute("data-target") || "symptomsInput";
      const input = document.getElementById(targetId);
      if (input) {
        input.value = query;
        input.focus();
        const form = input.closest("form");
        if (form && btn.getAttribute("data-auto-submit") === "true") {
          form.submit();
        }
      }
    });
  });

  // 2. Hospital Comparison Selection Tray (persisted in sessionStorage)
  const COMPARE_KEY = "sh_compare_ids";
  const tray = document.getElementById("compareTray");
  const trayCount = document.getElementById("compareCount");
  const trayLink = document.getElementById("compareGoBtn");
  const clearBtn = document.getElementById("compareClearBtn");

  function getCompareIds() {
    try {
      const raw = sessionStorage.getItem(COMPARE_KEY);
      const parsed = raw ? JSON.parse(raw) : [];
      return Array.isArray(parsed) ? parsed.map(String) : [];
    } catch {
      return [];
    }
  }

  function setCompareIds(ids) {
    const unique = Array.from(new Set(ids.map(String))).slice(0, 4);
    sessionStorage.setItem(COMPARE_KEY, JSON.stringify(unique));
    updateCompareUI(unique);
  }

  function updateCompareUI(ids) {
    document.querySelectorAll(".compare-checkbox").forEach((cb) => {
      cb.checked = ids.includes(String(cb.value));
    });
    if (!tray || !trayCount || !trayLink) return;
    if (ids.length > 0) {
      tray.classList.remove("d-none");
      trayCount.textContent = String(ids.length);
      const baseUrl = trayLink.getAttribute("data-base-url") || "/hospitals/compare";
      trayLink.href = `${baseUrl}?ids=${encodeURIComponent(ids.join(","))}`;
    } else {
      tray.classList.add("d-none");
    }
  }

  document.querySelectorAll(".compare-checkbox").forEach((cb) => {
    cb.addEventListener("change", () => {
      const current = getCompareIds();
      const val = String(cb.value);
      if (cb.checked) {
        if (current.length >= 4) {
          cb.checked = false;
          alert("You can compare up to 4 hospitals at a time.");
          return;
        }
        setCompareIds([...current, val]);
      } else {
        setCompareIds(current.filter((id) => id !== val));
      }
    });
  });

  if (clearBtn) {
    clearBtn.addEventListener("click", () => setCompareIds([]));
  }
  updateCompareUI(getCompareIds());

  // 3. District -> Coordinate Autofill on Hospital Registration / Edit
  const districtSelect = document.getElementById("districtCoordSelect");
  const latInput = document.getElementById("latitudeInput");
  const lngInput = document.getElementById("longitudeInput");
  if (districtSelect && latInput && lngInput && window.TN_DISTRICT_COORDS) {
    districtSelect.addEventListener("change", () => {
      const coords = window.TN_DISTRICT_COORDS[districtSelect.value];
      if (coords && (!latInput.value || latInput.dataset.autoFilled === "true")) {
        latInput.value = coords[0];
        lngInput.value = coords[1];
        latInput.dataset.autoFilled = "true";
        lngInput.dataset.autoFilled = "true";
      }
    });
  }
})();

/**
 * Initialize a Leaflet OpenStreetMap view for multiple hospital markers.
 */
window.initHospitalDirectoryMap = function (containerId, hospitals) {
  const el = document.getElementById(containerId);
  if (!el || typeof L === "undefined") return;

  const defaultCenter = [11.1271, 78.6569]; // Tamil Nadu center
  const map = L.map(containerId).setView(defaultCenter, 7);

  L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
    maxZoom: 18,
    attribution: "&copy; OpenStreetMap contributors",
  }).addTo(map);

  if (!Array.isArray(hospitals) || hospitals.length === 0) return;

  const bounds = [];
  hospitals.forEach((h) => {
    if (typeof h.lat !== "number" || typeof h.lng !== "number") return;
    bounds.push([h.lat, h.lng]);
    const emergencyTag = h.emergency
      ? '<span style="color:#b71c1c;font-weight:600;">24x7 Emergency</span><br>'
      : "";
    const popupHtml = `
      <div style="min-width:190px">
        <strong>${escapeHtml(h.name)}</strong><br>
        <small>${escapeHtml(h.type)} &bull; ${escapeHtml(h.city)}, ${escapeHtml(h.district)} - ${escapeHtml(h.pincode)}</small><br>
        ${emergencyTag}
        <a href="${encodeURI(h.url)}" style="font-weight:600;">View Hospital Details &rarr;</a>
      </div>`;
    L.marker([h.lat, h.lng]).addTo(map).bindPopup(popupHtml);
  });

  if (bounds.length === 1) {
    map.setView(bounds[0], 13);
  } else if (bounds.length > 1) {
    map.fitBounds(bounds, { padding: [30, 30] });
  }
};

function escapeHtml(str) {
  return String(str || "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#039;");
}
