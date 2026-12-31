#!/usr/bin/env node
'use strict';
// Antigravity ve diğer MCP istemcileri için depo kökü farkındalıklı NogAi Studio Tam Kontrol MCP giriş noktası.
const path = require('path');
process.env.NOGAI_KAYNAK_KOK ||= path.resolve(__dirname, '..');
require(path.join(__dirname, '..', 'kaynak', 'extension', 'antigravity', 'index.js'));
