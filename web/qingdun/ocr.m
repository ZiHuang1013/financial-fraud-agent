#import <Foundation/Foundation.h>
#import <ImageIO/ImageIO.h>
#import <Vision/Vision.h>

static void emitJSON(NSDictionary *payload) {
    NSData *data = [NSJSONSerialization dataWithJSONObject:payload options:0 error:nil];
    [[NSFileHandle fileHandleWithStandardOutput] writeData:data];
}
int main(int argc, const char *argv[]) {
    @autoreleasepool {
        if (argc != 2) {
            emitJSON(@{@"error": @"缺少图片路径"});
            return 2;
        }

        NSString *path = [NSString stringWithUTF8String:argv[1]];
        NSURL *url = [NSURL fileURLWithPath:path];
        CGImageSourceRef source = CGImageSourceCreateWithURL((__bridge CFURLRef)url, NULL);
        CGImageRef image = source ? CGImageSourceCreateImageAtIndex(source, 0, NULL) : NULL;
        if (source) CFRelease(source);
        if (!image) {
            emitJSON(@{@"error": @"无法读取图片，请换用 PNG 或 JPEG 格式"});
            return 3;
        }

        __block NSArray<VNRecognizedTextObservation *> *observations = @[];
        __block NSError *recognitionError = nil;
        VNRecognizeTextRequest *request = [[VNRecognizeTextRequest alloc]
            initWithCompletionHandler:^(VNRequest *completedRequest, NSError *error) {
                recognitionError = error;
                observations = (NSArray<VNRecognizedTextObservation *> *)completedRequest.results ?: @[];
            }];
        request.recognitionLevel = VNRequestTextRecognitionLevelAccurate;
        request.recognitionLanguages = @[@"zh-Hans", @"en-US"];
        request.usesLanguageCorrection = YES;
        request.minimumTextHeight = 0.008;

        VNImageRequestHandler *handler = [[VNImageRequestHandler alloc] initWithCGImage:image options:@{}];
        NSError *performError = nil;
        BOOL success = [handler performRequests:@[request] error:&performError];
        CGImageRelease(image);

        NSError *error = recognitionError ?: performError;
        if (!success || error) {
            NSString *message = error.localizedDescription ?: @"未知错误";
            emitJSON(@{@"error": [@"文字识别失败：" stringByAppendingString:message]});
            return 4;
        }

        observations = [observations sortedArrayUsingComparator:^NSComparisonResult(
            VNRecognizedTextObservation *left,
            VNRecognizedTextObservation *right
        ) {
            CGFloat rowDistance = fabs(CGRectGetMidY(left.boundingBox) - CGRectGetMidY(right.boundingBox));
            if (rowDistance > 0.025) {
                return CGRectGetMidY(left.boundingBox) > CGRectGetMidY(right.boundingBox)
                    ? NSOrderedAscending
                    : NSOrderedDescending;
            }
            return CGRectGetMinX(left.boundingBox) < CGRectGetMinX(right.boundingBox)
                ? NSOrderedAscending
                : NSOrderedDescending;
        }];

        NSMutableArray<NSString *> *lines = [NSMutableArray array];
        double confidenceTotal = 0;
        for (VNRecognizedTextObservation *observation in observations) {
            VNRecognizedText *candidate = [observation topCandidates:1].firstObject;
            NSString *line = [candidate.string stringByTrimmingCharactersInSet:
                NSCharacterSet.whitespaceAndNewlineCharacterSet];
            if (candidate && line.length > 0) {
                [lines addObject:line];
                confidenceTotal += candidate.confidence;
            }
        }

        double confidence = lines.count > 0 ? confidenceTotal / lines.count : 0;
        emitJSON(@{
            @"text": [lines componentsJoinedByString:@"\n"],
            @"lines": lines,
            @"confidence": @(confidence),
            @"engine": @"Apple Vision on-device OCR"
        });
        return 0;
    }
}
