; Kullanıcı bazlı kurulum: yönetici yetkisi istemez. win_paket.py çağırır:
; makensis -DKAYNAK=<paketlenecek klasör> -DLISTE=<liste.txt> -DLISANS=<LICENSE.txt> -DCIKTI=<setup.exe> -DSIMGE=<evren.ico> -DSURUM=1.0.0 [-DKUCUK] kurulum.nsi
;
; Güncelleme yerinde yapılmaz. Yeni sürüm yanda (NogAi.yeni) hazırlanır: değişmemiş dosyalar kurulu sürümden sabit bağlantıyla (hard link)
; alınır, yalnızca değişenler yazılır. Hepsi denetlendikten sonra klasörün adı değiştirilir; yarıda kalan kurulum eski sürümü bozmaz.
Unicode true
SetCompressor /SOLID /FINAL lzma
SetCompressorDictSize 32
!include MUI2.nsh
!include FileFunc.nsh
!include LogicLib.nsh
!define AD "NogAi Studio"
!define KAYIT "Software\Microsoft\Windows\CurrentVersion\Uninstall\NogAiStudio"
!define YENI "$LOCALAPPDATA\Programs\NogAi.yeni"
!define ESKI "$LOCALAPPDATA\Programs\NogAi.eski"
!define ISARET "$LOCALAPPDATA\EvrenStudio\tam-kurulum"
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
!define MUI_PAGE_CUSTOMFUNCTION_PRE Atla
!insertmacro MUI_PAGE_WELCOME
!define MUI_PAGE_CUSTOMFUNCTION_PRE Atla
!insertmacro MUI_PAGE_LICENSE "${LISANS}"
!define MUI_PAGE_CUSTOMFUNCTION_SHOW Baslik
!insertmacro MUI_PAGE_INSTFILES
!define MUI_PAGE_CUSTOMFUNCTION_PRE Atla
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "Turkish"

Var Guncelle     ; 1: uygulamanın içinden başlatıldı
Var Kilit        ; aynı anda ikinci kurulum çalışmasın

Function .onInit
  System::Call 'kernel32::CreateMutexW(p 0, i 0, w "NogAiStudioKurulum") p .r0 ?e'
  Pop $1
  StrCpy $Kilit $0
  ${If} $1 = 183
    MessageBox MB_OK|MB_ICONINFORMATION "NogAi Studio kurulumu zaten açık." /SD IDOK
    Abort
  ${EndIf}
  ${GetParameters} $0
  ClearErrors
  ${GetOptions} $0 "/GUNCELLE" $1
  ${IfNot} ${Errors}
    StrCpy $Guncelle 1
    SetAutoClose true
  ${EndIf}
FunctionEnd

Function Atla
  ${If} $Guncelle = 1
    Abort
  ${EndIf}
FunctionEnd

Function Baslik
!ifdef KUCUK
  !insertmacro MUI_HEADER_TEXT "Güncelleniyor" "Yalnızca değişen dosyalar yazılıyor. Ayarlarınız ve sohbetleriniz yerinde kalır."
!else
  ${If} ${FileExists} "$INSTDIR\NogAi Studio.exe"
    !insertmacro MUI_HEADER_TEXT "Güncelleniyor" "Değişmeyen dosyalar yerinde bırakılır. Ayarlarınız ve sohbetleriniz korunur."
  ${EndIf}
!endif
FunctionEnd

Function .onInstSuccess
  ${If} $Guncelle = 1
    Exec '"$INSTDIR\NogAi Studio.exe"'
  ${EndIf}
FunctionEnd

Function .onInstFailed
  SetOutPath "$TEMP"
  RMDir /r "${YENI}"
FunctionEnd

; Ekranda her klasör ve dosya ayrı ayrı yazılmaz; yalnızca yapılan iş görünür.
!macro YAZ metin
  SetDetailsPrint both
  DetailPrint "${metin}"
  SetDetailsPrint none
!macroend

!macro SURECLER un
; $R9: 1 ise süreç yolu ($R8) programın kurulum klasöründe. Kullanıcının başka Python'larına dokunulmaz.
Function ${un}Bizim
  StrCpy $R9 0
  StrLen $R7 "$INSTDIR\"
  StrCpy $R7 $R8 $R7
  ${If} $R7 == "$INSTDIR\"
    StrCpy $R9 1
  ${EndIf}
  ; 1.15.0 ve öncesi "Evren Studio" adıyla kuruluydu; aynı ayar klasörünü kullandığı için o da kapalı olmalı.
  StrLen $R7 "$LOCALAPPDATA\Programs\Evren Studio\"
  StrCpy $R7 $R8 $R7
  ${If} $R7 == "$LOCALAPPDATA\Programs\Evren Studio\"
    StrCpy $R9 1
  ${EndIf}
FunctionEnd

; $R6 numaralı sürecin exe yolu $R8'e yazılır; okunamıyorsa boş kalır.
Function ${un}SurecYolu
  StrCpy $R8 ""
  System::Call 'kernel32::OpenProcess(i 0x1000, i 0, i R6) p .R5'
  ${If} $R5 P<> 0
    System::Call 'kernel32::QueryFullProcessImageNameW(p R5, i 0, w .R8, *i ${NSIS_MAX_STRLEN}) i .R7'
    ${If} $R7 = 0
      StrCpy $R8 ""
    ${EndIf}
    System::Call 'kernel32::CloseHandle(p R5)'
  ${EndIf}
FunctionEnd

; Programın görünen pencerelerinin sayısı $0'a yazılır. $1 = 1 ise pencerelere kapanma isteği gönderilir (kaydedilmemiş dosya varsa program sorar).
Function ${un}Pencereler
  StrCpy $0 0
  StrCpy $2 0
  ${Do}
    FindWindow $2 "Chrome_WidgetWin_1" "" 0 $2
    ${If} $2 = 0
      ${Break}
    ${EndIf}
    System::Call 'user32::IsWindowVisible(p r2) i .r3'
    ${If} $3 <> 0
      System::Call 'user32::GetWindowThreadProcessId(p r2, *i .R6)'
      Call ${un}SurecYolu
      Call ${un}Bizim
      ${If} $R9 = 1
        IntOp $0 $0 + 1
        ${If} $1 = 1
          System::Call 'user32::PostMessageW(p r2, i 0x10, p 0, p 0)'
        ${EndIf}
      ${EndIf}
    ${EndIf}
  ${Loop}
FunctionEnd

; $1 = 1: kurulum klasöründen çalışan, penceresi kalmamış süreçleri (deneme sitesi, görsel motoru, günlük haber görevi) durdurur.
; $1 = 0: yalnızca uygulamanın kendi süreçlerini sayar, sonuç $0'da.
Function ${un}Arkadakiler
  StrCpy $0 0
  System::Call 'kernel32::GetCurrentProcessId() i .R4'
  System::Call 'kernel32::CreateToolhelp32Snapshot(i 2, i 0) p .R3'
  System::Alloc 556
  Pop $R2
  System::Call '*$R2(i 556)'
  System::Call 'kernel32::Process32FirstW(p R3, p R2) i .R1'
  ${DoWhile} $R1 <> 0
    System::Call '*$R2(i, i, i .R6)'
    ${If} $R6 <> $R4
      Call ${un}SurecYolu
      Call ${un}Bizim
      StrCpy $R7 $R8 "" -11
      ${If} $R9 = 1
      ${AndIf} $R7 == " Studio.exe"
        IntOp $0 $0 + 1
      ${EndIf}
      ${If} $R9 = 1
      ${AndIf} $1 = 1
        !insertmacro YAZ "Kapatılıyor: $R8"
        System::Call 'kernel32::OpenProcess(i 0x100001, i 0, i R6) p .R5'
        ${If} $R5 P<> 0
          System::Call 'kernel32::TerminateProcess(p R5, i 0)'
          System::Call 'kernel32::WaitForSingleObject(p R5, i 3000)'
          System::Call 'kernel32::CloseHandle(p R5)'
        ${EndIf}
      ${EndIf}
    ${EndIf}
    System::Call 'kernel32::Process32NextW(p R3, p R2) i .R1'
  ${Loop}
  System::Free $R2
  System::Call 'kernel32::CloseHandle(p R3)'
FunctionEnd

; Açık pencere varsa sorar ve kapatır, sonra arkada kalan süreçleri durdurur.
Function ${un}KapaliOlsun
  StrCpy $5 $Guncelle      ; içeriden güncellemede uygulama zaten kapanıyor: önce sormadan beklenir
  ${Do}
    StrCpy $1 0
    Call ${un}Pencereler
    ${If} $0 = 0
      ${Break}
    ${EndIf}
    ${If} $5 <> 1
      MessageBox MB_OKCANCEL|MB_ICONEXCLAMATION "NogAi Studio açık.$\r$\n$\r$\nTamam'a basınca kapatılır. Kaydedilmemiş dosyanız varsa program size sorar." /SD IDCANCEL IDOK +2
      Abort
      StrCpy $1 1
      Call ${un}Pencereler
    ${EndIf}
    StrCpy $5 0
    StrCpy $4 0
    StrCpy $1 0
    ${Do}
      Sleep 250
      Call ${un}Pencereler
      IntOp $4 $4 + 1
      ${If} $0 = 0
      ${OrIf} $4 > 80
        ${Break}
      ${EndIf}
    ${Loop}
  ${Loop}
  ; Penceresi kapanan uygulama ayarlarını yazıp kendisi çıksın; en çok 10 saniye beklenir.
  StrCpy $4 0
  ${Do}
    StrCpy $1 0
    Call ${un}Arkadakiler
    ${If} $0 = 0
    ${OrIf} $4 > 40
      ${Break}
    ${EndIf}
    Sleep 250
    IntOp $4 $4 + 1
  ${Loop}
  StrCpy $1 1
  Call ${un}Arkadakiler
FunctionEnd
!macroend
!insertmacro SURECLER ""
!insertmacro SURECLER "un."

; $1 yolundaki dosyanın boyutu ("boyut" + boşluk, 10 karakter) $2'ye, değişme zamanı $3'e yazılır. Dosya yoksa ikisi de boştur. $R0: ayrılmış bellek.
!macro DOSYA_BAK
  StrCpy $2 ""
  StrCpy $3 ""
  System::Call 'kernel32::GetFileAttributesExW(w r1, i 0, p R0) i .r4'
  ${If} $4 <> 0
    System::Call '*$R0(i, l, l, l .r3, i, i .r2)'
    StrCpy $2 "$2          " 10
  ${EndIf}
!macroend

; S satırı F ile aynıdır, ama programın çalışırken kendisinin değiştirdiği önbellek dosyasıdır: denetlenmez, küçük pakette olduğu gibi alınır.
; Liste satırı: D<göreli klasör> veya F<boyut:10><zaman:18><önceki sürümdeki zaman:18><ondan önceki:18><göreli dosya>
Function DegismeyenleriBagla
  InitPluginsDir
  File "/oname=$PLUGINSDIR\liste.txt" "${LISTE}"
  System::Alloc 64
  Pop $R0
  FileOpen $9 "$PLUGINSDIR\liste.txt" r
  FileReadUTF16LE $9 $8
  StrCpy $R1 0
  ${Do}
    ClearErrors
    FileReadUTF16LE $9 $8
    ${If} ${Errors}
      ${Break}
    ${EndIf}
    StrCpy $8 $8 -2         ; satır sonu
    StrCpy $7 $8 1
    ${If} $7 == "D"
      StrCpy $7 $8 "" 1
      CreateDirectory "${YENI}\$7"
    ${Else}
      StrCpy $7 $8 "" 65
      StrCpy $1 "$INSTDIR\$7"
      !insertmacro DOSYA_BAK
      StrCpy $5 $8 10 1
!ifdef KUCUK
      StrCpy $6 $8 1
      ${If} $6 == "S"
      ${AndIf} $2 != ""
        StrCpy $4 "${YENI}\$7"
        System::Call 'kernel32::CreateHardLinkW(w r4, w r1, p 0) i .r5'
        ${Continue}
      ${EndIf}
!endif
      ${If} $2 == $5
        StrCpy $6 $8 18 11
        StrCpy $5 $8 18 29
        StrCpy $4 $8 18 47
        ${If} $3 == $6
        ${OrIf} $3 == $5
        ${OrIf} $3 == $4
          StrCpy $4 "${YENI}\$7"
          System::Call 'kernel32::CreateHardLinkW(w r4, w r1, p 0) i .r5'
          ${If} $5 = 0       ; NTFS dışındaki diskte bağlantı kurulamaz, dosya kopyalanır
            System::Call 'kernel32::CopyFileW(w r1, w r4, i 0) i .r5'
          ${EndIf}
          ${If} $5 <> 0
            IntOp $R1 $R1 + 1
            ${If} $3 != $6
              ; İçerik aynı, yalnızca zaman damgası eski sürümün; File komutu dosyayı değişmemiş sayabilsin.
              System::Call 'kernel32::CreateFileW(w r4, i 0x100, i 7, p 0, i 3, i 0, p 0) p .r5'
              System::Call 'kernel32::SetFileTime(p r5, p 0, p 0, *l r6)'
              System::Call 'kernel32::CloseHandle(p r5)'
            ${EndIf}
          ${EndIf}
        ${EndIf}
      ${EndIf}
    ${EndIf}
  ${Loop}
  FileClose $9
  !insertmacro YAZ "Değişmediği için yeniden yazılmayan dosya: $R1"
FunctionEnd

; Hazırlanan klasör listeyle birebir aynı mı? İlk eksik dosya $7'de kalır; hepsi tamamsa $7 boştur.
Function Denetle
  FileOpen $9 "$PLUGINSDIR\liste.txt" r
  FileReadUTF16LE $9 $8
  ${Do}
    ClearErrors
    FileReadUTF16LE $9 $8
    ${If} ${Errors}
      StrCpy $7 ""
      ${Break}
    ${EndIf}
    StrCpy $7 $8 1
    ${If} $7 == "F"
      StrCpy $8 $8 -2
      StrCpy $7 $8 "" 65
      StrCpy $1 "${YENI}\$7"
      !insertmacro DOSYA_BAK
      StrCpy $5 $8 10 1
      StrCpy $6 $8 18 11
      ${If} $2 != $5
      ${OrIf} $3 != $6
        ${Break}
      ${EndIf}
    ${EndIf}
  ${Loop}
  FileClose $9
  System::Free $R0
FunctionEnd

; Hazır klasörü kurulu olanın yerine koyar. Olmazsa eskisi yerinde kalır.
Function YerineKoy
  SetOutPath "$TEMP"          ; çalışma klasörü taşınacak klasörü tutmasın
  ${If} ${FileExists} "$INSTDIR\*.*"
    StrCpy $6 0
    ${Do}
      Call KapaliOlsun
      RMDir /r "${ESKI}"
      ClearErrors
      Rename "$INSTDIR" "${ESKI}"
      ${IfNot} ${Errors}
        ${Break}
      ${EndIf}
      Sleep 500
      IntOp $6 $6 + 1
      ${If} $6 > 20
        MessageBox MB_RETRYCANCEL|MB_ICONEXCLAMATION "Program klasörü başka bir programda açık:$\r$\n$INSTDIR$\r$\n$\r$\nO klasörü gösteren pencereleri kapatıp yeniden deneyin. Vazgeçerseniz eski sürüm olduğu gibi kalır." /SD IDCANCEL IDRETRY +2
        Abort
        StrCpy $6 0
      ${EndIf}
    ${Loop}
  ${EndIf}
  StrCpy $6 0
  ${Do}
    ClearErrors
    Rename "${YENI}" "$INSTDIR"
    ${IfNot} ${Errors}
      ${Break}
    ${EndIf}
    Sleep 500
    IntOp $6 $6 + 1
    ${If} $6 > 20
      Rename "${ESKI}" "$INSTDIR"
      MessageBox MB_OK|MB_ICONSTOP "Yeni sürüm yerine konamadı. Eski sürüm geri getirildi. Bilgisayarı yeniden başlatıp kurulumu yeniden çalıştırın." /SD IDOK
      Abort
    ${EndIf}
  ${Loop}
  RMDir /r "${ESKI}"
FunctionEnd

Section
  SetDetailsPrint none
  ; Önceki kurulum tam klasör değiştirirken kesildiyse eski sürüm geri gelir.
  ${IfNot} ${FileExists} "$INSTDIR\NogAi Studio.exe"
  ${AndIf} ${FileExists} "${ESKI}\NogAi Studio.exe"
    RMDir /r "$INSTDIR"
    Rename "${ESKI}" "$INSTDIR"
  ${EndIf}
  Call KapaliOlsun
  RMDir /r "${YENI}"
  CreateDirectory "${YENI}"
  !insertmacro YAZ "Kurulu dosyalar karşılaştırılıyor (bir iki dakika sürebilir)"
  Call DegismeyenleriBagla
!ifdef KUCUK
  !insertmacro YAZ "Değişen ${ADET} dosya yazılıyor"
!else
  !insertmacro YAZ "Değişen dosyalar yazılıyor"
!endif
  SetOutPath "${YENI}"
  SetOverwrite ifdiff
  File /r "${KAYNAK}/*"
  SetOverwrite on
  SetOutPath "$TEMP"
  !insertmacro YAZ "Yeni sürüm denetleniyor"
  Call Denetle
  ${If} $7 != ""
    !insertmacro YAZ "Beklendiği gibi olmayan dosya: $7"
!ifdef KUCUK
    CreateDirectory "$LOCALAPPDATA\EvrenStudio"
    FileOpen $9 "${ISARET}" w
    FileWriteUTF16LE /BOM $9 "${SURUM}$\r$\n$7$\r$\n"
    FileClose $9
    RMDir /r "${YENI}"
    MessageBox MB_OK|MB_ICONINFORMATION "Kurulu dosyalar bu küçük güncellemeye uymuyor. Kurulu sürüm değiştirilmedi, kullanmayı sürdürebilirsiniz.$\r$\n$\r$\nUymayan dosya: $7$\r$\n$\r$\nNogAi Studio'yu açıp yeniden güncelleyin, bu kez tam paket iner." /SD IDOK
    Abort
!else
    MessageBox MB_YESNO|MB_ICONEXCLAMATION "Şu dosya yazılamadı, virüs programı engellemiş olabilir:$\r$\n$7$\r$\n$\r$\nYine de kurulsun mu? Hayır derseniz eski sürüm olduğu gibi kalır." /SD IDNO IDYES +2
    Abort
!endif
  ${EndIf}
  !insertmacro YAZ "Yeni sürüm yerine konuyor"
  WriteUninstaller "${YENI}\Kaldir.exe"
  Call YerineKoy
  !insertmacro YAZ "NogAi Studio ${SURUM} hazır"
  Delete "${ISARET}"
  ; Eski adla kurulu sürüm kaldırılır; ayarlar, sohbetler ve skill'ler %APPDATA% altında kalır ve kullanılmaya devam eder.
  RMDir /r "$LOCALAPPDATA\Programs\Evren Studio"
  Delete "$SMPROGRAMS\Evren Studio.lnk"
  Delete "$DESKTOP\Evren Studio.lnk"
  DeleteRegKey HKCU "Software\Classes\EvrenStudio.Skill"
  DeleteRegKey HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\EvrenStudio"
  SetOutPath "$INSTDIR"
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
  SetOutPath "$TEMP"
  RMDir /r "$LOCALAPPDATA\Programs\NogAi Studio"
  RMDir /r "${YENI}"
  RMDir /r "${ESKI}"
  Delete "$SMPROGRAMS\NogAi Studio.lnk"
  Delete "$DESKTOP\NogAi Studio.lnk"
  DeleteRegKey HKCU "Software\Classes\.evrenskill"
  DeleteRegKey HKCU "Software\Classes\NogAiStudio.Skill"
  DeleteRegKey HKCU "${KAYIT}"
SectionEnd
