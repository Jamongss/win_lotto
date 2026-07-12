; ============================================================
;  LottoApp - Inno Setup Script
;
;  빌드 전 dist\lotto_app.exe 가 존재해야 함 (build.bat 실행 후 자동 호출)
;  배포 exe 내부에 Python + 모든 라이브러리 포함 → 설치 PC에 Python 불필요
; ============================================================

#define MyAppName      "LottoApp"
#define MyAppVersion   "2.2.1"
#define MyAppPublisher "Jamong"
#define MyAppExeName   "lotto_app.exe"
#define MyAppId        "A3C7B2E1-9F4D-4A2B-8E1C-LottoApp00001"

[Setup]
AppId={{{#MyAppId}}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
; 사용자 로컬 앱 폴더에 설치 (관리자 권한 불필요)
DefaultDirName={localappdata}\{#MyAppName}
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
; 관리자 권한 불필요 — Python이 exe 내부에 포함되어 있음
PrivilegesRequired=lowest
OutputDir=dist_package
OutputBaseFilename=LottoApp_Setup_{#MyAppVersion}
Compression=lzma
SolidCompression=yes
WizardStyle=modern
UninstallDisplayName={#MyAppName}
UninstallDisplayIcon={app}\{#MyAppExeName}
SetupIconFile=app_icon.ico
ShowLanguageDialog=no
; 기존 버전 실행 중이면 자동 종료
CloseApplications=yes
CloseApplicationsFilter=*{#MyAppExeName}*

[Languages]
Name: "korean"; MessagesFile: "compiler:Languages\Korean.isl"

[Tasks]
Name: "desktopicon"; Description: "바탕화면에 바로가기 만들기"; GroupDescription: "추가 아이콘:"; Flags: unchecked

[Files]
; 메인 실행 파일 (Python + 모든 라이브러리 내장)
Source: "dist\{#MyAppExeName}"; DestDir: "{app}"; Flags: ignoreversion

; 역대 당첨번호 캐시 데이터 (있으면 포함 — 없어도 앱 실행 시 자동 다운로드)
Source: "data\lotto_history.csv"; DestDir: "{app}\data"; Flags: ignoreversion skipifsourcedoesntexist

[Dirs]
; 데이터/로그 폴더 미리 생성
Name: "{app}\data"
Name: "{app}\logs"

[Icons]
Name: "{group}\{#MyAppName}";       Filename: "{app}\{#MyAppExeName}"
Name: "{group}\{#MyAppName} 제거";  Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; \
    Description: "{#MyAppName} 실행"; \
    Flags: nowait postinstall skipifsilent

[UninstallRun]
Filename: "{sys}\taskkill.exe"; Parameters: "/f /im {#MyAppExeName}"; \
    Flags: runhidden; RunOnceId: "KillApp"

[Code]
// 기존 버전 감지 → 자동 제거 후 재설치
function GetUninstallerPath(): String;
var
  RegKey: String;
  UninstPath: String;
begin
  Result := '';
  RegKey := 'Software\Microsoft\Windows\CurrentVersion\Uninstall\{' + '{#MyAppId}' + '}_is1';
  if RegQueryStringValue(HKEY_LOCAL_MACHINE, RegKey, 'UninstallString', UninstPath) then
    Result := UninstPath
  else if RegQueryStringValue(HKEY_CURRENT_USER, RegKey, 'UninstallString', UninstPath) then
    Result := UninstPath;
end;

function InitializeSetup(): Boolean;
var
  UninstPath: String;
  ResultCode: Integer;
begin
  Result := True;
  UninstPath := GetUninstallerPath();
  if UninstPath <> '' then begin
    Exec('taskkill.exe', '/f /im {#MyAppExeName}', '', SW_HIDE, ewWaitUntilTerminated, ResultCode);
    if not Exec(RemoveQuotes(UninstPath), '/SILENT /NORESTART', '', SW_HIDE, ewWaitUntilTerminated, ResultCode) then begin
      MsgBox('이전 버전 제거에 실패했습니다. 수동으로 제거 후 다시 설치해 주세요.', mbError, MB_OK);
      Result := False;
    end;
  end;
end;
