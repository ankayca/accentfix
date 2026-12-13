#Requires AutoHotkey v2.0
#SingleInstance Force

; accentfix: select text, press the hotkey (default Ctrl+Alt+A), and the selection is
; replaced with its accented version (Turkish: "cocuk gunes" -> "çocuk güneş").
;
; AutoHotkey does the hotkey and all clipboard work; Python is only called to
; convert the text, through stdin/stdout pipes in UTF-8.
;
; Settings: %APPDATA%\accentfix\accentfix.ini (written by install_windows.ps1)
;   [accentfix]
;   Hotkey=^!a            ; AHK hotkey syntax: ^ Ctrl, ! Alt, + Shift, # Win
;   Lang=tr               ; language code (accentfix --list-languages)
;   Python=C:\...\python.exe
;   CopyTimeout=0.6       ; seconds to wait for Ctrl+C to fill the clipboard
;   PasteDelay=300        ; ms to wait after Ctrl+V before restoring the clipboard
; After editing it, right-click the tray icon and choose Reload Script.

global ConfigFile  := A_AppData "\accentfix\accentfix.ini"
global HotkeySpec  := IniRead(ConfigFile, "accentfix", "Hotkey", "^!a")
global PythonExe   := IniRead(ConfigFile, "accentfix", "Python", "python.exe")
global Lang        := IniRead(ConfigFile, "accentfix", "Lang", "tr")
global CopyTimeout := Number(IniRead(ConfigFile, "accentfix", "CopyTimeout", "0.6"))
global PasteDelay  := Integer(IniRead(ConfigFile, "accentfix", "PasteDelay", "300"))
global Busy := false

A_IconTip := "accentfix (" Lang ", " HotkeySpec ")"
try {
    Hotkey(HotkeySpec, FixSelection)
} catch as e {
    MsgBox("accentfix: the hotkey '" HotkeySpec "' in " ConfigFile " is not valid.`n`n" e.Message,
        "accentfix", "Iconx")
    ExitApp(1)
}

FixSelection(*) {
    global Busy
    if Busy
        return
    Busy := true
    saved := ClipboardAll()
    try {
        ; Wait (briefly) for the hotkey's modifiers to be released, so the
        ; Ctrl+C below is not seen as Ctrl+Alt+C.
        KeyWait("Alt", "T0.5")
        KeyWait("Shift", "T0.5")
        KeyWait("LWin", "T0.5")
        KeyWait("RWin", "T0.5")

        A_Clipboard := ""
        Send("^c")
        if !ClipWait(CopyTimeout)       ; nothing selected (or the app ignored Ctrl+C)
            return
        text := A_Clipboard
        if (text = "")
            return

        fixed := RunTrfix(text)
        if (fixed = "" || fixed == text) ; nothing to change
            return

        A_Clipboard := fixed
        Send("^v")
        ; The app reads the clipboard after it gets Ctrl+V: restoring too early
        ; would paste the old clipboard instead.
        Sleep(PasteDelay)
    } catch as e {
        TrayTip(e.Message, "accentfix", "Iconx")
    } finally {
        A_Clipboard := saved
        saved := ""
        Busy := false
    }
}

; Runs `python -m accentfix --lang <Lang> --stdin` with no console window, writes text to its
; stdin as UTF-8 and returns its stdout decoded as UTF-8.
RunTrfix(text) {
    static HANDLE_FLAG_INHERIT := 1, STARTF_USESTDHANDLES := 0x100
    static CREATE_NO_WINDOW := 0x08000000, PIPE_SIZE := 0x100000

    sa := Buffer(A_PtrSize = 8 ? 24 : 12, 0)          ; SECURITY_ATTRIBUTES
    NumPut("UInt", sa.Size, sa, 0)
    NumPut("Int", 1, sa, A_PtrSize * 2)                ; bInheritHandle

    if !DllCall("CreatePipe", "Ptr*", &inR := 0, "Ptr*", &inW := 0, "Ptr", sa, "UInt", PIPE_SIZE)
        throw Error("CreatePipe failed (" A_LastError ")")
    DllCall("CreatePipe", "Ptr*", &outR := 0, "Ptr*", &outW := 0, "Ptr", sa, "UInt", PIPE_SIZE)
    DllCall("CreatePipe", "Ptr*", &errR := 0, "Ptr*", &errW := 0, "Ptr", sa, "UInt", PIPE_SIZE)
    ; Our ends must not be inherited, or the child never sees end-of-input.
    for h in [inW, outR, errR]
        DllCall("SetHandleInformation", "Ptr", h, "UInt", HANDLE_FLAG_INHERIT, "UInt", 0)

    si := Buffer(A_PtrSize = 8 ? 104 : 68, 0)          ; STARTUPINFOW
    NumPut("UInt", si.Size, si, 0)
    NumPut("UInt", STARTF_USESTDHANDLES, si, A_PtrSize = 8 ? 60 : 44)
    hOff := A_PtrSize = 8 ? 80 : 56
    NumPut("Ptr", inR, si, hOff)
    NumPut("Ptr", outW, si, hOff + A_PtrSize)
    NumPut("Ptr", errW, si, hOff + 2 * A_PtrSize)
    pi := Buffer(A_PtrSize = 8 ? 24 : 16, 0)           ; PROCESS_INFORMATION

    ; CreateProcessW may write to the command line, so it gets its own buffer.
    cmd := '"' PythonExe '" -X utf8 -m accentfix --lang ' Lang ' --stdin'
    cmdBuf := Buffer(StrPut(cmd, "UTF-16"))
    StrPut(cmd, cmdBuf, "UTF-16")
    ok := DllCall("CreateProcessW", "Ptr", 0, "Ptr", cmdBuf, "Ptr", 0, "Ptr", 0, "Int", true,
        "UInt", CREATE_NO_WINDOW, "Ptr", 0, "Ptr", 0, "Ptr", si, "Ptr", pi)
    lastErr := A_LastError
    for h in [inR, outW, errW]
        DllCall("CloseHandle", "Ptr", h)
    if !ok {
        for h in [inW, outR, errR]
            DllCall("CloseHandle", "Ptr", h)
        throw Error("Could not start " PythonExe " (error " lastErr ").`nFix the Python= line in " ConfigFile)
    }
    hProcess := NumGet(pi, 0, "Ptr")
    DllCall("CloseHandle", "Ptr", NumGet(pi, A_PtrSize, "Ptr"))

    ; stdin: the text as UTF-8, without the terminating zero.
    size := StrPut(text, "UTF-8") - 1
    inBuf := Buffer(size + 1)
    StrPut(text, inBuf, "UTF-8")
    done := 0
    while (done < size) {
        if !DllCall("WriteFile", "Ptr", inW, "Ptr", inBuf.Ptr + done, "UInt", size - done,
                "UInt*", &written := 0, "Ptr", 0)
            break
        done += written
    }
    DllCall("CloseHandle", "Ptr", inW)

    out := ReadAll(outR)
    err := ReadAll(errR)
    DllCall("WaitForSingleObject", "Ptr", hProcess, "UInt", 5000)
    DllCall("GetExitCodeProcess", "Ptr", hProcess, "UInt*", &code := 0)
    DllCall("CloseHandle", "Ptr", hProcess)
    if (code != 0)
        throw Error("accentfix failed (exit " code "):`n" SubStr(err, 1, 400))
    return out
}

; Reads a pipe to its end and decodes it as UTF-8.
ReadAll(handle) {
    total := 0
    data := Buffer(65536)
    chunk := Buffer(65536)
    while DllCall("ReadFile", "Ptr", handle, "Ptr", chunk, "UInt", chunk.Size,
            "UInt*", &got := 0, "Ptr", 0) && got > 0 {
        if (total + got > data.Size)
            data.Size := Max(data.Size * 2, total + got)
        DllCall("RtlMoveMemory", "Ptr", data.Ptr + total, "Ptr", chunk, "UPtr", got)
        total += got
    }
    DllCall("CloseHandle", "Ptr", handle)
    return total ? StrGet(data, total, "UTF-8") : ""
}
