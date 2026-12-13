#ifndef PayloadRoot
  #define PayloadRoot "dist\\inno_payload"
#endif

#ifndef OutputDir
  #define OutputDir "dist\\inno_output"
#endif

#ifndef AppVersion
  #define AppVersion "dev"
#endif

#ifndef OutputBaseFilename
  #define OutputBaseFilename "EDMCModernOverlay-setup"
#endif

[Setup]
AppId=EDMCModernOverlay
AppName=EDMC Modern Overlay
AppVersion={#AppVersion}
AppPublisher=EDMC Modern Overlay
DefaultDirName={code:GetDefaultPluginDir}
DisableDirPage=no
UsePreviousAppDir=yes
DisableReadyMemo=yes
DisableProgramGroupPage=yes
DirExistsWarning=no
OutputDir={#OutputDir}
OutputBaseFilename={#OutputBaseFilename}
Compression=lzma2
SolidCompression=yes
PrivilegesRequired=lowest
CloseApplications=yes
RestartApplications=no
Uninstallable=no

[Tasks]
Name: "font"; Description: "Install Eurocaps font (you confirm you have a license to use this font)"; Flags: unchecked

[Files]
; Plugin payload
Source: "{#PayloadRoot}\EDMCModernOverlay\*"; DestDir: "{app}\EDMCModernOverlay"; Flags: ignoreversion recursesubdirs
; Preserve a user-installed font if it already exists
Source: "{#PayloadRoot}\EDMCModernOverlay\overlay_client\fonts\*"; DestDir: "{app}\EDMCModernOverlay\overlay_client\fonts"; Flags: ignoreversion recursesubdirs external skipifsourcedoesntexist
; Bundled assets staged to temp
Source: "{#PayloadRoot}\tools\generate_checksums.py"; DestDir: "{tmp}\tools"; Flags: ignoreversion deleteafterinstall
Source: "{#PayloadRoot}\tools\release_excludes.json"; DestDir: "{tmp}\tools"; Flags: ignoreversion deleteafterinstall
Source: "{#PayloadRoot}\checksums_payload.txt"; DestDir: "{tmp}"; Flags: ignoreversion deleteafterinstall
Source: "{#PayloadRoot}\extras\EUROCAPS.ttf"; DestDir: "{app}\EDMCModernOverlay\overlay_client\fonts"; DestName: "Eurocaps.ttf"; Flags: ignoreversion; Tasks: font

[Code]
const
  ChecksumScript = '\tools\generate_checksums.py';
  ExcludesFile = '\tools\release_excludes.json';
  PythonManualUrl = 'https://www.python.org/downloads/windows/';
  PythonMinMajor = 3;
  PythonMinMinor = 10;

procedure PerformPostInstallTasks; forward;

function BoolToStr(const Value: Boolean; const UseBoolStrs: Boolean): string;
begin
  if Value then
    Result := 'True'
  else
    Result := 'False';
end;

function GetDefaultPluginDir(Param: string): string;
begin
  if DirExists(ExpandConstant('{localappdata}\EDMarketConnector\plugins')) then
    Result := ExpandConstant('{localappdata}\EDMarketConnector\plugins')
  else
    Result := ExpandConstant('{userprofile}\AppData\Local\EDMarketConnector\plugins');
end;

function IsProcessRunning(const Name: string): Boolean;
var
  WbemLocator, WbemServices, WbemObjectSet: Variant;
begin
  Result := False;
  try
    WbemLocator := CreateOleObject('WbemScripting.SWbemLocator');
    WbemServices := WbemLocator.ConnectServer('.', 'root\cimv2');
    WbemObjectSet := WbemServices.ExecQuery(Format('Select * from Win32_Process where Name="%s"', [Name]));
    Result := (WbemObjectSet.Count > 0);
  except
    Result := False;
  end;
end;

function PrepareToInstall(var NeedsRestart: Boolean): string;
var
  response: Integer;
begin
  while IsProcessRunning('EDMarketConnector.exe') do
  begin
    response := MsgBox(
      'Please close EDMarketConnector before installing the overlay.' + #13#10#13#10 +
      'Click Retry after closing it, or Cancel to exit the installer.',
      mbError, MB_RETRYCANCEL or MB_DEFBUTTON2);
    if response <> IDRETRY then
    begin
      Result := 'Setup was cancelled because EDMarketConnector was running.';
      exit;
    end;
  end;
  Result := '';
end;

function NextButtonClick(CurPageID: Integer): Boolean;
var
  pluginTarget: string;
  response: Integer;
begin
  Result := True;
  if CurPageID = wpSelectDir then
  begin
    pluginTarget := ExpandConstant('{app}') + '\EDMCModernOverlay';
    if DirExists(pluginTarget) then
    begin
      response := MsgBox(
        'An existing EDMCModernOverlay installation was found at:' + #13#10 +
        pluginTarget + #13#10#13#10 +
        'The installer will perform an upgrade. User settings and fonts will be preserved.' + #13#10 +
        'Continue?',
        mbConfirmation, MB_YESNO or MB_DEFBUTTON2);
      if response <> IDYES then
        Result := False;
    end;
  end;
end;

function DisableDirIfExists(const DirPath: string): Boolean;
var
  target: string;
  idx: Integer;
  renamed: Boolean;
begin
  Result := True;
  if DirExists(DirPath) then
  begin
    target := DirPath + '.disabled';
    idx := 1;
    while DirExists(target) do
    begin
      target := DirPath + '.' + IntToStr(idx) + '.disabled';
      idx := idx + 1;
    end;
    renamed := RenameFile(DirPath, target);
    if renamed then
      MsgBox(Format('Legacy plugin folder "%s" was renamed to "%s" to avoid conflicts.', [DirPath, target]), mbInformation, MB_OK)
    else
    begin
      Result := False;
      MsgBox(Format('Failed to rename "%s". Please close any programs using it.', [DirPath]), mbError, MB_OK);
    end;
  end;
end;

procedure CurStepChanged(CurStep: TSetupStep);
var
  pluginRoot, legacy1, legacy2: string;
begin
  if CurStep = ssInstall then
  begin
    pluginRoot := ExpandConstant('{app}');
    legacy1 := pluginRoot + '\EDMC-ModernOverlay';
    legacy2 := pluginRoot + '\EDMCOverlay';
    if not DisableDirIfExists(legacy1) then
      WizardForm.Close;
    if not DisableDirIfExists(legacy2) then
      WizardForm.Close;
  end
  else if CurStep = ssPostInstall then
  begin
    PerformPostInstallTasks;
  end;
end;

function RunAndCheck(const FileName, Params, WorkDir, Friendly: string): Boolean;
var
  ResultCode: Integer;
begin
  Result := Exec(FileName, Params, WorkDir, SW_HIDE, ewWaitUntilTerminated, ResultCode);
  if (not Result) or (ResultCode <> 0) then
  begin
    MsgBox(Format('%s failed (code %d).', [Friendly, ResultCode]), mbError, MB_OK);
    Result := False;
  end;
end;

function GetChecksumScriptPath(): string;
begin
  Result := ExpandConstant('{tmp}') + ChecksumScript;
end;

function GetExcludesPath(): string;
begin
  Result := ExpandConstant('{tmp}') + ExcludesFile;
end;

function GetPayloadManifestPath(): string;
begin
  Result := ExpandConstant('{tmp}') + '\checksums_payload.txt';
end;

function PosExLocal(const SubStr, S: string; Offset: Integer): Integer;
var
  i, maxI: Integer;
begin
  Result := 0;
  if (Offset < 1) or (SubStr = '') then
    exit;
  maxI := Length(S) - Length(SubStr) + 1;
  for i := Offset to maxI do
  begin
    if Copy(S, i, Length(SubStr)) = SubStr then
    begin
      Result := i;
      exit;
    end;
  end;
end;

function ReadNextLine(const Text: string; var Index: Integer): string;
var
  startPos: Integer;
begin
  startPos := Index;
  while (Index <= Length(Text)) and (Text[Index] <> #10) do
    Index := Index + 1;
  Result := Copy(Text, startPos, Index - startPos);
  if (Index <= Length(Text)) and (Text[Index] = #10) then
    Index := Index + 1;
  StringChangeEx(Result, #13, '', True);
  Result := Trim(Result);
end;

function SplitVersionString(const Version: string; var Major, Minor, Patch: Integer): Boolean;
var
  p1, p2: Integer;
  sMajor, sMinor, sPatch: string;
begin
  Result := False;
  Major := -1;
  Minor := -1;
  Patch := -1;
  p1 := Pos('.', Version);
  if p1 = 0 then exit;
  p2 := PosExLocal('.', Version, p1 + 1);
  if p2 = 0 then exit;
  sMajor := Copy(Version, 1, p1 - 1);
  sMinor := Copy(Version, p1 + 1, p2 - p1 - 1);
  sPatch := Copy(Version, p2 + 1, MaxInt);
  Major := StrToIntDef(sMajor, -1);
  Minor := StrToIntDef(sMinor, -1);
  Patch := StrToIntDef(sPatch, -1);
  Result := (Major >= 0) and (Minor >= 0) and (Patch >= 0);
end;

function CompareVersions(const Left, Right: string): Integer;
var
  lMajor, lMinor, lPatch: Integer;
  rMajor, rMinor, rPatch: Integer;
begin
  if (not SplitVersionString(Left, lMajor, lMinor, lPatch)) or
     (not SplitVersionString(Right, rMajor, rMinor, rPatch)) then
  begin
    Result := 0;
    exit;
  end;
  if lMajor <> rMajor then Result := lMajor - rMajor
  else if lMinor <> rMinor then Result := lMinor - rMinor
  else Result := lPatch - rPatch;
end;

function IsPythonVersionAtLeast(const Version: string; MinMajor, MinMinor: Integer): Boolean;
var
  major, minor, patch: Integer;
begin
  Result := False;
  if not SplitVersionString(Version, major, minor, patch) then
    exit;
  if major > MinMajor then
    Result := True
  else if (major = MinMajor) and (minor >= MinMinor) then
    Result := True;
end;

function GetWindowsPythonMetadataPath(): string;
begin
  Result := ExpandConstant('{app}') + '\EDMCModernOverlay\windows_python_install.toml';
end;

function ParseWindowsPythonMetadata(var Version, Url, Sha, TargetTemplate, ExeTemplate: string): Boolean;
var
  contentAnsi: AnsiString;
  content, line, key, value: string;
  idx: Integer;
  inSection: Boolean;
  eqPos: Integer;
begin
  Result := False;
  Version := '';
  Url := '';
  Sha := '';
  TargetTemplate := '';
  ExeTemplate := '';

  if not LoadStringFromFile(GetWindowsPythonMetadataPath(), contentAnsi) then
  begin
    Log('Failed to read windows_python_install.toml for Windows Python metadata.');
    exit;
  end;

  content := contentAnsi;
  StringChangeEx(content, #13#10, #10, True);
  idx := 1;
  inSection := False;
  while idx <= Length(content) do
  begin
    line := ReadNextLine(content, idx);
    if line = '' then
      continue;
    if (line[1] = '#') or (line[1] = ';') then
      continue;
    if (line[1] = '[') and (line[Length(line)] = ']') then
    begin
      if inSection then
        break;
      inSection := CompareText(line, '[tool.windows_python_install]') = 0;
      continue;
    end;
    if not inSection then
      continue;
    eqPos := Pos('=', line);
    if eqPos = 0 then
      continue;
    key := Trim(Copy(line, 1, eqPos - 1));
    value := Trim(Copy(line, eqPos + 1, MaxInt));
    if (Length(value) >= 2) and (value[1] = '"') and (value[Length(value)] = '"') then
      value := Copy(value, 2, Length(value) - 2);
    if CompareText(key, 'version') = 0 then
      Version := value
    else if CompareText(key, 'url') = 0 then
      Url := value
    else if CompareText(key, 'sha256') = 0 then
      Sha := value
    else if CompareText(key, 'target_dir_template') = 0 then
      TargetTemplate := value
    else if CompareText(key, 'python_exe_template') = 0 then
      ExeTemplate := value;
  end;

  Result := (Version <> '') and (Url <> '') and (Sha <> '') and (TargetTemplate <> '') and (ExeTemplate <> '');
  if not Result then
    Log('Incomplete Windows Python metadata found in windows_python_install.toml.');
end;

function HasCmdLineSwitch(const Switch: string): Boolean;
var
  tail, needle: string;
begin
  tail := ' ' + Lowercase(GetCmdTail()) + ' ';
  needle := ' /' + Lowercase(Switch) + ' ';
  Result := Pos(needle, tail) > 0;
end;

function ExpandPythonTemplate(const Template, Version: string): string;
var
  major, minor, patch: Integer;
  majorStr, minorStr: string;
begin
  Result := Template;
  if SplitVersionString(Version, major, minor, patch) then
  begin
    majorStr := IntToStr(major);
    minorStr := IntToStr(minor);
    StringChangeEx(Result, '{MAJOR}', majorStr, True);
    StringChangeEx(Result, '{MINOR}', minorStr, True);
  end;
  StringChangeEx(Result, '%LOCALAPPDATA%', ExpandConstant('{localappdata}'), True);
end;

function ExtractUrlFilename(const Url: string): string;
var
  idx: Integer;
begin
  Result := '';
  for idx := Length(Url) downto 1 do
  begin
    if Url[idx] = '/' then
    begin
      Result := Copy(Url, idx + 1, MaxInt);
      exit;
    end;
  end;
end;

function GetPythonInfo(const PythonCommand: string; var ExePath, Version: string): Boolean;
var
  tmpFile: string;
  params: string;
  resultCode: Integer;
  outputAnsi: AnsiString;
  output, line1, line2: string;
  idx: Integer;
begin
  Result := False;
  tmpFile := ExpandConstant('{tmp}') + '\python_info.txt';
  DeleteFile(tmpFile);
  params := Format('/c ""%s" -c "import sys; print(sys.executable); print(''{}.{}.{}''.format(*sys.version_info[:3]))" > "%s""', [PythonCommand, tmpFile]);
  if not Exec(ExpandConstant('{cmd}'), params, '', SW_HIDE, ewWaitUntilTerminated, resultCode) then
    exit;
  if resultCode <> 0 then
    exit;
  if not LoadStringFromFile(tmpFile, outputAnsi) then
    exit;
  output := Trim(outputAnsi);
  if output = '' then
    exit;
  idx := 1;
  line1 := ReadNextLine(output, idx);
  line2 := ReadNextLine(output, idx);
  ExePath := Trim(line1);
  Version := Trim(line2);
  if ExePath = '' then
    ExePath := PythonCommand;
  Result := Version <> '';
end;

function FindPython(var PythonExe, PythonVersion: string; const DeterministicPath: string; var FoundViaPath: Boolean): Boolean;
var
  exePath, version: string;
begin
  Result := False;
  FoundViaPath := False;

  if GetPythonInfo('python', exePath, version) then
  begin
    if IsPythonVersionAtLeast(version, PythonMinMajor, PythonMinMinor) then
    begin
      PythonExe := exePath;
      PythonVersion := version;
      FoundViaPath := True;
      Result := True;
      exit;
    end
    else
      Log(Format('Python on PATH is %s (below required %d.%d).', [version, PythonMinMajor, PythonMinMinor]));
  end;

  if (DeterministicPath <> '') and FileExists(DeterministicPath) then
  begin
    if GetPythonInfo(DeterministicPath, exePath, version) then
    begin
      if IsPythonVersionAtLeast(version, PythonMinMajor, PythonMinMinor) then
      begin
        PythonExe := exePath;
        PythonVersion := version;
        Result := True;
        exit;
      end
      else
        Log(Format('Python at %s is %s (below required %d.%d).', [DeterministicPath, version, PythonMinMajor, PythonMinMinor]));
    end;
  end;
end;

function OnPythonInstallerDownloadProgress(const Url, FileName: string; const Progress, ProgressMax: Int64): Boolean;
begin
  Result := True;
end;

function DownloadFileWithPowerShell(const Url, Dest: string): Boolean;
var
  downloadPage: TDownloadWizardPage;
  localFileName: string;
  downloadedPath: string;
begin
  localFileName := ExtractFileName(Dest);
  if localFileName = '' then
    localFileName := 'python-installer.exe';
  downloadedPath := ExpandConstant('{tmp}') + '\' + localFileName;

  if FileExists(downloadedPath) then
    DeleteFile(downloadedPath);

  downloadPage := CreateDownloadPage(
    'Downloading Python',
    'Downloading Python installer. Please wait...',
    @OnPythonInstallerDownloadProgress
  );

  downloadPage.Show;
  try
    try
      downloadPage.Clear;
      downloadPage.Add(Url, localFileName, '');
      downloadPage.Download;
      Result := FileExists(downloadedPath);
      if not Result then
        Log('Python installer download completed but expected file was not found: ' + downloadedPath);
    except
      if downloadPage.AbortedByUser then
        Log('Python installer download canceled by user.')
      else
        Log('Python installer download failed: ' + GetExceptionMessage());
      Result := False;
    end;
  finally
    downloadPage.Hide;
  end;

  if (Result) and (CompareText(downloadedPath, Dest) <> 0) then
  begin
    Log(Format('Python download destination differs from requested path (%s vs %s).', [downloadedPath, Dest]));
    Result := False;
  end;
end;

function VerifySha256(const FilePath, Expected: string): Boolean;
var
  actual: string;
begin
  actual := Lowercase(GetSHA256OfFile(FilePath));
  Result := actual = Lowercase(Expected);
  if not Result then
    Log(Format('SHA-256 mismatch: expected %s, got %s', [Expected, actual]));
end;

function InstallPythonInstaller(const InstallerPath, TargetDir: string): Boolean;
var
  params: string;
  resultCode: Integer;
begin
  params := Format('/quiet InstallAllUsers=0 PrependPath=0 Include_launcher=0 Include_pip=1 TargetDir="%s"', [TargetDir]);
  Result := Exec(InstallerPath, params, '', SW_HIDE, ewWaitUntilTerminated, resultCode);
  if (not Result) or (resultCode <> 0) then
    Result := False;
end;

function GetChecksumManifest(): string;
begin
  Result := ExpandConstant('{app}') + '\EDMCModernOverlay\checksums.txt';
end;

procedure PerformPostInstallTasks;
var
  checksumScriptPath, manifest, appRoot, requirementsPath: string;
  stateDir, statePath, excludesPath, payloadManifest: string;
  pythonForChecks: string;
  response: Integer;
  metaVersion, metaUrl, metaSha, metaTargetTemplate, metaExeTemplate: string;
  pythonExe, pythonVersion, deterministicExe, deterministicTargetDir: string;
  pythonFound, foundViaPath, forceInstall: Boolean;
  installerPath, pathSource: string;
begin
  checksumScriptPath := GetChecksumScriptPath();
  excludesPath := GetExcludesPath();
  payloadManifest := GetPayloadManifestPath();
  manifest := GetChecksumManifest();
  appRoot := ExpandConstant('{app}');
  requirementsPath := appRoot + '\EDMCModernOverlay\overlay_client\requirements\base.txt';
  pythonForChecks := 'python';
  forceInstall := HasCmdLineSwitch('ForcePythonInstall');

  if not ParseWindowsPythonMetadata(metaVersion, metaUrl, metaSha, metaTargetTemplate, metaExeTemplate) then
  begin
    MsgBox('Python installer metadata could not be read from windows_python_install.toml. Cannot continue.', mbError, MB_OK);
    exit;
  end;

  deterministicTargetDir := ExpandPythonTemplate(metaTargetTemplate, metaVersion);
  deterministicExe := ExpandPythonTemplate(metaExeTemplate, metaVersion);
  pythonFound := FindPython(pythonExe, pythonVersion, deterministicExe, foundViaPath);

  if pythonFound then
  begin
    if foundViaPath then
      pathSource := 'PATH'
    else
      pathSource := 'deterministic path';
    Log(Format('Detected Python %s at %s (via %s).', [pythonVersion, pythonExe, pathSource]));
    if CompareVersions(pythonVersion, metaVersion) < 0 then
      Log(Format('Detected Python %s is older than pinned %s; continuing without upgrade.', [pythonVersion, metaVersion]));
  end
  else
    Log('No Python 3.10+ detected on PATH or deterministic path.');

  if forceInstall or (not pythonFound) then
  begin
    response := MsgBox(
      'Python 3.10+ is required to set up the overlay client.' + #13#10 +
      'Download and install Python now?' + #13#10#13#10 +
      'Manual download: ' + PythonManualUrl,
      mbConfirmation, MB_YESNO or MB_DEFBUTTON1);
    if response <> IDYES then
    begin
      if pythonFound then
        Log('User declined Python download; continuing with existing Python.')
      else
      begin
        MsgBox('Python 3.10+ is required. Please install it from ' + PythonManualUrl + ' and re-run the installer.', mbError, MB_OK);
        exit;
      end;
    end
    else
    begin
      installerPath := ExtractUrlFilename(metaUrl);
      if installerPath = '' then
        installerPath := 'python-installer.exe';
      installerPath := ExpandConstant('{tmp}') + '\' + installerPath;
      if FileExists(installerPath) then
        DeleteFile(installerPath);

      Log(Format('Downloading Python installer from %s to %s', [metaUrl, installerPath]));
      if not DownloadFileWithPowerShell(metaUrl, installerPath) then
      begin
        MsgBox('Failed to download the Python installer. Please install Python manually from ' + PythonManualUrl + '.', mbError, MB_OK);
        exit;
      end;

      Log('Verifying Python installer checksum...');
      if not VerifySha256(installerPath, metaSha) then
      begin
        MsgBox('Python installer checksum verification failed. Please install Python manually from ' + PythonManualUrl + '.', mbError, MB_OK);
        exit;
      end;

      Log(Format('Installing Python to %s', [deterministicTargetDir]));
      if not InstallPythonInstaller(installerPath, deterministicTargetDir) then
      begin
        MsgBox('Python installer failed. Please install Python manually from ' + PythonManualUrl + '.', mbError, MB_OK);
        exit;
      end;

      if FileExists(installerPath) then
        DeleteFile(installerPath);

      if not GetPythonInfo(deterministicExe, pythonExe, pythonVersion) then
      begin
        MsgBox('Python installation did not complete successfully (python.exe not found).', mbError, MB_OK);
        exit;
      end;
      if not IsPythonVersionAtLeast(pythonVersion, PythonMinMajor, PythonMinMinor) then
      begin
        MsgBox('Installed Python does not meet the 3.10+ requirement.', mbError, MB_OK);
        exit;
      end;

      Log(Format('Installed Python %s at %s.', [pythonVersion, pythonExe]));
      pythonFound := True;
    end;
  end;

  if not pythonFound then
  begin
    MsgBox('A usable Python 3.10+ interpreter was not found.', mbError, MB_OK);
    exit;
  end;

  pythonForChecks := pythonExe;
  if not RunAndCheck(pythonExe, '-c "import sys; sys.exit(0 if sys.version_info >= (3,10) else 1)"', '', 'System Python 3.10+ check') then
    exit;

  WizardForm.StatusLabel.Caption := 'Installing overlay dependencies...';
  WizardForm.ProgressGauge.Max := 2;
  WizardForm.ProgressGauge.Position := 1;
  WizardForm.ProgressGauge.Update;
  if not RunAndCheck(pythonExe, Format('-m pip install --user -r "%s"', [requirementsPath]), '', 'PyQt6 dependency installation') then
    exit;

  stateDir := ExpandConstant('{localappdata}') + '\EDMarketConnector\EDMCModernOverlay';
  if not ForceDirectories(stateDir) then
  begin
    MsgBox('Could not create the per-user Modern Overlay state directory.', mbError, MB_OK);
    exit;
  end;
  statePath := stateDir + '\overlay_python.txt';
  if not SaveStringToFile(statePath, pythonExe, False) then
  begin
    MsgBox('Could not save the selected system Python path.', mbError, MB_OK);
    exit;
  end;

  if FileExists(payloadManifest) then
  begin
    if not RunAndCheck(pythonForChecks, Format('"%s" --verify --root "%s" --manifest "%s" --excludes "%s" --skip "EDMCModernOverlay"', [checksumScriptPath, ExpandConstant('{tmp}'), payloadManifest, excludesPath]), '', 'Payload checksum validation') then
      exit;
  end;

  if not RunAndCheck(pythonForChecks, Format('"%s" --verify --root "%s" --manifest "%s" --excludes "%s"', [checksumScriptPath, appRoot, manifest, excludesPath]), '', 'Checksum validation') then
    exit;
end;


