import Foundation
import AVFoundation
import AppKit

struct ClipError: LocalizedError {
    let errorDescription: String?
    init(_ message: String) {errorDescription = message}
}

enum Access: String, CaseIterable {
    case guest = "No browser access"
    case firefox = "Firefox session"
    case chrome = "Chrome session"
}

struct Cut {
    let id: String
    let start: Int
    let end: Int
    var duration: Double {Double(end-start)/1000}
    var source: String { "https://www.youtube.com/watch?v=" + id }

    static func seconds(_ ms: Int) -> String {
        String(format:"%d.%03d",ms/1000,ms%1000)
    }
    static func clock(_ ms: Int) -> String {
        let s=ms/1000
        let clock=String(format:"%02d:%02d:%02d",s/3600,(s/60)%60,s%60)
        return ms%1000 == 0 ? clock : clock+String(format:".%03d",ms%1000)
    }
    static func isVideoID(_ id:String) -> Bool {
        id.utf8.count == 11 && id.range(of:#"^[A-Za-z0-9_-]{11}$"#,options:.regularExpression) != nil
    }
    init(id:String,start:Int,end:Int) throws {
        guard Self.isVideoID(id),start >= 0,end > start,end <= 604800000 else {
            throw ClipError("Choose a valid YouTube time range.")
        }
        self.id=id
        self.start=start
        self.end=end
    }
}

struct Tools {
    let ytdlp:URL
    let ffmpeg:URL
    let node:URL?
    static var folder:URL {
        FileManager.default.homeDirectoryForCurrentUser.appendingPathComponent("Movies/YouTube Clips",isDirectory:true)
    }
    static var directories:[String] {
        let home=FileManager.default.homeDirectoryForCurrentUser.path
        return [home+"/.local/bin","/opt/homebrew/bin","/usr/local/bin","/usr/bin","/bin"]
    }
    init() throws {
        func find(_ name:String) -> URL? {
            for dir in Self.directories {
                let url=URL(fileURLWithPath:dir).appendingPathComponent(name)
                if FileManager.default.isExecutableFile(atPath:url.path) {return url}
            }
            return nil
        }
        guard let yt=find("yt-dlp"), let ff=find("ffmpeg") else {throw ClipError("This Mac needs yt-dlp and FFmpeg in ~/.local/bin, /opt/homebrew/bin or /usr/local/bin.")}
        ytdlp=yt
        ffmpeg=ff
        node=find("node")
    }

    func arguments(_ c:Cut, access:Access) -> [String] {
        var args = ["--ignore-config","--no-plugin-dirs","--no-cache-dir","--no-remote-components","--no-playlist","--no-progress",
                    "--socket-timeout","20","--retries","2","--extractor-retries","2","--fragment-retries","2","--abort-on-unavailable-fragments",
                    "--ffmpeg-location",ffmpeg.deletingLastPathComponent().path,"--match-filter","!is_live"]
        if let node {args += ["--js-runtimes","node:"+node.path]}
        switch access {
        case .guest: args += ["--no-cookies-from-browser"]
        case .firefox: args += ["--cookies-from-browser","firefox"]
        case .chrome: args += ["--cookies-from-browser","chrome"]
        }
        args += ["--download-sections","*"+Cut.seconds(c.start)+"-"+Cut.seconds(c.end),"--force-keyframes-at-cuts",
                 "-f","bv[ext=mp4][height<=720]+ba[ext=m4a]/b[ext=mp4][height<=720]/bv[height<=720]+ba/b[height<=720]/b",
                 "--merge-output-format","mp4","--downloader-args",
                 "ffmpeg_o:-c:v libx264 -preset fast -crf 23 -vf 'scale=-2:trunc(min(720\\,ih)/2)*2' -pix_fmt yuv420p -c:a aac -b:a 112k -movflags +faststart -f mp4",
                 "-o","clip.mp4","--",c.source]
        return args
    }
    static func classify(_ text:String) -> ClipError {
        let s=text.lowercased()
        if s.contains("could not copy") || s.contains("cookie database") || s.contains("failed to decrypt") || s.contains("cookies database") || s.contains("cookies.sqlite") || s.contains("keychain") {
            return ClipError("yt-dlp could not use that browser session. For your own uploads, YouTube Studio’s Download action is an alternative.")
        }
        if s.contains("not a bot") || s.contains("http error 429") || s.contains("too many requests") {
            return ClipError("YouTube is limiting this request. Try later or use YouTube Studio for your own upload.")
        }
        if s.contains("private video") || s.contains("sign in") || s.contains("login required") || s.contains("members-only") {
            return ClipError("This video requires access. Check that you can play it and have permission to download it. For your own uploads, you can also use YouTube Studio.")
        }
        if s.contains("does not pass filter") || s.contains("does not pass the filter") {return ClipError("Use a finished video. Live broadcasts are unsupported.")}
        if s.contains("no space left") {return ClipError("Your Mac needs more free space for this export.")}
        if s.contains("403 forbidden") || s.contains("http error 403") || s.contains("server returned 403") {
            return ClipError("YouTube declined the media request. Check access and your yt-dlp version. No clip was copied.")
        }
        if s.contains("unsupported url") || s.contains("unavailable") || s.contains("requested format") || s.contains("drm protected") {
            return ClipError("The video is unavailable or has no supported downloadable stream.")
        }
        if s.contains("unable to download webpage") || s.contains("timed out") || s.contains("nodename nor servname") {
            return ClipError("Could not reach YouTube. Check your connection and try again.")
        }
        return ClipError("yt-dlp could not export this range. Check the end time, video access and installed yt-dlp version.")
    }

    static func validate(_ url:URL,cut:Cut) async throws {
        let asset=AVURLAsset(url:url)
        let actual=try await asset.load(.duration).seconds
        let pictures=try await asset.loadTracks(withMediaType:.video)
        let sound=try await asset.loadTracks(withMediaType:.audio)
        guard actual.isFinite,actual>0,let v=pictures.first else {throw ClipError("No playable frames were returned. Check the time range.")}
        guard abs(actual-cut.duration) < 0.6 else {throw ClipError("The returned duration did not match the selection. Check the end time and try again.")}
        guard let a=sound.first else {throw ClipError("This stream did not return an audio track. No clip was copied.")}
        let vf=try await v.load(.formatDescriptions).first
        let af=try await a.load(.formatDescriptions).first
        guard vf?.mediaSubType.rawValue == kCMVideoCodecType_H264,af?.mediaSubType.rawValue == kAudioFormatMPEG4AAC else {throw ClipError("The media did not convert to H.264 and AAC. Check FFmpeg.")}
    }
}

// One user-confirmed task. No listener, shell evaluation, link-triggered downloads or log files.
final class Job: @unchecked Sendable {
    private let lock=NSLock()
    private var stopped=false
    private var active:Process?
    func cancel() {
        lock.lock()
        stopped=true
        if let p=active, p.isRunning {
            let id=p.processIdentifier
            if id>1 && getpgid(id)==id {kill(-id,SIGTERM)} else {p.terminate()}
        }
        lock.unlock()
    }
    private func check() throws {
        lock.lock()
        defer{lock.unlock()}
        if stopped {throw CancellationError()}
    }
    private func execute(_ tools:Tools, folder:URL, arguments:[String]) throws -> (Int32,String) {
        let p=Process()
        p.executableURL=tools.ytdlp
        p.arguments=arguments
        p.currentDirectoryURL=folder
        var env=ProcessInfo.processInfo.environment
        env["PATH"]=Tools.directories.joined(separator:":")
        env["PYTHONNOUSERSITE"]="1"
        p.environment=env
        p.standardInput=FileHandle.nullDevice
        let out=Pipe()
        p.standardError=out
        p.standardOutput=out
        lock.lock()
        if stopped {lock.unlock();throw CancellationError()}
        do {try p.run()} catch {lock.unlock();throw error}
        active=p
        lock.unlock()
        var tail=Data()
        while true {
            let bytes=out.fileHandleForReading.availableData
            if bytes.isEmpty {break}
            tail.append(bytes)
            if tail.count>131072 {tail=Data(tail.suffix(65536))}
        }
        p.waitUntilExit()
        lock.lock()
        active=nil
        lock.unlock()
        try check()
        return (p.terminationStatus,String(decoding:tail,as:UTF8.self))
    }
    func export(_ c:Cut, access:Access) async throws -> URL {
        let tools=try Tools()
        let fm=FileManager.default
        let dest=Tools.folder
        try fm.createDirectory(at:dest,withIntermediateDirectories:true)
        let dir=dest.appendingPathComponent(".cut-"+UUID().uuidString,isDirectory:true)
        try fm.createDirectory(at:dir,withIntermediateDirectories:false,attributes:[.posixPermissions:0o700])
        defer {try? fm.removeItem(at:dir)}
        let file=dir.appendingPathComponent("clip.mp4")
        let args=tools.arguments(c,access:access)
        let (code,summary)=try execute(tools,folder:dir,arguments:args)
        guard code==0, fm.isReadableFile(atPath:file.path) else {throw Tools.classify(summary)}
        try await Tools.validate(file,cut:c)
        try check()
        let stem="YT_"+c.id+"_"+Cut.clock(c.start)+"_to_"+Cut.clock(c.end)
        let suffix=UUID().uuidString.prefix(5)
        let result=dest.appendingPathComponent(stem.replacingOccurrences(of:":",with:"-")+"_\(suffix).mp4")
        try fm.moveItem(at:file,to:result)
        return result
    }
}

@discardableResult
func copyMP4(_ file:URL,to board:NSPasteboard = .general) -> Bool {
    guard FileManager.default.isReadableFile(atPath:file.path) else {return false}
    board.clearContents()
    return board.writeObjects([file as NSURL])
}
