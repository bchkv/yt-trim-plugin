import AppKit
import Foundation
import Darwin

// The host handles one request on stdin. The browser starts a new process for each port.
struct Request: Decodable {
    let action:String
    let video:String?
    let start:Int?
    let end:Int?
    let name:String?
    let signedIn:Bool?
}
struct ResultMessage:Encodable {
    var ok:Bool
    var message:String
    var name:String? = nil
    var copied:Bool? = nil
}
enum Caller {
    case chrome,firefox
    static func verify(_ args:[String]) -> Caller? {
        if args.count>1 && ["chrome-extension://lbjhjkpdlnckbclamdkahkgdfadcfmcm/","chrome-extension://lbjhjkpdlnckbclamdkahkgdfadcfmcm"].contains(args[1]) {return .chrome}
        if args.count>2 && args[2]=="yt-trim@extensions.local" && (args[1] as NSString).lastPathComponent=="local.yt_trim.export.json" {return .firefox}
        return nil
    }
}
func answer(_ result:ResultMessage)->Never {
    guard let data=try? JSONEncoder().encode(result) else {exit(2)}
    var size=UInt32(data.count).littleEndian
    let header=withUnsafeBytes(of:&size){ Data($0) }
    try? FileHandle.standardOutput.write(contentsOf:header+data)
    exit(0)
}
func readPacket() throws -> Request {
    func exact(_ count:Int)throws->Data {
        var data=Data()
        while data.count<count {
            guard let more=try FileHandle.standardInput.read(upToCount:count-data.count),!more.isEmpty else {throw ClipError("Incomplete request.")}
            data.append(more)
        }
        return data
    }
    let h=try exact(4)
    let n=h.withUnsafeBytes{Int(UInt32(littleEndian:$0.loadUnaligned(as:UInt32.self)))}
    guard (2...4096).contains(n) else {throw ClipError("Invalid request size.")}
    return try JSONDecoder().decode(Request.self,from:exact(n))
}
func existing(_ name:String?) throws -> URL {
    guard let name, name.utf8.count<96, !name.contains("/"), !name.contains(".."),
        name.range(of:#"^YT_[A-Za-z0-9_-]{11}_[0-9.-]+_to_[0-9.-]+_[A-F0-9]{5}\.mp4\z"#,options:.regularExpression) != nil
    else {throw ClipError("No previous clip is available.")}
    let file=Tools.folder.appendingPathComponent(name)
    let props=try file.resourceValues(forKeys:[.isRegularFileKey,.isSymbolicLinkKey])
    guard props.isRegularFile==true,props.isSymbolicLink != true else {throw ClipError("That clip has moved.")}
    return file
}
func copied(_ url:URL) -> ResultMessage {
    let done=copyMP4(url)
    return ResultMessage(ok:true,message:done ? "MP4 copied. Paste in Obsidian with ⌘V." : "MP4 saved in Movies/YouTube Clips. Clipboard unavailable.",name:url.lastPathComponent,copied:done)
}
@MainActor
func authorize(_ caller:Caller, cut:Cut) throws -> Access {
    let profile=caller == .chrome ? "Chrome" : "Firefox"
    let prompt=NSAlert()
    let app=NSApplication.shared
    app.setActivationPolicy(.accessory)
    prompt.messageText="Use your \(profile) session for one export?"
    prompt.informativeText="Video \(cut.id)  •  \(Cut.clock(cut.start)) – \(Cut.clock(cut.end))\n\nThe local yt-dlp tool can read cookies across your browser profile, including sites outside YouTube. Using your account with yt-dlp carries a risk of account restrictions. Only allow this for an authorized download and a trusted yt-dlp installation."
    prompt.addButton(withTitle:"Cancel")
    prompt.addButton(withTitle:"Allow once")
    prompt.alertStyle = .warning
    app.activate(ignoringOtherApps:true)
    guard prompt.runModal() == .alertSecondButtonReturn else {throw ClipError("Cancelled. The browser session was not used.")}
    return caller == .chrome ? .chrome : .firefox
}
guard let caller=Caller.verify(CommandLine.arguments) else {exit(1)}
let request:Request
do {request=try readPacket()} catch {answer(ResultMessage(ok:false,message:"Invalid YT Trim request."))}
let job=Job()
signal(SIGPIPE,SIG_IGN)
signal(SIGTERM,SIG_IGN)
let quitSource=DispatchSource.makeSignalSource(signal:SIGTERM,queue:.global())
quitSource.setEventHandler {job.cancel();DispatchQueue.global().asyncAfter(deadline:.now()+2){exit(0)}}
quitSource.resume()
Task { @MainActor in
    do {
        switch request.action {
        case "check":
            _=try Tools()
            answer(ResultMessage(ok:true,message:"Helper ready"))
        case "copy":
            answer(copied(try existing(request.name)))
        case "export":
            guard let video=request.video,
                  let a=request.start,let b=request.end
            else {throw ClipError("Choose a valid YouTube time range.")}
            let cut=try Cut(id:video,start:a,end:b)
            let access:Access = request.signedIn == true ? try authorize(caller,cut:cut) : .guest
            let file=try await job.export(cut,access:access)
            answer(copied(file))
        default:throw ClipError("Unknown request.")
        }
    } catch let err as ClipError {answer(ResultMessage(ok:false,message:err.localizedDescription))}
      catch is CancellationError {answer(ResultMessage(ok:false,message:"Export cancelled."))}
      catch {answer(ResultMessage(ok:false,message:"Could not open or save the MP4. Check the clips folder and free space."))}
}
RunLoop.main.run()
