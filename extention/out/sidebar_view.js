"use strict";
var __createBinding = (this && this.__createBinding) || (Object.create ? (function(o, m, k, k2) {
    if (k2 === undefined) k2 = k;
    var desc = Object.getOwnPropertyDescriptor(m, k);
    if (!desc || ("get" in desc ? !m.__esModule : desc.writable || desc.configurable)) {
      desc = { enumerable: true, get: function() { return m[k]; } };
    }
    Object.defineProperty(o, k2, desc);
}) : (function(o, m, k, k2) {
    if (k2 === undefined) k2 = k;
    o[k2] = m[k];
}));
var __setModuleDefault = (this && this.__setModuleDefault) || (Object.create ? (function(o, v) {
    Object.defineProperty(o, "default", { enumerable: true, value: v });
}) : function(o, v) {
    o["default"] = v;
});
var __importStar = (this && this.__importStar) || (function () {
    var ownKeys = function(o) {
        ownKeys = Object.getOwnPropertyNames || function (o) {
            var ar = [];
            for (var k in o) if (Object.prototype.hasOwnProperty.call(o, k)) ar[ar.length] = k;
            return ar;
        };
        return ownKeys(o);
    };
    return function (mod) {
        if (mod && mod.__esModule) return mod;
        var result = {};
        if (mod != null) for (var k = ownKeys(mod), i = 0; i < k.length; i++) if (k[i] !== "default") __createBinding(result, mod, k[i]);
        __setModuleDefault(result, mod);
        return result;
    };
})();
Object.defineProperty(exports, "__esModule", { value: true });
exports.CodeBriefSidebarProvider = void 0;
const vscode = __importStar(require("vscode"));
const http = __importStar(require("http"));
function httpPost(backendUrl, data) {
    return new Promise((resolve, reject) => {
        const body = JSON.stringify(data);
        // URL'yi parçala
        const url = new URL(backendUrl);
        const options = {
            hostname: url.hostname,
            port: parseInt(url.port) || 8000,
            path: '/generate-report',
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Content-Length': Buffer.byteLength(body),
            },
        };
        const req = http.request(options, (res) => {
            let responseData = '';
            res.on('data', (chunk) => { responseData += chunk.toString(); });
            res.on('end', () => {
                try {
                    const parsed = JSON.parse(responseData);
                    resolve(parsed);
                }
                catch {
                    reject(new Error(`Backend geçersiz JSON döndürdü: ${responseData.slice(0, 200)}`));
                }
            });
        });
        req.setTimeout(300000, () => {
            req.destroy();
            reject(new Error('İstek zaman aşımına uğradı (5 dakika). Proje çok büyük olabilir.'));
        });
        req.on('error', (err) => {
            if (err.code === 'ECONNREFUSED') {
                reject(new Error(`Backend'e bağlanılamadı (${backendUrl}). Lütfen backend'in çalıştığından emin olun.`));
            }
            else {
                reject(err);
            }
        });
        req.write(body);
        req.end();
    });
}
class CodeBriefSidebarProvider {
    constructor(_extensionUri) {
        this._extensionUri = _extensionUri;
    }
    resolveWebviewView(webviewView, _context, _token) {
        this._view = webviewView;
        webviewView.webview.options = {
            enableScripts: true,
            localResourceRoots: [this._extensionUri],
        };
        webviewView.webview.html = this._buildHtml();
        // WebView'den gelen mesajları dinle
        webviewView.webview.onDidReceiveMessage(async (message) => {
            switch (message.command) {
                case 'generateReport':
                    if (message.data) {
                        await this._handleGenerate(message.data);
                    }
                    break;
                case 'openPdf':
                    if (message.path) {
                        const uri = vscode.Uri.file(message.path);
                        await vscode.env.openExternal(uri);
                    }
                    break;
                case 'selectProjectFolder': {
                    const folder = await vscode.window.showOpenDialog({
                        canSelectFiles: false,
                        canSelectFolders: true,
                        canSelectMany: false,
                        openLabel: 'Proje Klasörünü Seç',
                    });
                    if (folder && folder.length > 0) {
                        this._post({ command: 'folderSelected', path: folder[0].fsPath });
                    }
                    break;
                }
            }
        });
    }
    // ----------------------------------------------------------------
    // Backend isteği
    // ----------------------------------------------------------------
    async _handleGenerate(data) {
        const config = vscode.workspace.getConfiguration('codebrief');
        const backendUrl = config.get('backendUrl') || 'http://localhost:8000';
        this._post({ command: 'setStatus', status: 'loading', message: 'Kodlar okunuyor, Gemini analiz ediyor...\n(Bu işlem 1-3 dakika sürebilir)' });
        try {
            const result = await httpPost(backendUrl, data);
            if (result.status === 'error') {
                this._post({ command: 'setStatus', status: 'error', message: result.message || 'Bilinmeyen backend hatası.' });
                return;
            }
            this._post({
                command: 'setStatus',
                status: 'success',
                message: 'Rapor başarıyla oluşturuldu!',
                filePath: result.file_path,
            });
        }
        catch (err) {
            const msg = err instanceof Error ? err.message : String(err);
            this._post({ command: 'setStatus', status: 'error', message: msg });
        }
    }
    _post(data) {
        this._view?.webview.postMessage(data);
    }
    // ----------------------------------------------------------------
    // HTML
    // ----------------------------------------------------------------
    _buildHtml() {
        const workspaceFolder = vscode.workspace.workspaceFolders?.[0]?.uri?.fsPath ?? '';
        // Windows backslash'leri JS string'inde kaçır
        const defaultPath = workspaceFolder.replace(/\\/g, '\\\\');
        return /* html */ `<!DOCTYPE html>
<html lang="tr">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>CodeBrief AI</title>
<style>
  *, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }

  body {
    font-family: var(--vscode-font-family);
    font-size: var(--vscode-font-size);
    color: var(--vscode-foreground);
    background: var(--vscode-sideBar-background);
    padding: 0 12px 24px;
  }

  /* ── HEADER ── */
  .header {
    text-align: center;
    padding: 16px 0 12px;
    margin-bottom: 4px;
    border-bottom: 1px solid var(--vscode-widget-border, #333);
  }
  .header-title {
    font-size: 14px;
    font-weight: 700;
    letter-spacing: 0.4px;
  }
  .header-sub {
    font-size: 11px;
    color: var(--vscode-descriptionForeground);
    margin-top: 3px;
  }
  .badge {
    display: inline-block;
    background: var(--vscode-activityBarBadge-background, #0078d4);
    color: var(--vscode-activityBarBadge-foreground, #fff);
    font-size: 9px;
    padding: 2px 7px;
    border-radius: 10px;
    margin-top: 6px;
    font-weight: 700;
    letter-spacing: 0.8px;
    text-transform: uppercase;
  }

  /* ── SECTION LABEL ── */
  .section-label {
    font-size: 10px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 1px;
    color: var(--vscode-descriptionForeground);
    margin: 16px 0 8px;
  }

  /* ── FORM GROUP ── */
  .form-group { margin-bottom: 8px; }

  label {
    display: block;
    font-size: 11px;
    color: var(--vscode-descriptionForeground);
    margin-bottom: 4px;
  }

  input[type="text"] {
    width: 100%;
    padding: 6px 8px;
    background: var(--vscode-input-background);
    border: 1px solid var(--vscode-input-border, #555);
    color: var(--vscode-input-foreground);
    font-size: 12px;
    border-radius: 3px;
    outline: none;
    font-family: var(--vscode-font-family);
    transition: border-color 0.15s;
  }
  input[type="text"]:focus { border-color: var(--vscode-focusBorder, #0078d4); }
  input[type="text"]::placeholder { opacity: 0.5; }

  /* ── PATH GROUP ── */
  .path-group { display: flex; gap: 5px; }
  .path-group input { flex: 1; font-size: 11px; }

  /* ── SECONDARY BUTTON ── */
  .btn-sm {
    padding: 5px 9px;
    background: var(--vscode-button-secondaryBackground, #3a3d41);
    color: var(--vscode-button-secondaryForeground, #ccc);
    border: none;
    border-radius: 3px;
    font-size: 11px;
    cursor: pointer;
    white-space: nowrap;
    font-family: var(--vscode-font-family);
    transition: opacity 0.15s;
  }
  .btn-sm:hover { opacity: 0.85; }

  /* ── LOGO AREA ── */
  .logo-area {
    border: 1px dashed var(--vscode-input-border, #555);
    border-radius: 4px;
    padding: 10px;
    text-align: center;
    cursor: pointer;
    background: var(--vscode-input-background);
    transition: border-color 0.2s;
    user-select: none;
  }
  .logo-area:hover { border-color: var(--vscode-focusBorder, #0078d4); }
  .logo-area.has-logo { border-style: solid; border-color: #4caf50; }
  .logo-hint { font-size: 10px; color: var(--vscode-descriptionForeground); }
  .logo-name { font-size: 11px; color: #4caf50; margin-top: 4px; }
  .logo-clear {
    display: none;
    font-size: 10px;
    color: var(--vscode-errorForeground, #f44);
    cursor: pointer;
    margin-top: 5px;
    text-align: right;
  }
  .logo-clear.visible { display: block; }

  /* ── DIVIDER ── */
  .divider {
    border: none;
    border-top: 1px solid var(--vscode-widget-border, #333);
    margin: 14px 0;
  }

  /* ── GENERATE BUTTON ── */
  .btn-generate {
    width: 100%;
    padding: 10px;
    background: var(--vscode-button-background, #0078d4);
    color: var(--vscode-button-foreground, #fff);
    border: none;
    border-radius: 4px;
    font-size: 13px;
    font-weight: 700;
    cursor: pointer;
    margin-top: 18px;
    font-family: var(--vscode-font-family);
    letter-spacing: 0.3px;
    transition: opacity 0.2s;
  }
  .btn-generate:hover:not(:disabled) { opacity: 0.88; }
  .btn-generate:disabled { opacity: 0.45; cursor: not-allowed; }

  /* ── STATUS AREA ── */
  .status-area { margin-top: 14px; display: none; }
  .status-area.visible { display: block; }

  .status-card {
    border-radius: 4px;
    padding: 10px 12px;
    background: var(--vscode-input-background);
    font-size: 11px;
    line-height: 1.5;
    display: none;
  }
  .status-card.visible { display: block; }

  .status-loading { border-left: 3px solid var(--vscode-progressBar-background, #3794ff); }
  .status-success { border-left: 3px solid #4caf50; }
  .status-error   { border-left: 3px solid var(--vscode-errorForeground, #f44336); }

  .loading-inner { display: flex; align-items: center; gap: 9px; }

  .spinner {
    width: 14px; height: 14px; flex-shrink: 0;
    border: 2px solid transparent;
    border-top-color: var(--vscode-progressBar-background, #3794ff);
    border-radius: 50%;
    animation: spin 0.7s linear infinite;
  }
  @keyframes spin { to { transform: rotate(360deg); } }

  .loading-text { color: var(--vscode-descriptionForeground); }

  .btn-open-pdf {
    display: block; width: 100%; margin-top: 8px;
    padding: 7px; background: var(--vscode-button-background, #0078d4);
    color: var(--vscode-button-foreground, #fff); border: none;
    border-radius: 3px; font-size: 11px; cursor: pointer;
    font-family: var(--vscode-font-family); font-weight: 600;
    transition: opacity 0.15s;
  }
  .btn-open-pdf:hover { opacity: 0.85; }
</style>
</head>
<body>

<!-- HEADER -->
<div class="header">
  <div class="header-title">📄 CodeBrief AI</div>
  <div class="header-sub">Yapay Zeka Destekli Rapor Oluşturucu</div>
  <div class="badge">Gemini 2.5 Pro</div>
</div>

<!-- PROJE KLASÖRÜ -->
<div class="section-label">📁 Proje Klasörü</div>

<div class="form-group">
  <div class="path-group">
    <input type="text" id="projectPath" value="${defaultPath}"
           placeholder="D:\\Projects\\benim-projem" />
    <button class="btn-sm" onclick="selectFolder()">Seç</button>
  </div>
</div>

<hr class="divider">

<!-- KİŞİSELLEŞTİRME -->
<div class="section-label">🎓 Kapak Bilgileri</div>

<div class="form-group">
  <label>Üniversite Adı</label>
  <input type="text" id="universityName" placeholder="Ondokuz Mayıs Üniversitesi" />
</div>

<div class="form-group">
  <label>Fakülte / Bölüm</label>
  <input type="text" id="departmentName"
         placeholder="Mühendislik Fakültesi — Bilgisayar Mühendisliği" />
</div>

<div class="form-group">
  <label>Ders Adı</label>
  <input type="text" id="courseName" placeholder="Yazılım Mühendisliği" />
</div>

<div class="form-group">
  <label>Proje Adı <span style="opacity:0.5">(boş = klasör adı)</span></label>
  <input type="text" id="projectName" placeholder="CodeBrief AI" />
</div>

<div class="form-group">
  <label>Öğrenci Adı</label>
  <input type="text" id="studentName" placeholder="Adınız Soyadınız" />
</div>

<!-- LOGO -->
<div class="form-group" style="margin-top: 10px">
  <label>Üniversite Logosu <span style="opacity:0.5">(isteğe bağlı)</span></label>
  <div class="logo-area" id="logoArea" onclick="document.getElementById('logoInput').click()">
    <div class="logo-hint">📎 Tıkla ve logo seç (PNG / JPG / SVG)</div>
    <div class="logo-name" id="logoName"></div>
  </div>
  <a class="logo-clear" id="logoClear" onclick="clearLogo()">✕ Logoyu kaldır</a>
  <input type="file" id="logoInput" accept="image/png,image/jpeg,image/svg+xml"
         style="display:none" onchange="handleLogo(event)" />
</div>

<!-- GENERATE BUTTON -->
<button class="btn-generate" id="generateBtn" onclick="generateReport()">
  ✨ Rapor Oluştur
</button>

<!-- STATUS -->
<div class="status-area" id="statusArea">

  <div class="status-card status-loading" id="statusLoading">
    <div class="loading-inner">
      <div class="spinner"></div>
      <div class="loading-text" id="loadingText">Analiz ediliyor...</div>
    </div>
  </div>

  <div class="status-card status-success" id="statusSuccess">
    <div>✅ <strong>Rapor başarıyla oluşturuldu!</strong></div>
    <button class="btn-open-pdf" id="openPdfBtn" onclick="openPdf()">
      📄 PDF'i Aç
    </button>
  </div>

  <div class="status-card status-error" id="statusError">
    <div id="errorText">❌ Bir hata oluştu.</div>
  </div>

</div>

<!-- Hidden state -->
<input type="hidden" id="logoBase64" />
<input type="hidden" id="generatedFilePath" />

<script>
  const vscode = acquireVsCodeApi();

  // ── Klasör seçimi ──────────────────────────────────────
  function selectFolder() {
    vscode.postMessage({ command: 'selectProjectFolder' });
  }

  // ── Logo ───────────────────────────────────────────────
  function handleLogo(event) {
    const file = event.target.files[0];
    if (!file) { return; }
    const reader = new FileReader();
    reader.onload = function(e) {
      const parts = e.target.result.split(',');
      document.getElementById('logoBase64').value = parts[1] || '';
      document.getElementById('logoName').textContent = '✓ ' + file.name;
      document.getElementById('logoArea').classList.add('has-logo');
      document.getElementById('logoClear').classList.add('visible');
    };
    reader.readAsDataURL(file);
  }

  function clearLogo() {
    document.getElementById('logoBase64').value = '';
    document.getElementById('logoName').textContent = '';
    document.getElementById('logoArea').classList.remove('has-logo');
    document.getElementById('logoClear').classList.remove('visible');
    document.getElementById('logoInput').value = '';
  }

  // ── Rapor oluştur ──────────────────────────────────────
  function generateReport() {
    const projectPath = document.getElementById('projectPath').value.trim();
    if (!projectPath) {
      showStatus('error', 'Lütfen bir proje klasörü seçin veya girin.');
      return;
    }

    const data = {
      project_path:    projectPath,
      student_name:    document.getElementById('studentName').value.trim(),
      project_name:    document.getElementById('projectName').value.trim(),
      course_name:     document.getElementById('courseName').value.trim(),
      university_name: document.getElementById('universityName').value.trim(),
      department_name: document.getElementById('departmentName').value.trim(),
      logo_base64:     document.getElementById('logoBase64').value,
    };

    document.getElementById('generateBtn').disabled = true;
    showStatus('loading', 'Kodlar okunuyor, Gemini analiz ediyor…\\n(1–3 dakika sürebilir)');

    vscode.postMessage({ command: 'generateReport', data });
  }

  function openPdf() {
    const path = document.getElementById('generatedFilePath').value;
    if (path) { vscode.postMessage({ command: 'openPdf', path }); }
  }

  // ── Durum gösterimi ────────────────────────────────────
  function showStatus(type, message, filePath) {
    const area = document.getElementById('statusArea');
    area.classList.add('visible');

    // Hepsini gizle
    ['statusLoading','statusSuccess','statusError'].forEach(id => {
      document.getElementById(id).classList.remove('visible');
    });

    if (type === 'loading') {
      document.getElementById('loadingText').textContent = message;
      document.getElementById('statusLoading').classList.add('visible');

    } else if (type === 'success') {
      document.getElementById('statusSuccess').classList.add('visible');
      document.getElementById('generateBtn').disabled = false;
      if (filePath) {
        document.getElementById('generatedFilePath').value = filePath;
      }

    } else if (type === 'error') {
      document.getElementById('errorText').textContent = '❌ ' + message;
      document.getElementById('statusError').classList.add('visible');
      document.getElementById('generateBtn').disabled = false;
    }
  }

  // ── Backend mesajlarını dinle ──────────────────────────
  window.addEventListener('message', event => {
    const msg = event.data;

    if (msg.command === 'folderSelected') {
      document.getElementById('projectPath').value = msg.path;
    }

    if (msg.command === 'setStatus') {
      showStatus(msg.status, msg.message, msg.filePath);
    }
  });
</script>
</body>
</html>`;
    }
}
exports.CodeBriefSidebarProvider = CodeBriefSidebarProvider;
CodeBriefSidebarProvider.viewType = 'codebriefView';
//# sourceMappingURL=sidebar_view.js.map