; Instalador da Arqueia, só para quem está instalando: não pede administrador. Montado por empacotar/montar.py.
#ifndef Versao
  #error Rode pelo empacotar/montar.py
#endif

[Setup]
AppId={{6E0C7B52-3B1D-4C57-9E0B-2D1A5A9F4C31}
AppName=Arqueia
AppVersion={#Versao}
AppVerName=Arqueia {#Versao}
AppPublisher=Projeto Arqueia
PrivilegesRequired=lowest
DefaultDirName={localappdata}\Programs\Arqueia
DisableProgramGroupPage=yes
DefaultGroupName=Arqueia
UninstallDisplayIcon={app}\Arqueia.exe
SetupIconFile=..\build\recursos\arqueia.ico
WizardImageFile=..\build\recursos\lado-100.bmp,..\build\recursos\lado-200.bmp
WizardSmallImageFile=..\build\recursos\topo-100.bmp,..\build\recursos\topo-200.bmp
LicenseFile=..\LICENSE
OutputDir=..\dist
OutputBaseFilename=Arqueia-{#Versao}-instalador
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0.17763
CloseApplications=yes
RestartApplications=no
ChangesAssociations=yes

[Languages]
Name: "ptbr"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"

[Tasks]
Name: "atalho"; Description: "Criar atalho na área de trabalho"; GroupDescription: "Atalhos:"

[InstallDelete]
; Uma versão nova não convive com restos da anterior. Aqui só há arquivos do programa.
Type: filesandordirs; Name: "{app}\_internal"

[Files]
Source: "..\build\programa\Arqueia\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\build\recursos\arquivo.ico"; DestDir: "{app}"; Flags: ignoreversion

[Registry]
; Dois cliques em um .arqueia abrem a Arqueia. Só para este usuário, e a desinstalação apaga.
Root: HKCU; Subkey: "Software\Classes\.arqueia"; ValueType: string; ValueName: ""; ValueData: "Arqueia.Projeto"; Flags: uninsdeletevalue uninsdeletekeyifempty
Root: HKCU; Subkey: "Software\Classes\Arqueia.Projeto"; ValueType: string; ValueName: ""; ValueData: "Projeto da Arqueia"; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\Arqueia.Projeto\DefaultIcon"; ValueType: string; ValueName: ""; ValueData: "{app}\arquivo.ico"
Root: HKCU; Subkey: "Software\Classes\Arqueia.Projeto\shell\open\command"; ValueType: string; ValueName: ""; ValueData: """{app}\Arqueia.exe"" ""%1"""

[Icons]
Name: "{group}\Arqueia"; Filename: "{app}\Arqueia.exe"
Name: "{group}\Guia da Arqueia"; Filename: "{app}\Guia da Arqueia.pdf"
Name: "{userdesktop}\Arqueia"; Filename: "{app}\Arqueia.exe"; Tasks: atalho

[Run]
Filename: "{app}\Arqueia.exe"; Description: "Abrir a Arqueia agora"; Flags: nowait postinstall skipifsilent

; Os projetos ficam em %LOCALAPPDATA%\Arqueia, fora da pasta do programa, e a desinstalação não mexe neles.
