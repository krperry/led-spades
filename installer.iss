; Inno Setup script. Run build.ps1, which compiles the game first.
#ifndef AppVersion
  #define AppVersion "1.0.0"
#endif

[Setup]
AppId={{25C9A3F0-AEE0-5C6F-BF82-BDB570574737}
AppName=LED Spades
AppVersion={#AppVersion}
AppVerName=LED Spades {#AppVersion}
DefaultDirName={autopf}\LED Spades
DefaultGroupName=LED Spades
DisableProgramGroupPage=yes
; Installs for the current user, so no administrator password is needed.
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
OutputDir=dist
OutputBaseFilename=LEDSpadesSetup-{#AppVersion}
UninstallDisplayIcon={app}\LEDSpades.exe
SetupIconFile=assets\icon.ico
Compression=lzma2
SolidCompression=yes
WizardStyle=modern

[Tasks]
Name: "desktopicon"; Description: "Put a shortcut on the &desktop"

[InstallDelete]
; Clear the old version's libraries when upgrading.
Type: filesandordirs; Name: "{app}\_internal"

[Files]
Source: "dist\LEDSpades\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{autoprograms}\LED Spades"; Filename: "{app}\LEDSpades.exe"
Name: "{autodesktop}\LED Spades"; Filename: "{app}\LEDSpades.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\LEDSpades.exe"; Description: "&Play LED Spades now"; Flags: nowait postinstall skipifsilent
