// Local comparison only. Fingerprints are discarded from comparison after one minute.
for (const form of document.querySelectorAll("form[data-motionpick-repeat]")) {
  const field = form.querySelector("[data-repeat-message]");
  let submitting = false;
  let reported = null;
  form.addEventListener("submit", () => {
    submitting = true;
    reported = null;
  });
  form.addEventListener("formdata", event => {
    if (!submitting) return;
    if (reported !== null) {
      event.formData.set("repeat_matches", reported);
      return;
    }
    try {
      const words = new Set(field.value.normalize("NFKC").toLowerCase().match(/[\p{L}\p{N}]+/gu) || []);
      if (words.size < 4) return;
      const now = Date.now();
      const key = "motionpick.repeat.v2";
      let history = JSON.parse(sessionStorage.getItem(key) || "[]")
        .filter(record => record.time > now - 60000);
      let salt = sessionStorage.getItem("motionpick.repeat.salt");
      if (!salt || !history.length) {
        salt = String(crypto.getRandomValues(new Uint32Array(1))[0]);
        sessionStorage.setItem("motionpick.repeat.salt", salt);
      }
      const tokens = Array.from(words, word => {
        let hash = Number(salt);
        for (const letter of word) hash = Math.imul(hash ^ letter.codePointAt(0), 16777619);
        return hash >>> 0;
      });
      const current = new Set(tokens);
      const matches = history.filter(record => {
        const shared = record.tokens.filter(token => current.has(token)).length;
        return shared / (tokens.length + record.tokens.length - shared) >= 0.7;
      }).length;
      reported = String(matches);
      event.formData.set("repeat_matches", reported);
      history.push({time: now, tokens});
      sessionStorage.setItem(key, JSON.stringify(history.slice(-32)));
    } catch {
      // The normal submission still works when browser storage is unavailable.
    }
  });
}
