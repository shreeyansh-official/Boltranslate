const el = (id) => document.getElementById(id);
const source = el("source");
const upload = el("audio");
const output = el("output");
const record = el("record");
const sourceLang = el("source-lang");
const targetLang = el("target-lang");
let examplesUsed = 0;
let recorder;
let recording = false;
let busy = false;
const examples = [
  "Charging port बदलायला आठशे रुपये लागतील. फोन शुक्रवारी घेऊन जा.",
  "A125 चा display connector बदला. खर्च ₹950 आहे.",
  "चार्जरसाठी 65 W लागतात. बॅटरी बदलायला ₹1,500 लागतील.",
];

function message(text, error = false) {
  el("status").textContent = text;
  el("status").classList.toggle("error", error);
}

function refresh() {
  el("count").textContent = source.value.length + " / 500";
  el("translate").disabled = busy || recording || !source.value.trim() || !sourceLang.value || !targetLang.value;
  el("example").disabled = busy || recording || sourceLang.value !== "mar_Deva";
  sourceLang.disabled = targetLang.disabled = busy || recording || !sourceLang.options.length;
  source.readOnly = busy || recording;
  record.disabled = busy || !sourceLang.options.length;
  upload.disabled = busy || recording || !sourceLang.options.length;
  document.querySelector(".upload").classList.toggle("disabled", upload.disabled);
}

function clearResult() {
  output.textContent = "Your translation appears here.";
  output.classList.add("placeholder");
  el("baseline").hidden = true;
  el("copy").disabled = true;
  el("check-list").replaceChildren();
  el("check-summary").textContent = "";
  el("check-message").textContent = sourceLang.value === "mar_Deva" && targetLang.value === "eng_Latn" ? "Translate repair text to compare recognized details across languages." : "Repair detail checks are available for Marathi to English.";
}

async function request(path, options) {
  const response = await fetch(path, { method: "POST", ...options });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(typeof data.detail === "string" ? data.detail : "The request failed. Try again or check the model setup.");
  }
  return data;
}

function render(data) {
  output.textContent = data.translation;
  output.classList.remove("placeholder");
  el("copy").disabled = false;
  el("baseline").hidden = data.translation === data.baseline;
  el("baseline-text").textContent = data.baseline;
  if (sourceLang.value !== "mar_Deva" || targetLang.value !== "eng_Latn") {
    el("check-message").textContent = "Repair detail checks are available for Marathi to English.";
    return;
  }
  const matches = data.details.filter((detail) => detail.ok).length;
  el("check-summary").textContent = data.details.length ? matches + " matched" : "";
  el("check-message").textContent = data.details.length
    ? "Checks compare recognized details against the input or transcript."
    : "No supported prices, measurements, days, dates, or part names were found.";
  el("check-list").replaceChildren(...data.details.map((detail) => {
    const item = document.createElement("li");
    const label = document.createElement("strong");
    label.textContent = detail.kind + " · " + detail.value;
    const state = document.createElement("span");
    state.textContent = detail.ok ? "Matched" : "Review · input " + detail.expected + ", output " + detail.found;
    state.classList.toggle("review", !detail.ok);
    item.append(label, state);
    return item;
  }));
}

source.addEventListener("input", () => { clearResult(); message(""); refresh(); });

el("example").addEventListener("click", () => {
  source.value = examples[examplesUsed++ % examples.length];
  source.dispatchEvent(new Event("input"));
  source.focus();
});

el("translate").addEventListener("click", async () => {
  busy = true;
  refresh();
  message("Translating…");
  try {
    const data = await request("/api/translate", {
      headers: { "Content-Type": "application/json" }, body: JSON.stringify({ text: source.value, source_lang: sourceLang.value, target_lang: targetLang.value }),
    });
    render(data);
    message(data.strategy === "protected" ? "Restored recognized details. Compare the two translations to check sentence meaning." : "");
  } catch (error) { message(error.message, true); }
  finally { busy = false; refresh(); }
});

async function sendAudio(file) {
  if (busy || !file) return;
  busy = true;
  refresh();
  message("Transcribing…");
  const form = new FormData();
  form.append("audio", file, file.name || "recording.webm");
  try {
    const data = await request("/api/transcribe", { body: form });
    if (data.text.length > 500) throw new Error("The transcript exceeds 500 characters. Try a shorter clip.");
    sourceLang.value = "mar_Deva";
    source.value = data.text;
    clearResult();
    message("Transcript ready. Review it before translating.");
  } catch (error) { message(error.message, true); }
  finally { busy = false; upload.value = ""; refresh(); }
}

upload.addEventListener("change", () => sendAudio(upload.files[0]));

record.addEventListener("click", async () => {
  if (recording) { recorder.stop(); return; }
  if (!navigator.mediaDevices?.getUserMedia || !window.MediaRecorder) {
    message("Microphone recording requires a supported browser and a secure connection. You can upload a clip.", true);
    return;
  }
  record.disabled = true;
  let stream;
  try {
    stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    recorder = new MediaRecorder(stream);
    const chunks = [];
    recorder.addEventListener("dataavailable", (event) => chunks.push(event.data));
    const stopTimer = setTimeout(() => {
      if (recorder.state !== "inactive") recorder.stop();
    }, 55_000);
    recorder.addEventListener("stop", () => {
      clearTimeout(stopTimer);
      stream.getTracks().forEach((track) => track.stop());
      recording = false;
      record.textContent = "Record Marathi audio";
      sendAudio(new Blob(chunks, { type: recorder.mimeType }));
    });
    recorder.start();
    recording = true;
    record.textContent = "Stop recording";
    message("Recording… up to 55 seconds.");
  } catch {
    stream?.getTracks().forEach((track) => track.stop());
    message("The microphone could not start. Check browser permissions or upload a clip.", true);
  } finally { refresh(); }
});

el("copy").addEventListener("click", async () => {
  try { await navigator.clipboard.writeText(output.textContent); message("Translation copied."); }
  catch { message("Select the translation and copy it manually.", true); }
});
refresh();

for (const select of [sourceLang, targetLang]) {
  select.addEventListener("change", () => { clearResult(); message(""); refresh(); });
}
async function loadLanguages() {
  try {
    const response = await fetch("/api/languages");
    if (!response.ok) throw new Error();
    const codes = await response.json();
    const names = new Intl.DisplayNames(["en"], { type: "language" });
    const scripts = new Intl.DisplayNames(["en"], { type: "script" });
    const options = codes.map((code) => {
      const [language, script] = code.split("_");
      return { code, label: `${names.of(language) || language} (${scripts.of(script) || script}) — ${code}` };
    }).sort((a, b) => a.label.localeCompare(b.label));
    for (const select of [sourceLang, targetLang]) {
      for (const option of options) select.add(new Option(option.label, option.code));
    }
    sourceLang.value = "mar_Deva";
    targetLang.value = "eng_Latn";
    clearResult();
  } catch {
    message("Could not load language choices. Refresh the page and try again.", true);
  } finally { refresh(); }
}
loadLanguages();
