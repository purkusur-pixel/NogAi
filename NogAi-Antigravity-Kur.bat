@echo off
chcp 65001 >nul
title NogAi Studio - Antigravity Tam Kontrol MCP Kurulumu
set "BETIK_DIZIN=%~dp0"
set "NODE_EXE=%LOCALAPPDATA%\Programs\NogAi Studio\NogAi Studio.exe"
if exist "%NODE_EXE%" (
  set "ELECTRON_RUN_AS_NODE=1"
) else (
  set "NODE_EXE=node"
)
"%NODE_EXE%" -e "const fs=require('fs'),os=require('os'),path=require('path');const kok=process.argv[1].replace(/[\\/]+$/,'');const hedef=path.join(os.homedir(),'.gemini','config','plugins','nogai-kontrol');const agKaynak=path.join(kok,'kaynak','extension','antigravity');const {ARAC_SEMALARI}=require(path.join(kok,'kaynak','extension','lib','antigravity.js'));const surum=require(path.join(kok,'kaynak','extension','package.json')).version;for(const d of ['server','assets','skills/nogai-kontrol','rules'])fs.mkdirSync(path.join(hedef,d),{recursive:true});const sunucuHedef=path.join(hedef,'server','index.js');fs.copyFileSync(path.join(agKaynak,'index.js'),sunucuHedef);fs.copyFileSync(path.join(kok,'kaynak','extension','media','logo.svg'),path.join(hedef,'assets','logo.svg'));fs.copyFileSync(path.join(agKaynak,'SKILL.md'),path.join(hedef,'skills','nogai-kontrol','SKILL.md'));fs.copyFileSync(path.join(agKaynak,'AGENTS.md'),path.join(hedef,'rules','AGENTS.md'));const araclar=ARAC_SEMALARI.map(({function:f})=>({name:f.name,description:f.description,inputSchema:f.parameters,annotations:f.annotations}));fs.writeFileSync(path.join(hedef,'server','araclar.json'),JSON.stringify({surum,araclar},null,2));fs.writeFileSync(path.join(hedef,'plugin.json'),JSON.stringify({name:'nogai-kontrol',displayName:'NogAi Studio Tam Kontrol',version:surum,description:'NogAi Studio masaustu uygulamasini Antigravity icinden kodla ve MCP araclariyla tamamen yonetin.',logo:'assets/logo.svg',author:{name:'NogAi Studio',url:'https://nogai.com.tr'},homepage:'https://github.com/purkusur-pixel/NogAi',repository:'https://github.com/purkusur-pixel/NogAi',suggestedPrompts:['NogAi Studio durumunu ve acik sohbetini goster','NogAi Studio baslat ve Turbo ile gorev calistir','NogAi Studio skill listesini goster ve yeni Python skill ekle']},null,2)+'\n');fs.writeFileSync(path.join(hedef,'mcp_config.json'),JSON.stringify({mcpServers:{'nogai-kontrol':{command:process.execPath,args:[sunucuHedef],env:{ELECTRON_RUN_AS_NODE:'1',NOGAI_KAYNAK_KOK:kok}}}},null,2)+'\n');process.stdout.write('[TAMAM] Antigravity genel eklentisi kuruldu: '+hedef+'\n');" "%BETIK_DIZIN:~0,-1%" | more
echo.
echo Tamamlandi! Antigravity tum projelerde nogai-kontrol MCP sunucusunu kullanabilir.
pause
