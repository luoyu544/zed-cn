; Zed CN 安装脚本模板
; 此文件仅作为模板，实际脚本由 5_package.py 自动生成

!include "MUI2.nsh"
!include "FileFunc.nsh"

; 基本配置示例
Name "Zed CN"
OutFile "Zed_CN-setup.exe"
InstallDir "$PROGRAMFILES64\Zed CN"
RequestExecutionLevel admin

; 页面定义
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_LICENSE "LICENSE"
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH

; 卸载页面
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES

; 语言
!insertmacro MUI_LANGUAGE "SimpChinese"

Section "Install"
    SetOutPath "$INSTDIR"
    File "zed.exe"
    WriteUninstaller "$INSTDIR\Uninstall.exe"
    
    ; 开始菜单
    CreateDirectory "$SMPROGRAMS\Zed CN"
    CreateShortcut "$SMPROGRAMS\Zed CN\Zed CN.lnk" "$INSTDIR\zed.exe"
    
    ; 注册表
    WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\Zed CN" "DisplayName" "Zed CN"
    WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\Zed CN" "UninstallString" '"$INSTDIR\Uninstall.exe"'
SectionEnd

Section "Uninstall"
    Delete "$INSTDIR\zed.exe"
    Delete "$INSTDIR\Uninstall.exe"
    RMDir "$INSTDIR"
    Delete "$SMPROGRAMS\Zed CN\Zed CN.lnk"
    RMDir "$SMPROGRAMS\Zed CN"
    DeleteRegKey HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\Zed CN"
SectionEnd
