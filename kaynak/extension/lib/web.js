'use strict';
const vscode = require('vscode');
const crypto = require('crypto');

/** Sıkı CSP ile webview gövdesi. */
function sayfa(w, kok, ad, sinif = '', ek = []) {
  const u = (...p) => w.asWebviewUri(vscode.Uri.joinPath(kok, 'media', ...p));
  const nonce = crypto.randomBytes(16).toString('base64');
  return `<!DOCTYPE html><html lang="tr"><head><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src ${w.cspSource} data:; font-src ${w.cspSource}; style-src ${w.cspSource} 'unsafe-inline'; script-src 'nonce-${nonce}'">
<meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="stylesheet" href="${u('codicons', 'codicon.css')}"><link rel="stylesheet" href="${u('ortak.css')}">${[ad, ...ek].map((x) => `<link rel="stylesheet" href="${u(x + '.css')}">`).join('')}
<title>NogAi</title></head><body class="${sinif}" data-logo="${u('logo.svg')}"><div id="kok"></div>
<script nonce="${nonce}" src="${u('ortak.js')}"></script>${[ad, ...ek].map((x) => `<script nonce="${nonce}" src="${u(x + '.js')}"></script>`).join('')}</body></html>`;
}
module.exports = { sayfa };
