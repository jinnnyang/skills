import Cocoa
import ApplicationServices

let OUT = "/tmp/thsclick.out"
var lines: [String] = []

func emit(_ s: String) {
    lines.append(s)
    print(s)
}

func finish(_ code: Int32) -> Never {
    try? lines.joined(separator: "\n").write(toFile: OUT, atomically: true, encoding: .utf8)
    exit(code)
}

func describe(_ e: AXUIElement) -> String {
    var role: CFTypeRef?
    var title: CFTypeRef?
    var actions: CFArray?
    AXUIElementCopyAttributeValue(e, kAXRoleAttribute as CFString, &role)
    AXUIElementCopyAttributeValue(e, kAXTitleAttribute as CFString, &title)
    AXUIElementCopyActionNames(e, &actions)
    let r = (role as? String) ?? "nil"
    let t = (title as? String) ?? "nil"
    let a = (actions as? [String])?.joined(separator: ",") ?? "nil"
    return "role=\(r) title=\(t) actions=\(a)"
}

let args = CommandLine.arguments
guard args.count >= 2 else {
    emit("usage: thsclick trust|prompt|axinfo|axpress|axset|postclick ...")
    finish(2)
}

switch args[1] {
case "trust":
    emit("\(AXIsProcessTrusted())")
    finish(0)

case "prompt":
    let opts = [kAXTrustedCheckOptionPrompt.takeUnretainedValue() as String: true] as CFDictionary
    emit("\(AXIsProcessTrustedWithOptions(opts))")
    finish(0)

case "axinfo", "axpress", "axset":
    guard args.count >= 5, let pid = Int32(args[2]),
          let x = Double(args[3]), let y = Double(args[4]) else {
        emit("usage: thsclick \(args[1]) <pid> <x> <y> [value]")
        finish(2)
    }
    let app = AXUIElementCreateApplication(pid)
    var elem: AXUIElement?
    let err = AXUIElementCopyElementAtPosition(app, Float(x), Float(y), &elem)
    if err != .success {
        emit("ax_error \(err.rawValue) trusted=\(AXIsProcessTrusted())")
        finish(1)
    }
    guard let e = elem else {
        emit("no_element")
        finish(1)
    }
    emit(describe(e))
    if args[1] == "axpress" {
        let perr = AXUIElementPerformAction(e, kAXPressAction as CFString)
        emit("press=\(perr.rawValue)")
    } else if args[1] == "axset" {
        guard args.count >= 6 else {
            emit("usage: thsclick axset <pid> <x> <y> <value>")
            finish(2)
        }
        let serr = AXUIElementSetAttributeValue(
            e, kAXValueAttribute as CFString, args[5] as CFString)
        emit("set=\(serr.rawValue)")
    }
    finish(0)

case "postclick":
    guard args.count >= 5, let pid = Int32(args[2]),
          let x = Double(args[3]), let y = Double(args[4]) else {
        emit("usage: thsclick postclick <pid> <x> <y>")
        finish(2)
    }
    let point = CGPoint(x: x, y: y)
    let src = CGEventSource(stateID: .hidSystemState)
    let down = CGEvent(mouseEventSource: src, mouseType: .leftMouseDown,
                       mouseCursorPosition: point, mouseButton: .left)
    let up = CGEvent(mouseEventSource: src, mouseType: .leftMouseUp,
                     mouseCursorPosition: point, mouseButton: .left)
    down?.postToPid(pid)
    usleep(60000)
    up?.postToPid(pid)
    emit("posted \(x),\(y) pid \(pid) trusted=\(AXIsProcessTrusted())")
    finish(0)

default:
    emit("unknown command \(args[1])")
    finish(2)
}
