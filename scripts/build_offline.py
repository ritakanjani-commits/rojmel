import os, re, subprocess

with open("index.html", "r", encoding="utf-8") as f:
    html = f.read()

def must_replace(text, old, new, label):
    if old not in text:
        raise SystemExit(f"ERROR: Could not find {label}")
    return text.replace(old, new, 1)

html = must_replace(html, "<title>Rojmel</title>", "<title>Rojmel Offline</title>", "title")
html = must_replace(
    html,
    '<label for="scriptUrlInput">Apps Script Web App URL</label><input type="url" id="scriptUrlInput" placeholder="https://script.google.com/macros/s/.../exec">',
    "",
    "scriptUrlInput"
)
html = must_replace(
    html,
    '<button class="primary-btn" style="background:#475569;margin-top:10px" onclick="syncFromSheet()">Refresh from Google Sheet</button>',
    '<div style="margin-top:12px;font-size:12px;color:#64748b;text-align:center">100% Offline Mode &bull; Saara data sirf is phone me save rehta hai.</div>',
    "syncFromSheet button"
)
html = must_replace(
    html,
    'href="https://ritakanjani-commits.github.io/rojmel/Rojmel.apk"',
    'href="https://ritakanjani-commits.github.io/rojmel/Rojmel-Offline.apk"',
    "voiceApkBtn link"
)
html = must_replace(html, 'const URL_KEY = "rojmel_script_url";\n', "", "URL_KEY")

html = re.sub(
    r'function sanitizeSheetName\(raw\)\s*\{[\s\S]*?function getActiveSheetName\(\)\s*\{[\s\S]*?return derived;\s*\}\n',
    "",
    html,
    count=1
)

old_create = '''const sheetName = makeUniqueSheetName(name, books, null);
const newBook = { id: "book_" + Date.now(), name, sheetName };
books.push(newBook);
saveBooks(books);
const url = getScriptUrl();
if (url) {
fetch(url, {
method: "POST",
mode: "no-cors",
headers: { "Content-Type": "application/json" },
body: JSON.stringify({ action: "create_book", sheet: sheetName })
}).catch(() => {});
}'''
html = must_replace(html, old_create, 'const newBook = { id: "book_" + Date.now(), name };\nbooks.push(newBook);\nsaveBooks(books);', "create_book")

html = must_replace(html, 'function getScriptUrl() {\nreturn localStorage.getItem(URL_KEY) || "";\n}\n', "", "getScriptUrl")

old_summary = '''const url = getScriptUrl();
const el = document.getElementById("syncStatus");
if (url) {
const label = isDefaultBook() ? 'Google Sheet connected' : 'Google Sheet connected (' + escapeHTML(getActiveSheetName()) + ')';
el.innerHTML = '<span class="sync-dot ok"></span>' + label;
} else {
el.innerHTML = '<span class="sync-dot"></span>Local mode (Setup me Apps Script URL daalein)';
}'''
html = must_replace(html, old_summary, 'const el = document.getElementById("syncStatus");\nif (el) {\nel.innerHTML = \'<span class="sync-dot ok"></span>Offline mode (data phone me save hai)\';\n}', "summary_sync")

html = must_replace(
    html,
    'if (id === "settingsScreen") {\ndocument.getElementById("scriptUrlInput").value = getScriptUrl();\ndocument.getElementById("openingSilakInput").value = getBaseSilak() || "";\n}',
    'if (id === "settingsScreen") {\ndocument.getElementById("openingSilakInput").value = getBaseSilak() || "";\n}',
    "openScreen settingsScreen"
)

old_sync_bg = '''function syncSheetInBackground(url, payload, okMsg, failMsg) {
if (!url) return;
const syncEl = document.getElementById("syncStatus");
if (syncEl) syncEl.textContent = "Google Sheet me sync ho raha hai...";
try {
fetch(url, {
method: "POST",
mode: "no-cors",
keepalive: true,
headers: { "Content-Type": "application/json" },
body: JSON.stringify(payload)
}).then(() => {
if (syncEl) syncEl.textContent = okMsg || "Google Sheet me save ho gaya!";
}).catch(() => {
if (syncEl) syncEl.textContent = failMsg || "Phone me save hai, sheet sync failed.";
});
} catch (err) {
if (syncEl) syncEl.textContent = failMsg || "Phone me save hai, sheet sync failed.";
}
}
'''
html = must_replace(html, old_sync_bg, "", "syncSheetInBackground")

html = must_replace(html, 'const url = getScriptUrl();\nconst sheetName = getActiveSheetName();\n', "", "save vars")
html = must_replace(html, '''if (url) {
syncSheetInBackground(
url,
{ action: "update", sheet: sheetName, oldEntry, entry: updated },
"Google Sheet update ho gayi!",
"Phone me update hai, sheet sync failed."
);
}
''', "", "save update sync")
html = must_replace(html, '''if (url) {
syncSheetInBackground(
url,
{ ...entry, action: "add", sheet: sheetName },
"Google Sheet me save ho gaya!",
"Phone me save hai, sheet sync failed."
);
}
''', "", "save add sync")
html = must_replace(html, '''const url = getScriptUrl();
const sheetName = getActiveSheetName();
if (url) {
syncSheetInBackground(
url,
{ action: "delete", sheet: sheetName, entry: removed },
"Google Sheet se delete ho gayi!",
"Phone se delete hai, sheet sync failed."
);
}
''', "", "delete sync")

old_settings = '''function saveSettings() {
const url = document.getElementById("scriptUrlInput").value.trim();
const silak = document.getElementById("openingSilakInput").value.trim();
localStorage.setItem(URL_KEY, url);
localStorage.setItem(silakStorageKey(), silak || "0");
document.getElementById("settingsStatus").textContent = "Setup save ho gaya!";
updateHomeSummary();
}
async function syncFromSheet() {
const status = document.getElementById("settingsStatus");
const url = getScriptUrl();
if (!url) {
status.textContent = "Pehle Apps Script URL daalein.";
return;
}
const sheetName = getActiveSheetName();
status.textContent = "Sheet (" + sheetName + ") se data la rahe hain...";
try {
const res = await fetch(url + "?action=list&sheet=" + encodeURIComponent(sheetName));
const data = await res.json();
if (Array.isArray(data.entries)) {
setEntries(data.entries);
rebuildAccountsFromEntries(data.entries);
status.textContent = "Sync complete (" + sheetName + ")! " + data.entries.length + " entries mili.";
updateHomeSummary();
} else {
status.textContent = "Sheet response valid nahi hai.";
}
} catch (e) {
status.textContent = "Sync error: " + e.message;
}
}'''
html = must_replace(html, old_settings, '''function saveSettings() {
const silak = document.getElementById("openingSilakInput").value.trim();
localStorage.setItem(silakStorageKey(), silak || "0");
document.getElementById("settingsStatus").textContent = "Setup save ho gaya!";
updateHomeSummary();
}''', "settings fns")

bad = ["script.google.com", "fetch(", "syncSheetInBackground", "syncFromSheet", "scriptUrlInput", "URL_KEY", "create_book", "getScriptUrl", "getActiveSheetName", "sanitizeSheetName", "makeUniqueSheetName", "Google Sheet", "Apps Script", "/Rojmel.apk"]
left = [t for t in bad if t.lower() in html.lower()]
if left:
    raise SystemExit(f"ERROR: Leftover sheet references in offline.html: {left}")

with open("offline.html", "w", encoding="utf-8") as f:
    f.write(html)

m = re.search(r"<script>([\s\S]*?)</script>", html)
if not m:
    raise SystemExit("ERROR: No <script> tag found")
with open("/tmp/offline_syntax_check.js", "w", encoding="utf-8") as f:
    f.write(m.group(1))
subprocess.run(["node", "--check", "/tmp/offline_syntax_check.js"], check=True)
print("OK offline.html generated:", len(html.encode("utf-8")), "bytes")

with open(".github/workflows/build-apk.yml", "r", encoding="utf-8") as f:
    yml = f.read()

m_java = re.search(r"cat << 'INNER_EOF' > android-app/app/src/main/java/com/rojmel/app/MainActivity\.java\n([\s\S]*?)\n\s*INNER_EOF", yml)
if not m_java:
    raise SystemExit("ERROR: Could not extract MainActivity.java")

lines = m_java.group(1).splitlines()
min_indent = min((len(l) - len(l.lstrip()) for l in lines if l.strip()), default=0)
java = "\n".join(l[min_indent:] if len(l) >= min_indent else l for l in lines) + "\n"

java = must_replace(java, "package com.rojmel.app;", "package com.rojmel.offline;", "java package")
java = re.sub(r'^\s*private static final String LIVE_URL = "[^"]*";\s*\n', "", java, flags=re.M)
java = must_replace(java, 'private static final String LOCAL_URL = "file:///android_asset/index.html";', 'private static final String LOCAL_URL = "file:///android_asset/offline.html";', "LOCAL_URL")
java = re.sub(
    r'if\s*\(\s*request\s*!=\s*null\s*&&\s*request\.isForMainFrame\(\)\s*&&\s*LIVE_URL\.equals\(request\.getUrl\(\)\.toString\(\)\)\s*\)\s*\{\s*view\.loadUrl\(LOCAL_URL\);\s*\}',
    "",
    java
)
java = must_replace(java, "webView.loadUrl(LIVE_URL);", "webView.loadUrl(LOCAL_URL);", "loadUrl")

for bad_java in ["com.rojmel.app", "LIVE_URL", "index.html"]:
    if bad_java in java:
        raise SystemExit(f"ERROR: Leftover {bad_java} in MainActivity.java")

out_java_dir = "android-offline-app/app/src/main/java/com/rojmel/offline"
os.makedirs(out_java_dir, exist_ok=True)
with open(os.path.join(out_java_dir, "MainActivity.java"), "w", encoding="utf-8") as f:
    f.write(java)
print("OK MainActivity.java generated:", len(java.encode("utf-8")), "bytes")
