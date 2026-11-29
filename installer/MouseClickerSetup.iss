; Mouse Clicker - web installer (Inno Setup 6.1+)
;
; The setup program does not contain the app. When run, it downloads the
; newest MouseClicker.exe from this repository's latest GitHub Release,
; checks it against the published SHA-256, and installs it for the current
; user (no admin rights needed). Running setup again upgrades in place.
;
; The installer is versioned separately from the app and is meant to stay
; byte-for-byte the same across app releases: Windows SmartScreen builds
; reputation per file, so an unchanging setup file keeps the reputation it has
; earned. Only rebuild it (tag installer-vN) when this script changes.
;
; Build:  iscc /DInstallerVersion=1 installer\MouseClickerSetup.iss
;
; Test build (never published):  iscc /DLocalTest installer\MouseClickerSetup.iss
;   Produces MouseClickerSetup-LocalTest.exe, which does everything the real
;   installer does except the download: it takes MouseClicker.exe, its .sha256
;   and version.txt from the folder it is run from, then runs the same checksum
;   check. Used to test installing before any public release exists.

#define MyAppName "Mouse Clicker"
#define AppGuid "6E7B2F0A-3C1D-4B8E-9A55-2D7C41F0B9E3"
#ifndef InstallerVersion
  #define InstallerVersion "0"
#endif
#define MyAppExe "MouseClicker.exe"
#ifndef ReleaseBaseUrl
  ; Always resolves to the newest published (non-draft, non-prerelease) release.
  #define ReleaseBaseUrl "https://github.com/michaelnmadani/mouseclicker/releases/latest/download/"
#endif

[Setup]
AppId={{{#AppGuid}}
AppName={#MyAppName}
; The real app version is written to Apps & features after install (see [Code]).
AppVersion=latest
VersionInfoVersion={#InstallerVersion}
AppVerName={#MyAppName}
AppPublisher=Mike Madani
DefaultDirName={localappdata}\Programs\{#MyAppName}
DisableDirPage=auto
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
UsePreviousAppDir=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
CloseApplications=force
RestartApplications=no
UninstallDisplayName={#MyAppName}
UninstallDisplayIcon={app}\{#MyAppExe}
WizardStyle=modern
Compression=lzma2
SolidCompression=yes
OutputDir=..\dist
#ifdef LocalTest
OutputBaseFilename=MouseClickerSetup-LocalTest
#else
OutputBaseFilename=MouseClickerSetup
#endif

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
; Downloaded during setup (see [Code]), then copied into place.
Source: "{tmp}\{#MyAppExe}"; DestDir: "{app}"; Flags: external ignoreversion

[UninstallDelete]
; The app keeps its settings (the chosen theme) here; remove them on uninstall.
Type: filesandordirs; Name: "{userappdata}\MouseClicker"

[Icons]
Name: "{autoprograms}\{#MyAppName}"; Filename: "{app}\{#MyAppExe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExe}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExe}"; Description: "{cm:LaunchProgram,{#MyAppName}}"; Flags: nowait postinstall skipifsilent

[Code]
var
  DownloadPage: TDownloadWizardPage;
  InstalledVersion: String;

function OnDownloadProgress(const Url, FileName: String; const Progress, ProgressMax: Int64): Boolean;
begin
  Result := True;
end;

#ifdef LocalTest
function InitializeSetup(): Boolean;
begin
  Result := SuppressibleMsgBox('TEST BUILD' + #13#10#13#10 +
    'This installer does not download anything. It installs MouseClicker.exe ' +
    'from the folder it is in:' + #13#10 + ExpandConstant('{src}') + #13#10#13#10 +
    'Continue?', mbInformation, MB_OKCANCEL, IDOK) = IDOK;
end;

{ Copy a file from the setup's folder into the temp folder, where the
  download would have put it. }
procedure TakeLocal(const FileName: String);
begin
  if not FileCopy(ExpandConstant('{src}\') + FileName,
                  ExpandConstant('{tmp}\') + FileName, False) then
    RaiseException(FileName + ' was not found next to the test installer.');
end;
#endif

procedure InitializeWizard;
begin
  DownloadPage := CreateDownloadPage('Downloading {#MyAppName}',
    'Getting the latest version from GitHub...', @OnDownloadProgress);
end;

function ReadFirstLine(const FileName: String): String;
var
  Lines: TArrayOfString;
begin
  Result := '';
  if LoadStringsFromFile(ExpandConstant('{tmp}\') + FileName, Lines) and
     (GetArrayLength(Lines) > 0) then
    Result := Trim(Lines[0]);
end;

{ The release publishes "<sha256>  MouseClicker.exe" next to the exe. }
function ReadExpectedHash(): String;
var
  Lines: TArrayOfString;
  S: String;
begin
  Result := '';
  if LoadStringsFromFile(ExpandConstant('{tmp}\{#MyAppExe}.sha256'), Lines) and
     (GetArrayLength(Lines) > 0) then
  begin
    S := Trim(Lines[0]);
    if Pos(' ', S) > 0 then
      S := Copy(S, 1, Pos(' ', S) - 1);
    Result := Lowercase(S);
  end;
end;

function NextButtonClick(CurPageID: Integer): Boolean;
var
  Expected: String;
begin
  Result := True;
  if CurPageID <> wpReady then
    exit;

#ifdef LocalTest
  try
    TakeLocal('{#MyAppExe}.sha256');
    TakeLocal('version.txt');
    TakeLocal('{#MyAppExe}');
    InstalledVersion := Copy(ReadFirstLine('version.txt'), 1, 32);
    Expected := ReadExpectedHash();
    if Length(Expected) <> 64 then
      RaiseException('The release checksum is missing or invalid.');
    if Lowercase(GetSHA256OfFile(ExpandConstant('{tmp}\{#MyAppExe}'))) <> Expected then
      RaiseException('MouseClicker.exe does not match its SHA-256 checksum.');
  except
    SuppressibleMsgBox('Could not install {#MyAppName}:' + #13#10#13#10 +
      GetExceptionMessage, mbCriticalError, MB_OK, IDOK);
    Result := False;
  end;
#else
  DownloadPage.Show;
  try
    try
      DownloadPage.Clear;
      DownloadPage.Add('{#ReleaseBaseUrl}{#MyAppExe}.sha256', '{#MyAppExe}.sha256', '');
      DownloadPage.Add('{#ReleaseBaseUrl}version.txt', 'version.txt', '');
      DownloadPage.Download;
      InstalledVersion := Copy(ReadFirstLine('version.txt'), 1, 32);

      Expected := ReadExpectedHash();
      if Length(Expected) <> 64 then
        RaiseException('The release checksum is missing or invalid.');

      { Inno Setup checks the SHA-256 and fails the download on a mismatch. }
      DownloadPage.Clear;
      DownloadPage.Add('{#ReleaseBaseUrl}{#MyAppExe}', '{#MyAppExe}', Expected);
      DownloadPage.Download;
    except
      if DownloadPage.AbortedByUser then
        Log('Download cancelled by user.')
      else
        SuppressibleMsgBox('Could not download {#MyAppName}:' + #13#10#13#10 +
          GetExceptionMessage + #13#10#13#10 +
          'Check your internet connection and try again.',
          mbCriticalError, MB_OK, IDOK);
      Result := False;
    end;
  finally
    DownloadPage.Hide;
  end;
#endif
end;

{ Show the version that was actually downloaded in Settings > Apps. }
procedure CurStepChanged(CurStep: TSetupStep);
begin
  if (CurStep = ssDone) and (InstalledVersion <> '') then
    RegWriteStringValue(HKA,
      'Software\Microsoft\Windows\CurrentVersion\Uninstall\{' + '{#AppGuid}' + '}_is1',
      'DisplayVersion', InstalledVersion);
end;
