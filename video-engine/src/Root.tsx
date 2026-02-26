/**
 * Root — Remotion entry point
 *
 * Registers the CourseVideo composition with dynamic duration
 * calculated from the timeline data passed via props.
 */
import React from "react";
import { Composition } from "remotion";
import { CourseVideo } from "./CourseVideo";
import { CourseVideoData } from "./types";

export const RemotionRoot: React.FC = () => {
    return (
        <>
            <Composition
                id="CourseVideo"
                component={CourseVideo}
                fps={30}
                width={1920}
                height={1080}
                // Default duration — overridden by calculateMetadata when props are provided
                durationInFrames={30 * 300}
                defaultProps={{}}
                calculateMetadata={async ({ props }) => {
                    const data = (props as { data?: CourseVideoData }).data;
                    if (data?.timeline?.segments) {
                        const fps = data.timeline.fps || 30;
                        const totalDuration = data.timeline.segments.reduce(
                            (sum, s) => sum + s.duration,
                            0
                        );
                        const totalFrames = Math.ceil(totalDuration * fps);
                        return {
                            durationInFrames: totalFrames,
                            fps,
                        };
                    }
                    // Fallback for studio preview
                    return {
                        durationInFrames: 30 * 18, // 18 seconds for preview
                        fps: 30,
                    };
                }}
            />
        </>
    );
};
