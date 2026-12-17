; Cubeon Bench uses a short, standard NSIS flow with the bundled artwork.
!define MUI_ABORTWARNING
!define MUI_WELCOMEPAGE_TITLE "Install Cubeon Bench"
!define MUI_WELCOMEPAGE_TEXT "Cubeon Bench is an offline studio for Minecraft textures, skins, animations, and resource packs.$\r$\n$\r$\nYour projects stay in a folder you choose inside the app.$\r$\n$\r$\nClick Next to continue."
!define MUI_FINISHPAGE_TITLE "Cubeon Bench is installed"
!define MUI_FINISHPAGE_RUN_TEXT "Launch Cubeon Bench"
!define MUI_FINISHPAGE_TEXT "Cubeon Bench is ready.$\r$\n$\r$\nChoose a project folder on first launch, then start creating.$\r$\n$\r$\nClick Finish to close Setup."

; WebView2 under Wine can otherwise open with a blank painted surface. This
; branch only runs when the Wine registry is present and is skipped on Windows.
!macro NSIS_HOOK_POSTINSTALL
  EnumRegKey $0 HKLM "Software\Wine" 0
  StrCmp $0 "" cubeon_wine_skip
  WriteRegStr HKCU "Software\Wine\AppDefaults\msedgewebview2.exe" "Version" "win7"
cubeon_wine_skip:
!macroend
