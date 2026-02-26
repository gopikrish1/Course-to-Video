/**
 * CourseVideo — Main Remotion Composition
 *
 * Reads segment + timeline data (passed as props or loaded from JSON),
 * and sequences each segment into its respective scene component
 * with correct frame durations matching the audio timing.
 */
import React from "react";
import { AbsoluteFill, Sequence, Audio, staticFile } from "remotion";
import { CourseVideoData, SegmentData } from "./types";
import { SlideScene } from "./components/SlideScene";
import { CodeScene } from "./components/CodeScene";
import { DiagramScene } from "./components/DiagramScene";

interface CourseVideoProps {
    jobId?: string;
    data?: CourseVideoData;
}

// Default fallback data for Remotion Studio preview
const DEFAULT_DATA: CourseVideoData = {
    title: "Sample Course",
    job_id: "preview",
    segments: [
        {
            id: "seg1",
            type: "slide",
            script: "Welcome to this course!",
            visual: "bullet_points",
            title: "Welcome",
            bullet_points: ["Learn the basics", "Build real projects", "Master the concepts"],
        },
        {
            id: "seg2",
            type: "code",
            script: "Let's write our first function.",
            code: 'def hello(name):\n    """Say hello."""\n    print(f"Hello, {name}!")\n\nhello("World")',
            language: "python",
        },
        {
            id: "seg3",
            type: "slide",
            script: "That's all for today!",
            visual: "bullet_points",
            title: "Summary",
            bullet_points: ["Functions are reusable blocks", "Use def to define them"],
        },
    ],
    timeline: {
        fps: 30,
        segments: [
            { segment_id: "seg1", duration: 5, audio_path: "" },
            { segment_id: "seg2", duration: 8, audio_path: "" },
            { segment_id: "seg3", duration: 5, audio_path: "" },
        ],
    },
};

/**
 * Render the appropriate scene component for a segment type.
 */
const renderScene = (segment: SegmentData) => {
    switch (segment.type) {
        case "code":
            return <CodeScene segment={segment} />;
        case "diagram":
            return <DiagramScene segment={segment} />;
        case "slide":
        default:
            return <SlideScene segment={segment} />;
    }
};

export const CourseVideo: React.FC<CourseVideoProps> = ({ data }) => {
    const videoData = data || DEFAULT_DATA;
    const fps = videoData.timeline.fps || 30;

    // Build a lookup map: segment_id → timeline info
    const timelineMap = new Map(
        videoData.timeline.segments.map((t) => [t.segment_id, t])
    );

    // Calculate frame offsets for each segment
    let currentFrame = 0;
    const sequenceItems = videoData.segments.map((segment) => {
        const timelineEntry = timelineMap.get(segment.id);
        const duration = timelineEntry?.duration || 5; // default 5 seconds
        const durationInFrames = Math.ceil(duration * fps);
        const audioPath = timelineEntry?.audio_path || "";

        const item = {
            segment,
            startFrame: currentFrame,
            durationInFrames,
            audioPath,
        };

        currentFrame += durationInFrames;
        return item;
    });

    return (
        <AbsoluteFill style={{ backgroundColor: "#0f0c29" }}>
            {sequenceItems.map(({ segment, startFrame, durationInFrames, audioPath }) => (
                <Sequence
                    key={segment.id}
                    from={startFrame}
                    durationInFrames={durationInFrames}
                    name={`${segment.type}: ${segment.id}`}
                >
                    {renderScene(segment)}

                    {/* Audio overlay — only when actual audio file exists */}
                    {audioPath && audioPath.length > 0 && (
                        <Audio src={staticFile(`audio/${segment.id}.mp3`)} />
                    )}
                </Sequence>
            ))}
        </AbsoluteFill>
    );
};
