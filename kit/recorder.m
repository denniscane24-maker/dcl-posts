// Clip Recorder: plays a YouTube video in its own window (the normal YouTube embed player) and records chosen parts of it, picture and sound.
// ClipRecorder VIDEO_ID OUTDIR tall|wide START-END [START-END ...]     -> OUTDIR/rec_START.mp4, OUTDIR/rec.json, OUTDIR/log.txt
// It never skips ads, signs in or gets round YouTube checks: if the player refuses, it stops and says why.
#import <Cocoa/Cocoa.h>
#import <WebKit/WebKit.h>
#import <ScreenCaptureKit/ScreenCaptureKit.h>
#import <AVFoundation/AVFoundation.h>
static FILE *LOGF; static void say(NSString *f, ...) { va_list a; va_start(a, f); NSString *s = [[NSString alloc] initWithFormat:f arguments:a]; va_end(a); fprintf(LOGF, "%s\n", s.UTF8String); fflush(LOGF); }
@interface App : NSObject <NSApplicationDelegate, SCStreamOutput, SCStreamDelegate, WKScriptMessageHandler>
@property NSWindow *win; @property WKWebView *web; @property SCStream *vs, *as; @property NSString *vid, *dir; @property NSMutableArray *parts, *done; @property BOOL tall;
@property AVAssetWriter *wr; @property AVAssetWriterInput *vi, *ai; @property BOOL rec, begun; @property CMTime t0; @property double from, to, startedAt; @property NSDate *wait; @property dispatch_queue_t q; @property id act; @property int frames, sounds; @property double level;
@end
@implementation App
- (void)quit:(NSString *)why code:(int)c { say(@"%@ %@", c ? @"FAILED:" : @"FINISHED:", why); NSData *j = [NSJSONSerialization dataWithJSONObject:self.done options:NSJSONWritingPrettyPrinted error:nil]; [j writeToFile:[self.dir stringByAppendingPathComponent:@"rec.json"] atomically:YES]; exit(c); }
- (void)applicationDidFinishLaunching:(NSNotification *)n {
  if (!CGPreflightScreenCaptureAccess()) { CGRequestScreenCaptureAccess(); [self quit:@"needs Screen Recording permission (System Settings > Privacy & Security > Screen & System Audio Recording > Clip Recorder), then run again" code:3]; }
  self.act = [NSProcessInfo.processInfo beginActivityWithOptions:NSActivityUserInitiated|NSActivityIdleDisplaySleepDisabled reason:@"recording"]; self.q = dispatch_queue_create("rec", DISPATCH_QUEUE_SERIAL);
  NSRect s = NSScreen.mainScreen.visibleFrame; double h = self.tall ? MIN(1080, s.size.height-10) : MIN(1080, (s.size.width-10)*9/16), w = self.tall ? round(h*9/16) : round(h*16/9); if (h > s.size.height) { h = s.size.height; w = round(h*16/9); }
  self.win = [[NSWindow alloc] initWithContentRect:NSMakeRect(NSMidX(s)-w/2, NSMidY(s)-h/2, w, h) styleMask:NSWindowStyleMaskBorderless backing:NSBackingStoreBuffered defer:NO]; self.win.backgroundColor = NSColor.blackColor; self.win.level = NSFloatingWindowLevel; self.win.title = @"Clip Recorder";
  WKWebViewConfiguration *c = [WKWebViewConfiguration new]; c.mediaTypesRequiringUserActionForPlayback = WKAudiovisualMediaTypeNone; [c.userContentController addScriptMessageHandler:self name:@"yt"];
  self.web = [[WKWebView alloc] initWithFrame:self.win.contentView.bounds configuration:c]; [self.win.contentView addSubview:self.web]; [self.win orderFrontRegardless];
  NSString *html = [NSString stringWithFormat:@"<meta name=referrer content=strict-origin-when-cross-origin><style>html,body,#p{margin:0;width:100%%;height:100%%;background:#000;overflow:hidden}</style><div id=p></div><script src='https://www.youtube.com/iframe_api'></script><script>var P,S=-1;function m(x){webkit.messageHandlers.yt.postMessage(x)}function onYouTubeIframeAPIReady(){P=new YT.Player('p',{width:'100%%',height:'100%%',videoId:'%@',playerVars:{autoplay:0,controls:0,disablekb:1,fs:0,rel:0,iv_load_policy:3,cc_load_policy:0,playsinline:1},events:{onReady:e=>m('ready'),onStateChange:e=>{S=e.data},onError:e=>m('error '+e.data)}})}function go(t){P.unMute();P.setVolume(100);P.seekTo(t,true);P.playVideo()}function st(){return P&&P.getCurrentTime?[P.getCurrentTime(),S,P.getDuration()]:[-1,-1,0]}</script>", self.vid];
  [self.web loadHTMLString:html baseURL:[NSURL URLWithString:@"https://local.dcl.cliprecorder"]];
  dispatch_after(dispatch_time(DISPATCH_TIME_NOW, 40*NSEC_PER_SEC), dispatch_get_main_queue(), ^{ if (!self.vs) [self quit:@"the YouTube player did not load" code:4]; });
}
- (void)userContentController:(WKUserContentController *)u didReceiveScriptMessage:(WKScriptMessage *)m {
  say(@"player: %@", m.body); if ([m.body hasPrefix:@"error"]) [self quit:[@"YouTube player " stringByAppendingString:m.body] code:4]; if ([m.body isEqual:@"ready"] && !self.vs) [self capture];
}
- (void)capture {
  [SCShareableContent getShareableContentExcludingDesktopWindows:NO onScreenWindowsOnly:YES completionHandler:^(SCShareableContent *c, NSError *e) { dispatch_async(dispatch_get_main_queue(), ^{
    if (!c) [self quit:e.localizedDescription code:3]; SCWindow *w = nil; for (SCWindow *x in c.windows) if (x.windowID == self.win.windowNumber) w = x; if (!w) [self quit:@"own window not found" code:5];
    SCStreamConfiguration *v = [SCStreamConfiguration new]; v.width = self.tall ? 1080 : 1920; v.height = self.tall ? 1920 : 1080; v.minimumFrameInterval = CMTimeMake(1, 30); v.showsCursor = NO; v.scalesToFit = YES; v.queueDepth = 8; v.pixelFormat = kCVPixelFormatType_420YpCbCr8BiPlanarVideoRange; v.colorSpaceName = kCGColorSpaceITUR_709; if (@available(macOS 14.0, *)) v.ignoreShadowsSingleWindow = YES;
    SCStreamConfiguration *a = [SCStreamConfiguration new]; a.width = 16; a.height = 16; a.minimumFrameInterval = CMTimeMake(1, 1); a.capturesAudio = YES; a.sampleRate = 48000; a.channelCount = 2;
    self.vs = [[SCStream alloc] initWithFilter:[[SCContentFilter alloc] initWithDesktopIndependentWindow:w] configuration:v delegate:self]; self.as = [[SCStream alloc] initWithFilter:[[SCContentFilter alloc] initWithDisplay:c.displays.firstObject excludingWindows:@[]] configuration:a delegate:self];
    [self.vs addStreamOutput:self type:SCStreamOutputTypeScreen sampleHandlerQueue:self.q error:nil]; [self.as addStreamOutput:self type:SCStreamOutputTypeAudio sampleHandlerQueue:self.q error:nil];
    [self.vs startCaptureWithCompletionHandler:^(NSError *x) { if (x) [self quit:x.localizedDescription code:3]; [self.as startCaptureWithCompletionHandler:^(NSError *y) { if (y) [self quit:y.localizedDescription code:3]; dispatch_async(dispatch_get_main_queue(), ^{ [self next]; }); }]; }];
  }); }];
}
- (void)next {
  if (!self.parts.count) [self quit:[NSString stringWithFormat:@"%lu parts recorded", self.done.count] code:0];
  NSArray *p = [self.parts[0] componentsSeparatedByString:@"-"]; [self.parts removeObjectAtIndex:0]; self.from = [p[0] doubleValue]; self.to = [p[1] doubleValue]; self.wait = [NSDate date]; say(@"part %.1f-%.1f", self.from, self.to);
  [self.web evaluateJavaScript:[NSString stringWithFormat:@"go(%f)", MAX(0, self.from-6)] completionHandler:nil]; [self poll];     // 6 s run-up: the player's title bar has faded by then
}
- (void)poll {
  [self.web evaluateJavaScript:@"st()" completionHandler:^(NSArray *r, NSError *e) {
    double t = [r isKindOfClass:NSArray.class] ? [r[0] doubleValue] : -1; int s = [r isKindOfClass:NSArray.class] ? [r[1] intValue] : -1;
    if (!self.rec) { if (s == 1 && t >= self.from-.4 && t < self.from+1.5) [self begin:t]; else if (-self.wait.timeIntervalSinceNow > 150) [self quit:[NSString stringWithFormat:@"playback never reached %.1f (player time %.1f, state %d)", self.from, t, s] code:4]; }
    else if (t >= self.to+.4 || s == 0) { [self end:t]; return; } else if (s != 1) say(@"  note: player state %d at %.1f (buffering or ad)", s, t);
    dispatch_after(dispatch_time(DISPATCH_TIME_NOW, 40*NSEC_PER_MSEC), dispatch_get_main_queue(), ^{ [self poll]; }); }];
}
- (void)begin:(double)t {
  NSString *f = [self.dir stringByAppendingPathComponent:[NSString stringWithFormat:@"rec_%.1f.mp4", self.from]]; [NSFileManager.defaultManager removeItemAtPath:f error:nil]; NSError *e;
  AVAssetWriter *w = [AVAssetWriter assetWriterWithURL:[NSURL fileURLWithPath:f] fileType:AVFileTypeMPEG4 error:&e]; if (!w) [self quit:e.localizedDescription code:5];
  self.vi = [AVAssetWriterInput assetWriterInputWithMediaType:AVMediaTypeVideo outputSettings:@{AVVideoCodecKey:AVVideoCodecTypeH264, AVVideoWidthKey:@(self.tall ? 1080 : 1920), AVVideoHeightKey:@(self.tall ? 1920 : 1080), AVVideoCompressionPropertiesKey:@{AVVideoAverageBitRateKey:@14000000}}];
  self.ai = [AVAssetWriterInput assetWriterInputWithMediaType:AVMediaTypeAudio outputSettings:@{AVFormatIDKey:@(kAudioFormatMPEG4AAC), AVSampleRateKey:@48000, AVNumberOfChannelsKey:@2, AVEncoderBitRateKey:@192000}];
  self.vi.expectsMediaDataInRealTime = self.ai.expectsMediaDataInRealTime = YES; [w addInput:self.vi]; [w addInput:self.ai]; [w startWriting]; self.startedAt = t; dispatch_sync(self.q, ^{ self.wr = w; self.begun = NO; self.frames = self.sounds = 0; self.level = 0; }); self.rec = YES;
}
- (void)end:(double)t {
  __block AVAssetWriter *w; dispatch_sync(self.q, ^{ w = self.wr; self.wr = nil; [self.vi markAsFinished]; [self.ai markAsFinished]; }); self.rec = NO; NSString *f = w.outputURL.lastPathComponent; [self.web evaluateJavaScript:@"P.pauseVideo()" completionHandler:nil];
  [w finishWritingWithCompletionHandler:^{ dispatch_async(dispatch_get_main_queue(), ^{ say(@"  saved %@: %d frames, loudest sound %.3f, %@", f, self.frames, self.level, w.status == AVAssetWriterStatusCompleted ? @"ok" : w.error.localizedDescription);
    [self.done addObject:@{@"file":f, @"video":self.vid, @"source_start":@(self.startedAt), @"source_end":@(t), @"want":@[@(self.from), @(self.to)], @"frames":@(self.frames), @"peak":@(self.level)}]; [self next]; }); }];
}
- (void)stream:(SCStream *)s didOutputSampleBuffer:(CMSampleBufferRef)b ofType:(SCStreamOutputType)k {
  if (!self.wr || !CMSampleBufferIsValid(b)) return; CMTime p = CMSampleBufferGetPresentationTimeStamp(b);
  if (k == SCStreamOutputTypeScreen) { NSArray *a = (__bridge NSArray *)CMSampleBufferGetSampleAttachmentsArray(b, false); if ([a.firstObject[SCStreamFrameInfoStatus] intValue] != SCFrameStatusComplete) return;
    if (!self.begun) { [self.wr startSessionAtSourceTime:p]; self.t0 = p; self.begun = YES; } if (self.vi.readyForMoreMediaData && [self.vi appendSampleBuffer:b]) self.frames++; }
  else if (k == SCStreamOutputTypeAudio && self.begun && CMTimeCompare(p, self.t0) >= 0) { if (self.ai.readyForMoreMediaData && [self.ai appendSampleBuffer:b]) self.sounds++;
    CMBlockBufferRef d = CMSampleBufferGetDataBuffer(b); size_t n = 0; char *c; if (d && !CMBlockBufferGetDataPointer(d, 0, NULL, &n, &c)) for (size_t i = 0; i+4 <= n; i += 64) { float x = fabsf(*(float *)(c+i)); if (x > self.level && x < 4) self.level = x; } }
}
- (void)stream:(SCStream *)s didStopWithError:(NSError *)e { [self quit:e.localizedDescription code:5]; }
@end
int main(int c, const char **v) { @autoreleasepool {
  if (c < 5) { puts("ClipRecorder VIDEO_ID OUTDIR tall|wide START-END ..."); return 2; }
  App *a = [App new]; a.vid = @(v[1]); a.dir = @(v[2]); a.tall = !strcmp(v[3], "tall"); a.parts = [NSMutableArray new]; a.done = [NSMutableArray new]; [NSFileManager.defaultManager createDirectoryAtPath:a.dir withIntermediateDirectories:YES attributes:nil error:nil];
  LOGF = fopen([a.dir stringByAppendingPathComponent:@"log.txt"].UTF8String, "w"); NSCharacterSet *bad = [[NSCharacterSet characterSetWithCharactersInString:@"abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_"] invertedSet]; if (a.vid.length != 11 || [a.vid rangeOfCharacterFromSet:bad].length) { say(@"FAILED: bad video id"); return 2; }
  for (int i = 4; i < c; i++) [a.parts addObject:@(v[i])]; NSApplication *n = NSApplication.sharedApplication; n.activationPolicy = NSApplicationActivationPolicyRegular; n.delegate = a; [n run]; } }
