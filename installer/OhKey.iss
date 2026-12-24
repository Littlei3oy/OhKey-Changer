; Oh!Key installer (Inno Setup 6). Built by GitHub Actions, or locally:
;   iscc installer\OhKey.iss /DAppVersion=3.50 /DHaveX64 /DHaveX86
; One setup for every Windows PC: the 64-bit OhKey.exe on 64-bit Windows, the 32-bit one on 32-bit Windows
; (people never have to choose). Built with only one of them, it holds just that one.
; Installs for the current user only (no admin), into %LocalAppData%\Programs\OhKey - the same folder
; OhKey.exe uses on its own, so settings and word lists stay when you update.
; Updates: Oh!Key downloads the new OhKey-Setup and runs it with /SILENT; this setup closes the running
; Oh!Key, installs over it, and starts it again.

#if !Defined(HaveX64) && !Defined(HaveX86)
  #error Build OhKey.exe first (dist\x64 or dist\x86) - see build.py
#endif
#ifndef AppVersion
  #define AppVersion "0.0"
#endif

[Setup]
AppId={{6A1F0E3C-4B8D-4E5A-9F2B-0D7C3E8A1B42}
AppName=Oh!Key
AppVersion={#AppVersion}
AppVerName=Oh!Key {#AppVersion}
AppPublisher=Oh!Key
AppPublisherURL=https://github.com/
DefaultDirName={localappdata}\Programs\OhKey
DisableDirPage=yes
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
OutputDir=..\dist
OutputBaseFilename=OhKey-Setup-v{#AppVersion}
SetupIconFile=..\OhKey.ico
UninstallDisplayIcon={app}\OhKey.exe
UninstallDisplayName=Oh!Key
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
#ifdef HaveX64
ArchitecturesInstallIn64BitMode=x64compatible
#ifndef HaveX86
ArchitecturesAllowed=x64compatible
#endif
#endif
; closes a running Oh!Key before files are replaced (same mutex name the app uses)
AppMutex=Local\OhKey_single_instance
CloseApplications=yes
RestartApplications=no

[Languages]
Name: "en"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "startup"; Description: "Start Oh!Key with Windows"; GroupDescription: "Options:"
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Options:"; Flags: unchecked

[Files]
#ifdef HaveX64
Source: "..\dist\x64\OhKey.exe"; DestDir: "{app}"; Flags: ignoreversion; Check: Is64BitInstallMode
#endif
#ifdef HaveX86
  #ifdef HaveX64
Source: "..\dist\x86\OhKey.exe"; DestDir: "{app}"; Flags: ignoreversion; Check: not Is64BitInstallMode
  #else
Source: "..\dist\x86\OhKey.exe"; DestDir: "{app}"; Flags: ignoreversion
  #endif
#endif

[Icons]
Name: "{userprograms}\Oh!Key"; Filename: "{app}\OhKey.exe"; WorkingDir: "{app}"
Name: "{userstartup}\Oh!Key"; Filename: "{app}\OhKey.exe"; WorkingDir: "{app}"; Tasks: startup
Name: "{userdesktop}\Oh!Key"; Filename: "{app}\OhKey.exe"; WorkingDir: "{app}"; Tasks: desktopicon

[Run]
; also after a silent update (no skipifsilent), so Oh!Key comes back by itself
Filename: "{app}\OhKey.exe"; Description: "Start Oh!Key"; Flags: nowait postinstall

[UninstallRun]
Filename: "{sys}\taskkill.exe"; Parameters: "/f /im OhKey.exe"; Flags: runhidden; RunOnceId: "StopOhKey"

[UninstallDelete]
; the app's own files next to OhKey.exe (settings, word lists, logs) - removed with the program
Type: filesandordirs; Name: "{app}"
Type: files; Name: "{userstartup}\Oh!Key.lnk"

[Code]
// An update is started by the running OhKey.exe, so this Setup inherits its PyInstaller variables.
// The OhKey.exe we start at the end must not see them, or it looks for python312.dll in the old
// app's temp folder (already gone) -> "Failed to load Python DLL". Also fixes updates from v3.53.
function SetEnvironmentVariable(lpName: String; lpValue: String): BOOL;
  external 'SetEnvironmentVariableW@kernel32.dll stdcall';
function ClearEnvironmentVariable(lpName: String; lpValue: Cardinal): BOOL;
  external 'SetEnvironmentVariableW@kernel32.dll stdcall';

function InitializeSetup(): Boolean;
begin
  ClearEnvironmentVariable('_MEIPASS2', 0);
  ClearEnvironmentVariable('_PYI_APPLICATION_HOME_DIR', 0);
  ClearEnvironmentVariable('_PYI_ARCHIVE_FILE', 0);
  ClearEnvironmentVariable('_PYI_PARENT_PROCESS_LEVEL', 0);
  ClearEnvironmentVariable('_PYI_SPLASH_IPC', 0);
  SetEnvironmentVariable('PYINSTALLER_RESET_ENVIRONMENT', '1');
  Result := True;
end;

// Before anything is removed: Oh!Key asks whether to undo what it changed in Windows (the network order).
// It asks only when there is something to undo. Not in a silent uninstall: nobody is there to answer.
procedure CurUninstallStepChanged(Step: TUninstallStep);
var
  Code: Integer;
begin
  if (Step = usUninstall) and not UninstallSilent then
    Exec(ExpandConstant('{app}\OhKey.exe'), '--before-uninstall', ExpandConstant('{app}'), SW_SHOWNORMAL, ewWaitUntilTerminated, Code);
end;

// An Oh!Key that crashed while handing over to this Setup (v3.64 with the macropad tool on) can stay open
// behind its error box and keep OhKey.exe locked, so a silent update could not replace it.
// Close every OhKey.exe first; the new one is started again at the end.
function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  Code: Integer;
begin
  Exec(ExpandConstant('{sys}\taskkill.exe'), '/f /im OhKey.exe', '', SW_HIDE, ewWaitUntilTerminated, Code);
  Sleep(500);
  Result := '';
end;
