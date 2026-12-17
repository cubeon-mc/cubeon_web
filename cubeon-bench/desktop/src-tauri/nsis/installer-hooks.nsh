; Branded copy for the Cubeon Bench setup wizard.
; Included before the MUI pages are declared in Tauri's NSIS template.

!define MUI_WELCOMEPAGE_TITLE "Welcome to Cubeon Bench"
!define MUI_WELCOMEPAGE_TEXT "This wizard will install Cubeon Bench on your computer.$\r$\n$\r$\nCubeon Bench is an offline studio for Minecraft textures, skins and resource packs. Your projects stay in a folder you choose.$\r$\n$\r$\nClick Next to continue."

!define MUI_FINISHPAGE_TITLE "Cubeon Bench is ready to create"
!define MUI_FINISHPAGE_RUN_TEXT "Launch Cubeon Bench"
!define MUI_FINISHPAGE_TEXT "Cubeon Bench has been installed.$\r$\n$\r$\nOpen Cubeon Bench, choose your project folder, and start editing. Tick the options below to launch the app now or add a desktop shortcut.$\r$\n$\r$\nClick Finish to close Setup."

; Wine's bundled WebView2 runtime can paint a blank window when it reports
; Windows 10/11. Using Windows 7 compatibility for msedgewebview2.exe fixes
; rendering under Wine and is skipped on real Windows (no Wine registry key).
!macro NSIS_HOOK_POSTINSTALL
  EnumRegKey $0 HKLM "Software\Wine" 0
  StrCmp $0 "" cubeon_wine_skip
  WriteRegStr HKCU "Software\Wine\AppDefaults\msedgewebview2.exe" "Version" "win7"
cubeon_wine_skip:
!macroend
