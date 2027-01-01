{ script_backend - plugin de pruebas que juega solo: pulsa las teclas de un
  guion y anota en un fichero lo que VPA escribe y dibuja.

  No abre ninguna ventana ni necesita servidor grafico. Sirve para probar el
  ejecutable de verdad, de punta a punta, comparando TEXTO y no imagenes (ver
  TESTS/game/vpagame.py, que es quien lo usa).

  Entrada, por variables de entorno:
    VPA_SCRIPT   guion: una linea por tecla, 'KeyCode Unicode Modifiers' en
                 decimal (VPAGK_* y VPAG_MOD_*), o 'M x y' para mover el raton
    VPA_SCRIPT_LOG  fichero de salida

  Salida, una linea por suceso, en coordenadas de superficie (ya sumado el
  viewport):
    K n               se entrega la linea n del guion
    T x y color texto OutTextXY
    L x1 y1 x2 y2 color
    O x y radio color  Circle
    C                 ClearDevice
    E                 el guion ha terminado y VPA vuelve a esperar

  Una tecla solo se entrega cuando VPA lleva IdlePolls sondeos seguidos sin
  dibujar nada: asi lo que sale entre 'K n' y 'K n+1' es la respuesta a la
  tecla n, sin depender de tiempos.

  Se construye con 'make game-test'. Parte de TESTS/abi/stub_backend.lpr.
}
library script_backend;

{$MODE OBJFPC}{$H+}

uses
  SysUtils;

{$I vpagraph_abi.inc}

const
  ScrName    : PAnsiChar = 'x11';
  ScrVersion : PAnsiChar = '1.0';

var
  Initialized : Boolean = False;
  LastError   : TVPAGraphInt32 = VPAG_OK;
  LastMessage : array[0..127] of AnsiChar;
  CurColor    : TVPAGraphUInt32 = 15;
  CurX, CurY  : TVPAGraphInt32;
  VpX1, VpY1  : TVPAGraphInt32;
  VpX2, VpY2  : TVPAGraphInt32;
  VpClip      : TVPAGraphUInt8 = VPAG_TRUE;
  SurfW, SurfH: TVPAGraphInt32;
  Frames      : TVPAGraphInt32 = 0;
  Script, Log : Text;
  Line_No     : Integer = 0;
  Finished    : Boolean = False;
  Idle        : Integer = 0;
  MouseX      : TVPAGraphInt32 = 240;
  MouseY      : TVPAGraphInt32 = 240;

const
  IdlePolls = 30;

procedure Note(const S: AnsiString);
begin
  WriteLn(Log, S);
  Idle := 0;
end;

{ Deja un mensaje de error, copiandolo a un buffer PROPIO del plugin: la
  cadena no cruza la frontera hasta que el llamante pide GetLastError con su
  propio buffer. }
procedure SetError(Code: TVPAGraphInt32; const Msg: AnsiString);
var
  N: Integer;
begin
  LastError := Code;
  N := Length(Msg);
  if N > High(LastMessage) then N := High(LastMessage);
  if N > 0 then Move(Msg[1], LastMessage[0], N);
  LastMessage[N] := #0;
end;

function ScrInit(Params: PVPAGraphInitParams): TVPAGraphInt32; cdecl;
begin
  if Params = nil then
  begin
    SetError(VPAG_ERR_INVALID_PARAM, 'Params es nil');
    ScrInit := VPAG_ERR_INVALID_PARAM;
    Exit;
  end;
  if Params^.StructSize < SizeOf(TVPAGraphInitParams) then
  begin
    SetError(VPAG_ERR_STRUCT_SIZE, 'TVPAGraphInitParams demasiado pequeno');
    ScrInit := VPAG_ERR_STRUCT_SIZE;
    Exit;
  end;
  if (Params^.Width <= 0) or (Params^.Height <= 0) then
  begin
    SetError(VPAG_ERR_INVALID_PARAM, 'ancho o alto no positivos');
    ScrInit := VPAG_ERR_INVALID_PARAM;
    Exit;
  end;
  SurfW := Params^.Width;
  SurfH := Params^.Height;
  VpX1 := 0; VpY1 := 0; VpX2 := SurfW - 1; VpY2 := SurfH - 1;
  CurX := 0; CurY := 0;
  if not Initialized then
  begin
    Assign(Script, GetEnvironmentVariable('VPA_SCRIPT'));
    Reset(Script);
    Assign(Log, GetEnvironmentVariable('VPA_SCRIPT_LOG'));
    Rewrite(Log);
  end;
  Initialized := True;
  SetError(VPAG_OK, '');
  ScrInit := VPAG_OK;
end;

function ScrShutdown: TVPAGraphInt32; cdecl;
begin
  if Initialized then
  begin
    Close(Script);
    Close(Log);
  end;
  Initialized := False;   { idempotente a proposito }
  ScrShutdown := VPAG_OK;
end;

function ScrGetLastError(Buffer: PAnsiChar; BufferSize: TVPAGraphUInt32): TVPAGraphInt32; cdecl;
var
  N, Len: TVPAGraphUInt32;
begin
  Len := 0;
  while LastMessage[Len] <> #0 do Inc(Len);
  if (Buffer <> nil) and (BufferSize > 0) then
  begin
    N := Len;
    if N > BufferSize - 1 then N := BufferSize - 1;
    if N > 0 then Move(LastMessage[0], Buffer^, N);
    PAnsiChar(Buffer)[N] := #0;
  end;
  ScrGetLastError := TVPAGraphInt32(Len);
end;

{ Presentar antes de Init es un error del llamante, y el stub lo dice: el
  cargador de la Fase 3 puede comprobar asi que respeta el ciclo de vida. }
function ScrPresent: TVPAGraphInt32; cdecl;
begin
  if not Initialized then
  begin
    SetError(VPAG_ERR_INIT, 'Present antes de Init');
    ScrPresent := VPAG_ERR_INIT;
    Exit;
  end;
  Inc(Frames);
  ScrPresent := VPAG_OK;
end;

function ScrGraphResult: TVPAGraphInt32; cdecl;
begin
  ScrGraphResult := LastError;
end;

function ScrSuspend: TVPAGraphInt32; cdecl;
begin
  ScrSuspend := VPAG_OK;
end;

function ScrResume: TVPAGraphInt32; cdecl;
begin
  ScrResume := VPAG_OK;
end;

procedure ScrClearDevice; cdecl;
begin
  Note('C');
  CurX := 0; CurY := 0;
end;

procedure ScrSetViewPort(X1, Y1, X2, Y2: TVPAGraphInt32; Clip: TVPAGraphBool); cdecl;
begin
  VpX1 := X1; VpY1 := Y1; VpX2 := X2; VpY2 := Y2; VpClip := Clip;
  CurX := 0; CurY := 0;
end;

procedure ScrGetViewSettings(X1, Y1, X2, Y2: PVPAGraphInt32; Clip: PVPAGraphUInt8); cdecl;
begin
  if X1 <> nil then X1^ := VpX1;
  if Y1 <> nil then Y1^ := VpY1;
  if X2 <> nil then X2^ := VpX2;
  if Y2 <> nil then Y2^ := VpY2;
  if Clip <> nil then Clip^ := VpClip;
end;

procedure ScrSetColor(Color: TVPAGraphUInt32); cdecl;
begin
  CurColor := Color;
end;

function ScrGetColor: TVPAGraphUInt32; cdecl;
begin
  ScrGetColor := CurColor;
end;

procedure ScrSetLineStyle(LineStyle, Pattern, Thickness: TVPAGraphUInt32); cdecl;
begin
end;

procedure ScrSetFillStyle(Pattern: TVPAGraphUInt32; Color: TVPAGraphUInt32); cdecl;
begin
end;

procedure ScrSetWriteMode(WriteMode: TVPAGraphUInt32); cdecl;
begin
end;

procedure ScrPutPixel(X, Y: TVPAGraphInt32; Color: TVPAGraphUInt32); cdecl;
begin
end;

function ScrGetPixel(X, Y: TVPAGraphInt32): TVPAGraphUInt32; cdecl;
begin
  ScrGetPixel := 0;
end;

procedure ScrLine(X1, Y1, X2, Y2: TVPAGraphInt32); cdecl;
begin
  Note(Format('L %d %d %d %d %d', [X1 + VpX1, Y1 + VpY1, X2 + VpX1, Y2 + VpY1, CurColor]));
  CurX := X2; CurY := Y2;
end;

procedure ScrLineTo(X, Y: TVPAGraphInt32); cdecl;
begin
  CurX := X; CurY := Y;
end;

procedure ScrLineRel(DX, DY: TVPAGraphInt32); cdecl;
begin
  Inc(CurX, DX); Inc(CurY, DY);
end;

procedure ScrMoveTo(X, Y: TVPAGraphInt32); cdecl;
begin
  CurX := X; CurY := Y;
end;

procedure ScrRectangle(X1, Y1, X2, Y2: TVPAGraphInt32); cdecl;
begin
end;

procedure ScrBar(X1, Y1, X2, Y2: TVPAGraphInt32); cdecl;
begin
end;

procedure ScrCircle(X, Y: TVPAGraphInt32; Radius: TVPAGraphUInt32); cdecl;
begin
  Note('O ' + IntToStr(X + VpX1) + ' ' + IntToStr(Y + VpY1) + ' ' +
    IntToStr(Radius) + ' ' + IntToStr(CurColor));
end;

procedure ScrEllipse(X, Y: TVPAGraphInt32; StartAngle, EndAngle: TVPAGraphInt32;
  XRadius, YRadius: TVPAGraphUInt32); cdecl;
begin
end;

{ Mismo calculo que ptcgraph: cabecera de 12 bytes y un entero de 16 bits por
  pixel. Aunque el stub no dibuje, esto tiene que ser exacto: el cargador y
  VPA reservan memoria con lo que devuelva. }
function ScrImageSize(X1, Y1, X2, Y2: TVPAGraphInt32): TVPAGraphInt32; cdecl;
begin
  ScrImageSize := 12 + ((X2 - X1 + 1) * (Y2 - Y1 + 1)) * 2;
end;

procedure ScrGetImage(X1, Y1, X2, Y2: TVPAGraphInt32; Bitmap: Pointer;
  BitmapSize: TVPAGraphInt32); cdecl;
var
  Header: PVPAGraphInt32;
begin
  if (Bitmap = nil) or (BitmapSize < ScrImageSize(X1, Y1, X2, Y2)) then Exit;
  { la cabecera si se rellena: es lo que VPA lee despues }
  Header := PVPAGraphInt32(Bitmap);
  Header[0] := X2 - X1 + 1;
  Header[1] := Y2 - Y1 + 1;
  Header[2] := 0;
  FillChar((PByte(Bitmap) + 12)^, BitmapSize - 12, 0);
end;

procedure ScrPutImage(X, Y: TVPAGraphInt32; Bitmap: Pointer;
  BitmapSize: TVPAGraphInt32; BitBlt: TVPAGraphUInt32); cdecl;
begin
end;

procedure ScrSetRGBPalette(ColorNum, R, G, B: TVPAGraphInt32); cdecl;
begin
end;

procedure ScrGetRGBPalette(ColorNum: TVPAGraphInt32; R, G, B: PVPAGraphInt32); cdecl;
begin
  if R <> nil then R^ := 0;
  if G <> nil then G^ := 0;
  if B <> nil then B^ := 0;
end;

procedure ScrSetRGBPaletteBlock(FirstColor, Count: TVPAGraphInt32;
  RGBTriplets: PVPAGraphUInt8); cdecl;
begin
end;

procedure ScrOutTextXY(X, Y: TVPAGraphInt32; Text: PAnsiChar); cdecl;
begin
  Note(Format('T %d %d %d %s', [X + VpX1, Y + VpY1, CurColor, AnsiString(Text)]));
end;

procedure ScrSetTextStyle(Font, Direction, CharSize: TVPAGraphUInt32); cdecl;
begin
end;

procedure ScrSetTextJustify(Horiz, Vert: TVPAGraphUInt32); cdecl;
begin
end;

{ Devuelve siempre un identificador valido: el stub no carga nada, pero el
  nucleo tiene que poder distinguir "cargada" de "fallo". }
function ScrInstallUserFont(FontFileName: PAnsiChar): TVPAGraphInt32; cdecl;
begin
  if FontFileName = nil then
    ScrInstallUserFont := VPAG_ERR_INVALID_PARAM
  else
    ScrInstallUserFont := 1;
end;

function ScrGetScreenSize(Width, Height: PVPAGraphInt32): TVPAGraphInt32; cdecl;
begin
  if (Width = nil) or (Height = nil) then
  begin
    ScrGetScreenSize := VPAG_ERR_INVALID_PARAM;
    Exit;
  end;
  Width^ := 1920;
  Height^ := 1080;
  ScrGetScreenSize := VPAG_OK;
end;

function ScrSetFullscreen(Enable: TVPAGraphBool): TVPAGraphInt32; cdecl;
begin
  ScrSetFullscreen := VPAG_OK;
end;

function ScrGetWindowSize(Width, Height: PVPAGraphInt32): TVPAGraphInt32; cdecl;
begin
  if (Width = nil) or (Height = nil) then
  begin
    ScrGetWindowSize := VPAG_ERR_INVALID_PARAM;
    Exit;
  end;
  Width^ := SurfW;
  Height^ := SurfH;
  ScrGetWindowSize := VPAG_OK;
end;

{ Sin raton que se mueva solo: el evento de raton solo cambia lo que devuelve
  GetMouseState, que es lo que VPA consulta. }
function ScrPollEvent(EventOut: PVPAGraphEvent): TVPAGraphInt32; cdecl;
var
  S: AnsiString;
  A: TStringArray;
begin
  ScrPollEvent := 0;
  if EventOut = nil then Exit(VPAG_ERR_INVALID_PARAM);
  if Finished then Exit;
  Inc(Idle);
  if Idle < IdlePolls then Exit;
  Idle := 0;
  if Eof(Script) then
  begin
    WriteLn(Log, 'E');
    Flush(Log);
    Finished := True;
    Exit;
  end;
  ReadLn(Script, S);
  Inc(Line_No);
  WriteLn(Log, 'K ', Line_No);
  A := S.Split([' ']);
  if A[0] = 'M' then
  begin
    MouseX := StrToInt(A[1]);
    MouseY := StrToInt(A[2]);
    Exit;
  end;
  EventOut^.EventType := VPAG_EVENT_KEY_DOWN;
  EventOut^.KeyCode := StrToInt(A[0]);
  EventOut^.UnicodeChar := StrToInt(A[1]);
  EventOut^.Modifiers := StrToInt(A[2]);
  ScrPollEvent := 1;
end;

function ScrGetModifiers: TVPAGraphUInt32; cdecl;
begin
  ScrGetModifiers := 0;
end;

procedure ScrGetMouseState(X, Y: PVPAGraphInt32; Buttons: PVPAGraphUInt32;
  Inside: PVPAGraphUInt8); cdecl;
begin
  if X <> nil then X^ := MouseX;
  if Y <> nil then Y^ := MouseY;
  if Buttons <> nil then Buttons^ := 0;
  if Inside <> nil then Inside^ := VPAG_TRUE;
end;

procedure ScrSetMousePos(X, Y: TVPAGraphInt32); cdecl;
begin
  MouseX := X;
  MouseY := Y;
end;

procedure ScrShowMouse(Show: TVPAGraphBool); cdecl;
begin
end;

function ScrDumpFrame(Prefix: PAnsiChar): TVPAGraphInt32; cdecl;
begin
  ScrDumpFrame := VPAG_ERR_UNSUPPORTED;
end;

function VPAGraph_GetInterface(RequestedABIVersion: TVPAGraphUInt32;
  InterfaceSize: TVPAGraphUInt32;
  InterfaceOut: PVPAGraphInterface): TVPAGraphInt32; cdecl;
begin
  if InterfaceOut = nil then
  begin
    VPAGraph_GetInterface := VPAG_ERR_INVALID_PARAM;
    Exit;
  end;
  if RequestedABIVersion <> VPAGRAPH_ABI_VERSION then
  begin
    VPAGraph_GetInterface := VPAG_ERR_ABI_MISMATCH;
    Exit;
  end;
  if InterfaceSize < SizeOf(TVPAGraphInterface) then
  begin
    VPAGraph_GetInterface := VPAG_ERR_STRUCT_SIZE;
    Exit;
  end;

  FillChar(InterfaceOut^, SizeOf(TVPAGraphInterface), 0);
  with InterfaceOut^ do
  begin
    StructSize         := SizeOf(TVPAGraphInterface);
    ABIVersion         := VPAGRAPH_ABI_VERSION;
    BackendName        := ScrName;
    BackendVersion     := ScrVersion;

    Init               := @ScrInit;
    Shutdown           := @ScrShutdown;
    GetLastError       := @ScrGetLastError;
    Present            := @ScrPresent;
    GraphResult        := @ScrGraphResult;
    Suspend            := @ScrSuspend;
    Resume             := @ScrResume;

    ClearDevice        := @ScrClearDevice;
    SetViewPort        := @ScrSetViewPort;
    GetViewSettings    := @ScrGetViewSettings;
    SetColor           := @ScrSetColor;
    GetColor           := @ScrGetColor;
    SetLineStyle       := @ScrSetLineStyle;
    SetFillStyle       := @ScrSetFillStyle;
    SetWriteMode       := @ScrSetWriteMode;
    PutPixel           := @ScrPutPixel;
    GetPixel           := @ScrGetPixel;
    Line               := @ScrLine;
    LineTo             := @ScrLineTo;
    LineRel            := @ScrLineRel;
    MoveTo             := @ScrMoveTo;
    Rectangle          := @ScrRectangle;
    Bar                := @ScrBar;
    Circle             := @ScrCircle;
    Ellipse            := @ScrEllipse;

    ImageSize          := @ScrImageSize;
    GetImage           := @ScrGetImage;
    PutImage           := @ScrPutImage;

    SetRGBPalette      := @ScrSetRGBPalette;
    GetRGBPalette      := @ScrGetRGBPalette;
    SetRGBPaletteBlock := @ScrSetRGBPaletteBlock;

    OutTextXY          := @ScrOutTextXY;
    SetTextStyle       := @ScrSetTextStyle;
    SetTextJustify     := @ScrSetTextJustify;
    InstallUserFont    := @ScrInstallUserFont;

    GetScreenSize      := @ScrGetScreenSize;
    SetFullscreen      := @ScrSetFullscreen;
    GetWindowSize      := @ScrGetWindowSize;

    PollEvent          := @ScrPollEvent;
    GetModifiers       := @ScrGetModifiers;
    GetMouseState      := @ScrGetMouseState;
    SetMousePos        := @ScrSetMousePos;
    ShowMouse          := @ScrShowMouse;

    DumpFrame          := @ScrDumpFrame;
  end;
  VPAGraph_GetInterface := VPAG_OK;
end;

exports
  VPAGraph_GetInterface;

begin
  LastMessage[0] := #0;
end.
