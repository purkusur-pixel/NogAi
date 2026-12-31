; Kullanıcı bazlı kurulum: yönetici yetkisi istemez.
; makensis -DKAYNAK=<uygulama klasörü> -DCIKTI=<setup.exe> -DSIMGE=<evren.ico> -DSURUM=1.0.0 kurulum.nsi
Unicode true
SetCompressor /SOLID /FINAL lzma
SetCompressorDictSize 32
!include MUI2.nsh
!define AD "NogAi Studio"
!define KAYIT "Software\Microsoft\Windows\CurrentVersion\Uninstall\NogAiStudio"
Name "${AD}"
OutFile "${CIKTI}"
InstallDir "$LOCALAPPDATA\Programs\NogAi Studio"
RequestExecutionLevel user
BrandingText "${AD} ${SURUM}"
VIProductVersion "${SURUM}.0"
VIAddVersionKey /LANG=1055 "ProductName" "${AD}"
VIAddVersionKey /LANG=1055 "FileDescription" "${AD} kurulumu"
VIAddVersionKey /LANG=1055 "FileVersion" "${SURUM}"
VIAddVersionKey /LANG=1055 "LegalCopyright" "MIT"
!define MUI_ICON "${SIMGE}"
!define MUI_UNICON "${SIMGE}"
!define MUI_ABORTWARNING
!define MUI_FINISHPAGE_RUN "$INSTDIR\NogAi Studio.exe"
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_LICENSE "${KAYNAK}/resources/app/LICENSE.txt"
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "Turkish"

; Açık uygulamanın dosyaları değiştirilemez; exe yazılamıyorsa kullanıcıdan kapatması istenir.
!macro KAPALI_OLSUN un
Function ${un}KapaliOlsun
  dene:
  IfFileExists "$INSTDIR\NogAi Studio.exe" 0 tamam
  ClearErrors
  FileOpen $0 "$INSTDIR\NogAi Studio.exe" a
  IfErrors 0 kapat
  MessageBox MB_RETRYCANCEL|MB_ICONEXCLAMATION "NogAi Studio açık. Kapatıp yeniden deneyin." /SD IDCANCEL IDRETRY dene
  Abort
  kapat:
  FileClose $0
  tamam:
  ; 1.15.0 ve öncesi "Evren Studio" adıyla kuruluydu; aynı ayar klasörünü kullandığı için o da kapalı olmalı.
  IfFileExists "$LOCALAPPDATA\Programs\Evren Studio\Evren Studio.exe" 0 bitti
  ClearErrors
  FileOpen $0 "$LOCALAPPDATA\Programs\Evren Studio\Evren Studio.exe" a
  IfErrors 0 eskikapat
  MessageBox MB_RETRYCANCEL|MB_ICONEXCLAMATION "Evren Studio açık. Kapatıp yeniden deneyin." /SD IDCANCEL IDRETRY dene
  Abort
  eskikapat:
  FileClose $0
  bitti:
FunctionEnd
!macroend
!insertmacro KAPALI_OLSUN ""
!insertmacro KAPALI_OLSUN "un."

Section
  Call KapaliOlsun
  ; Eski sürümün dosyaları karışmasın. Kullanıcı verisi bu klasörde değildir.
  RMDir /r "$INSTDIR\resources"
  RMDir /r "$INSTDIR\python"
  RMDir /r "$INSTDIR\rag"
  SetOutPath "$INSTDIR"
  File /r "${KAYNAK}/*"
  ; Eski adla kurulu sürüm kaldırılır; ayarlar, sohbetler ve skill'ler %APPDATA% altında kalır ve kullanılmaya devam eder.
  RMDir /r "$LOCALAPPDATA\Programs\Evren Studio"
  Delete "$SMPROGRAMS\Evren Studio.lnk"
  Delete "$DESKTOP\Evren Studio.lnk"
  DeleteRegKey HKCU "Software\Classes\EvrenStudio.Skill"
  DeleteRegKey HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\EvrenStudio"
  WriteUninstaller "$INSTDIR\Kaldir.exe"
  CreateShortcut "$SMPROGRAMS\NogAi Studio.lnk" "$INSTDIR\NogAi Studio.exe"
  CreateShortcut "$DESKTOP\NogAi Studio.lnk" "$INSTDIR\NogAi Studio.exe"
  WriteRegStr HKCU "Software\Classes\.evrenskill" "" "NogAiStudio.Skill"
  WriteRegStr HKCU "Software\Classes\NogAiStudio.Skill" "" "NogAi skill paketi"
  WriteRegStr HKCU "Software\Classes\NogAiStudio.Skill\DefaultIcon" "" "$INSTDIR\NogAi Studio.exe,0"
  WriteRegStr HKCU "Software\Classes\NogAiStudio.Skill\shell\open\command" "" '"$INSTDIR\NogAi Studio.exe" "%1"'
  WriteRegStr HKCU "${KAYIT}" "DisplayName" "${AD}"
  WriteRegStr HKCU "${KAYIT}" "DisplayVersion" "${SURUM}"
  WriteRegStr HKCU "${KAYIT}" "DisplayIcon" "$INSTDIR\NogAi Studio.exe"
  WriteRegStr HKCU "${KAYIT}" "UninstallString" '"$INSTDIR\Kaldir.exe"'
  WriteRegStr HKCU "${KAYIT}" "QuietUninstallString" '"$INSTDIR\Kaldir.exe" /S'
  WriteRegDWORD HKCU "${KAYIT}" "NoModify" 1
  WriteRegDWORD HKCU "${KAYIT}" "NoRepair" 1
  System::Call 'shell32::SHChangeNotify(i 0x08000000, i 0, p 0, p 0)'
SectionEnd

Section "Uninstall"
  Call un.KapaliOlsun
  ; haber-tara skill'inin kullanıcı isteğiyle eklediği günlük görev artık olmayan bir dosyayı çağırmasın.
  nsExec::Exec '"$SYSDIR\schtasks.exe" /Delete /TN "NogAi Studio günlük haber taraması" /F'
  Pop $0
  nsExec::Exec '"$SYSDIR\schtasks.exe" /Delete /TN "Evren Studio günlük haber taraması" /F'
  Pop $0
  ; Yalnızca kurulan program silinir; ayarlar, skill'ler ve sohbetler %APPDATA% altında kalır.
  RMDir /r "$LOCALAPPDATA\Programs\NogAi Studio"
  Delete "$SMPROGRAMS\NogAi Studio.lnk"
  Delete "$DESKTOP\NogAi Studio.lnk"
  DeleteRegKey HKCU "Software\Classes\.evrenskill"
  DeleteRegKey HKCU "Software\Classes\NogAiStudio.Skill"
  DeleteRegKey HKCU "${KAYIT}"
SectionEnd
